#!/usr/bin/env python3
"""1491: cold Q1 old-segment bimodal gap-inside 5-sample composition registry.
Rows (seed,age,lag,depth) copied verbatim from /tmp/helper1490/1486_run.py.
Gap (-0.0754,-0.0621); fast lag<=61 (n=6), slow lag>=166 (n=22).
Inside-gap 5 samples (fast 2, slow 3) per-sample table vs outside-gap 23
samples split by fast/slow and depth below/above gap: count and
lag/age/depth median & range; inside share of each cluster.
Registry only, no upgrade, no pass. Seeds not independent. Offline.
"""
import statistics

rows=[(2, 202, 51, -0.0413), (12, 202, 57, -0.0713), (18, 202, 60, -0.0618), (24, 218, 60, -0.0622), (28, 205, 60, -0.0598), (1, 219, 61, -0.0514), (8, 203, 166, -0.0741), (0, 202, 181, -0.0825), (3, 205, 181, -0.0651), (5, 202, 181, -0.1005), (10, 205, 181, -0.0884), (13, 219, 181, -0.0829), (15, 203, 181, -0.0835), (23, 205, 181, -0.1035), (7, 203, 182, -0.0592), (9, 218, 182, -0.0973), (11, 199, 182, -0.0639), (17, 205, 182, -0.0979), (21, 205, 182, -0.1078), (22, 205, 182, -0.0459), (25, 199, 182, -0.0481), (27, 200, 182, -0.0797), (29, 203, 182, -0.1024), (20, 205, 196, -0.0956), (4, 205, 206, -0.144), (19, 202, 206, -0.0792), (6, 205, 208, -0.0998), (14, 199, 208, -0.0881)]

GAP_LO, GAP_HI = -0.0754, -0.0621

def cluster(r):
    if r[2] <= 61:
        return "fast"
    if r[2] >= 166:
        return "slow"
    return "mid"

def zone(r):
    if GAP_LO < r[3] < GAP_HI:
        return "inside"
    if r[3] <= GAP_LO:
        return "below"
    return "above"  # r[3] >= GAP_HI

fast = [r for r in rows if cluster(r) == "fast"]
slow = [r for r in rows if cluster(r) == "slow"]
inside = sorted([r for r in rows if zone(r) == "inside"], key=lambda r: r[3])
outside = [r for r in rows if zone(r) != "inside"]

print(f"N1491 total={len(rows)} fast_lag_le61={len(fast)} slow_lag_ge166={len(slow)} "
      f"gap=({GAP_LO:.4f},{GAP_HI:.4f}) width={GAP_HI-GAP_LO:.4f} "
      f"n_inside={len(inside)} n_outside={len(outside)}")

# Inside-gap per-sample table (sorted by depth ascending)
for r in inside:
    print(f"INSIDE1491 cluster={cluster(r)} seed={r[0]} age={r[1]} lag={r[2]} depth={r[3]:.4f} "
          f"dist_to_lo={r[3]-GAP_LO:.4f} dist_to_hi={GAP_HI-r[3]:.4f}")

def summary(label, group):
    if not group:
        print(f"SUMMARY1491 {label} n=0 lag_med=NA lag_range=NA age_med=NA age_range=NA "
              f"depth_med=NA depth_range=NA")
        return
    lag = [r[2] for r in group]
    age = [r[1] for r in group]
    dep = [r[3] for r in group]
    print(f"SUMMARY1491 {label} n={len(group)} "
          f"lag_med={statistics.median(lag):.1f} lag_range=[{min(lag)},{max(lag)}] "
          f"age_med={statistics.median(age):.1f} age_range=[{min(age)},{max(age)}] "
          f"depth_med={statistics.median(dep):.4f} depth_range=[{min(dep):.4f},{max(dep):.4f}]")

# Inside summaries
summary("inside_all", inside)
summary("inside_fast", [r for r in inside if cluster(r) == "fast"])
summary("inside_slow", [r for r in inside if cluster(r) == "slow"])

# Outside: cross cells fast/slow x below/above
for c in ("fast", "slow"):
    for z in ("below", "above"):
        summary(f"outside_{c}_{z}",
                [r for r in outside if cluster(r) == c and zone(r) == z])

# Outside marginals: by cluster, by zone, and all outside
summary("outside_fast_all", [r for r in outside if cluster(r) == "fast"])
summary("outside_slow_all", [r for r in outside if cluster(r) == "slow"])
summary("outside_below_all", [r for r in outside if zone(r) == "below"])
summary("outside_above_all", [r for r in outside if zone(r) == "above"])
summary("outside_all", outside)

# Inside share of each cluster and composition of inside set
n_fast_in = sum(1 for r in inside if cluster(r) == "fast")
n_slow_in = sum(1 for r in inside if cluster(r) == "slow")
print(f"SHARE1491 inside_fast={n_fast_in}/{len(fast)}={n_fast_in/len(fast):.4f} "
      f"inside_slow={n_slow_in}/{len(slow)}={n_slow_in/len(slow):.4f} "
      f"inside_all={len(inside)}/{len(rows)}={len(inside)/len(rows):.4f} "
      f"inside_composition_fast={n_fast_in}/{len(inside)}={n_fast_in/len(inside):.4f} "
      f"inside_composition_slow={n_slow_in}/{len(inside)}={n_slow_in/len(inside):.4f} "
      f"outside_fast={len(fast)-n_fast_in}/{len(fast)}={(len(fast)-n_fast_in)/len(fast):.4f} "
      f"outside_slow={len(slow)-n_slow_in}/{len(slow)}={(len(slow)-n_slow_in)/len(slow):.4f}")

print("NOTE1491 seeds not independent (same year-end, n_fast=6); gap-inside composition registry only, no upgrade, no pass.")
print("TRIALS1491 parameter_sets_tried=1 (gap/clusters inherited, no search)")
