#!/usr/bin/env python3
"""Item 313: cross-year parameter stability of item 62 gate/holding period.
Grid ONLY existing neighbourhood: gate MA window 10/20/60d x hold 5/10/15/20d = 12 cells.
Baseline cell = gate20/hold10 (item 62). 8 slots, T signal / T+1 close buy, hold Hd
trading days close sell (sealed limit-down/suspension defer), gate-closed = no new
entries (existing holds run to exit). Costs 0.25/0.5/1% round-trip, 30 seeds (seed=k,
same cold-pick stream across cells per seed).
Yearly = standalone fresh-capital run each calendar year (2026 to 2026-11-30),
forced exit at year end; yearly terminal-1 = year return. Full = 2021-01-04..2026-11-30.
Engine/universe identical to item 292 (which reproduces 62): main board incl. delisted,
point-in-time isST, listed>=120, price>=3, no |R|>25% in 60d, cold = r20 pct>0.6 &
amt20 pct<=0.2 & off60 pct<=0.2, entry day eligible/traded/not sealed limit-up.
WARNING: yearly optimum is in-sample description over 12 cells x 6 years = 72 cell-years;
it must NOT be used to retune parameters year by year.
Data: cache_full5_v2.npz + bs_aligned_v2.npz (daily_bs-derived, point-in-time isST).
"""
import hashlib, os
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
GATES = (10, 20, 60); HOLDS = (5, 10, 15, 20); COSTS = (0.0025, 0.005, 0.01)
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    print(f"INPUT {os.path.basename(f)} sha256={h.hexdigest()[:16]} bytes={os.path.getsize(f)}")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")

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
lvl = np.cumprod(1+mret)
above = {g: lvl > pd.Series(lvl).rolling(g).mean().values for g in GATES}

S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) TRIALS cells=12 cell_years=72 runs=84(12full+72yearly) seeds=30")
cn = np.array([int(mask[t].sum()) for t in range(S, E)])
print(f"FUNNEL cold candidates/day med={np.median(cn):.0f} mean={cn.mean():.2f} zero_days={int((cn==0).sum())} elig/day med={np.median(elig[S:E].sum(1)):.0f} main_syms={int(main.sum())}")
for g in GATES:
    print(f"GATE{g} open_share_full={above[g][S:E].mean():.3f} open_days={int(above[g][S:E].sum())}/{(E-S)}")

cold = [None]*T
for t in range(S, E):
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): cold[t] = idx

def run(gate, Hd, start, end, K=8, nsim=30):
    ab = above[gate]; nc = len(COSTS); costs = np.array(COSTS)
    fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim); occ = np.zeros(nsim)
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); nt = 0; oc = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1+r-costs); hold[j] = -1; nt += 1
            if t < end and ab[t] and cold[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cold[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0); oc += sum(1 for h in hold if h >= 0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0)
        ntr[k] = nt; occ[k] = oc/(end-start+1)
    return dict(fin=fin, mdd=mdd, ntr=ntr, occ=occ)

def med(o, ci=1): return float(np.median(o["fin"][:, ci]))
def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f}")

cells = [(g, h) for g in GATES for h in HOLDS]
full = {}
for g, h in cells:
    o = run(g, h, S, E); full[(g, h)] = o
    print(f"FULL gate{g} hold{h}: 0.25%[{summ(o,0)}] 0.5%[{summ(o,1)}] 1%[{summ(o,2)}] ntr_med={int(np.median(o['ntr']))} occ={o['occ'].mean():.2f}", flush=True)
rank_full = sorted(cells, key=lambda c: -med(full[c]))
print("FULL_RANK 0.5%: " + " > ".join(f"g{g}h{h}={med(full[(g,h)]):.3f}" for g, h in rank_full))
for ci, cl in ((0, "0.25%"), (2, "1%")):
    b = max(cells, key=lambda c: med(full[c], ci))
    print(f"FULL_OPTIMUM cost{cl}: gate{b[0]} hold{b[1]} med={med(full[b],ci):.3f} baseline_g20h10_med={med(full[(20,10)],ci):.3f}")
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EQW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")

years = {}
for y in range(2021, 2027):
    s0 = days.index(next(x for x in days if x >= ("2021-01-04" if y == 2021 else f"{y}-01-01")))
    e0 = max(i for i, x in enumerate(days) if x <= ("2026-11-30" if y == 2026 else f"{y}-12-31"))
    years[y] = (s0, e0)
    bench = float(np.prod(1+mret[s0+1:e0+1]))
    print(f"YEAR {y} {days[s0]}..{days[e0]} td={e0-s0+1} bench_eqw_fin={bench:.3f} gate_open_share=" +
          " ".join(f"g{g}={above[g][s0:e0].mean():.3f}" for g in GATES), flush=True)

yr = {}
for y, (s0, e0) in years.items():
    for g, h in cells:
        o = run(g, h, s0, e0); yr[(y, g, h)] = o
        print(f"YEARCELL {y} gate{g} hold{h}: 0.5% med={med(o):.3f} ret={med(o)-1:+.3f} p10={np.percentile(o['fin'][:,1],10):.3f} "
              f"0.25%med={med(o,0):.3f} 1%med={med(o,2):.3f} ntr_med={int(np.median(o['ntr']))}", flush=True)

opt_seq, base_ranks = [], []
for y in years:
    vals = {c: med(yr[(y,)+c]) for c in cells}
    order = sorted(cells, key=lambda c: -vals[c]); best, worst = order[0], order[-1]
    opt_seq.append(best); base_ranks.append(order.index((20, 10))+1)
    print(f"YEAROPT {y}: best=g{best[0]}h{best[1]} med={vals[best]:.3f} ret={vals[best]-1:+.3f} "
          f"baseline_g20h10 med={vals[(20,10)]:.3f} rank={order.index((20,10))+1}/12 gap_best-base={vals[best]-vals[(20,10)]:.3f} "
          f"worst=g{worst[0]}h{worst[1]} med={vals[worst]:.3f} spread={vals[best]-vals[worst]:.3f} "
          f"cells_above1={sum(1 for v in vals.values() if v>1)}/12")
    for ci, cl in ((0, "0.25%"), (2, "1%")):
        b = max(cells, key=lambda c: med(yr[(y,)+c], ci))
        print(f"YEAROPT_COST {y} {cl}: best=g{b[0]}h{b[1]} med={med(yr[(y,)+b],ci):.3f}")
    gm = {g: np.mean([vals[(g, h)] for h in HOLDS]) for g in GATES}
    hm = {h: np.mean([vals[(g, h)] for g in GATES]) for h in HOLDS}
    print(f"MARGINAL {y}: gate_mean_med " + " ".join(f"g{g}={gm[g]:.3f}" for g in GATES) +
          " | hold_mean_med " + " ".join(f"h{h}={hm[h]:.3f}" for h in HOLDS) +
          f" | best_gate_marginal=g{max(gm,key=gm.get)} best_hold_marginal=h{max(hm,key=hm.get)}")

print("OPT_SEQUENCE " + " ".join(f"{y}:g{g}h{h}" for y, (g, h) in zip(years, opt_seq)) +
      f" distinct_optima={len(set(opt_seq))}/6 baseline_ranks={base_ranks} baseline_rank_full={rank_full.index((20,10))+1}/12")
for y1, y2 in zip(list(years)[:-1], list(years)[1:]):
    a = [med(yr[(y1,)+c]) for c in cells]; b = [med(yr[(y2,)+c]) for c in cells]
    rho, p = stats.spearmanr(a, b)
    print(f"RANKCORR {y1}-{y2}: spearman_rho={rho:.3f} p={p:.3f} (12 cells)")
rho_all = []
for y in years:
    a = [med(yr[(y,)+c]) for c in cells]; b = [med(full[c]) for c in cells]
    rho, p = stats.spearmanr(a, b); rho_all.append(rho)
    print(f"RANKCORR {y}-vs-FULL: spearman_rho={rho:.3f} p={p:.3f}")
print(f"RANKCORR adjacent mean_rho={np.mean([stats.spearmanr([med(yr[(y1,)+c]) for c in cells],[med(yr[(y2,)+c]) for c in cells])[0] for y1,y2 in zip(list(years)[:-1],list(years)[1:])]):.3f} year_vs_full_mean_rho={np.mean(rho_all):.3f}")
for name, seq in (("opt_gate", [g for g, h in opt_seq]), ("opt_hold", [h for g, h in opt_seq])):
    rho, p = stats.spearmanr(list(years), seq)
    print(f"TREND {name} seq={seq} spearman_vs_year rho={rho:.3f} p={p:.3f} (n=6, descriptive only)")
# oracle (in-sample yearly best, chained) vs baseline chained: quantifies lookahead premium, NOT achievable
oracle = np.prod([max(med(yr[(y,)+c]) for c in cells) for y in years])
base_ch = np.prod([med(yr[(y, 20, 10)]) for y in years])
fullbest_ch = np.prod([med(yr[(y,)+rank_full[0]]) for y in years])
print(f"CHAINED yearly-standalone medians product 0.5%: oracle_yearly_best={oracle:.3f} baseline_g20h10={base_ch:.3f} "
      f"full_sample_best_g{rank_full[0][0]}h{rank_full[0][1]}={fullbest_ch:.3f} (oracle/full-best are in-sample, NOT achievable/OOS)")
print("NOTE: yearly optimum = best of 12 cells in-sample each year (72 cell-years searched); do NOT retune by it. "
      "2026 partial to 2026-11-30. Close-fill slippage 未核实. Seeds overlap across cells (paired), years standalone fresh capital.")
