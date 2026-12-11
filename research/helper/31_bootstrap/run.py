#!/usr/bin/env python3
"""31 bootstrap: weekly resampling of cold-pool versions. Engine copied verbatim from 62-deep run.py (itself 10/62 engine); original docstring: 62-deep: cold-pool final version (D+gate lag1) deep-dive per GUIDE_FROM_HARK / H standard.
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

# ---------- slot engine (10/62 engine + optional capacity/slippage/open-entry/r-cap) ----------
def run(mask_=None, K=8, Hd=10, lag=1, gate=True, gate_w=20, costs=(0.0025, 0.005, 0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=0,
        capacity_cny=None, slip_tier=None, r_cap=None, r_zero_above=None, entry_open=False):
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
    fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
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
                                   amt_en=float(AMT_BS[ent[j], i]) if np.isfinite(AMT_BS[ent[j], i]) else np.nan,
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
                        i = int(i); hold[j] = i; ent[j] = t; exd[j] = t + Hd
                        amt_en = AMT_BS[t, i]
                        if capacity_cny is not None:
                            slot_cny[j] = cap[j, 0] * capacity_cny
                            frac[j] = 1.0 if not np.isfinite(amt_en) else min(1.0, 0.01 * amt_en / slot_cny[j])
                        else:
                            frac[j] = 1.0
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
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e0 - s0) / 243, s=s0, e=e0, trades=trades)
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

# ---------- 31: versions (selection rationale in report; no new search) ----------
# V0 cold final D+gate lag1 fixed10 K8 (62). Best-3 by pre-stated rule applied to
# already-reported 62/27/28 results: highest 0.5% median among versions NOT
# explicitly rejected as unexecutable/post-hoc (excl. T+1-open 4.372, gate-MA10
# 3.043, trail10 2.762 rejected in 27, K1B1 3.114 phase luck in 28):
#   off_le25 2.714, base 2.535, K10 2.489. Plus V1 no-gate D lag1 (10 original).
# off_le25 is a threshold-scan peak: bootstrapped as upper-bound reference only,
# NOT adopted; bootstrap cannot cure selection bias.
VERSIONS = [
 ("V0_base_D+gate_fixed10_K8", {}),
 ("V1_D_nogate_fixed10_K8", dict(gate=False)),
 ("V2_D+gate_fixed10_K10", dict(K=10)),
 ("V3_D+gate_off25_fixed10_K8_PEAK_REF_ONLY", dict(mask_=cand_mask(c=0.25))),
]
# funnel
elig_day=[int(elig[t].sum()) for t in range(s,e+1)]
cand_day=[int(mask[t].sum()) for t in range(s,e+1)]
print(f"FUNNEL window_days {e-s+1} eligible_per_day med {np.median(elig_day):.0f} mean {np.mean(elig_day):.1f} | candidates_per_day med {np.median(cand_day):.0f} mean {np.mean(cand_day):.2f} zero_cand_days {sum(1 for c in cand_day if c==0)} | gate_above_share {float(np.mean(above[s:e+1])):.3f}",flush=True)
print("TRIALS this_item: 4 versions x 3 costs x (1000 iid-week + 1000 4wk-block) bootstrap, paired week indices across versions/bench, boot_seed 20261211; no new parameter search. Inherited: prior ~15000-set search + 62 variants/27 19 rules/28 112 configs (selection bias not removed by bootstrap).",flush=True)

def weekly_matrix(o,ci):
    # returns (nseed, nweek) weekly log returns, keys
    mats=[]; keys=None
    for k in range(o["curves"].shape[0]):
        keys,a=weekly_series(o["curves"][k,:,ci],o["s"],o["e"]); mats.append(a)
    return keys,np.array(mats)
def bench_weekly(s0,e0):
    wk={}; dd=np.array(days[s0:e0+1])
    for i,dstr in enumerate(dd[1:]):
        key=dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key]=wk.get(key,0.0)+float(np.log1p(mret[s0+1+i]))  # log口径与策略周对数收益一致
    keys=sorted(wk); return keys,np.array([wk[k] for k in keys])

rng=np.random.default_rng(20261211)
NB=1000
# paired indices drawn once, reused for every version/cost/bench
# nweek known after first run; draw lazily with fixed seed sequence documented
runs={}; RES={"versions":{}}
bench=bench_stats(); print(f"BENCH main-board EQW: {bench}",flush=True)
for seg,kw in (("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))):
    print(f"BENCH {seg}: {bench_stats(**kw)}",flush=True)
rc=run(mask_=elig,curve=True)
print("RANDOM-CONTROL gated K8:", {c:summ(rc,ci) for ci,c in enumerate((0.0025,0.005,0.01))}, flush=True)

idx_iid=None; idx_block=None; bkeys=None; bwk=None
boot_rows=[]
for tag,kw in VERSIONS:
    o=run(curve=True,**kw); runs[tag]=o
    summ3={f"cost{c}":summ(o,ci) for ci,c in enumerate((0.0025,0.005,0.01))}
    seg={sg:summ(run(start=kw2.get("start","2021-01-04"),end=kw2.get("end","2026-11-30"),**kw),1)
         for sg,kw2 in (("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02")))}
    yr=yearly(o,1)
    wt=weekly_ttest(o,1); wtr=weekly_ttest(o,1,other=rc)
    # rolling fixed-param: restart each test year 2024-26 (no reselection)
    roll={}
    for y in (2024,2025,2026):
        oo=run(start=f"{y}-01-01",end=("2026-11-30" if y==2026 else f"{y}-12-31"),**kw)
        roll[y]=summ(oo,1)
    roll_cum=round(float(np.prod([roll[y]["med"] for y in roll])),3)
    print(f"VERSION {tag}: {summ3} segments05 {seg} yearly05 {yr} weekly_t_vs_bench {wt} weekly_t_vs_random {wtr} rolling_fixed {roll} rolling_cum {roll_cum}",flush=True)
    RES["versions"][tag]=dict(summ=summ3,segments=seg,yearly={str(k):v for k,v in yr.items()},
        weekly_t_vs_bench=wt,weekly_t_vs_random=wtr,rolling_fixed={str(k):v for k,v in roll.items()},rolling_cum=roll_cum,bootstrap={})
    for ci,cost in enumerate((0.0025,0.005,0.01)):
        keys,W=weekly_matrix(o,ci); nw=W.shape[1]
        if idx_iid is None:
            idx_iid=rng.integers(0,nw,size=(NB,nw))
            # circular 4-week blocks: ceil(nw/4) blocks, truncate
            starts=rng.integers(0,nw,size=(NB,int(np.ceil(nw/4))))
            idx_block=np.concatenate([(starts[:,j:j+1]+np.arange(4))%nw for j in range(starts.shape[1])],axis=1)[:,:nw]
            bkeys,bwk=bench_weekly(o["s"],o["e"])
            assert bkeys==keys, (len(bkeys),len(keys))
            print(f"WEEKS n={nw} first={keys[0]} last={keys[-1]} bench_weekly_log_sum {bwk.sum():.4f} bench_terminal_from_weekly {np.exp(bwk.sum()):.4f} (bench weekly = daily log1p sums; small diff vs BENCH fin from window start alignment)",flush=True)
            # bench bootstrap (paired)
            bt=np.exp(bwk[idx_iid].sum(1)); bb=np.exp(bwk[idx_block].sum(1))
            for nm,arr in (("iid",bt),("block4",bb)):
                q=np.percentile(arr,[5,50,95])
                print(f"BOOT BENCH {nm}: p5 {q[0]:.3f} p50 {q[1]:.3f} p95 {q[2]:.3f} P(<1) {np.mean(arr<1):.3f} P(>=2) {np.mean(arr>=2):.3f}",flush=True)
            RES["bench_boot"]={nm:dict(p5=round(float(np.percentile(a,5)),3),p50=round(float(np.percentile(a,50)),3),p95=round(float(np.percentile(a,95)),3),p_lt1=round(float(np.mean(a<1)),3),p_ge2=round(float(np.mean(a>=2)),3)) for nm,a in (("iid",bt),("block4",bb))}
            globals()["_bt"]=bt; globals()["_bb"]=bb
        med_wk=np.median(W,axis=0)  # weekly log ret of median-of-seeds approx: median across seeds per week
        # exact median curve weekly:
        _,medcurve_wk=weekly_series(np.median(o["curves"][:,:,ci],axis=0),o["s"],o["e"])
        for nm,idx,bench_arr in (("iid",idx_iid,_bt),("block4",idx_block,_bb)):
            term_med=np.exp(medcurve_wk[idx].sum(1))
            # seed+week: draw seed per replicate (same rng stream order fixed)
            seed_draw=rng.integers(0,W.shape[0],size=NB)
            term_sw=np.exp(np.array([W[seed_draw[b],idx[b]].sum() for b in range(NB)]))
            for layer,arr in (("median_curve",term_med),("seed_plus_week",term_sw)):
                q=np.percentile(arr,[5,50,95])
                row=dict(version=tag,cost=cost,method=nm,layer=layer,p5=round(float(q[0]),3),p50=round(float(q[1]),3),p95=round(float(q[2]),3),
                         p_lt1=round(float(np.mean(arr<1)),3),p_ge2=round(float(np.mean(arr>=2)),3),
                         p_lt_bench_paired=round(float(np.mean(arr<bench_arr)),3),
                         orig_terminal_medcurve=round(float(np.exp(medcurve_wk.sum())),3))
                boot_rows.append(row)
                print(f"BOOT {tag} cost{cost} {nm} {layer}: p5 {row['p5']} p50 {row['p50']} p95 {row['p95']} P(<1) {row['p_lt1']} P(>=2) {row['p_ge2']} P(<bench_paired) {row['p_lt_bench_paired']} orig_medcurve_terminal {row['orig_terminal_medcurve']}",flush=True)
                RES["versions"][tag]["bootstrap"][f"{cost}|{nm}|{layer}"]=row
    # weekly autocorr diagnostic (median curve, 0.5%)
    _,mw=weekly_series(np.median(o["curves"][:,:,1],axis=0),o["s"],o["e"])
    ac=[round(float(np.corrcoef(mw[:-lag],mw[lag:])[0,1]),3) for lag in (1,2,4)]
    print(f"WEEKLY-AUTOCORR {tag} lag1/2/4 {ac} weekly_logret mean {mw.mean():.5f} sd {mw.std(ddof=1):.5f} n {len(mw)}",flush=True)
    RES["versions"][tag]["weekly_autocorr"]=ac
pd.DataFrame(boot_rows).to_csv(f"{OUT}/bootstrap.csv",index=False)
RES["meta"]=dict(boot_seed=20261211,n_boot=NB,methods="iid week resample (paired indices) + circular 4-week block; layers: median curve, seed+week",
  selection="best3 rule stated in code header; off25 peak ref only not adopted",
  trials="4 versions x3 costs x2 methods x2 layers x1000; inherited ~15000 search",
  unverified="real slippage, earnings filter, deterministic pick vs random-seed pick: 未核实 (same as 62-deep)")
json.dump(RES,open(f"{OUT}/results.json","w"),ensure_ascii=False,indent=1,default=str)
print("SAVED results.json + bootstrap.csv",flush=True)
