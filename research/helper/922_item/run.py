#!/usr/bin/env python3
"""922: 117 rolling sample-out review. W4 fixed params, 12m train / 3m test
rolling windows (step 3m), costs 0.25/0.5/1%, per-window terminal + t.
W4 verbatim 911/906: prev-day LU R>=0.095, no LU prior 2nd day, main-board
valid non-ST price>=3, rp60<=0.5, open band [0.96,0.97]; buy open t,
sell close t+1 (T+1 executable). Params FIXED, no re-estimation in train
windows: train window is对照统计 only, so this is sample-splitting
stability, NOT true param-tuning OOS. Weekly equal-weight: each ISO week
return = mean net return of that week's signals (0 if none, cash);
window terminal = prod(1+weekly). t = mean/(sd/sqrt(n)) over all ISO
weeks in window (incl. zero weeks). Benchmark: main-board equal weight
daily (main & valid & non-ST(t-1) & price>=3(t-1)), compounded to weekly,
same windows; diff t paired by week. Paper only."""
import os, hashlib, math
from collections import defaultdict
from datetime import date
import numpy as np, pandas as pd
W = os.path.expanduser("~/workspace/18w-work")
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
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60)/(H60-L60)

# signals + gross trade return (buy open t, sell close t+1)
trades = []  # (t, gross)
funnel = [0]*5
for t in range(max(2, s0), e0):
    a = LU[t-1]; funnel[0] += int(a.sum())
    a = a & ~LU[t-2]; funnel[1] += int(a.sum())
    a = a & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3); funnel[2] += int(a.sum())
    a = a & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5); funnel[3] += int(a.sum())
    cand = np.where(a)[0]
    if len(cand):
        op = O[t, cand]/Cf[t-1, cand]; keep = cand[(op >= 0.96) & (op <= 0.97)]
        funnel[4] += int(len(keep))
        for j in keep:
            if np.isfinite(O[t, j]) and O[t, j] > 0 and np.isfinite(Cf[t+1, j]):
                trades.append((t, Cf[t+1, j]/O[t, j]-1))
print(f"FUNNEL {funnel} orig=[80600,61470,58272,13001,247] match={funnel==[80600,61470,58272,13001,247]}")
assert funnel == [80600,61470,58272,13001,247]
print(f"ANCHOR signals={len(trades)} orig=247 match={len(trades)==247}")
assert len(trades) == 247
g = np.array([x[1] for x in trades])
print(f"TRADE gross mean={g.mean():.4f} median={np.median(g):.4f} win={np.mean(g>0):.4f}")

# benchmark daily EW return
bench_d = np.full(T, np.nan)
for t in range(1, T):
    m = main & valid[t] & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3)
    if m.sum() > 100: bench_d[t] = np.mean(R[t, m])

def wk(t):
    iso = date.fromisoformat(days[t]).isocalendar()
    return (iso[0], iso[1])

# all ISO weeks spanned by entry window, in order, with month tag = month of first entry day in week
week_order, week_month = [], {}
for t in range(max(2, s0), e0):
    w = wk(t)
    if w not in week_month:
        week_month[w] = days[t][:7]; week_order.append(w)
# strategy weekly gross-mean inputs per cost; bench weekly compounded
sig_by_week = defaultdict(list)
for t, gr in trades: sig_by_week[wk(t)].append(gr)
bench_by_week = defaultdict(list)
for t in range(max(2, s0), e0):
    if np.isfinite(bench_d[t]): bench_by_week[wk(t)].append(bench_d[t])
bench_w = {w: float(np.prod(1+np.array(v))-1) if v else 0.0 for w, v in bench_by_week.items()}

COSTS = [0.0025, 0.005, 0.01]
def strat_weekly(cost):
    out = {}
    for w in week_order:
        v = sig_by_week.get(w, [])
        out[w] = float(np.mean([(1+x)*(1-cost)-1 for x in v])) if v else 0.0
    return out
SW = {c: strat_weekly(c) for c in COSTS}

def stats(weeks, series):
    r = np.array([series[w] for w in weeks], float)
    term = float(np.prod(1+r)); n = len(r)
    tval = float(r.mean()/(r.std(ddof=1)/math.sqrt(n))) if n > 1 and r.std(ddof=1) > 0 else float('nan')
    eq = np.cumprod(1+r); dd = float(np.min(eq/np.maximum.accumulate(eq)-1)) if n else float('nan')
    return term, tval, dd, float(r.mean())

def months_add(ym, k):
    y, m = int(ym[:4]), int(ym[5:7]); m2 = m-1+k
    return f"{y+m2//12:04d}-{m2%12+1:02d}"

# rolling windows: train 12m, test next 3m, step 3m; first test 2022-01
windows = []
test_start = "2022-01"
while test_start <= "2026-10":
    train = [months_add(test_start, k) for k in range(-12, 0)]
    test = [months_add(test_start, k) for k in range(0, 3)]
    windows.append((train, test)); test_start = months_add(test_start, 3)
print(f"WINDOWS n={len(windows)} first_train={windows[0][0][0]}..{windows[0][0][-1]} "
      f"first_test={windows[0][1][0]}..{windows[0][1][-1]} last_test={windows[-1][1][0]}..{windows[-1][1][-1]} "
      f"(last test partial: data entry ends {days[e0-1]})")
print(f"TRIALS windows={len(windows)} x costs={len(COSTS)} = {len(windows)*len(COSTS)} window-cost cells; "
      f"params fixed, 0 param sets searched")

for i, (train, test) in enumerate(windows, 1):
    tr_w = [w for w in week_order if week_month[w] in train]
    te_w = [w for w in week_order if week_month[w] in test]
    n_tr = sum(len(sig_by_week.get(w, [])) for w in tr_w)
    n_te = sum(len(sig_by_week.get(w, [])) for w in te_w)
    b_term, b_t, _, _ = stats(te_w, bench_w)
    parts = []
    for c in COSTS:
        term, tv, dd, _ = stats(te_w, SW[c])
        diff = {w: SW[c][w]-bench_w[w] for w in te_w}
        _, dt, _, _ = stats(te_w, diff)
        tr_term, tr_t, _, _ = stats(tr_w, SW[c])
        parts.append(f"cost{c*100:g}%: test_term={term:.4f} test_t={tv:+.2f} diff_t={dt:+.2f} "
                     f"train_term={tr_term:.4f} train_t={tr_t:+.2f}")
    print(f"WIN {i:02d} train={train[0]}..{train[-1]}(sig{n_tr}) test={test[0]}..{test[-1]}"
          f"{'*partial' if test[-1]>'2026-11' else ''}(sig{n_te},weeks{len(te_w)}) "
          f"bench_term={b_term:.4f} bench_t={b_t:+.2f} | " + " | ".join(parts))

# pooled test period (all test windows concatenated = 2022-01..2026-11) + full period
for label, mset in [("POOLED_TEST_2022-01..2026-11", None), ("FULL_2021-01..2026-11", None)]:
    if label.startswith("POOLED"):
        ws = [w for w in week_order if week_month[w] >= "2022-01"]
    else:
        ws = list(week_order)
    nsig = sum(len(sig_by_week.get(w, [])) for w in ws)
    b_term, b_t, b_dd, _ = stats(ws, bench_w)
    print(f"{label} weeks={len(ws)} signals={nsig} bench_term={b_term:.4f} bench_t={b_t:+.2f} bench_dd={b_dd:.4f}")
    for c in COSTS:
        term, tv, dd, mw = stats(ws, SW[c])
        diff = {w: SW[c][w]-bench_w[w] for w in ws}
        _, dt, _, _ = stats(ws, diff)
        print(f"  {label} cost{c*100:g}% term={term:.4f} weekly_t={tv:+.2f} diff_t_vs_bench={dt:+.2f} "
              f"maxdd={dd:.4f} mean_weekly={mw:.4f}")

# window terminal distribution per cost (test windows)
for c in COSTS:
    terms, ts_ = [], []
    for train, test in windows:
        te_w = [w for w in week_order if week_month[w] in test]
        term, tv, _, _ = stats(te_w, SW[c]); terms.append(term); ts_.append(tv)
    terms = np.array(terms)
    print(f"WIN_DIST cost{c*100:g}% n={len(terms)} median={np.median(terms):.4f} "
          f"p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} "
          f"min={terms.min():.4f} max={terms.max():.4f} windows_gt1={int((terms>1).sum())}/{len(terms)} "
          f"windows_t_gt0={int((np.array(ts_)>0).sum())}/{len(ts_)}")

# segments + yearly at 0.5% (weekly compounding within segment/year)
for label, cond in [("SEG_2021-23", lambda m: m <= "2023-12"), ("SEG_2024-26", lambda m: m >= "2024-01")]:
    ws = [w for w in week_order if cond(week_month[w])]
    nsig = sum(len(sig_by_week.get(w, [])) for w in ws)
    term, tv, dd, _ = stats(ws, SW[0.005]); b_term, b_t, _, _ = stats(ws, bench_w)
    print(f"{label} weeks={len(ws)} signals={nsig} cost0.5% term={term:.4f} t={tv:+.2f} dd={dd:.4f} bench_term={b_term:.4f}")
for y in range(2021, 2027):
    ws = [w for w in week_order if week_month[w].startswith(str(y))]
    nsig = sum(len(sig_by_week.get(w, [])) for w in ws)
    term, tv, dd, _ = stats(ws, SW[0.005]); b_term, _, _, _ = stats(ws, bench_w)
    print(f"YEAR {y}{' *incomplete' if y==2026 else ''} weeks={len(ws)} signals={nsig} "
          f"cost0.5% term={term:.4f} t={tv:+.2f} bench_term={b_term:.4f}")
print("DONE paper only, params fixed, no re-estimation (not true tuning OOS)")
