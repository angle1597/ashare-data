#!/usr/bin/env python3
"""Item 316: three NEW preregistered hypotheses, each run ONCE, no tuning.

PREREGISTRATION (frozen before any run; checked vs HELPER_TODO 1-340 titles
and 262 DEAD_ENDS_AND_LIVE: no hammer/shadow, no volume-shrinking new high,
no MAX/lottery item exists):
Universe (all): main board 600/601/603/605/000/001/002/003, incl. delisted,
point-in-time isST excluded on signal day, close>=3, >=120 traded days hist,
no |daily ret|>25% in prior 60d (bad60==0, adjustment-error guard).
Entry (all): signal day t close -> buy t+1 open (T+1 executable); skip if
t+1 not traded, open gap >=+9.5% vs prev close, or t+1 sealed limit-up.
Exit: close of entry+H-1; if sealed limit-down that day extend day by day
(max +5, then force at forward-filled close; delisted/halted exit at last
close, return 0 while halted). Costs round-trip 0.25/0.5/1% deducted at exit.
Portfolio: each entry-day cohort gets 1/H of capital, equal weight inside
cohort (H overlapping cohort slots, cash when no cohort). Random control:
same entry days & cohort sizes, random eligible+buyable main-board non-ST,
30 seeds. Benchmark: main-board non-ST equal-weight daily mean return.
ALIVE criterion (frozen): at 0.5% cost, weekly excess log-return vs random
(seed-mean) t>2 AND both segments 2021-23 / 2024-26 terminal >1 AND full
terminal > benchmark. Anything else = dead for this item, no retuning.

H1 hammer reversal: (min(O,C)-L)/C>=0.03 AND |C-O|/C<=0.01 AND 20d ret<0,
    not sealed limit-down on t. H=5.
H2 shrinking-volume 60d new high continuation: C[t]>=max(C[t-59:t]) AND
    V[t]<=0.7*mean(V[t-20:t]) AND not sealed limit-up on t. H=10.
H3 low-MAX lottery avoidance: each Friday (last trading day of ISO week)
    bottom decile of MAX20=max daily return past 20d among eligible.
    H=5.
Trial count: 3 hypotheses x 1 frozen grid each (x3 costs reported).
"""
import hashlib, os
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, Hh, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2 T={T} N={N} days {days[0]}..{days[-1]}")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(Hh), Hh, Cf); Lf = np.where(np.isfinite(L), L, Cf)
Of = np.where(np.isfinite(O), O, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
nhist = np.cumsum(traded, 0)
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0)
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days)")

# benchmark: main non-ST EW daily
m = main & traded & ~bad & ~ISST & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
buyable = np.zeros_like(traded)  # buyable[t] = can buy at open of t
gap = np.zeros_like(C); gap[1:] = Of[1:]/Cf[:-1]-1
buyable[1:] = traded[1:] & (gap[1:] < 0.095) & ~luS[1:]

def cohorts_from_signal(sig, hold, fridays_only=False):
    """sig[t,i] bool. Returns list of (entry_day, [stock idx]) after filters."""
    out = []
    for t in range(S, E):
        if fridays_only and t not in fridays_only:
            continue
        idx = np.where(sig[t] & elig[t] & buyable[t+1])[0]
        if len(idx) and t+1+hold-1 <= E:
            out.append((t+1, idx))
    return out

def run_cohorts(cohorts, hold):
    """Daily gross return + exit-cost drag (per unit cost) over [S,E]."""
    gross = np.zeros(E-S+1); drag = np.zeros(E-S+1); ntr = 0; trade_rets = []
    for e, idx in cohorts:
        w = 1.0/(hold*len(idx))
        for i in idx:
            x = e+hold-1; ext = 0
            while x < E and dnS[x, i] and ext < 5:
                x += 1; ext += 1
            gross[e-S] += w*(Cf[e, i]/Of[e, i]-1)
            if x > e:
                gross[e+1-S:x+1-S] += w*Rc[e+1:x+1, i]
            drag[x-S] += w; ntr += 1
            trade_rets.append(Cf[x, i]/Of[e, i]-1)
    return gross, drag, ntr, np.array(trade_rets)

wk_key = pd.factorize([pd.Timestamp(days[t]).isocalendar()[:2] for t in range(S, E+1)])[0]
def weekly(daily):
    s = pd.Series(np.log1p(np.clip(daily, -0.99, None)))
    return s.groupby(wk_key).sum().values
def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) < 3 or x.std(ddof=1) == 0: return float("nan")
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))
def seg_term(daily, a, b):
    idx = [t-S for t in range(S, E+1) if a <= days[t] <= b]
    return float(np.prod(1+daily[idx])) if idx else float("nan")
def maxdd(daily):
    eq = np.cumprod(1+daily); return float((eq/np.maximum.accumulate(eq)-1).min())

bench_daily = mret[S:E+1]
print(f"BENCH main_nonST_EW term={np.prod(1+bench_daily):.4f} maxdd={maxdd(bench_daily):.4f} "
      f"seg21_23={seg_term(bench_daily,'2021-01-01','2023-12-31'):.4f} seg24_26={seg_term(bench_daily,'2024-01-01','2026-12-31'):.4f}")

# signals
with np.errstate(invalid="ignore", divide="ignore"):
    lower_shadow = (np.minimum(Of, Cf)-Lf)/Cf
    body = np.abs(Cf-Of)/Cf
sig1 = (lower_shadow >= 0.03) & (body <= 0.01) & (r20 < 0) & ~dnS
from numpy.lib.stride_tricks import sliding_window_view as sw
# prior 59 closes max: window ending t-1
win = sw(Cf, 59, axis=0)  # win[k]=Cf[k:k+59]
pm = np.full_like(C, np.nan); pm[59:] = np.nanmax(win[:-1], axis=2)[:T-59]
csV = np.cumsum(np.nan_to_num(V), 0)
v20prior = np.full_like(C, np.nan)
v20prior[20:] = (csV[19:-1]-np.vstack([np.zeros((1,N)), csV[:-21]]))/20
sig2 = (Cf >= pm) & (np.nan_to_num(V) <= 0.7*v20prior) & (v20prior > 0) & ~luS
max20 = np.full_like(C, np.nan); max20[19:] = np.max(sw(Rc, 20, axis=0), axis=2)
# fridays: last trading day of each ISO week within window
fridays = set()
for t in range(S, E):
    if pd.Timestamp(days[t]).isocalendar()[:2] != pd.Timestamp(days[t+1]).isocalendar()[:2]:
        fridays.add(t)
sig3 = np.zeros_like(elig)
for t in fridays:
    idx = np.where(elig[t] & np.isfinite(max20[t]))[0]
    if len(idx) < 300: continue
    thr = np.quantile(max20[t, idx], 0.10)
    sig3[t, idx[max20[t, idx] <= thr]] = True

for name, sig, hold, fri in [("H1_hammer_H5", sig1, 5, None),
                             ("H2_shrinkvol_newhigh_H10", sig2, 10, None),
                             ("H3_lowMAX_decile_H5", sig3, 5, fridays)]:
    cohorts = cohorts_from_signal(sig, hold, fri)
    gross, drag, ntr, trets = run_cohorts(cohorts, hold)
    print(f"\n== {name} cohorts={len(cohorts)} trades={ntr} "
          f"cohort_size_med={np.median([len(c[1]) for c in cohorts]):.0f} "
          f"trade_gross_mean={trets.mean():.4f} median={np.median(trets):.4f} win={(trets>0).mean():.4f}")
    # random control 30 seeds
    rand_terms = {c: [] for c in (0.0025, 0.005, 0.01)}; rand_wk = []
    for seed in range(30):
        rng = np.random.default_rng(316000+seed); rc = []
        for e, idx in cohorts:
            pool = np.where(elig[e-1] & buyable[e])[0]
            rc.append((e, rng.choice(pool, min(len(idx), len(pool)), replace=False)))
        rg, rd, _, _ = run_cohorts(rc, hold)
        for c in rand_terms: rand_terms[c].append(np.prod(1+rg-rd*c))
        rand_wk.append(weekly(rg-rd*0.005))
    rand_wk_mean = np.mean(rand_wk, axis=0)
    for c in (0.0025, 0.005, 0.01):
        net = gross-drag*c; rt = np.array(rand_terms[c])
        print(f" cost={c} term={np.prod(1+net):.4f} maxdd={maxdd(net):.4f} "
              f"seg21_23={seg_term(net,'2021-01-01','2023-12-31'):.4f} seg24_26={seg_term(net,'2024-01-01','2026-12-31'):.4f} "
              f"rand_term_med={np.median(rt):.4f} p10={np.percentile(rt,10):.4f} p90={np.percentile(rt,90):.4f}")
    net5 = gross-drag*0.005; wk = weekly(net5); bwk = weekly(bench_daily)
    yrs = {y: round(seg_term(net5, f"{y}-01-01", f"{y}-12-31"), 4) for y in range(2021, 2027)}
    print(f" weekly n={len(wk)} t_vs0={tstat(wk):.3f} t_vs_bench={tstat(wk-bwk):.3f} t_vs_random={tstat(wk-rand_wk_mean):.3f}")
    print(f" yearly_0.5pct {yrs}")
    alive = (tstat(wk-rand_wk_mean) > 2 and seg_term(net5,'2021-01-01','2023-12-31') > 1
             and seg_term(net5,'2024-01-01','2026-12-31') > 1 and np.prod(1+net5) > np.prod(1+bench_daily))
    print(f" VERDICT {'ALIVE' if alive else 'DEAD'} (frozen criterion)")
print("\nTRIALS 3 hypotheses x1 frozen grid; no tuning, no retry")
