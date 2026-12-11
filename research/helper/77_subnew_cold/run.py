#!/usr/bin/env python3
"""HELPER_TODO #77 sub-new (listed 1-3y) cold pool: 62-deep D+gate lag1 x listing age.

Pre-declared (before running):
 Mechanism: 1-3y after IPO the initial hype/lockup overhang has faded, research
  coverage is thin and early holders capitulate, so a cold/deep-drawdown sub-new
  stock may be neglected beyond fundamentals; money from IPO-chasers exiting and
  institutions that cannot yet size it. Failure regime: genuine post-IPO earnings
  collapse / lockup-release supply waves / small-cap liquidity crunch; sub-new
  cold may be adverse selection (bad IPOs) not neglect.
 Listing date: local meta.csv ipoDate (baostock-style snapshot, ~/workspace/18w-work
  /data/meta.csv) joined by 6-digit code; 3397/3446 panel syms covered, the 49
  missing syms never trade in panel (verified in-script), so no left-truncation
  approximation needed. Snapshot vintage / ipoDate accuracy vs exchange: 未核实.
  Age at signal day T = calendar days(T - ipoDate). Bands: LT1 <365, 13 [365,1095),
  35 [1095,1825), 052 [183,730), 14 [365,1460). Note baseline elig requires
  >=120 traded days, so LT1 effectively ~0.5-1y.
 Arms (all: 62-deep cold mask, K=8, hold10, lag1 T+1 close buy, gate MA20, 30 seeds):
  BASE    cold, random fill (must reproduce 2.5349 @0.5%)
  PRI13   cold, age 1-3y candidates fill free slots first (random within tier)
  ONLY13  cold AND age 1-3y only (independent basket)
  PRI_LT1 / PRI35  age <1y / 3-5y priority (control bands)
  PRI052 / PRI14   age 0.5-2y / 1-4y priority (+-one-band sensitivity)
Data: cache_full5_v2.npz + bs_aligned_v2.npz + data/meta.csv (~/workspace/18w-work).
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
r20p = pct(r20, elig); amtp = pct(amt20, elig); offp = pct(off60, elig)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)   # 62-deep D: 0.4/0.2/0.2
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
above = lvl > pd.Series(lvl).rolling(20).mean().values
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} ({e-s+1} trading days, yrs={(e-s)/243:.2f})")

# ---------- listing age from meta.csv ipoDate ----------
code6_of_col = [x[-6:] for x in syms]; col_of_code6 = {c: i for i, c in enumerate(code6_of_col)}
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
meta["c6"] = meta.code.astype(str).str[-6:]
ipo_of = dict(zip(meta.c6, meta.ipoDate))
ord_days = np.array([dt.date.fromisoformat(x).toordinal() for x in days])
ipo_ord = np.full(N, np.nan)
for j, c6 in enumerate(code6_of_col):
    v = ipo_of.get(c6)
    if isinstance(v, str) and len(v) >= 10:
        ipo_ord[j] = dt.date.fromisoformat(v[:10]).toordinal()
missing = np.isnan(ipo_ord)
print(f"IPO meta_rows={len(meta)} panel_syms={N} covered={int((~missing).sum())} missing={int(missing.sum())} "
      f"missing_traded_cells={int(traded[:, missing].sum())} ipo_range={meta.ipoDate.min()}..{meta.ipoDate.max()} "
      f"meta_status={meta.status.value_counts(dropna=False).to_dict()} outDate_nonnull={int(meta.outDate.notna().sum())}")
AGE = ord_days[:, None] - ipo_ord[None, :]          # calendar days since IPO, NaN if unknown
BANDS = {"LT1": AGE < 365, "13": (AGE >= 365) & (AGE < 1095), "35": (AGE >= 1095) & (AGE < 1825),
         "052": (AGE >= 183) & (AGE < 730), "14": (AGE >= 365) & (AGE < 1460),
         "GE5": AGE >= 1825}
AGE13 = BANDS["13"]
for tag, B in BANDS.items():
    cw = mask[s:e+1]; ew = elig[s:e+1]
    print(f"SUPPLY {tag}: cold_cand_days={int(cw.sum())} share_of_cold={float(B[s:e+1][cw].mean()):.4f} "
          f"share_of_elig={float(B[s:e+1][ew].mean()):.4f} cand_per_day={float((B[s:e+1]&cw).sum()/(e-s+1)):.3f}")
    for y in range(2021, 2027):
        tt = [t for t in range(s, e+1) if days[t][:4] == str(y)]; c_ = mask[tt]
        if c_.sum(): print(f"SUPPLY {tag} {y}: cold_cand={int(c_.sum())} share={float(B[tt][c_].mean()):.4f} band_per_day={float((B[tt]&c_).sum()/len(tt)):.3f}")
print(f"SUPPLY age_unknown_cold_cand_days={int((np.isnan(AGE[s:e+1]) & mask[s:e+1]).sum())}")
# candidate-level forward return by band (signal T, buy T+1 close, sell T+11 close, gross; overlapping, descriptive only)
for tag, B in BANDS.items():
    rs = []
    for t in range(s, e-11):
        if not above[t+1]: continue
        idx = np.where(mask[t] & B[t] & traded[t+1] & ~luS[t+1] & elig[t+1])[0]
        if len(idx): rs.extend((P[t+11, idx]/P[t+1, idx]-1).tolist())
    rs = np.array(rs)
    if len(rs): print(f"CAND-FWD10 {tag}: n_cand_days={len(rs)} mean_gross={rs.mean():.5f} median={np.median(rs):.5f} win_gross={float((rs>0).mean()):.4f}")
rs = []
for t in range(s, e-11):
    if not above[t+1]: continue
    idx = np.where(mask[t] & traded[t+1] & ~luS[t+1] & elig[t+1])[0]
    if len(idx): rs.extend((P[t+11, idx]/P[t+1, idx]-1).tolist())
rs = np.array(rs); print(f"CAND-FWD10 ALL-COLD: n_cand_days={len(rs)} mean_gross={rs.mean():.5f} median={np.median(rs):.5f} win_gross={float((rs>0).mean()):.4f}")

# ---------- slot engine (62-deep + priority tier) ----------
def run(mask_=None, prio=None, K=8, Hd=10, costs=(0.0025,0.005,0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=0, capacity_cny=None):
    """prio: bool matrix; candidates with prio[signal_day] fill free slots first."""
    mask_ = mask if mask_ is None else mask_
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T; cand_hi = [None]*T
    for t in range(s0, e0):
        if not above[t]: continue
        mm = mask_[t-1] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx):
            cands[t] = idx
            cand_hi[t] = prio[t-1, idx] if prio is not None else np.zeros(len(idx), bool)
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; trades = []; expo = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        frac = [1.0]*K; hi_flag = [False]*K
        eq = np.zeros((e0-s0+1, nc)); ex_daily = np.zeros(e0-s0+1); tl = []
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1 + frac[j]*(r - np.array(costs)))
                    tl.append(dict(seed=k, ent=ent[j], ex=t, i=int(i), r=float(r), hi=bool(hi_flag[j]),
                                   age_days=float(AGE[ent[j]-1, i]) if np.isfinite(AGE[ent[j]-1, i]) else np.nan, f=float(frac[j]),
                                   amt_en=float(AMT_BS[ent[j], i]) if np.isfinite(AMT_BS[ent[j], i]) else np.nan))
                    hold[j] = -1
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    keep = [q for q, i in enumerate(cands[t]) if i not in held]
                    cl = [int(cands[t][q]) for q in keep]; hi = [bool(cand_hi[t][q]) for q in keep]
                    hi_list = [i for i, h in zip(cl, hi) if h]; lo_list = [i for i, h in zip(cl, hi) if not h]
                    if prio is not None: rng.shuffle(hi_list); rng.shuffle(lo_list)
                    pick = (hi_list + lo_list)[:len(free)] if prio is not None else list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd; hi_flag[j] = bool(prio[t-1, i]) if prio is not None else bool(AGE13[t-1, i])
                        if capacity_cny is not None:
                            slot_cny = cap[j, 0]*capacity_cny; a = AMT_BS[t, i]
                            frac[j] = 1.0 if not np.isfinite(a) else min(1.0, 0.01*a/slot_cny)
                        else: frac[j] = 1.0
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*(1 + frac[j]*(P[t, hold[j]]/P[ent[j], hold[j]]-1))
            eq[t-s0] = v.sum(0); ex_daily[t-s0] = sum(1 for h in hold if h >= 0)/K
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = len(tl)
        if curve: curves.append(eq); expo.append(ex_daily)
        if collect == 2 or (collect == 1 and k == 0): trades.extend(tl)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e0-s0)/243, s=s0, e=e0, trades=trades)
    if curve: out["curves"] = np.array(curves); out["expo"] = np.array(expo)
    return out

def summ(o, ci=1):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]; med = np.median(f)
    return dict(med=round(float(med),4), p10=round(float(np.percentile(f,10)),4),
                p90=round(float(np.percentile(f,90)),4), cagr=round(float(med**(1/o["yrs"])-1),4),
                mdd_med=round(float(np.median(md)),4), ntr=int(np.median(o["ntr"])))
def yearly(o, ci=1):
    cur = o["curves"][:, :, ci]; dd = np.array(days[o["s"]:o["e"]+1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        if not len(idx): continue
        i0 = max(idx[0]-1, 0); i1 = idx[-1]
        rr = cur[:, i1]/cur[:, i0]-1 if y > 2021 else cur[:, i1]-1
        yr[y] = (round(float(np.median(rr)),4), round(float(np.percentile(rr,10)),4))
    return yr
def bench_stats(start="2021-01-04", end="2026-11-30"):
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    lv = np.cumprod(1+mret[s0+1:e0+1]); pk = np.maximum.accumulate(lv)
    dd = np.array(days[s0:e0+1]); by = {}; prev = 1.0
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd[1:]])[0]
        if not len(idx): continue
        v = lv[idx[-1]]; by[y] = round(float(v/prev-1),4); prev = v
    return dict(fin=round(float(lv[-1]),4), mdd=round(float((lv/pk-1).min()),4), by_year=by)
def weekly_series(vals, s0, e0):
    dd = np.array(days[s0:e0+1]); lr = np.diff(np.log(vals)); wk = {}
    for i, dstr in enumerate(dd[1:]):
        key = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key] = wk.get(key,0.0)+lr[i]
    keys = sorted(wk); return keys, np.array([wk[k] for k in keys])
def weekly_ttest(o, ci=1, other=None):
    cur = np.median(o["curves"][:, :, ci], axis=0); keys, a = weekly_series(cur, o["s"], o["e"])
    if other is None:
        br = mret[o["s"]+1:o["e"]+1]; wk = {}
        dd = np.array(days[o["s"]:o["e"]+1])
        for i, dstr in enumerate(dd[1:]):
            key = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key] = wk.get(key,0.0)+br[i]
        b = np.array([wk[k] for k in keys])
    else:
        _, b = weekly_series(np.median(other["curves"][:, :, ci], axis=0), other["s"], other["e"])
    t, p = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a-b)),5), t=round(float(t),3), p=round(float(p),4))

RES = {}
ARMS = {
 "BASE":    dict(),
 "PRI13":   dict(prio=BANDS["13"]),
 "ONLY13":  dict(mask_=mask & BANDS["13"]),
 "PRI_LT1": dict(prio=BANDS["LT1"]),
 "PRI35":   dict(prio=BANDS["35"]),
 "PRI052":  dict(prio=BANDS["052"]),
 "PRI14":   dict(prio=BANDS["14"]),
}
runs = {}
for tag, kw in ARMS.items():
    o = run(curve=True, collect=2, **kw); runs[tag] = o
    tr = pd.DataFrame(o["trades"])
    rec = {f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025,0.005,0.01))}
    rec["yearly_0.5%"] = yearly(o, 1)
    rec["seg_2021-23"] = summ(run(end="2023-12-29", **kw), 1)
    rec["seg_2024-26"] = summ(run(start="2024-01-02", **kw), 1)
    rec["weekly_t_vs_bench"] = weekly_ttest(o, 1)
    rec["hi_trade_share"] = round(float(tr.hi.mean()),4) if len(tr) else None
    rec["trade_mean_net05"] = round(float((tr.r-0.005).mean()),5) if len(tr) else None
    rec["trade_win_net05"] = round(float(((tr.r-0.005) > 0).mean()),4) if len(tr) else None
    if len(tr) and tr.hi.any() and (~tr.hi).any():
        rec["hi_mean_net05"] = round(float((tr[tr.hi].r-0.005).mean()),5)
        rec["lo_mean_net05"] = round(float((tr[~tr.hi].r-0.005).mean()),5)
        rec["hi_win"] = round(float(((tr[tr.hi].r-0.005) > 0).mean()),4)
        rec["lo_win"] = round(float(((tr[~tr.hi].r-0.005) > 0).mean()),4)
    rec["entry_amt_med_cny"] = int(tr.amt_en.median()) if len(tr) else None
    rec["entry_amt_share_lt1e8"] = round(float((tr.amt_en < 1e8).mean()),4) if len(tr) else None
    rec["avg_slot_fill"] = round(float(np.median(o["expo"], axis=0).mean()),4)
    RES[tag] = rec
    print(f"ARM {tag}: {rec}", flush=True)
    tr.assign(entry_day=[days[t] for t in tr.ent], code=[code6_of_col[i] for i in tr.i]).to_csv(f"{OUT}/trades_{tag}.csv", index=False)

print(f"BENCH main-board EQW: {bench_stats()} seg21-23={bench_stats(end='2023-12-29')} seg24-26={bench_stats(start='2024-01-02')}")
for a, b in (("PRI13","BASE"), ("ONLY13","BASE"), ("PRI_LT1","BASE"), ("PRI35","BASE"), ("PRI052","BASE"), ("PRI14","BASE")):
    print(f"WEEKLY-T {a} vs {b}: {weekly_ttest(runs[a], 1, other=runs[b])}")
rc = run(mask_=elig, curve=True)
print(f"RANDOM-CONTROL gated elig: cost0.005={summ(rc,1)} weekly_t_base_vs_random={weekly_ttest(runs['BASE'],1,other=rc)} weekly_t_pri13_vs_random={weekly_ttest(runs['PRI13'],1,other=rc)}")

# breakeven cost (PRI13 / ONLY13 / BASE), concentration (PRI13), rolling fixed-rule years, capacity PRI13
grid = tuple(round(0.001*i,4) for i in range(0,31))
def breakeven(kw, target=1.0):
    o = run(costs=grid, **kw); vals = np.array([np.median(o["fin"][:,ci]) for ci in range(len(grid))])
    for i in range(len(grid)-1):
        if (vals[i]-target)*(vals[i+1]-target) <= 0 and vals[i] != vals[i+1]:
            return round(float(grid[i]+(target-vals[i])*(grid[i+1]-grid[i])/(vals[i+1]-vals[i])),4)
    return None
for tag in ("BASE","PRI13","ONLY13"):
    print(f"BREAKEVEN {tag}: med=1 at cost {breakeven(ARMS[tag])} med=bench({bench_stats()['fin']}) at {breakeven(ARMS[tag], bench_stats()['fin'])}")
cur = np.median(runs["PRI13"]["curves"][:, :, 1], axis=0); dd = np.array(days[s:e+1])
months = sorted(set(x[:7] for x in dd)); lm = {}; prev = 1.0
for mo in months:
    idx = np.where([x[:7] == mo for x in dd])[0]; lm[mo] = float(np.log(cur[idx[-1]]/prev)); prev = cur[idx[-1]]
top3 = sorted(lm.items(), key=lambda kv: -kv[1])[:3]; tot = sum(lm.values())
print(f"CONCENTRATION PRI13: total_log={tot:.4f} top3={[(a,round(b,4)) for a,b in top3]} share={sum(b for _,b in top3)/tot:.4f} terminal_wo_top3={np.exp(tot-sum(b for _,b in top3)):.4f} pos_months={sum(1 for v in lm.values() if v>0)}/{len(months)} worst_month={min(lm.items(), key=lambda kv: kv[1])}")
for tag in ("BASE","PRI13","ONLY13"):
    yrs = {}
    for y in (2024,2025,2026):
        yrs[y] = summ(run(start=f"{y}-01-01", end=f"{y}-12-31" if y<2026 else "2026-11-30", **ARMS[tag]), 1)
    print(f"ROLLING-FIXED {tag} standalone years (empty start, no param selection): {yrs}")
for acct in (100_000, 500_000, 2_000_000):
    o = run(costs=(0.005,), capacity_cny=acct, collect=2, **ARMS["PRI13"]); tr = pd.DataFrame(o["trades"])
    print(f"CAPACITY PRI13 acct={acct}: {summ(o,0)} bind_share={float((tr.f<0.999).mean()):.4f} mean_f={float(tr.f.mean()):.4f}")

# best / worst 10 trades, main arm seed0 (net of 0.5% cost) + age of trades
for tag in ("PRI13", "ONLY13"):
    tr = pd.DataFrame(runs[tag]["trades"]); tr0 = tr[tr.seed == 0].copy()
    tr0["net05"] = tr0.r - 0.005; tr0["entry_day"] = [days[t] for t in tr0.ent]; tr0["exit_day"] = [days[t] for t in tr0.ex]
    tr0["code"] = [code6_of_col[i] for i in tr0.i]; tr0["age_yrs"] = tr0.age_days/365.25
    cols = ["entry_day","exit_day","code","age_yrs","r","net05","hi"]
    print(f"BEST10 {tag} seed0:\n{tr0.nlargest(10,'net05')[cols].round(4).to_string(index=False)}")
    print(f"WORST10 {tag} seed0:\n{tr0.nsmallest(10,'net05')[cols].round(4).to_string(index=False)}")
    print(f"TRADE-AGE {tag}: pooled age_yrs median={float((tr.age_days/365.25).median()):.3f} share_1_3y={float(((tr.age_days>=365)&(tr.age_days<1095)).mean()):.4f} share_lt1={float((tr.age_days<365).mean()):.4f} share_3_5={float(((tr.age_days>=1095)&(tr.age_days<1825)).mean()):.4f} share_ge5={float((tr.age_days>=1825).mean()):.4f}")
# summary.csv
rows = []
for tag, rec in RES.items():
    rows.append(dict(arm=tag, med_025=rec["cost0.0025"]["med"], med_05=rec["cost0.005"]["med"],
                     p10_05=rec["cost0.005"]["p10"], p90_05=rec["cost0.005"]["p90"], med_10=rec["cost0.01"]["med"],
                     mdd_05=rec["cost0.005"]["mdd_med"], ntr=rec["cost0.005"]["ntr"],
                     seg21_23=rec["seg_2021-23"]["med"], seg24_26=rec["seg_2024-26"]["med"],
                     weekly_t_bench=rec["weekly_t_vs_bench"]["t"], hi_share=rec["hi_trade_share"],
                     avg_slot_fill=rec["avg_slot_fill"], trade_mean_net05=rec["trade_mean_net05"]))
pd.DataFrame(rows).to_csv(f"{OUT}/summary.csv", index=False)
print("TRIALS: 7 arms (BASE/PRI13/ONLY13/PRI_LT1/PRI35/PRI052/PRI14) x 3 costs same sims, 30 seeds; segments/years/breakeven/capacity are re-slices of same arms; cold-pool definition inherited from prior ~15000-set search (62), age bands pre-declared in task, not re-searched here")
json.dump(RES, open(f"{OUT}/results.json","w"), ensure_ascii=False, indent=1, default=str)
print("DONE")
