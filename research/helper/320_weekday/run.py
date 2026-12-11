#!/usr/bin/env python3
"""Item 320: entry-weekday effect of strategy 62 (Mon-Fri entry return diffs + t).

62 = cold picks (r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2) + gate (main-board
EQW level above 20d MA on entry day), 8 slots, T signal / T+1 close buy, hold 10
trading days close sell (sealed limit-down/suspension defer), costs 0.25/0.5/1%.
Engine/data identical to items 292/310 (cache_full5_v2 + bs_aligned_v2 PIT isST).

FROZEN design (before run):
Layer A (primary, seed-free): every cold candidate on every gate-open entry day,
  hypothetical buy entry close, sell entry+10 close (defer sealed-LD/suspension,
  same as engine). Aggregate candidates to entry-date mean first (date = unit),
  then group dates by calendar weekday of ENTRY day (Mon=0..Fri=4; holidays mean
  some Mon/Tue have no/few entries - counts printed). Report gross and excess vs
  main-board EQW over the identical entry->exit span (per candidate, then date-mean),
  mean/median/sd/t-vs-0/t-vs-rest, segments 2021-23 vs 2024-26, one-way ANOVA F,
  all 10 pairwise Welch t. Multiple comparisons: 5 groups => 10 pairs, Bonferroni
  alpha=0.05/10=0.005 (|t| crit ~2.81 at large df); 5 vs-rest tests Bonferroni
  alpha=0.01 (|t| crit ~2.58). Naive t: entry dates overlap (10d holds), so t is
  optimistic - stated, not hidden. Net mean = gross mean - 0.005 (0.5% round trip).
Layer B (tradable check): actual 62, 30 seeds (seed=k as 292/310), baseline plus
  5 arms restricting NEW entries to a single weekday (slots/gate/cold unchanged).
  Terminal med(p10,p90) at 3 costs, occupancy, trades, paired diff vs baseline.
  NOTE: single-weekday arms mechanically lower occupancy/exposure (hold 10d spans
  2 same-weekdays), so terminal gaps confound weekday alpha with cash drag.
  Also pooled actual trades grouped by entry weekday (seeds overlap: descriptive).
Confound noted a priori: hold=10 trading days => exit weekday ~= entry weekday,
so any effect is entry+exit weekday jointly, not entry alone.
Trials: 1 grouping x 5 weekdays + 5 restriction arms; no parameter search.
"""
import hashlib, os, datetime as dt, itertools
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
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
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20

S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
WD = np.array([dt.date.fromisoformat(x).weekday() for x in days])
NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri"]
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) gate_open_entry_days={int(above[S:E].sum())}/{(E-S)}")
print("FUNNEL trading_days_by_weekday " + " ".join(f"{NAMES[w]}={int((WD[S:E+1]==w).sum())}" for w in range(5)))
print("FUNNEL gate_open_days_by_weekday " + " ".join(f"{NAMES[w]}={int((above[S:E] & (WD[S:E]==w)).sum())}" for w in range(5)))

def exit_day(t, i, Hd=10):
    x = t + Hd
    while x < E and not (traded[x, i] and not dnS[x, i]):
        x += 1
    return min(x, E)

# ---- Layer A: candidate-date level ----
rows = []  # (t, wd, n_cand, date_mean_gross, date_mean_excess, cand_win_share)
cand_by_wd = {w: [] for w in range(5)}
for t in range(S, E):
    if not above[t]:
        continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx) == 0:
        continue
    gs, xs = [], []
    for i in idx:
        x = exit_day(t, int(i))
        g = P[x, i]/P[t, i] - 1
        b = lvl[x]/lvl[t] - 1
        gs.append(g); xs.append(g - b)
    gs = np.array(gs); xs = np.array(xs)
    rows.append((t, int(WD[t]), len(idx), gs.mean(), xs.mean(), float((gs > 0).mean())))
    cand_by_wd[int(WD[t])].extend(gs.tolist())
rows = np.array([(r[0], r[1], r[2], r[3], r[4], r[5]) for r in rows], dtype=float)
print(f"LAYER_A entry_dates_with_candidates={len(rows)} total_candidates={int(rows[:,2].sum())}")

def t1(x):
    x = np.asarray(x, float)
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else float("nan")

for col, lab in ((3, "gross"), (4, "excess_vs_EQW")):
    groups = [rows[rows[:, 1] == w, col] for w in range(5)]
    F, pF = stats.f_oneway(*groups)
    print(f"LAYER_A {lab} ANOVA F={F:.3f} p={pF:.4f} (5 groups, date-level, overlapping holds => optimistic)")
for w in range(5):
    sel = rows[:, 1] == w; rest = ~sel
    g, x = rows[sel, 3], rows[sel, 4]
    gr, xr = rows[rest, 3], rows[rest, 4]
    seg1 = sel & np.array([days[int(t)] <= "2023-12-31" for t in rows[:, 0]])
    seg2 = sel & ~np.array([days[int(t)] <= "2023-12-31" for t in rows[:, 0]])
    cand = np.array(cand_by_wd[w])
    tg_rest = stats.ttest_ind(g, gr, equal_var=False).statistic
    tx_rest = stats.ttest_ind(x, xr, equal_var=False).statistic
    print(f"LAYER_A {NAMES[w]} n_dates={int(sel.sum())} n_cand={int(rows[sel,2].sum())} cand_per_date_med={np.median(rows[sel,2]):.1f} "
          f"gross_mean={g.mean():.4f} gross_med={np.median(g):.4f} gross_sd={g.std(ddof=1):.4f} t_vs0={t1(g):.2f} "
          f"net_mean_0.5pct={g.mean()-0.005:.4f} excess_mean={x.mean():.4f} excess_t_vs0={t1(x):.2f} "
          f"t_gross_vs_rest={tg_rest:.2f} t_excess_vs_rest={tx_rest:.2f} cand_win={np.mean(cand>0):.4f} cand_mean={cand.mean():.4f} "
          f"seg21_23_gross_mean={rows[seg1,3].mean():.4f}(n={int(seg1.sum())}) seg24_26_gross_mean={rows[seg2,3].mean():.4f}(n={int(seg2.sum())}) "
          f"seg21_23_excess_mean={rows[seg1,4].mean():.4f} seg24_26_excess_mean={rows[seg2,4].mean():.4f}")
print("LAYER_A pairwise Welch t (10 pairs; Bonferroni alpha=0.005, |t|crit~2.81):")
for a, b in itertools.combinations(range(5), 2):
    ga, gb = rows[rows[:,1]==a,3], rows[rows[:,1]==b,3]
    xa, xb = rows[rows[:,1]==a,4], rows[rows[:,1]==b,4]
    tg = stats.ttest_ind(ga, gb, equal_var=False)
    tx = stats.ttest_ind(xa, xb, equal_var=False)
    print(f" PAIR {NAMES[a]}-{NAMES[b]} gross_diff={ga.mean()-gb.mean():.4f} t={tg.statistic:.2f} p={tg.pvalue:.4f} | "
          f"excess_diff={xa.mean()-xb.mean():.4f} t={tx.statistic:.2f} p={tx.pvalue:.4f}")

# ---- Layer B: actual 62, baseline + single-weekday entry arms ----
def run(entry_wd=None, K=8, Hd=10, costs=(0.0025, 0.005, 0.01), nsim=30, start=S, end=E):
    cold = [None]*T
    for t in range(start, end):
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cold[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; occ = np.zeros((nsim, end-start+1)); trades = []  # (wd, gross)
    for k in range(nsim):
        rngc = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    r = P[t, i]/P[ent[j], i] - 1
                    cap[j] *= (1 + r - np.array(costs)); hold[j] = -1; tl += 1
                    if entry_wd is None: trades.append((int(WD[ent[j]]), r))
            if t < end and above[t] and cold[t] is not None and (entry_wd is None or WD[t] == entry_wd):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cold[t] if i not in held]
                    pick = list(rngc.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0); occ[k, t-start] = sum(1 for h in hold if h >= 0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = tl
        curves.append(eq)
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ, trades=trades)

def summ(o, ci=1):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f}")

base = run(None)
print(f"LAYER_B base: 0.25% {summ(base,0)} | 0.5% {summ(base,1)} | 1% {summ(base,2)} "
      f"occ_mean={base['occ'].mean():.2f} ntr_med={int(np.median(base['ntr']))}")
tr = np.array(base["trades"], dtype=float)
for w in range(5):
    g = tr[tr[:, 0] == w, 1]
    print(f"LAYER_B pooled_trades {NAMES[w]} n={len(g)} share={len(g)/len(tr):.4f} gross_mean={g.mean():.4f} "
          f"gross_med={np.median(g):.4f} win={np.mean(g>0):.4f} net_mean_0.5pct={g.mean()-0.005:.4f} (30 seeds pooled, not independent)")
for w in range(5):
    o = run(w)
    d05 = o["fin"][:, 1] - base["fin"][:, 1]
    print(f"LAYER_B only_{NAMES[w]}: 0.25% {summ(o,0)} | 0.5% {summ(o,1)} | 1% {summ(o,2)} "
          f"occ_mean={o['occ'].mean():.2f} ntr_med={int(np.median(o['ntr']))} "
          f"paired_diff_0.5pct_med={np.median(d05):.3f} share_seeds_above_base={np.mean(d05>0):.3f}")

dd = np.array(days[S:E+1])
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EQW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
print("NOTE: calendar weekday of entry; exit weekday~=entry (hold 10 trading days) so entry+exit jointly; "
      "date-level t optimistic (overlapping holds, shared market days); single-weekday arms confound alpha with cash drag; "
      "close-fill slippage 未核实; Bonferroni: 10 pairs alpha=0.005 |t|crit~2.81, 5 vs-rest alpha=0.01 |t|crit~2.58.")
print("TRIALS 1 grouping x5 weekdays + 5 restriction arms; no parameter search")
