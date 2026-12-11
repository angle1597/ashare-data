#!/usr/bin/env python3
"""62-deep: cold-pool final version (D+gate lag1) deep-dive per GUIDE_FROM_HARK / H standard.
Reuses the exact engine formulas of 10_cold_v2/run.py + 62_cold_final/run.py
(same features, eligibility with real per-day isST, slot engine, seeds 0..29,
flat round-trip cost per slot capital: cap *= 1 + r - cost). Extensions only:
breakeven cost scan, monthly concentration, early-segment decomposition,
capacity cap (single ticket <= 1% of entry-day turnover; accounts 100k/500k/2M CNY,
uninvested excess stays cash), turnover-tier slippage stress, >=5 variants,
best/worst trades audit, control weekly t (bench + gated random), rolling OOS
(train 3y -> test next year), regime/failure splits, risk stats.
Data: ~/workspace/18w-work/data/cache_full5_v2.npz (1500x3446, 2020-09-28..2026-12-08)
      + bs_aligned_v2.npz (real isST, amt in CNY) + full5_last_traded_v2.npy + meta.csv (names).
Window 2021-01-04..2026-11-30. Base must reproduce 62: 0.5% med 2.535 p10 2.185 mdd -0.216.
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]
syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
AMT_BS = bs["amt"].astype(float)  # CNY (verified amt/(close*vol_lots) median ~100)
last_traded = np.load(f"{W}/full5_last_traded_v2.npy")
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
name_of = {r.code.replace(".", ""): r.name for r in meta.itertuples()}
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")

# ---------- features (identical to 10_cold_v2/run.py) ----------
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0)  # close*vol(lots); amt20 ranking only, as before
amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300:
            continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o + 0.5) / len(idx)
    return P_
r20p = pct(r20, elig); amtp = pct(amt20, elig); offp = pct(off60, elig)
def cand_mask(a=0.4, b=0.2, c=0.2):
    return elig & (r20p > 1 - a) & (amtp <= b) & (offp <= c)
mask = cand_mask()
P = np.cumprod(1 + Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mret)
def gate_above(w=20):
    ma = pd.Series(lvl).rolling(w).mean().values
    return lvl > ma
above = gate_above(20)
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} ({e - s + 1} trading days, yrs={(e - s) / 243:.2f})")

# prior-5d mean turnover (CNY), excl entry day: amt5[t]=mean AMT_BS[t-5:t]; nan if any missing/nonfinite
AMT5=np.full_like(AMT_BS,np.nan)
_cs=np.nancumsum(np.where(np.isfinite(AMT_BS),AMT_BS,0),axis=0); _cn=np.cumsum(np.isfinite(AMT_BS),axis=0)
AMT5[5:]=(_cs[4:-1]-np.vstack([np.zeros((1,N)),_cs[:-6]]))/5.0
_ok=(_cn[4:-1]-np.vstack([np.zeros((1,N)),_cn[:-6]]))>=1
AMT5[5:]=np.where(_ok,AMT5[5:],np.nan)  # suspended days amt=0 in sum/5; nan only if all 5 missing
# ---------- slot engine (10/62 engine + optional capacity/slippage/open-entry/r-cap) ----------
def run(mask_=None, K=8, Hd=10, lag=1, gate=True, gate_w=20, costs=(0.0025, 0.005, 0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=0,
        capacity_cny=None, slip_tier=None, r_cap=None, r_zero_above=None, entry_open=False, liq_pct=None, liq_mode="partial"):
    """collect: 0 none, 1 seed0 trades, 2 all-seed trades.
    capacity_cny: initial account CNY; per-ticket invested CNY <= 1% of entry-day
      turnover (AMT_BS); excess of the slot stays cash (earns 0). Single cost col used.
    slip_tier: (amt_threshold_cny, extra_roundtrip_cost) added when entry amt < threshold.
    r_cap / r_zero_above: cap gross trade return / zero it if above threshold."""
    mask_ = mask if mask_ is None else mask_
    s0 = days.index(next(x for x in days if x >= start))
    e0 = max(i for i, x in enumerate(days) if x <= end)
    okday = gate_above(gate_w) if gate else np.ones(T, bool)
    cands = [None] * T
    for t in range(s0, e0):
        if not okday[t]:
            continue
        if entry_open:  # signal t-1 close, buy t open: only traded-at-open known then
            mm = mask_[t - 1] & traded[t] & np.isfinite(O[t]) & (O[t] > 0)
        else:
            mm = mask_[t - lag] & traded[t] & ~luS[t]
            if lag:
                mm = mm & elig[t]
        idx = np.where(mm)[0]
        if len(idx):
            cands[t] = idx
    nc = len(costs)
    fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim); ATT=[0]; BIND=[0]; SKIP=[0]; MISS=[0]
    curves = []; trades = []; expo = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K
        frac = [1.0] * K; extra = [0.0] * K; slot_cny = [np.nan] * K
        eq = np.zeros((e0 - s0 + 1, nc)); ex_daily = np.zeros(e0 - s0 + 1); tl = []
        for t in range(s0, e0 + 1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i] / P[ent[j], i] - 1
                    if entry_open and np.isfinite(O[ent[j], i]) and O[ent[j], i] > 0:
                        r = (1 + r) * Cf[ent[j], i] / O[ent[j], i] - 1
                    r_raw = r
                    if r_cap is not None:
                        r = min(r, r_cap)
                    if r_zero_above is not None and r > r_zero_above:
                        r = 0.0
                    cap[j] *= (1 + frac[j] * (r - np.array(costs) - extra[j]))
                    tl.append(dict(seed=k, ent=ent[j], ex=t, i=int(i), r=float(r_raw),
                                   f=float(frac[j]), extra=float(extra[j]),
                                   amt5_en=float(AMT5[ent[j], i]) if np.isfinite(AMT5[ent[j], i]) else np.nan, amt_en=float(AMT_BS[ent[j], i]) if np.isfinite(AMT_BS[ent[j], i]) else np.nan,
                                   amt_ex=float(AMT_BS[t, i]) if np.isfinite(AMT_BS[t, i]) else np.nan,
                                   slot_cny_en=float(slot_cny[j])))
                    hold[j] = -1
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        i = int(i); amt_en = AMT_BS[t, i]
                        if liq_pct is not None:
                            ATT[0]+=1; slot_cny[j]=cap[j,0]*capacity_cny; a5=AMT5[t,i]
                            if not np.isfinite(a5) or a5<=0:
                                MISS[0]+=1; SKIP[0]+=1; continue
                            capamt=liq_pct*a5
                            if capamt < slot_cny[j]-1e-9:
                                BIND[0]+=1
                                if liq_mode=="skip":
                                    SKIP[0]+=1; continue
                            frac[j]=min(1.0, capamt/slot_cny[j])
                        elif capacity_cny is not None:
                            slot_cny[j] = cap[j, 0] * capacity_cny
                            frac[j] = 1.0 if not np.isfinite(amt_en) else min(1.0, 0.01 * amt_en / slot_cny[j])
                        else:
                            frac[j] = 1.0
                        hold[j] = i; ent[j] = t; exd[j] = t + Hd
                        extra[j] = slip_tier[1] if (slip_tier and np.isfinite(amt_en) and amt_en < slip_tier[0]) else 0.0
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0:
                    v[j] = cap[j] * (1 + frac[j] * (P[t, i] / P[ent[j], i] - 1))
            eq[t - s0] = v.sum(0)
            ex_daily[t - s0] = sum(1 for h in hold if h >= 0) / K
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq / pk - 1).min(0); ntr[k] = len(tl)
        if curve:
            curves.append(eq); expo.append(ex_daily)
        if collect == 2 or (collect == 1 and k == 0):
            trades.extend(tl)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e0 - s0) / 243, s=s0, e=e0, trades=trades, att=ATT[0], bind=BIND[0], skip=SKIP[0], miss=MISS[0])
    if curve:
        out["curves"] = np.array(curves); out["expo"] = np.array(expo)
    return out

def summ(o, ci=1):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]; med = np.median(f)
    return dict(med=round(float(med), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3), cagr=round(float(med ** (1 / o["yrs"]) - 1), 3),
                mdd_med=round(float(np.median(md)), 3), ntr=int(np.median(o["ntr"])))

def yearly(o, ci=1):
    cur = o["curves"][:, :, ci]; dd = np.array(days[o["s"]:o["e"] + 1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        if len(idx) == 0:
            continue
        i0 = max(idx[0] - 1, 0); i1 = idx[-1]
        rr = cur[:, i1] / cur[:, i0] - 1 if y > 2021 else cur[:, i1] - 1
        yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    return yr

def bench_stats(start="2021-01-04", end="2026-11-30"):
    s0 = days.index(next(x for x in days if x >= start))
    e0 = max(i for i, x in enumerate(days) if x <= end)
    lv = np.cumprod(1 + mret[s0 + 1:e0 + 1])
    pk = np.maximum.accumulate(lv)
    dd = np.array(days[s0:e0 + 1]); by = {}; prev = 1.0
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd[1:]])[0]
        if len(idx) == 0:
            continue
        v = lv[idx[-1]]; by[y] = round(float(v / prev - 1), 3); prev = v
    return dict(fin=round(float(lv[-1]), 3), mdd=round(float((lv / pk - 1).min()), 3), by_year=by)

def weekly_series(curve_vals, s0, e0):
    dd = np.array(days[s0:e0 + 1])
    lr = np.diff(np.log(curve_vals))
    wk = {}
    for i, dstr in enumerate(dd[1:]):
        key = dt.date.fromisoformat(dstr).isocalendar()[:2]
        wk[key] = wk.get(key, 0.0) + lr[i]
    keys = sorted(wk)
    return keys, np.array([wk[k] for k in keys])

def weekly_ttest(o, ci=1, other=None):
    """Paired t on weekly log returns: strat median curve vs bench (other=None)
    or vs other run's median curve."""
    cur = np.median(o["curves"][:, :, ci], axis=0)
    keys, a = weekly_series(cur, o["s"], o["e"])
    if other is None:
        br = mret[o["s"] + 1:o["e"] + 1]
        wk = {}
        dd = np.array(days[o["s"]:o["e"] + 1])
        for i, dstr in enumerate(dd[1:]):
            key = dt.date.fromisoformat(dstr).isocalendar()[:2]
            wk[key] = wk.get(key, 0.0) + br[i]
        b = np.array([wk[k] for k in keys])
    else:
        ocur = np.median(other["curves"][:, :, ci], axis=0)
        _, b = weekly_series(ocur, other["s"], other["e"])
    t, p = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a - b)), 4),
                t=round(float(t), 2), p=round(float(p), 4),
                mean_wk_strat=round(float(np.mean(a)), 4), mean_wk_other=round(float(np.mean(b)), 4))


# ---------- item 30 main ----------
# Pre-registered rules (written before seeing grid results):
#  amt5 = mean of bs amt (CNY) over prior 5 trading days t-5..t-1, entry day t excluded.
#  partial (primary): invest min(slot_cny, liq_pct*amt5); excess stays cash in slot; no replacement pick.
#  skip (sensitivity): if liq_pct*amt5 < slot_cny, do not fill that slot that day; no same-day replacement.
#  amt5 missing/nonpositive: skip in both modes, counted. Sell side unconstrained (diagnostic only).
print("RULES partial=primary(min(slot,pct*amt5),excess cash,no replacement) skip=sensitivity(cap<slot -> no fill,no same-day replacement) amt5=sum bs amt CNY t-5..t-1 /5 excl entry day, suspended day amt=0; all-5-missing -> skip counted (v1 all-5-required caused 30 miss-skips and cascade seed noise med 2.39 with zero binds, corrected); sell unconstrained diagnostic only",flush=True)
# amt field check
vv=np.isfinite(AMT_BS)&traded&(Cf>0)&(np.nan_to_num(V)>0)
ratio=(AMT_BS[vv]/(Cf[vv]*V[vv]))
print(f"AMT-FIELD bs amt CNY check amt/(close*vol_lots): med {np.median(ratio):.3f} p10 {np.percentile(ratio,10):.3f} p90 {np.percentile(ratio,90):.3f} n {vv.sum()} (100 => vol in lots, amt in CNY)",flush=True)
# funnel
win=slice(s,e+1)
print(f"FUNNEL window_days {e-s+1} gate_above_days {int(above[win].sum())} elig_stockdays {int(elig[win].sum())} cand_stockdays {int(mask[win].sum())} cand_days_gt0 {int((mask[win].sum(1)>0).sum())} amt5_missing_share_elig {float(np.isnan(AMT5[win][elig[win]]).mean()):.4f}",flush=True)
base=run(curve=True,collect=2)
B={f"cost{c}":summ(base,ci) for ci,c in enumerate((0.0025,0.005,0.01))}
B["yearly_0.5%"]=yearly(base,1)
for seg,kw in (("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))):
    B[seg]=summ(run(**kw),1)
B["weekly_ttest_vs_bench"]=weekly_ttest(base,1)
print(f"BASE D+gate lag1 no-cap: {B}",flush=True)
print(f"BENCH main-board EQW: {bench_stats()} seg21-23 {bench_stats(end='2023-12-29')} seg24-26 {bench_stats(start='2024-01-02')}",flush=True)
rc=run(mask_=elig,curve=True)
print(f"RANDOM-CONTROL gated: cost0.005 {summ(rc,1)} weekly strat-vs-random {weekly_ttest(base,1,other=rc)}",flush=True)
tr=pd.DataFrame(base["trades"])
print(f"BASE-TRADES pooled {len(tr)} per-seed med {int(np.median(base['ntr']))} amt5_en CNY med {tr['amt5_en'].median():.0f} p10 {tr['amt5_en'].quantile(.1):.0f} p90 {tr['amt5_en'].quantile(.9):.0f} amt_en med {tr['amt_en'].median():.0f} slot_cny_at_100k med {(tr['slot_cny_en']).median() if tr['slot_cny_en'].notna().any() else float('nan'):.0f}",flush=True)
# slot size implied: initial slot = acct/8; distribution of required participation at entry (slot0/amt5)
for acct in (100000,500000,2000000):
    part=(acct/8)/tr['amt5_en']
    print(f"PARTICIPATION acct={acct} initial-slot/amt5 med {part.median():.4f} p90 {part.quantile(.9):.4f} share>1% {(part>0.01).mean():.4f} share>2% {(part>0.02).mean():.4f} share>5% {(part>0.05).mean():.4f}",flush=True)
RES={"base":B,"grid":{}}
def cell(acct,pct,mode,**kw):
    o=run(costs=(0.005,),capacity_cny=acct,liq_pct=pct,liq_mode=mode,collect=2,curve=True,**kw)
    t=pd.DataFrame(o["trades"])
    d=dict(**summ(o,0),att=o["att"],bind=o["bind"],skip=o["skip"],miss=o["miss"],
      bind_rate_att=round(o["bind"]/o["att"],4) if o["att"] else None,
      skip_rate_att=round(o["skip"]/o["att"],4) if o["att"] else None,
      mean_f=round(float(t["f"].mean()),4) if len(t) else None,
      med_f=round(float(t["f"].median()),4) if len(t) else None,
      decay_vs_base_med=round(summ(o,0)["med"]-B["cost0.005"]["med"],3),
      yearly=yearly(o,0))
    # exit diagnostic: invested*(1+r) vs pct*amt5 at exit day (prior5 before exit)
    if len(t):
        ex5=np.array([AMT5[int(x),int(i)] for x,i in zip(t["ex"],t["i"])])
        inv=t["slot_cny_en"].values*t["f"].values*(1+t["r"].values)
        d["exit_bind_share_diag"]=round(float(np.nanmean(inv>pct*ex5)),4)
    return o,d
for mode in ("partial","skip"):
  for acct in (100000,500000,2000000):
    for pct in (0.01,0.02,0.05):
        o,d=cell(acct,pct,mode)
        if mode=="partial":
            for seg,kw in (("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))):
                oo,_=cell(acct,pct,mode,**kw); d[seg]=summ(oo,0)
        print(f"GRID mode={mode} acct={acct} pct={pct}: {d}",flush=True)
        RES["grid"][f"{mode}|{acct}|{pct}"]=d
        if mode=="partial" and acct==2000000 and pct==0.01:
            print(f"WEEKLY-T worst-cell(200w,1%,partial) vs bench: {weekly_ttest(o,0)}",flush=True)
            t=pd.DataFrame(o["trades"]); t["entry_day"]=[days[x] for x in t["ent"]]; t["exit_day"]=[days[x] for x in t["ex"]]
            t["sym"]=[syms[x] for x in t["i"]]; t.to_csv(os.path.join(OUT,"trades_worst_cell.csv"),index=False)
# rolling fixed-rule test years (no parameter fitted in this item; cap grid is sensitivity, not selection)
for y in (2024,2025,2026):
    kw=dict(start=f"{y}-01-01",end=f"{y}-12-31")
    ob=run(costs=(0.005,),**kw); ow,_=cell(2000000,0.01,"partial",**kw)
    print(f"ROLLING-FIXED test{y} (empty start, params fixed from 62): base {summ(ob,0)} worst-cell {summ(ow,0)}",flush=True)
# cost sensitivity of worst cell
for c in (0.0025,0.005,0.01):
    o=run(costs=(c,),capacity_cny=2000000,liq_pct=0.01,liq_mode="partial")
    print(f"WORST-CELL-COST cost={c}: {summ(o,0)}",flush=True)
# seed0 base trades file
t0=tr[tr.seed==0].copy(); t0["entry_day"]=[days[x] for x in t0["ent"]]; t0["exit_day"]=[days[x] for x in t0["ex"]]; t0["sym"]=[syms[x] for x in t0["i"]]
t0.to_csv(os.path.join(OUT,"trades_base_seed0.csv"),index=False)
json.dump(RES,open(os.path.join(OUT,"results.json"),"w"),indent=1,default=str)
print("TRIALS primary_grid=9 (3 acct x 3 pct, partial) + skip_sensitivity=9 + base; no cell selected as new strategy; inherited selection ~15000 param sets from prior rounds (62 report) not washed out",flush=True)
print("DONE",flush=True)
# appended audit prints (best/worst seed0 + grid csv)
rows=[]
for k,v in RES["grid"].items():
    mode,acct,pct=k.split("|"); rows.append(dict(mode=mode,acct=int(acct),pct=float(pct),med=v["med"],p10=v["p10"],p90=v["p90"],mdd=v["mdd_med"],ntr=v["ntr"],att=v["att"],bind_rate=v["bind_rate_att"],skip_rate=v["skip_rate_att"],mean_f=v["mean_f"],decay=v["decay_vs_base_med"],exit_bind_diag=v["exit_bind_share_diag"]))
pd.DataFrame(rows).to_csv(os.path.join(OUT,"grid.csv"),index=False)
for tag,tt in (("BEST10",t0.nlargest(10,"r")),("WORST10",t0.nsmallest(10,"r"))):
    print(tag+" seed0: "+"; ".join(f"{r.sym} {r.entry_day}->{r.exit_day} r={r.r:.4f} amt5={r.amt5_en:.0f}" for r in tt.itertuples()),flush=True)
