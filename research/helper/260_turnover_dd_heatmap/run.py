#!/usr/bin/env python3
"""Item 260: turnover-percentile x 60d-drawdown-percentile 2D heatmap.
Engine/data identical to helper-236 (cache_full5_v2 + bs_aligned_v2 isST),
plus turn_aligned_v2 turnover (percent, as in helper-238).
Main caliber (stated): signal day T close; cross-sectional percentiles within
that day's eligible pool; buy T+1 close (entry-day recheck: traded, main-board,
non-ST point-in-time, price>=3, not sealed limit-up); sell at close 10 trading
days after entry (sealed limit-down / not traded -> defer to next traded
non-sealed day, cap +20d else drop+count); roundtrip cost 0.5% deducted
(0.25%/1% sensitivity on overall + robust region only).
Eligible on T: main-board prefix, non-ST (daily isST), traded, listed>=120d,
price>=3, no |ret|>25% in prior 61d (236 bad60), finite off60, turnover>0.
off60 = C / max(H,60d) - 1 (<=0); its percentile LOW = deepest drawdown.
Turnover = single-day turn on T (percent). Bins: quintiles 5x5 fixed ex ante.
Cells with n<200 are masked in display. Events overlap heavily (daily signals,
10d hold) -> n is NOT independent samples; segment/year consistency and
neighbour smoothness are the robustness criteria, not naive t on pooled events.
Robust region (defined ex ante): cell mean>0 in BOTH segments (2021-23,
2024-26) AND >=2 orthogonal neighbours also mean>0 in both segments.
Spike check: best cell vs mean of its orthogonal neighbours; 3x3 smoothed
(neighbourhood mean of cell means) ranking.
Trials: 1 heatmap (25 cells) + marginals; no parameter search.
"""
import os
import numpy as np
import pandas as pd
from collections import Counter

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
tr = np.load(f"{W}/turn_aligned_v2.npz", allow_pickle=True)
assert list(tr["days"]) == days and list(tr["syms"]) == syms
TURN = tr["turn"].astype(float)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")
print(f"prefix counter: {dict(Counter(s[:5] for s in syms))}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"main-board syms {int(main.sum())}/{N}")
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
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = (traded & main & (~ISST) & (Cf >= 3) & (nhist >= 120) & (bad60 == 0)
        & np.isfinite(off60) & np.isfinite(TURN) & (TURN > 0))

# cross-sectional percentile ranks within eligible pool, per day
def pct_rank(x, elig):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
p_turn = pct_rank(TURN, elig)
p_dd = pct_rank(off60, elig)   # low pct = deepest 60d drawdown

# forward return: entry t+1 close, exit entry+10 close, defer if sealed-down/not traded
P = np.cumprod(1+Rc, axis=0)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
# last signal day: exit t+11 <= e0 (allow deferral beyond? no: cap exit <= e0+20 but
# keep signal window so nominal exit <= 2026-11-30; deferral may pass it, counted)
s_last = e0 - 11
entry_ok = traded & main & (~ISST) & (Cf >= 3) & (~luS)
rows_t, rows_i, rows_ret, rows_defer = [], [], [], []
dropped_exit = 0; dropped_entry = 0
for t in range(s0, s_last+1):
    idx = np.where(elig[t] & np.isfinite(p_turn[t]) & np.isfinite(p_dd[t]))[0]
    en = t+1; ex_nom = en+10
    ok = entry_ok[en, idx]
    dropped_entry += int((~ok).sum())
    idx = idx[ok]
    # exit day per stock: first day >= ex_nom, <= ex_nom+20, traded & not sealed-down
    ex = np.full(len(idx), -1)
    for k in range(0, 21):
        day = ex_nom+k
        if day >= T: break
        cand = (ex < 0) & traded[day, idx] & (~dnS[day, idx])
        ex[cand] = day
    keep = ex >= 0
    dropped_exit += int((~keep).sum())
    idx_k, ex_k = idx[keep], ex[keep]
    ret = P[ex_k, idx_k]/P[en, idx_k]-1
    rows_t.append(np.full(len(idx_k), t)); rows_i.append(idx_k)
    rows_ret.append(ret); rows_defer.append(ex_k-ex_nom)
t_arr = np.concatenate(rows_t); i_arr = np.concatenate(rows_i)
ret_gross = np.concatenate(rows_ret); defer = np.concatenate(rows_defer)
ret = ret_gross - 0.005
pt = p_turn[t_arr, i_arr]; pd_ = p_dd[t_arr, i_arr]
turn_raw = TURN[t_arr, i_arr]; off_raw = off60[t_arr, i_arr]
sig_days = np.array([days[t] for t in t_arr]); years = np.array([int(x[:4]) for x in sig_days])
seg = np.where(sig_days <= "2023-12-31", 0, 1)
print(f"WINDOW signal {days[s0]}..{days[s_last]} ({s_last-s0+1} signal days) "
      f"entry T+1 close, exit entry+10 close (defer sealed-down/not-traded, cap+20)")
print(f"EVENTS n={len(ret)} elig_mean_per_day={elig[s0:s_last+1].sum(1).mean():.1f} "
      f"dropped_entry_recheck={dropped_entry} dropped_exit_no_day={dropped_exit} "
      f"deferred_exit={int((defer>0).sum())} ({(defer>0).mean()*100:.2f}%) max_defer={int(defer.max())}")
print(f"turn_raw pctiles 1/25/50/75/99: {np.percentile(turn_raw,[1,25,50,75,99]).round(3)}")
print(f"off60_raw pctiles 1/25/50/75/99: {np.percentile(off_raw,[1,25,50,75,99]).round(4)}")

def stats(r):
    if len(r) == 0: return dict(n=0)
    return dict(n=int(len(r)), mean=float(r.mean()), med=float(np.median(r)),
                win=float((r > 0).mean()), hit50=float((r >= 0.5).mean()),
                p10=float(np.percentile(r, 10)), p90=float(np.percentile(r, 90)))
def fmt(s):
    if s["n"] < 200: return f"—(n={s['n']}<200)"
    return (f"n={s['n']} mean={s['mean']*100:+.2f}% med={s['med']*100:+.2f}% "
            f"win={s['win']*100:.1f}% hit50={s['hit50']*100:.2f}% p10={s['p10']*100:+.1f}% p90={s['p90']*100:+.1f}%")

print("\n== OVERALL (all eligible events, net of cost) ==")
for c in (0.0025, 0.005, 0.01):
    print(f"cost{c}: {fmt(stats(ret_gross-c))}")
print(f"seg2021-23 cost0.005: {fmt(stats(ret[seg==0]))}")
print(f"seg2024-26 cost0.005: {fmt(stats(ret[seg==1]))}")
for y in range(2021, 2027):
    print(f"year{y} cost0.005: {fmt(stats(ret[years==y]))}")

# benchmark: main-board equal-weight forward 10d from T+1 (same entry/exit days, gross)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
bench_fwd = np.array([lvl[t+11]/lvl[t+1]-1 for t in range(s0, s_last+1)])
print(f"BENCH mainEQW fwd10d gross mean={bench_fwd.mean()*100:+.2f}% med={np.median(bench_fwd)*100:+.2f}% "
      f"(per signal day, n_days={len(bench_fwd)}); overall event mean gross={ret_gross.mean()*100:+.2f}%")
# daily-mean excess, Newey-West lag10 t (overlap-aware, still approx)
day_mean = pd.Series(ret).groupby(t_arr).mean()
day_idx = day_mean.index.values
excess = day_mean.values - np.array([lvl[t+11]/lvl[t+1]-1-0.005 for t in day_idx])
x = excess - excess.mean(); n = len(x); LAG = 10
var = (x@x)/n + 2*sum((1-k/(LAG+1))*(x[k:]@x[:-k])/n for k in range(1, LAG+1))
t_nw = excess.mean()/np.sqrt(var/n)
print(f"DAILY excess vs bench(net both): mean={excess.mean()*100:+.3f}%/10d NW(lag10) t={t_nw:.2f} n_days={n}")

bt = np.minimum((pt*5).astype(int), 4)   # turnover quintile 0=lowest
bd = np.minimum((pd_*5).astype(int), 4)  # dd quintile 0=deepest drawdown
print("\n== MARGINALS cost0.005 ==")
for q in range(5):
    print(f"turn Q{q+1} ({q*20}-{(q+1)*20}pct): {fmt(stats(ret[bt==q]))} "
          f"seg1mean={ret[(bt==q)&(seg==0)].mean()*100:+.2f}% seg2mean={ret[(bt==q)&(seg==1)].mean()*100:+.2f}% "
          f"turn_raw_med={np.median(turn_raw[bt==q]):.2f}%")
for q in range(5):
    lab = "deepest" if q == 0 else ("near-high" if q == 4 else "")
    print(f"dd Q{q+1} ({q*20}-{(q+1)*20}pct {lab}): {fmt(stats(ret[bd==q]))} "
          f"seg1mean={ret[(bd==q)&(seg==0)].mean()*100:+.2f}% seg2mean={ret[(bd==q)&(seg==1)].mean()*100:+.2f}% "
          f"off60_raw_med={np.median(off_raw[bd==q])*100:.1f}%")

print("\n== HEATMAP 5x5 cost0.005: rows=dd quintile (Q1 deepest .. Q5 near-high), cols=turn quintile (Q1 lowest .. Q5 highest) ==")
cell = {}
for a in range(5):
    for b in range(5):
        msk = (bd == a) & (bt == b)
        cell[(a, b)] = dict(all=stats(ret[msk]),
                            seg1=stats(ret[msk & (seg == 0)]), seg2=stats(ret[msk & (seg == 1)]),
                            turn_med=float(np.median(turn_raw[msk])) if msk.any() else np.nan,
                            off_med=float(np.median(off_raw[msk])) if msk.any() else np.nan)
for a in range(5):
    for b in range(5):
        c = cell[(a, b)]
        print(f"CELL ddQ{a+1} turnQ{b+1}: {fmt(c['all'])} | seg21-23 mean={c['seg1']['mean']*100:+.2f}% n={c['seg1']['n']} "
              f"| seg24-26 mean={c['seg2']['mean']*100:+.2f}% n={c['seg2']['n']} "
              f"| turn_raw_med={c['turn_med']:.2f}% off60_raw_med={c['off_med']*100:.1f}%")
print("\nHEATMAP mean% matrix (masked if n<200):")
print("dd\\turn  " + "  ".join(f"Q{b+1:>7}" for b in range(5)))
for a in range(5):
    row = []
    for b in range(5):
        c = cell[(a, b)]["all"]
        row.append(f"{c['mean']*100:+7.2f}" if c["n"] >= 200 else "      —")
    print(f"ddQ{a+1}    " + "  ".join(row))
print("HEATMAP n matrix:")
for a in range(5):
    print(f"ddQ{a+1}    " + "  ".join(f"{cell[(a,b)]['all']['n']:7d}" for b in range(5)))
print("HEATMAP seg21-23 mean% / seg24-26 mean% matrices:")
for sg in ("seg1", "seg2"):
    print(sg)
    for a in range(5):
        print(f"ddQ{a+1}    " + "  ".join(
            f"{cell[(a,b)][sg]['mean']*100:+7.2f}" if cell[(a,b)][sg]["n"] >= 200 else "      —"
            for b in range(5)))

# robustness: both-segment positive + neighbours; spike check; 3x3 smoothing
def both_pos(a, b):
    return cell[(a, b)]["seg1"]["mean"] > 0 and cell[(a, b)]["seg2"]["mean"] > 0
def neigh(a, b):
    return [(a+da, b+db) for da, db in ((-1,0),(1,0),(0,-1),(0,1))
            if 0 <= a+da < 5 and 0 <= b+db < 5]
print("\n== ROBUSTNESS ==")
robust = []
for a in range(5):
    for b in range(5):
        nb = neigh(a, b); nb_pos = sum(both_pos(x, y) for x, y in nb)
        if both_pos(a, b) and nb_pos >= 2:
            robust.append((a, b))
            print(f"ROBUST ddQ{a+1} turnQ{b+1}: mean={cell[(a,b)]['all']['mean']*100:+.2f}% "
                  f"seg1={cell[(a,b)]['seg1']['mean']*100:+.2f}% seg2={cell[(a,b)]['seg2']['mean']*100:+.2f}% "
                  f"both_pos_neighbours={nb_pos}/{len(nb)} n={cell[(a,b)]['all']['n']}")
print(f"robust_cells={len(robust)}/25 both_pos_cells={sum(both_pos(a,b) for a in range(5) for b in range(5))}/25")
best = max(cell, key=lambda k: cell[k]["all"]["mean"])
nb = neigh(*best); nb_mean = np.mean([cell[k]["all"]["mean"] for k in nb])
print(f"BEST cell ddQ{best[0]+1} turnQ{best[1]+1}: mean={cell[best]['all']['mean']*100:+.2f}% "
      f"neighbour_mean={nb_mean*100:+.2f}% spike_gap={(cell[best]['all']['mean']-nb_mean)*100:+.2f}pp "
      f"seg1={cell[best]['seg1']['mean']*100:+.2f}% seg2={cell[best]['seg2']['mean']*100:+.2f}% n={cell[best]['all']['n']}")
worst = min(cell, key=lambda k: cell[k]["all"]["mean"])
print(f"WORST cell ddQ{worst[0]+1} turnQ{worst[1]+1}: mean={cell[worst]['all']['mean']*100:+.2f}% "
      f"seg1={cell[worst]['seg1']['mean']*100:+.2f}% seg2={cell[worst]['seg2']['mean']*100:+.2f}% n={cell[worst]['all']['n']}")
smooth = {}
for a in range(5):
    for b in range(5):
        vals = [cell[(x, y)]["all"]["mean"] for x in range(max(0,a-1), min(5,a+2))
                for y in range(max(0,b-1), min(5,b+2))]
        smooth[(a, b)] = float(np.mean(vals))
rank = sorted(smooth, key=lambda k: -smooth[k])
print("3x3-smoothed ranking (cell: smoothed mean%): " +
      ", ".join(f"ddQ{a+1}/turnQ{b+1}:{smooth[(a,b)]*100:+.2f}" for a, b in rank))
if robust:
    msk = np.zeros(len(ret), bool)
    for a, b in robust: msk |= (bd == a) & (bt == b)
    print(f"ROBUST-REGION pooled (post-hoc union, descriptive only): {fmt(stats(ret[msk]))}")
    for c in (0.0025, 0.01):
        print(f"robust-region cost{c}: {fmt(stats(ret_gross[msk]-c))}")
    print(f"robust-region seg21-23: {fmt(stats(ret[msk&(seg==0)]))}")
    print(f"robust-region seg24-26: {fmt(stats(ret[msk&(seg==1)]))}")
    for y in range(2021, 2027):
        print(f"robust-region year{y}: {fmt(stats(ret[msk&(years==y)]))}")
    # non-overlapping sensitivity: signal days every 10th trading day
    keep_days = set(range(s0, s_last+1, 10))
    msk_no = msk & np.isin(t_arr, list(keep_days))
    print(f"robust-region nonoverlap(10d stride) cost0.005: {fmt(stats(ret[msk_no]))}")
    msk_all_no = np.isin(t_arr, list(keep_days))
    print(f"overall nonoverlap(10d stride) cost0.005: {fmt(stats(ret[msk_all_no]))}")
print(f"unique signal days with events={len(np.unique(t_arr))} of {s_last-s0+1} "
      f"first_event_signal={days[int(t_arr.min())]} last_event_signal={days[int(t_arr.max())]} "
      f"(nhist>=120 binds at panel start, same as 236)")
# post-hoc descriptive regions (labelled as such; NOT pre-registered, NOT a strategy backtest)
regions = {
 "least_bad_plateau_ddQ2-4_turnQ2-3": (bd >= 1) & (bd <= 3) & (bt >= 1) & (bt <= 2),
 "high_turn_Q5_all_dd": bt == 4,
 "high_turn_Q5_ddQ3-5_shallow": (bt == 4) & (bd >= 2),
 "high_turn_Q5_ddQ1_deepest": (bt == 4) & (bd == 0),
 "low_turn_Q1_all_dd": bt == 0,
}
keep_days = set(range(s0, s_last+1, 10)); msk_no_all = np.isin(t_arr, list(keep_days))
for name, msk in regions.items():
    print(f"REGION {name} cost0.005: {fmt(stats(ret[msk]))} "
          f"seg21-23mean={ret[msk&(seg==0)].mean()*100:+.2f}% seg24-26mean={ret[msk&(seg==1)].mean()*100:+.2f}% "
          f"nonoverlap10d_mean={ret[msk&msk_no_all].mean()*100:+.2f}% n_no={int((msk&msk_no_all).sum())}")
    print(f"REGION {name} yearly means%: " + " ".join(
        f"{y}:{ret[msk&(years==y)].mean()*100:+.2f}" for y in range(2021, 2027)))
print(f"overall nonoverlap(10d stride) cost0.005: {fmt(stats(ret[msk_no_all]))}")
print("TRIALS: 1 fixed 5x5 heatmap (25 cells) + 10 marginals + 5 post-hoc descriptive regions; "
      "no parameter search; regions are descriptive, not a backtested strategy")
