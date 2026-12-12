#!/usr/bin/env python3
"""927: W4 controls - same-period main-board equal weight + random same-count
stock selection x1000. Paper only, no new rule, no param search.

W4 definition/bookkeeping verbatim 924 (=911/906 signal build, script 44
run_single two-pass): entry day t: t-1 limit-up (R>=0.095), t-2 not limit-up,
main-board, valid[t-1], point-in-time non-ST[t-1], Cf[t-1]>=3, rp60[t-1]<=0.5,
open band O[t]/Cf[t-1] in [0.96,0.97]; window t in [2021-01-04, 2026-11-30),
2026 incomplete. Single stock full position, 30 seeds random pick among
same-day signals, capital busy until exit+1, buy open t, sell close t+1
(deferred while suspended / sealed limit-down), 100-share lot fraction f on
10000 capital, factor = 1 + f*(r - cost). Costs 0.25%/0.5%/1% round-trip.

Random control (1000 reps, fixed seed 927): on each W4 signal day t draw
k_t = (number of W4 signals that day) stocks WITHOUT replacement from the
eligible pool main-board & valid[t-1] & non-ST[t-1] & Cf[t-1]>=3 & finite
O[t]>0 (pool includes the W4 names themselves; open-sealed-limit-up names are
NOT excluded, per spec pool - share reported). Same entry (open t), same exit
(close t+1, same deferral), same lot fraction, same cost.
  - Portfolio layer (terminal, comparable to W4): per rep apply the identical
    two-pass bookkeeping over the signal days, picking the first of the k_t
    drawn in random-key order (uniform over the pool; picking 1 of a random
    k-subset is uniform, so k_t binds only the event layer).
  - Event layer: all 247 drawn events per rep, mean net return (cost 0.5%).
Draws vectorised per day: iid uniform keys (1000 x pool), k smallest via
argpartition, sorted by key. Deterministic given seed 927 and day order.

Equal-weight control verbatim 924: daily EW return of main-board valid
non-ST price>=3 (eligibility at t-1), compounded over entry window, no cost.

Diff t values (event layer, weekly): W4 weekly mean net return (cost 0.5%,
ISO week of entry, 121 weeks) minus (a) EW return same ISO week, (b) random
expected weekly mean net return (mean over 1000 reps, same weeks/counts);
t = mean(diff)/(sd(diff)/sqrt(n_weeks)). Also log-terminal z of W4 median vs
random log-terminal distribution (labelled z, not t).
Trials: 1000 placebo reps + 3 cost levels, 0 strategy parameters searched."""
import os, hashlib
from collections import defaultdict
from datetime import date
import numpy as np, pandas as pd

W = os.environ.get("W4_DATA_DIR", os.path.expanduser("~/workspace/18w-work"))
EXP = {"cache_full5_v2.npz": "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605",
       "bs_aligned_v2.npz": "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf"}
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    h = hashlib.sha256(open(f, 'rb').read()).hexdigest()
    print(f"MANIFEST {os.path.basename(f)} sha256={h} match_original={h == EXP[os.path.basename(f)]}")
    assert h == EXP[os.path.basename(f)]
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
didx = {x: i for i, x in enumerate(days)}
s = didx["2021-01-04"]; e = didx["2026-11-30"]
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60)/(H60-L60)

# --- W4 signals verbatim 924/911 (funnel asserted) ---
stages = dict.fromkeys(["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band_9697"], 0)
sig = {}
for t in range(max(2, s), e):
    a = LU[t-1]; stages["lu_prev"] += int(a.sum())
    a = a & ~LU[t-2]; stages["no_lu_prev2"] += int(a.sum())
    a = a & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3)
    stages["main_valid_nonST_price3"] += int(a.sum())
    a = a & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5)
    stages["rp60_le05"] += int(a.sum())
    cand = np.where(a)[0]
    if len(cand):
        op = O[t, cand]/Cf[t-1, cand]; keep = cand[(op >= 0.96) & (op <= 0.97)]
        stages["open_band_9697"] += int(len(keep))
        if len(keep): sig[t] = [int(i) for i in keep]
print("FUNNEL " + " ".join(f"{k}={v}" for k, v in stages.items()))
assert [stages[k] for k in stages] == [80600, 61470, 58272, 13001, 247]
total = sum(len(v) for v in sig.values())
print(f"ANCHOR signals={total} signal_days={len(sig)} orig=247/186 match={total==247 and len(sig)==186}")
assert total == 247 and len(sig) == 186
sig_days = sorted(sig)
print(f"WINDOW entry {days[sig_days[0]]}..{days[sig_days[-1]]} window_days={e-s} (2026 incomplete)")

CAPITAL = 10000.0
def exit_next_close(en, i):
    x = en + 1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(CAPITAL // (p * 100)) * 100
    return sh * p / CAPITAL if sh > 0 else 0.0

# --- W4 portfolio, 30 seeds verbatim 924 ---
seed_trades = []
for sd in range(30):
    rng = np.random.default_rng(sd); tl = []; free = s
    for en in sig_days:
        if en < free or en >= e: continue
        idx = [i for i in sig[en] if np.isfinite(O[en, i])]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_next_close(en, i)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x + 1
    taken = []; free2 = s
    for en, x, i in tl:
        if en < free2: continue
        f = lot_fraction(O[en, i])
        if f <= 0: continue
        taken.append(dict(en=en, ex=x, i=i, r=float(C[x, i]/O[en, i]-1), f=float(f),
                          yr=int(days[en][:4])))
        free2 = x + 1
    seed_trades.append(taken)
print(f"W4 TRADES per_seed median={np.median([len(t) for t in seed_trades]):.0f} "
      f"min={min(len(t) for t in seed_trades)} max={max(len(t) for t in seed_trades)} orig_median=150")
assert np.median([len(t) for t in seed_trades]) == 150

def wk(t):
    ic = date.fromisoformat(days[t]).isocalendar(); return (ic[0], ic[1])

# W4 event layer
ev = []
for en, idxs in sig.items():
    for i in idxs:
        x = exit_next_close(en, i)
        if x is not None and x > en and np.isfinite(C[x, i]) and np.isfinite(O[en, i]):
            ev.append((en, float(C[x, i]/O[en, i]-1)))
print(f"W4 EVENT n={len(ev)} mean_gross={np.mean([r for _, r in ev]):.4f} orig=0.0126")

# --- equal-weight control verbatim 924 ---
ew_daily = {}
for t in range(s+1, e+1):
    m = main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & valid[t]
    ew_daily[t] = float(np.mean(R[t, m])) if m.sum() else 0.0
ew_term = float(np.prod([1+ew_daily[t] for t in range(s+1, e+1)]))
ew_week = {}
for t, r in ew_daily.items():
    k = wk(t); ew_week[k] = (1+ew_week[k])*(1+r)-1 if k in ew_week else r
ew_seg, ew_year = {}, {}
for nm, yrs in (("2021-23", (2021,2022,2023)), ("2024-26", (2024,2025,2026))):
    ew_seg[nm] = float(np.prod([1+ew_daily[t] for t in ew_daily if int(days[t][:4]) in yrs]))
for y in range(2021, 2027):
    ew_year[y] = float(np.prod([1+ew_daily[t] for t in ew_daily if int(days[t][:4]) == y]))
print(f"EW terminal={ew_term:.4f} seg2021-23={ew_seg['2021-23']:.4f} seg2024-26={ew_seg['2024-26']:.4f} "
      f"(daily EW main valid nonST price>=3, no cost, {days[s+1]}..{days[e]})")
print("EW YEARLY " + " ".join(f"{y}={ew_year[y]:.4f}" for y in range(2021, 2027)) + " (2026 incomplete)")
assert abs(ew_term - 1.3197) <= 0.002

def portfolio_metrics(trade_lists, cost):
    """trade_lists: list of lists of dict(en,ex,r,f,yr). Returns arrays/dicts."""
    terms, dds, ntr = [], [], []
    yearly = defaultdict(list); seg = defaultdict(list)
    for taken in trade_lists:
        eq = 1.0; peak = 1.0; dd = 0.0
        yfac = defaultdict(float); sfac = defaultdict(float)
        for tr in taken:
            g = 1 + tr['f']*(tr['r'] - cost); eq *= g
            peak = max(peak, eq); dd = min(dd, eq/peak-1)
            yfac[tr['yr']] = yfac.get(tr['yr'], 1.0)*g
            k = "2021-23" if tr['yr'] <= 2023 else "2024-26"
            sfac[k] = sfac.get(k, 1.0)*g
        terms.append(eq); dds.append(dd); ntr.append(len(taken))
        for y in range(2021, 2027): yearly[y].append(yfac.get(y, 1.0))
        for k in ("2021-23", "2024-26"): seg[k].append(sfac.get(k, 1.0))
    return dict(terms=np.array(terms), dds=np.array(dds), ntr=np.array(ntr),
                yearly={y: float(np.median(yearly[y])) for y in range(2021, 2027)},
                seg={k: float(np.median(seg[k])) for k in ("2021-23", "2024-26")})

QS = [1, 5, 10, 25, 50, 75, 90, 95, 99]
def qstr(a):
    return " ".join(f"p{q}={np.percentile(a, q):.4f}" for q in QS)

# W4 metrics at 3 costs (anchor at 0.5%)
w4 = {}
for cost in (0.0025, 0.005, 0.01):
    m = portfolio_metrics(seed_trades, cost); w4[cost] = m
    print(f"W4 cost={cost:.4f} terminal_med={np.median(m['terms']):.4f} "
          f"p10={np.percentile(m['terms'],10):.4f} p90={np.percentile(m['terms'],90):.4f} "
          f"maxDD_med={np.median(m['dds']):.4f} seg2021-23={m['seg']['2021-23']:.4f} "
          f"seg2024-26={m['seg']['2024-26']:.4f}")
    print(f"  W4 YEARLY cost={cost:.4f} " + " ".join(f"{y}={m['yearly'][y]:.4f}" for y in range(2021, 2027)))
b = w4[0.005]
print(f"ANCHOR W4 med={np.median(b['terms']):.4f} orig=3.7996 p10={np.percentile(b['terms'],10):.4f} orig=2.8857 "
      f"seg={b['seg']['2021-23']:.4f}/{b['seg']['2024-26']:.4f} orig=2.6825/1.3892")
assert abs(np.median(b['terms'])-3.7996) <= 0.002 and abs(np.percentile(b['terms'],10)-2.8857) <= 0.002
assert abs(b['seg']['2021-23']-2.6825) <= 0.002 and abs(b['seg']['2024-26']-1.3892) <= 0.002
print("ANCHOR GATE PASSED W4 identical to 924/script 44")

# --- random control x1000 ---
REPS, SEED = 1000, 927
rng = np.random.default_rng(SEED)
# per-day draws: store first-pick (en, ex, r, f) per rep + event sums
first_pick = {t: None for t in sig_days}   # t -> (ex array, r array, f array) len REPS
ev_net_sum = np.zeros(REPS)                # sum of net event returns, cost 0.5%
ev_gross_sum = np.zeros(REPS)
week_net_sum = defaultdict(lambda: np.zeros(REPS))  # ISO week -> sum net over events
week_ev_count = defaultdict(int)
pool_sizes, sealed_open, drawn_total, defer_cnt = [], 0, 0, 0
for t in sig_days:
    k = len(sig[t])
    pool = np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3)
                    & np.isfinite(O[t]) & (O[t] > 0))[0]
    pool_sizes.append(len(pool))
    keys = rng.random((REPS, len(pool)))
    part = np.argpartition(keys, k-1, axis=1)[:, :k]
    pk = np.take_along_axis(keys, part, axis=1)
    order = np.argsort(pk, axis=1)
    drawn = pool[np.take_along_axis(part, order, axis=1)]  # (REPS,k) random-key order
    drawn_total += drawn.size
    sealed_open += int(np.sum(O[t, drawn]/Cf[t-1, drawn] >= 1.095))
    # exit for every drawn event (vectorised first step, loop only deferrals)
    ex = np.full(drawn.shape, t+1, dtype=int)
    cx = C[t+1, drawn]
    bad = ~np.isfinite(cx) | (valid[t+1, drawn] & (R[t+1, drawn] <= -0.095))
    if bad.any():
        defer_cnt += int(bad.sum())
        bi, bj = np.where(bad)
        for a_, b_ in zip(bi, bj):
            x = exit_next_close(t, int(drawn[a_, b_]))
            ex[a_, b_] = x if x is not None else -1
    ok = ex > t
    with np.errstate(invalid="ignore", divide="ignore"):
        r_all = np.where(ok, C[np.maximum(ex, 0), drawn]/O[t, drawn] - 1, np.nan)
    # event layer: W4 events all had valid exits (247/247); random exits that
    # never resolve (delisted while suspended) are dropped and counted
    net = r_all - 0.005
    ev_net_sum += np.nansum(net, axis=1)
    ev_gross_sum += np.nansum(r_all, axis=1)
    wk_t = wk(t)
    week_net_sum[wk_t] += np.nansum(net, axis=1)
    week_ev_count[wk_t] += k
    # portfolio first pick
    i0 = drawn[:, 0]; ex0 = ex[:, 0]; r0 = r_all[:, 0]
    p0 = O[t, i0]
    sh = (CAPITAL // (p0*100))*100
    f0 = np.where(sh > 0, sh*p0/CAPITAL, 0.0)
    first_pick[t] = (ex0, r0, f0)
print(f"RANDOM reps={REPS} seed={SEED} pool_size med={np.median(pool_sizes):.0f} "
      f"min={min(pool_sizes)} max={max(pool_sizes)} drawn_events_per_rep={total} "
      f"open_sealed_lu_share={sealed_open/drawn_total:.4f} exit_deferred_share={defer_cnt/drawn_total:.4f}")

# random portfolio bookkeeping per rep (two-pass verbatim)
rand_trades = []
for rep in range(REPS):
    tl = []; free = s
    for en in sig_days:
        if en < free: continue
        ex0, r0, f0 = first_pick[en]
        x = int(ex0[rep])
        if x <= en or not np.isfinite(r0[rep]): continue
        tl.append((en, x, float(r0[rep]), float(f0[rep]))); free = x + 1
    taken = []; free2 = s
    for en, x, r, f in tl:
        if en < free2 or f <= 0: continue
        taken.append(dict(en=en, ex=x, r=r, f=f, yr=int(days[en][:4]))); free2 = x + 1
    rand_trades.append(taken)

for cost in (0.0025, 0.005, 0.01):
    m = portfolio_metrics(rand_trades, cost)
    w4med = float(np.median(w4[cost]['terms']))
    pct = float(np.mean(m['terms'] < w4med)*100)
    p_ge = float((1 + np.sum(m['terms'] >= w4med))/(REPS+1))
    print(f"RANDOM cost={cost:.4f} trades_med={np.median(m['ntr']):.0f} "
          f"terminal mean={np.mean(m['terms']):.4f} {qstr(m['terms'])} "
          f"maxDD_med={np.median(m['dds']):.4f} seg2021-23_med={m['seg']['2021-23']:.4f} "
          f"seg2024-26_med={m['seg']['2024-26']:.4f}")
    print(f"  RANDOM YEARLY cost={cost:.4f} " + " ".join(f"{y}={m['yearly'][y]:.4f}" for y in range(2021, 2027))
          + " (median over reps)")
    print(f"  W4_vs_RANDOM cost={cost:.4f} W4_med={w4med:.4f} percentile_in_random={pct:.2f} "
          f"p_random_ge_W4med={p_ge:.4f} n_random_ge={int(np.sum(m['terms'] >= w4med))}/{REPS}")
    if cost == 0.005:
        rand05 = m
        lg = np.log(m['terms'])
        z = (np.log(w4med) - np.mean(lg))/np.std(lg, ddof=1)
        print(f"  LOGTERM random mean={np.mean(lg):.4f} sd={np.std(lg, ddof=1):.4f} "
              f"W4med_log={np.log(w4med):.4f} z={z:.3f} (z, not t)")
        # each W4 seed terminal percentile summary
        seed_pct = [float(np.mean(m['terms'] < x)*100) for x in w4[cost]['terms']]
        print(f"  W4_SEED_PERCENTILES min={min(seed_pct):.2f} med={np.median(seed_pct):.2f} max={max(seed_pct):.2f} (30 seeds in random dist)")

# event layer comparison (cost 0.5%)
rand_ev_mean = ev_net_sum/total
w4_ev_mean_net = float(np.mean([r for _, r in ev]) - 0.005)
print(f"EVENT cost=0.0050 W4_mean_net={w4_ev_mean_net:.4f} n={len(ev)} | "
      f"RANDOM mean_net mean={np.mean(rand_ev_mean):.4f} {qstr(rand_ev_mean)} "
      f"W4_percentile={np.mean(rand_ev_mean < w4_ev_mean_net)*100:.2f} "
      f"p_random_ge_W4={(1+np.sum(rand_ev_mean >= w4_ev_mean_net))/(REPS+1):.4f}")
print(f"EVENT gross W4_mean={np.mean([r for _, r in ev]):.4f} RANDOM_gross_mean_of_means={np.mean(ev_gross_sum/total):.4f}")

# weekly t values (event layer, cost 0.5%)
wk_ret = defaultdict(list)
for en, r in ev: wk_ret[wk(en)].append(r - 0.005)
w4_wk = {k: float(np.mean(v)) for k, v in wk_ret.items()}
rand_wk_exp = {k: float(np.mean(week_net_sum[k])/week_ev_count[k]) for k in week_net_sum}
assert set(w4_wk) == set(rand_wk_exp)
def tstat(a):
    a = np.array(a); return float(np.mean(a)/(np.std(a, ddof=1)/np.sqrt(len(a)))), float(np.mean(a)), len(a)
t_wk, m_wk, n_wk = tstat(list(w4_wk.values()))
t_ew, m_ew, n_ew = tstat([w4_wk[k]-ew_week[k] for k in w4_wk if k in ew_week])
t_rd, m_rd, n_rd = tstat([w4_wk[k]-rand_wk_exp[k] for k in w4_wk])
print(f"WEEKLY W4 weekly_t={t_wk:.3f} mean_weekly_net={m_wk:.4f} n_weeks={n_wk}")
print(f"DIFF_T W4_minus_EW t={t_ew:.3f} mean_diff={m_ew:.4f} n_weeks={n_ew}")
print(f"DIFF_T W4_minus_RANDOM_expected t={t_rd:.3f} mean_diff={m_rd:.4f} n_weeks={n_rd} "
      f"(random weekly mean averaged over {REPS} reps)")
print("DONE trials=1000 random reps + 3 cost levels, 0 strategy params searched, paper only")
