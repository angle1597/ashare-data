#!/usr/bin/env python3
"""Item 245: permutation / random control x1000 for cold-pool rule 62 (D+gate lag1).

Question: on the SAME entry dates, with the SAME number of candidates per date
as rule 62, but with candidate identities replaced by random draws, what is the
terminal-value distribution, and where does 62's terminal value sit in it
(permutation p-value)?

Null A (primary, eligibility-matched): candidates drawn uniformly without
  replacement from that day's entry-eligible pool = main-board, non-ST (point-in
  -time isST), price>=3, listed>=120d, no |ret|>25% in prior 61d, finite
  r20/off60, amt20>0, traded that day, not limit-up sealed. This isolates the
  candidate-selection rule (r20 top40% & amt20 lowest20% & off60 deepest20%)
  from the eligibility filters.
Null B (sensitivity, literal): candidates drawn from main-board non-ST traded
  not-limit-up-sealed that day only (no >=3 / history / bad-return filters).
Baseline 62 itself is also run 1000x (random pick among its candidates when
  candidates > free slots), so the p-value is not hostage to one seed.

Engine identical to 62 / item-236 run.py: 8 slots, hold 10 trading days,
T signal -> T+1 close buy (entry day re-checks eligibility/traded/not sealed
limit-up, gate = main-board EQW level > 20d MA on entry day), sell at close
after 10d, limit-down-sealed/suspended exits deferred, forced exit at window
end, round-trip cost deducted at exit. Vectorised across the 1000 simulations
(state arrays [nsim, 8]); entry picks are uniform without replacement among
that day's candidates excluding currently held names, exactly as the scalar
engine. RNG: one numpy default_rng stream per run, seeds recorded in output.
No parameter search. Trials: baseline 1000 + nullA 1000 + nullB 1000 (full
window) + baseline segments/rolling 6 x 1000 for the P2 table.
"""
import os, time, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

t_start = time.time()
W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} numpy={np.__version__}")
for f in ["data/cache_full5_v2.npz", "bs_aligned_v2.npz", "data/daily_bs.parquet",
          "data/fin_bs.parquet", "data/meta.csv"]:
    print(f"dep {f}: exists={os.path.exists(os.path.join(W, f))}")

main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
print(f"main-board syms {int(main.sum())}/{N}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)

def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out

bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
nhist = np.cumsum(traded, 0)
base_common = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig = base_common & main & (Cf >= 3) & (~ISST)

def make_mask(elig_):
    def pct(x):
        P = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(elig_[t])[0]
            if len(idx) < 300:
                continue
            o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o + 0.5) / len(idx)
        return P
    return elig_ & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)

mask62 = make_mask(elig)
P = np.cumprod(1 + Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

COSTS = np.array([0.0025, 0.005, 0.01])
K, HD = 8, 10

def day_lists(s, e):
    """Per entry day t in [s,e): 62 candidates, poolA, poolB (only gate-open days)."""
    cand, poolA, poolB = {}, {}, {}
    for t in range(s, e):
        if not above[t]:
            continue
        idx = np.where(mask62[t - 1] & traded[t] & elig[t] & ~luS[t])[0]
        if len(idx) == 0:
            continue
        cand[t] = idx
        poolA[t] = np.where(elig[t] & traded[t] & ~luS[t])[0]
        poolB[t] = np.where(main & ~ISST[t] & traded[t] & ~luS[t])[0]
    return cand, poolA, poolB

def draw_without_replacement(rng, pool, n, S):
    """[S,n] uniform samples without replacement from pool (n << len(pool))."""
    pos = rng.integers(0, len(pool), size=(S, n))
    # repair within-row duplicates by rejection on the duplicated entries only
    for _ in range(50):
        sp = np.sort(pos, axis=1)
        dup_rows = np.where((sp[:, 1:] == sp[:, :-1]).any(axis=1))[0]
        if len(dup_rows) == 0:
            break
        for r in dup_rows:
            seen = set(); row = pos[r]
            for j in range(n):
                while row[j] in seen:
                    row[j] = rng.integers(0, len(pool))
                seen.add(int(row[j]))
    return pool[pos]

def simulate(mode, seed, start="2021-01-04", end="2026-11-30", nsim=1000, curve=False):
    """mode: 'baseline' | 'randA' | 'randB'. Vectorised over nsim simulations."""
    s = days.index(next(x for x in days if x >= start))
    e = max(i for i, x in enumerate(days) if x <= end)
    cand, poolA, poolB = day_lists(s, e)
    rng = np.random.default_rng(seed)
    S = nsim
    cap = np.full((S, K, len(COSTS)), 1.0 / K)
    hold = np.full((S, K), -1, dtype=int)
    ent = np.zeros((S, K), dtype=int); exd = np.zeros((S, K), dtype=int)
    ntr = np.zeros(S, dtype=int)
    eq = np.zeros((S, e - s + 1, len(COSTS))) if curve else None
    rows = np.arange(S)
    for t in range(s, e + 1):
        hc = np.maximum(hold, 0)
        # exits first (as scalar engine)
        tradable = traded[t, hc] & ~dnS[t, hc]
        exit_mask = (hold >= 0) & (t >= exd) & (tradable | (t == e))
        if exit_mask.any():
            r = P[t, hc] / P[ent, hc] - 1
            cap[exit_mask] *= (1 + r[exit_mask, None] - COSTS[None, :])
            hold[exit_mask] = -1
            ntr += exit_mask.sum(axis=1)
        # entries
        if t < e and t in cand:
            free = hold < 0
            nfree = free.sum(axis=1)
            if nfree.max() > 0:
                n = len(cand[t])
                if mode == "baseline":
                    cand_mat = np.broadcast_to(cand[t], (S, n))
                elif mode == "randA":
                    cand_mat = draw_without_replacement(rng, poolA[t], n, S)
                elif mode == "randB":
                    cand_mat = draw_without_replacement(rng, poolB[t], n, S)
                else:
                    raise ValueError(mode)
                order = np.argsort(rng.random((S, n)), axis=1)
                remaining = nfree.copy()
                for p_ in range(n):
                    if remaining.max() == 0:
                        break
                    stock = cand_mat[rows, order[:, p_]]
                    held_already = (hold == stock[:, None]).any(axis=1)
                    take = (remaining > 0) & ~held_already
                    if not take.any():
                        continue
                    slot = np.argmax(free, axis=1)  # first free slot
                    rr = rows[take]
                    hold[rr, slot[take]] = stock[take]
                    ent[rr, slot[take]] = t
                    exd[rr, slot[take]] = t + HD
                    free[rr, slot[take]] = False
                    remaining[take] -= 1
        if curve:
            hc = np.maximum(hold, 0)
            ratio = np.where(hold >= 0, P[t, hc] / P[ent, hc], 1.0)
            eq[:, t - s, :] = (cap * ratio[:, :, None]).sum(axis=1)
    fin = cap.sum(axis=1)  # forced exit at e empties all slots
    out = dict(fin=fin, ntr=ntr, s=s, e=e, cand=cand, poolA=poolA, poolB=poolB)
    if curve:
        pk = np.maximum.accumulate(eq, axis=1)
        out["mdd"] = (eq / pk - 1).min(axis=1)
        out["curves"] = eq
    return out

def qstats(f):
    qs = [0, 1, 5, 10, 25, 50, 75, 90, 95, 99, 100]
    v = np.percentile(f, qs)
    return dict(n=int(len(f)), mean=round(float(f.mean()), 4), sd=round(float(f.std(ddof=1)), 4),
                **{f"p{q}": round(float(x), 4) for q, x in zip(qs, v)})

def summ(o, ci):
    f = o["fin"][:, ci]
    d = dict(med=round(float(np.median(f)), 3), p10=round(float(np.percentile(f, 10)), 3),
             p90=round(float(np.percentile(f, 90)), 3), ntr_med=int(np.median(o["ntr"])),
             ntr_mean=round(float(o["ntr"].mean()), 1))
    if "mdd" in o:
        d["mdd_med"] = round(float(np.median(o["mdd"][:, ci])), 3)
    return d

SEEDS = dict(baseline=245001, randA=245002, randB=245003)
print(f"SEEDS {SEEDS} nsim=1000 each (full window); segment/rolling seeds = baseline seed + 100*index")
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s0]}..{days[e0]} days={e0-s0+1} elig_mean={elig[s0:e0+1].sum(1).mean():.1f} "
      f"cand_signal_mean={mask62[s0:e0+1].sum(1).mean():.2f}")

base = simulate("baseline", SEEDS["baseline"], curve=True)
cand_counts = np.array([len(v) for v in base["cand"].values()])
gate_days = int(above[s0:e0].sum())
print(f"CANDIDATES entry-days_with_cand={len(cand_counts)} gate_open_days={gate_days} "
      f"count_mean_on_cand_days={cand_counts.mean():.2f} median={np.median(cand_counts):.0f} "
      f"p90={np.percentile(cand_counts,90):.0f} max={cand_counts.max()} total={cand_counts.sum()}")
print(f"POOLS mean_size poolA_elig={np.mean([len(v) for v in base['poolA'].values()]):.1f} "
      f"poolB_main_nonST={np.mean([len(v) for v in base['poolB'].values()]):.1f}")
for ci, c in enumerate(COSTS):
    print(f"BASELINE62_1000 cost{c}: {summ(base, ci)} quantiles={qstats(base['fin'][:,ci])}")

rand = {}
for mode in ("randA", "randB"):
    o = simulate(mode, SEEDS[mode], curve=True)
    rand[mode] = o
    for ci, c in enumerate(COSTS):
        print(f"{mode.upper()}_1000 cost{c}: {summ(o, ci)} quantiles={qstats(o['fin'][:,ci])}")

# permutation p-values: primary = P(random terminal >= baseline-62 median terminal)
for mode in ("randA", "randB"):
    for ci, c in enumerate(COSTS):
        rf = rand[mode]["fin"][:, ci]; bf = base["fin"][:, ci]
        med = float(np.median(bf)); p10 = float(np.percentile(bf, 10))
        ge_med = int((rf >= med).sum()); ge_p10 = int((rf >= p10).sum())
        # pooled pairwise P(random >= an independent baseline draw), exact via sorting
        bs_sorted = np.sort(bf)
        pair = float(np.mean(np.searchsorted(bs_sorted, rf, side="right") / len(bf)))
        z = (med - rf.mean()) / rf.std(ddof=1)
        print(f"PVALUE {mode} cost{c}: baseline_med={med:.4f} baseline_p10={p10:.4f} "
              f"rand_ge_med={ge_med}/1000 p_raw={ge_med/1000:.4f} p_plus1={(ge_med+1)/1001:.4f} "
              f"rand_ge_baseline_p10={ge_p10}/1000 p_raw_p10={ge_p10/1000:.4f} "
              f"pairwise_P_rand_ge_baseline_draw={pair:.4f} z_med_vs_rand={(z):.2f} "
              f"rand_max={rf.max():.4f} med_minus_rand_p99={med-np.percentile(rf,99):.4f}")

for mode in ("randA", "randB"):
    for ci, c in enumerate(COSTS):
        print(f"SELECTION_DIFF {mode} cost{c}: baseline_med_minus_rand_med="
              f"{np.median(base['fin'][:,ci])-np.median(rand[mode]['fin'][:,ci]):.4f} "
              f"ntr_med baseline={int(np.median(base['ntr']))} rand={int(np.median(rand[mode]['ntr']))}")
# P2 extras from baseline-1000 (segments / rolling standalone, yearly, weekly t, bench)
seg1 = simulate("baseline", SEEDS["baseline"] + 100, end="2023-12-29")
seg2 = simulate("baseline", SEEDS["baseline"] + 200, start="2024-01-02")
print(f"BASELINE seg2021_23 cost0.005: {summ(seg1,1)}")
print(f"BASELINE seg2024_26 cost0.005: {summ(seg2,1)}")
cur = base["curves"][:, :, 1]; dts = np.array(days[base["s"]:base["e"] + 1]); yr = {}
for y in range(2021, 2027):
    idx = np.where([x[:4] == str(y) for x in dts])[0]; i0 = max(idx[0] - 1, 0); i1 = idx[-1]
    rr = cur[:, i1] / cur[:, i0] - 1 if y > 2021 else cur[:, i1] - 1
    yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
print(f"BASELINE yearly_0.5% med/p10 (1000 seeds): {yr}")
lr = np.diff(np.log(np.median(cur, axis=0))); br = mret[base["s"] + 1:base["e"] + 1]; wk = {}
for i, dd in enumerate(dts[1:]):
    key = dt.date.fromisoformat(dd).isocalendar()[:2]
    wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
keys = sorted(wk); a = np.array([wk[k][0] for k in keys]); b = np.array([wk[k][1] for k in keys])
tt, pp = stats.ttest_rel(a, b)
print(f"BASELINE weekly t vs mainEQW (median curve of 1000): n_weeks={len(keys)} "
      f"mean_wk_excess={np.mean(a-b):.4f} t={tt:.2f} p={pp:.4f}")
bench = float(lvl[e0] / lvl[s0 - 1]); bpk = np.maximum.accumulate(lvl[s0:e0 + 1])
bmdd = float((lvl[s0:e0 + 1] / bpk - 1).min())
print(f"BENCH mainEQW terminal={bench:.3f} mdd={bmdd:.3f} alt_lvl_e_over_lvl_s={lvl[e0]/lvl[s0]:.3f}")
cum = 1.0; parts = {}
for i, y in enumerate(range(2023, 2027)):
    oy = simulate("baseline", SEEDS["baseline"] + 300 + 100 * i,
                  start=f"{y}-01-01", end=f"{y}-12-31" if y < 2026 else "2026-11-30")
    sy = summ(oy, 1); parts[y] = sy; cum *= sy["med"]
print(f"ROLLING fixed-param yearly standalone 0.5% (1000 seeds/yr): {parts} cum_product_of_medians={cum:.3f}")
print("REFERENCE item236 baseline 30 seeds 0-29: cost0.005 med=2.535 p10=2.185 p90=2.947 mdd_med=-0.216 "
      "ntr=675; seg 1.175/2.247; random-unmatched-count med=0.885 p10=0.511 ntr=815")
print(f"TRIALS: baseline 1000 + randA 1000 + randB 1000 full-window, baseline seg/rolling 6x1000; "
      f"no parameter search; actual_nsim=1000 (not reduced)")
print(f"RUNTIME_SEC {time.time()-t_start:.1f}")
