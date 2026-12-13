#!/usr/bin/env python3
"""1486: cold Q1 old-segment bimodal depth IQR-gap nearest-neighbour registry.
Rows (seed,age,lag,depth) copied verbatim from 1481 run.py.
Fast lag<=61 (n=6) depth IQR [-0.0621,-0.0535]; slow lag>=166 (n=22)
depth IQR [-0.0993,-0.0754]; IQR gap interval (-0.0754,-0.0621), width 0.0133.
New: actual samples nearest each gap edge, samples inside the gap,
minimum cross-cluster depth-distance pair, age comparison of those samples.
Registry only, no upgrade. Offline, self-contained.
"""
rows=[(2, 202, 51, -0.0413), (12, 202, 57, -0.0713), (18, 202, 60, -0.0618), (24, 218, 60, -0.0622), (28, 205, 60, -0.0598), (1, 219, 61, -0.0514), (8, 203, 166, -0.0741), (0, 202, 181, -0.0825), (3, 205, 181, -0.0651), (5, 202, 181, -0.1005), (10, 205, 181, -0.0884), (13, 219, 181, -0.0829), (15, 203, 181, -0.0835), (23, 205, 181, -0.1035), (7, 203, 182, -0.0592), (9, 218, 182, -0.0973), (11, 199, 182, -0.0639), (17, 205, 182, -0.0979), (21, 205, 182, -0.1078), (22, 205, 182, -0.0459), (25, 199, 182, -0.0481), (27, 200, 182, -0.0797), (29, 203, 182, -0.1024), (20, 205, 196, -0.0956), (4, 205, 206, -0.144), (19, 202, 206, -0.0792), (6, 205, 208, -0.0998), (14, 199, 208, -0.0881)]

def q(v,p):
    v=sorted(v); i=(len(v)-1)*p; lo=int(i); hi=min(lo+1,len(v)-1)
    return v[lo]+(v[hi]-v[lo])*(i-lo)

fast=[r for r in rows if r[2]<=61]
slow=[r for r in rows if r[2]>=166]
GAP_LO, GAP_HI = -0.0754, -0.0621  # inherited rounded IQR edges from 1481
print(f"N1486 total={len(rows)} fast_le61={len(fast)} slow_ge166={len(slow)}")
print(f"GAP1486 interval=({GAP_LO:.4f},{GAP_HI:.4f}) width={GAP_HI-GAP_LO:.4f} "
      f"recomputed_fast_q25={q([r[3] for r in fast],0.25):.4f} "
      f"recomputed_slow_q75={q([r[3] for r in slow],0.75):.4f}")

def dist_to_gap(d):
    if d <= GAP_LO: return GAP_LO - d
    if d >= GAP_HI: return d - GAP_HI
    return 0.0

def fmt(r, cluster):
    return (f"cluster={cluster} seed={r[0]} age={r[1]} lag={r[2]} depth={r[3]:.4f} "
            f"dist_to_gap={dist_to_gap(r[3]):.4f} "
            f"dist_to_lo_edge={abs(r[3]-GAP_LO):.4f} dist_to_hi_edge={abs(r[3]-GAP_HI):.4f}")

# Fast smallest-depth side (closest to / into gap from fast side), slow largest-depth side
for r in sorted(fast, key=lambda r: r[3])[:3]:
    print("NEAR1486 fast_smallest " + fmt(r, "fast"))
for r in sorted(slow, key=lambda r: -r[3])[:3]:
    print("NEAR1486 slow_largest " + fmt(r, "slow"))

# Nearest actual sample on each side of each gap edge (all 28 rows)
tagged=[(r, "fast") for r in fast]+[(r, "slow") for r in slow]
for edge_name, edge in [("lo", GAP_LO), ("hi", GAP_HI)]:
    below=max((t for t in tagged if t[0][3] < edge), key=lambda t: t[0][3])
    above=min((t for t in tagged if t[0][3] > edge), key=lambda t: t[0][3])
    print(f"EDGE1486 {edge_name}_edge={edge:.4f} below " + fmt(below[0], below[1]))
    print(f"EDGE1486 {edge_name}_edge={edge:.4f} above " + fmt(above[0], above[1]))
    print(f"EDGE1486 {edge_name}_edge age_diff_above_minus_below={above[0][1]-below[0][1]:+d} "
          f"depth_span_across_edge={above[0][3]-below[0][3]:.4f}")

# Actual samples strictly inside the gap interval
inside=sorted([t for t in tagged if GAP_LO < t[0][3] < GAP_HI], key=lambda t: t[0][3])
n_fast_in=sum(1 for _, c in inside if c == "fast")
n_slow_in=sum(1 for _, c in inside if c == "slow")
print(f"INSIDE1486 n_inside={len(inside)} n_fast_inside={n_fast_in} n_slow_inside={n_slow_in} "
      f"share_of_all={len(inside)/len(rows):.4f}")
for r, c in inside:
    print("INSIDE1486 " + fmt(r, c))

# Minimum cross-cluster depth-distance pairs (top 3)
pairs=sorted(((abs(f[3]-s[3]), f, s) for f in fast for s in slow), key=lambda t: t[0])
for rank, (d, f, s) in enumerate(pairs[:3], 1):
    print(f"PAIR1486 rank={rank} depth_dist={d:.4f} "
          f"fast_seed={f[0]} fast_age={f[1]} fast_lag={f[2]} fast_depth={f[3]:.4f} "
          f"slow_seed={s[0]} slow_age={s[1]} slow_lag={s[2]} slow_depth={s[3]:.4f} "
          f"age_diff_slow_minus_fast={s[1]-f[1]:+d}")

print("NOTE1486 seeds not independent (same year-end, n_fast=6); gap nearest-neighbour registry only, no upgrade, no pass.")
print("TRIALS1486 parameter_sets_tried=1 (gap/clusters inherited from 1481, no search)")
