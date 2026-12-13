#!/usr/bin/env python3
"""1607: 62 cold-pool 2026 weekly replay report (NOT real paper tracking;
real paper tracking starts 2026-12-14). Frozen rule (1596 docstring):
main board, real point-in-time isST excluded, price>=3, hist>=120,
no |r|>25% in 61d; mask r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2
within eligible; gate main-EQW level > MA20 on entry day; signal t-1,
buy t close (excl sealed limit-up), 8 slots random (seeds 0-29),
hold 10 trading days, sell close, defer limit-down/halt.
Continuous run 2021-01-04..cache end so positions carry into 2026;
2026 NAV rebased to last 2025 trading day close, per seed, then median.
Data: cache_full5_v2.npz + bs_aligned_v2.npz (actual end printed).
2026-12-09..11 exist only in data-3y csv.gz with amount/isST/turnover
blank -> frozen rule not runnable there, marked missing, not extended.
Costs: roundtrip per trade 0.25%/0.5%/1%."""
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
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} cache_end={days[-1]}")
s = days.index("2021-01-04"); e = T-1
print(f"RUN window {days[s]}..{days[e]} ndays={e-s+1} seeds=0-29 slots=8 hold=10")
i26 = [t for t in range(s, e+1) if days[t].startswith("2026")]
base_t = max(t for t in range(s, e+1) if days[t] < "2026")
print(f"2026 trading_days_in_cache={len(i26)} {days[i26[0]]}..{days[i26[-1]]} rebase_day={days[base_t]}")
# funnel 2026 (entry-day view)
raw_cand = np.zeros(T, int); buy_cand = np.zeros(T, int)
for t in range(s, e):
    raw_cand[t] = int(mask[t-1].sum())
    if above[t]:
        buy_cand[t] = int((mask[t-1] & traded[t] & elig[t] & ~luS[t]).sum())
print(f"FUNNEL2026 elig_per_day_med={int(np.median(elig[i26].sum(1)))} mask_tminus1_per_day_med={int(np.median(raw_cand[i26]))} "
      f"gate_open_days={int(above[i26].sum())}/{len(i26)} buyable_per_gateopen_day_med={int(np.median(buy_cand[[t for t in i26 if above[t]]]))}")

def cold_run(mask_, K=8, Hd=10, costs=(0.0025, 0.005, 0.01), nsim=30):
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    nc = len(costs); curves = []; ntr = np.zeros(nsim)
    entries = np.zeros((nsim, T), int); exits = np.zeros((nsim, T), int)
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); ntl = 0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(costs)); hold[j] = -1; ntl += 1; exits[k, t] += 1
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

COSTS = (0.0025, 0.005, 0.01)
cold = cold_run(mask)
dts = days[s:e+1]
def st(curves):
    fin = curves[:, -1]; pk = np.maximum.accumulate(curves, 1); mdd = (curves/pk-1).min(1)
    return (f"med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
            f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f}")
for ci, cost in enumerate(COSTS):
    print(f"FULL2021-{days[e]} cost{cost}: {st(cold['curves'][:,:,ci])} trades_med={int(np.median(cold['ntr']))}")
# 2026 rebased curves
reb = {}
for ci, cost in enumerate(COSTS):
    cur = cold['curves'][:, :, ci]
    reb[cost] = cur[:, i26[0]-s:] / cur[:, [base_t-s]]
    print(f"YTD2026 cost{cost}: terminal {st(reb[cost])} (mdd within 2026, rebased)")
print(f"2026 entries_med_total={int(np.median(cold['entries'][:, i26].sum(1)))} exits_med_total={int(np.median(cold['exits'][:, i26].sum(1)))} "
      f"entries_p10={np.percentile(cold['entries'][:,i26].sum(1),10):.1f} entries_p90={np.percentile(cold['entries'][:,i26].sum(1),90):.1f}")
eqw26 = np.prod(1+mret[i26])
print(f"EQW2026 terminal_factor={eqw26:.4f} gate_open_share={above[i26].mean():.4f}")

# weekly table ISO weeks 1..53 of 2026
print("WEEKLY iso_week|trading_days|gate_open|raw_cand_sum|buyable_cand_sum|entries_med|exits_med|nav2026_0.5pct_med|nav2026_p10|nav2026_p90|week_ret_med")
wk_rows = []
for wk in range(1, 54):
    ts = [t for t in i26 if datetime.date.fromisoformat(days[t]).isocalendar()[1] == wk]
    if not ts:
        if wk == 1:
            note = "缺:2026年内无交易日(元旦假期,首个交易日2026-01-05属W02)"
        elif wk < 50:
            note = "缺:该周无交易日(节假日休市,缓存内无2026年该周交易日)"
        else:
            note = "缺:未到(缓存截止2026-12-08;12-09..11属W50,仅data-3y有OHLCV且amount/isST/turnover空白)"
        print(f"W{wk:02d}|0|-|-|-|-|-|-|-|-|{note}")
        wk_rows.append((wk, None)); continue
    last = ts[-1]; li = last - i26[0]
    nav = reb[0.005][:, li]
    prev_ts = [t for t in i26 if t < ts[0]]
    prev_li = (prev_ts[-1]-i26[0]) if prev_ts else None
    wret = nav/reb[0.005][:, prev_li]-1 if prev_li is not None else nav-1
    partial = " (部分周:数据至12-08,12-09..11字段空白缺)" if wk == 50 else ""
    print(f"W{wk:02d} {days[ts[0]]}..{days[ts[-1]]}|{len(ts)}|{int(above[ts].sum())}|{int(raw_cand[ts].sum())}|{int(buy_cand[ts].sum())}|"
          f"{np.median(cold['entries'][:,ts].sum(1)):.1f}|{np.median(cold['exits'][:,ts].sum(1)):.1f}|"
          f"{np.median(nav):.4f}|{np.percentile(nav,10):.4f}|{np.percentile(nav,90):.4f}|{np.median(wret):+.4f}{partial}")
    wk_rows.append((wk, ts))
missing = [wk for wk, ts in wk_rows if ts is None]
print(f"MISSING_WEEKS count={len(missing)} weeks={missing} partial=W50(to 2026-12-08)")

# P2 support stats
cc = cold['curves'][:, :, 1]
def seg(cur, y0, y1):
    idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
    base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
    return cur[:, idx[-1]]/base
print(f"SEG cold0.5% 2021-23 med={np.median(seg(cc,2021,2023)):.4f} 2024-26 med={np.median(seg(cc,2024,2026)):.4f}")
for y in range(2021, 2027):
    print(f"YEAR {y} cold0.5% med={np.median(seg(cc,y,y)):.4f}")
wkkey = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
groups = wkkey.groupby(wkkey).indices
def weekly(curves):
    return np.array([[curves[k][idx[-1]]/(curves[k][idx[0]-1] if idx[0] > 0 else 1.0)-1
                      for idx in groups.values()] for k in range(len(curves))])
we = weekly(np.array([np.cumprod(1+mret[s:e+1])]))[0]
w = weekly(cc); ts_ = [stats.ttest_rel(w[k], we).statistic for k in range(30)]
print(f"WEEKT cold vsEQW full t_med={np.median(ts_):.3f} p10={np.percentile(ts_,10):.3f} p90={np.percentile(ts_,90):.3f} nweeks={len(we)} EQW_full_terminal={np.prod(1+mret[s:e+1]):.4f}")
rand = cold_run(elig); rc_ = rand['curves'][:, :, 1]
print(f"RANDOM eligible-control 0.5% {st(rc_)} trades_med={int(np.median(rand['ntr']))}")
w2 = weekly(rc_); ts2 = [stats.ttest_rel(w[k], w2[k]).statistic for k in range(30)]
print(f"WEEKT cold vs random-control t_med={np.median(ts2):.3f} p10={np.percentile(ts2,10):.3f} p90={np.percentile(ts2,90):.3f}")
prod = np.ones(30)
for y in range(2023, 2027): prod *= seg(cc, y, y)
print(f"ROLL pseudoOOS 2023-26 yearly-fixed product med={np.median(prod):.4f} p10={np.percentile(prod,10):.4f} p90={np.percentile(prod,90):.4f}")
print("DONE")
