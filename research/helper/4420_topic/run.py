#!/usr/bin/env python3
"""4420 多重检验折扣: Bonferroni/BH on sourced best t/p values.
Sources (no hand-invented t):
- 62/3071 weekly t=1.3381, uncorr p=0.1809; checked=3124 proxy, recorded N>=15000
  (HELPER 4019, watchdog-log.md:372)
- 4241 small-cap Q1 monthly portfolio weekly t=+1.8096 (watchdog-log.md:412)
- cold-pool 1000-random weekly t=1.916 (memory/2026-12-13.md:148)
- 3061 cold v2 weekly t=1.1840 (watchdog-log.md:364)
- 4012 placebo empirical p=0.0040, z=4.7960, excl. multiple trials (memory/2026-12-15.md:131)
- W4 pure-gap 2026H2 weekly t=-4.149 (negative; memory/2026-12-15.md:305) -> no positive edge
- NOTE: parent brief '62 t+2.085' is NOT a t: 2.0852 is timing-variant terminal
  multiple vs 2.7307 (memory/2026-12-15.md:131). Excluded as t.
p from t: normal approx (weekly df~300, two-sided); 4012 uses its empirical p.
BH: optimistic bound treating listed items as top ranks 1..k of N trials.
"""
import math
from statistics import NormalDist
nd = NormalDist()

items = [  # (name, t or None, empirical p or None)
    ("4012 placebo empirical", None, 0.0040),
    ("cold-pool t=1.916", 1.916, None),
    ("4241 smallcapQ1 t=+1.8096", 1.8096, None),
    ("62/3071 t=1.3381", 1.3381, None),
    ("3061 coldv2 t=1.1840", 1.1840, None),
    ("W4 pure-gap 2026H2 t=-4.149 (neg)", -4.149, None),
]
def p_two(t): return math.erfc(abs(t)/math.sqrt(2))
for it in items:
    pass
rows = [(n, t, (p if p is not None else p_two(t))) for n, t, p in items]
# positive-edge family for BH (exclude negative W4)
pos = sorted([r for r in rows if r[2] is not None and not r[0].startswith("W4")], key=lambda r: r[2])
Ns = [3124, 4420, 15000]
print("4420 multiple-testing discount  alpha=0.05")
print("N scenarios: 3124=4019 checked-count proxy; 4420=current item no. (checked+inflight proxy); 15000=4019 recorded trial lower bound. True trials >> item count (variants per item).")
for N in Ns:
    zcrit = nd.inv_cdf(1 - 0.025/N)
    emax = math.sqrt(2*math.log(N))
    print(f"\nN={N}: Bonferroni two-sided |t| crit={zcrit:.4f}  E[max|z| under null]~sqrt(2lnN)={emax:.4f}  BH rank1 p thresh={0.05/N:.3e}")
    # BH optimistic q
    k = len(pos); q = [1.0]*k; run = 1.0
    for i in range(k-1, -1, -1):
        run = min(run, N*pos[i][2]/(i+1)); q[i] = min(1.0, run)
    for i, (n, t, p) in enumerate(pos):
        print(f"  rank{i+1} {n}: p_uncorr={p:.4f} Bonf_p={min(1.0,N*p):.4f} BH_q(optimistic)={q[i]:.4f} sig={min(1.0,N*p)<0.05}")
    n,t,p = rows[-1]
    print(f"  {n}: p_uncorr(two-sided)={p:.3e} Bonf_p={min(1.0,N*p):.4f}  # significant NEGATIVE, not a buy edge")
print("\ncheck 62: normal-approx p for t=1.3381 =", round(p_two(1.3381),4), "vs 4019 reported 0.1809")
print("still-significant positive items at any N:", 0)
print("formal_pass=0")
