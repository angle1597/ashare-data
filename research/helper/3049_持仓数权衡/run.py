#!/usr/bin/env python3
"""3049 持仓数5/10/20收益回撤权衡 (paper only, local only).
Object: 冷门池v2 D lag1 (same frozen definition/engine as 3035 run.py):
 main-board prefixes, listed>=120d, price>=3, PIT isST excluded,
 no |daily ret|>25% in prior 60d; candidate = r20 pct>0.6 & amt20 pct<=0.2
 & off60 pct<=0.2 (cross-sectional (rank+0.5)/n among eligible, skip day if
 eligible<300); T signal, T+1 close buy (recheck elig/traded/not sealed
 limit-up), K slots equal weight, hold 10 trading days, sell close
 (sealed limit-down/suspended defer), |R|>25% counted 0,
 cost = fixed round-trip fraction of slot capital.
Only K varies: 5 / 8 (baseline) / 10 / 20, ALL reported, no best-picking.
30 seeds (0-29, same seeds each K), cost 0.5%, window 2021-01-04..2026-11-30
(same as 3035 full window; data to 2026-12-08, no extension needed).
Note: candidate pool is thin (~4/day median), so K=10/20 slots often idle cash;
occupancy printed. formal_pass=0 (slot-count sensitivity only, not a pass claim;
3035 gate already formal_pass=0).
"""
import numpy as np

W = '/home/hatch/workspace'
d = np.load(f'{W}/18w-work/data/cache_full5_v2.npz', allow_pickle=True)
bs = np.load(f'{W}/18w-work/bs_aligned_v2.npz', allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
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
off60 = Cf / hi60 - 1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) \
    & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P[t, ii] = (o + 0.5) / len(ii)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1 + Rc, axis=0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1}")
cands = {}
for t in range(s, e):
    ii = np.where(mask[t-1] & traded[t] & elig[t] & ~luS[t])[0]
    if len(ii): cands[t] = ii
cn = [int(mask[t].sum()) for t in range(s, e)]
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} "
      f"zero_days={sum(c==0 for c in cn)}/{len(cn)} elig/day median="
      f"{np.median([int(elig[t].sum()) for t in range(s, e)]):.0f}")

def run(seed, K, cost=0.005, Hd=10):
    rng = np.random.default_rng(seed)
    cap = np.full(K, 1.0 / K); hold = np.full(K, -1)
    ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e - s + 1); ntr = 0; occ = []
    for t in range(s, e + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                r = P[t, i] / P[ent[j], i] - 1; cap[j] *= (1 + r - cost); hold[j] = -1; ntr += 1
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [i for i in cands[t] if i not in held]
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * P[t, hold[j]] / P[ent[j], hold[j]]
        eq[t - s] = v.sum(); occ.append((hold >= 0).mean())
    peak = np.maximum.accumulate(eq)
    return eq[-1], float(np.min(eq / peak - 1)), ntr, float(np.mean(occ))

seeds = list(range(30))
print("TRIALS K in {5,8,10,20} all reported, no best-picking; 1 frozen definition, cost 0.5%, seeds 0-29 same each K")
for K in (5, 8, 10, 20):
    terms, dds, ntrs, occs = [], [], [], []
    for sd in seeds:
        term, dd, ntr, occ = run(sd, K)
        terms.append(term); dds.append(dd); ntrs.append(ntr); occs.append(occ)
    terms, dds = np.array(terms), np.array(dds)
    print(f"K={K} term_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} "
          f"p90={np.percentile(terms,90):.4f} term_min={terms.min():.4f} term_max={terms.max():.4f} "
          f"dd_med={np.median(dds):.4f} dd_p10={np.percentile(dds,10):.4f} dd_p90={np.percentile(dds,90):.4f} "
          f"trades_med={np.median(ntrs):.0f} trades_min={min(ntrs)} trades_max={max(ntrs)} "
          f"occupancy_med={np.median(occs):.4f}")
print("NOTE K=8 should reproduce 3035 baseline med 2.3811 p10 1.8037 p90 3.2193 dd -0.3746 trades 922")
print("formal_pass=0")
