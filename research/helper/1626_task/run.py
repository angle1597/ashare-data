#!/usr/bin/env python3
"""1626: 62 lag版2026回放周报. Same as 1607 except gate above[t]
(entry-day close, lookahead) -> above[t-1] (signal-day close, per
1620). Original rerun in same script, paired seeds 0-29, anchor
2026 terminal 1.0915 @0.5%. Frozen otherwise: main board, real
point-in-time isST excl, price>=3, hist>=120, no |r|>25% in 61d;
mask r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2 within eligible
at t-1; buy t close (excl sealed LU, elig[t] recheck kept), 8 slots
random, hold 10 trading days, sell close, defer limit-down/halt.
Continuous 2021-01-04..cache end; 2026 NAV rebased to 2025-12-31
per seed. Costs roundtrip 0.25/0.5/1%, 0.5% main. 2026-12-09..11
only in data-3y with amount/isST/turnover blank -> missing, not run.
Replay, not real paper tracking."""
import os, datetime
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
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
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
       & (amt20 > 0) & main & (Cf >= 3) & (~ISST)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
s = days.index("2021-01-04"); e = T-1
i26 = [t for t in range(s, e+1) if days[t].startswith("2026")]
base_t = max(t for t in range(s, e+1) if days[t] < "2026")
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} cache_end={days[-1]}")
print(f"RUN window {days[s]}..{days[e]} ndays={e-s+1} seeds=0-29 slots=8 hold=10")
print(f"2026 trading_days_in_cache={len(i26)} {days[i26[0]]}..{days[i26[-1]]} rebase_day={days[base_t]}")
# funnel 2026 entry-day view, both gates
raw_cand = np.zeros(T, int)
buy = {0: np.zeros(T, int), 1: np.zeros(T, int)}
gate_open = {0: np.zeros(T, bool), 1: np.zeros(T, bool)}
for t in range(s, e+1):
    gate_open[0][t] = bool(above[t]); gate_open[1][t] = bool(above[t-1])
for t in range(s, e):
    raw_cand[t] = int(mask[t-1].sum())
    for lag in (0, 1):
        if above[t-lag]:
            buy[lag][t] = int((mask[t-1] & traded[t] & elig[t] & ~luS[t]).sum())
for lag, lab in [(0, "orig"), (1, "lag")]:
    op = [t for t in i26 if gate_open[lag][t]]
    print(f"FUNNEL2026 {lab} elig_per_day_med={int(np.median(elig[i26].sum(1)))} mask_tminus1_per_day_med={int(np.median(raw_cand[i26]))} "
          f"gate_open_days={len(op)}/{len(i26)} buyable_per_gateopen_day_med={int(np.median(buy[lag][op])) if op else 0} buyable_sum={int(buy[lag][i26].sum())}")
flip26 = [t for t in i26 if bool(above[t]) != bool(above[t-1])]
print(f"FLIP2026 flip_days={len(flip26)} orig_on_lag_off={sum(1 for t in flip26 if above[t])} orig_off_lag_on={sum(1 for t in flip26 if not above[t])}")

COSTS = (0.0025, 0.005, 0.01)
def cold_run(mask_, gate_lag, K=8, Hd=10, nsim=30):
    cands = [None]*T
    for t in range(s, e):
        if not above[t-gate_lag]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    nc = len(COSTS); curves = []; ntr = np.zeros(nsim)
    entries = np.zeros((nsim, T), int); exits = np.zeros((nsim, T), int)
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); ntl = 0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1; ntl += 1; exits[k, t] += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; entries[k, t] += 1
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s] = v.sum(0)
        curves.append(eq); ntr[k] = ntl
    return dict(curves=np.array(curves), ntr=ntr, entries=entries, exits=exits)

orig = cold_run(mask, 0); lag = cold_run(mask, 1); rand = cold_run(elig, 1)
def st(curves):
    fin = curves[:, -1]; pk = np.maximum.accumulate(curves, 1); mdd = (curves/pk-1).min(1)
    return (f"med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
            f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f}")
for lab, run in [("orig", orig), ("lag", lag), ("randlag", rand)]:
    for ci, cost in enumerate(COSTS):
        print(f"FULL {lab} cost{cost}: {st(run['curves'][:,:,ci])} trades_med={int(np.median(run['ntr']))}")
reb = {}
for lab, run in [("orig", orig), ("lag", lag), ("randlag", rand)]:
    for ci, cost in enumerate(COSTS):
        cur = run['curves'][:, :, ci]
        reb[(lab, cost)] = cur[:, i26[0]-s:] / cur[:, [base_t-s]]
        print(f"YTD2026 {lab} cost{cost}: terminal {st(reb[(lab,cost)])} (mdd within 2026, rebased)")
    print(f"2026 {lab} entries_med_total={int(np.median(run['entries'][:, i26].sum(1)))} exits_med_total={int(np.median(run['exits'][:, i26].sum(1)))} "
          f"entries_p10={np.percentile(run['entries'][:,i26].sum(1),10):.1f} entries_p90={np.percentile(run['entries'][:,i26].sum(1),90):.1f}")
for ci, cost in enumerate(COSTS):
    fo, fl = reb[("orig", cost)][:, -1], reb[("lag", cost)][:, -1]
    print(f"PAIRED2026 cost{cost} lag-orig med={np.median(fl-fo):.4f} p10={np.percentile(fl-fo,10):.4f} p90={np.percentile(fl-fo,90):.4f} "
          f"ratio_med={np.median(fl/fo):.4f} lag_wins={int((fl>fo).sum())}/30")
print(f"EQW2026 terminal_factor={np.prod(1+mret[i26]):.4f}")

print("WEEKLY iso_week|days|gate_lag_open|gate_orig_open|raw_cand_sum|buyable_lag_sum|buyable_orig_sum|entries_lag_med|exits_lag_med|entries_orig_med|nav_lag_med|nav_lag_p10|nav_lag_p90|nav_orig_med|week_ret_lag_med")
missing = []
for wk in range(1, 54):
    ts = [t for t in i26 if datetime.date.fromisoformat(days[t]).isocalendar()[1] == wk]
    if not ts:
        missing.append(wk)
        if wk == 1: note = "缺:2026年内无交易日(元旦假期,首个交易日2026-01-05属W02)"
        elif wk < 50: note = "缺:该周无交易日(节假日休市,缓存内无2026年该周交易日)"
        else: note = "缺:未到(缓存截止2026-12-08;12-09..11属W50,仅data-3y有OHLCV且amount/isST/turnover空白)"
        print(f"W{wk:02d}|0|-|-|-|-|-|-|-|-|-|-|-|-|{note}"); continue
    li = ts[-1]-i26[0]; nav = reb[("lag", 0.005)][:, li]; navo = reb[("orig", 0.005)][:, li]
    prev = [t for t in i26 if t < ts[0]]
    wret = nav/reb[("lag", 0.005)][:, prev[-1]-i26[0]]-1 if prev else nav-1
    partial = " (部分周:数据至12-08,12-09..11字段空白缺)" if wk == 50 else ""
    print(f"W{wk:02d} {days[ts[0]]}..{days[ts[-1]]}|{len(ts)}|{int(gate_open[1][ts].sum())}|{int(gate_open[0][ts].sum())}|{int(raw_cand[ts].sum())}|"
          f"{int(buy[1][ts].sum())}|{int(buy[0][ts].sum())}|{np.median(lag['entries'][:,ts].sum(1)):.1f}|{np.median(lag['exits'][:,ts].sum(1)):.1f}|"
          f"{np.median(orig['entries'][:,ts].sum(1)):.1f}|{np.median(nav):.4f}|{np.percentile(nav,10):.4f}|{np.percentile(nav,90):.4f}|"
          f"{np.median(navo):.4f}|{np.median(wret):+.4f}{partial}")
print(f"MISSING_WEEKS count={len(missing)} weeks={missing} partial=W50(to 2026-12-08)")

dts = days[s:e+1]
def seg(cur, y0, y1):
    idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
    base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
    return cur[:, idx[-1]]/base
for lab, run in [("orig", orig), ("lag", lag), ("randlag", rand)]:
    c = run['curves'][:, :, 1]
    print(f"SEG {lab} 2021-23 med={np.median(seg(c,2021,2023)):.4f} 2024-26 med={np.median(seg(c,2024,2026)):.4f}")
    print(f"YEAR {lab} " + " ".join(f"{y}={np.median(seg(c,y,y)):.4f}" for y in range(2021, 2027)))
wkkey = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
groups = wkkey.groupby(wkkey).indices
def weekly(curves):
    return np.array([[curves[k][idx[-1]]/(curves[k][idx[0]-1] if idx[0] > 0 else 1.0)-1
                      for idx in groups.values()] for k in range(len(curves))])
we = weekly(np.array([np.cumprod(1+mret[s:e+1])]))[0]
print(f"EQW full terminal={np.prod(1+mret[s:e+1]):.4f} nweeks={len(groups)}")
ws = {}
for lab, run in [("orig", orig), ("lag", lag), ("randlag", rand)]:
    w = weekly(run['curves'][:, :, 1]); ws[lab] = w
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(30)]
    te = [stats.ttest_rel(w[k], we).statistic for k in range(30)]
    print(f"WEEKT {lab} vs0 t_med={np.median(t0):.3f} p10={np.percentile(t0,10):.3f} p90={np.percentile(t0,90):.3f} | "
          f"vsEQW t_med={np.median(te):.3f} p10={np.percentile(te,10):.3f} p90={np.percentile(te,90):.3f} wk_mean_med={np.median(w.mean(1)):.5f}")
for a, b in [("lag", "orig"), ("lag", "randlag")]:
    td = [stats.ttest_rel(ws[a][k], ws[b][k]).statistic for k in range(30)]
    print(f"WEEKT {a}-vs-{b} paired t_med={np.median(td):.3f} p10={np.percentile(td,10):.3f} p90={np.percentile(td,90):.3f}")
for lab, run in [("orig", orig), ("lag", lag)]:
    c = run['curves'][:, :, 1]; prod = np.ones(30)
    for y in range(2023, 2027): prod *= seg(c, y, y)
    print(f"ROLL pseudoOOS {lab} 2023-26 med={np.median(prod):.4f} p10={np.percentile(prod,10):.4f} p90={np.percentile(prod,90):.4f}")
print("DONE")
