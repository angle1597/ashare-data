#!/usr/bin/env python3
"""1496: cold Q1 old-segment gap inside/outside age comparison registry.
Rows (seed,age,lag,depth) copied verbatim from 1491_run.py (source: 1491).
Gap (-0.0754,-0.0621); fast lag<=61, slow lag>=166 (inherited from 1491).
Inside-gap 5 samples (fast2 slow3) age vs outside groups fast-above(4)/
slow-below(16)/slow-above(3)/fast-below(0): age median, min-max, IQR
(linear-interpolation quartiles), share of inside ages inside each group's
range and IQR. Registry only, no upgrade, no pass. Seeds not independent.
New parameters: 0. Offline, self-contained.
"""
import statistics

# Source: 1491_run.py rows (seed,age,lag,depth), verbatim.
rows=[(2, 202, 51, -0.0413), (12, 202, 57, -0.0713), (18, 202, 60, -0.0618), (24, 218, 60, -0.0622), (28, 205, 60, -0.0598), (1, 219, 61, -0.0514), (8, 203, 166, -0.0741), (0, 202, 181, -0.0825), (3, 205, 181, -0.0651), (5, 202, 181, -0.1005), (10, 205, 181, -0.0884), (13, 219, 181, -0.0829), (15, 203, 181, -0.0835), (23, 205, 181, -0.1035), (7, 203, 182, -0.0592), (9, 218, 182, -0.0973), (11, 199, 182, -0.0639), (17, 205, 182, -0.0979), (21, 205, 182, -0.1078), (22, 205, 182, -0.0459), (25, 199, 182, -0.0481), (27, 200, 182, -0.0797), (29, 203, 182, -0.1024), (20, 205, 196, -0.0956), (4, 205, 206, -0.144), (19, 202, 206, -0.0792), (6, 205, 208, -0.0998), (14, 199, 208, -0.0881)]

GAP_LO, GAP_HI = -0.0754, -0.0621  # inherited from 1491

def cluster(r):
    return "fast" if r[2] <= 61 else ("slow" if r[2] >= 166 else "mid")

def zone(r):
    if GAP_LO < r[3] < GAP_HI:
        return "inside"
    return "below" if r[3] <= GAP_LO else "above"

def pct(sorted_vals, q):
    """Linear-interpolation percentile (q in [0,1])."""
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    pos = q * (len(sorted_vals) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)

def age_stats(group):
    ages = sorted(r[1] for r in group)
    return ages, statistics.median(ages), pct(ages, 0.25), pct(ages, 0.75)

inside = sorted([r for r in rows if zone(r) == "inside"], key=lambda r: r[3])
outside = [r for r in rows if zone(r) != "inside"]
groups = {
    "inside_all": inside,
    "inside_fast": [r for r in inside if cluster(r) == "fast"],
    "inside_slow": [r for r in inside if cluster(r) == "slow"],
    "outside_fast_above": [r for r in outside if cluster(r) == "fast" and zone(r) == "above"],
    "outside_slow_below": [r for r in outside if cluster(r) == "slow" and zone(r) == "below"],
    "outside_slow_above": [r for r in outside if cluster(r) == "slow" and zone(r) == "above"],
    "outside_fast_below": [r for r in outside if cluster(r) == "fast" and zone(r) == "below"],
    "outside_all": outside,
}

print(f"N1496 total={len(rows)} n_inside={len(inside)} n_outside={len(outside)} "
      f"gap=({GAP_LO:.4f},{GAP_HI:.4f}) source=1491_rows")
for r in inside:
    print(f"INSIDE1496 cluster={cluster(r)} seed={r[0]} age={r[1]} lag={r[2]} depth={r[3]:.4f}")

inside_ages = [r[1] for r in inside]
for label, group in groups.items():
    if not group:
        print(f"AGE1496 {label} n=0 age_med=NA age_range=NA age_q1=NA age_q3=NA age_iqr=NA ages=NA")
        continue
    ages, med, q1, q3 = age_stats(group)
    print(f"AGE1496 {label} n={len(group)} age_med={med:.1f} age_range=[{min(ages)},{max(ages)}] "
          f"age_q1={q1:.2f} age_q3={q3:.2f} age_iqr={q3-q1:.2f} ages={ages}")

# Share of inside ages falling in each outside group's range / IQR; median gaps
_, inside_med, _, _ = age_stats(inside)
for label in ("outside_fast_above", "outside_slow_below", "outside_slow_above", "outside_all"):
    ages, med, q1, q3 = age_stats(groups[label])
    in_range = sum(1 for a in inside_ages if min(ages) <= a <= max(ages))
    in_iqr = sum(1 for a in inside_ages if q1 <= a <= q3)
    print(f"OVERLAP1496 vs={label} inside_age_in_range={in_range}/{len(inside_ages)}={in_range/len(inside_ages):.4f} "
          f"inside_age_in_iqr={in_iqr}/{len(inside_ages)}={in_iqr/len(inside_ages):.4f} "
          f"med_diff_inside_minus_group={inside_med-med:+.1f}")

print("NOTE1496 seeds not independent (same year-end, n_fast=6, n_inside=5); age registry only, no upgrade, no pass; age does not separate inside/outside (see medians/ranges above).")
print("TRIALS1496 parameter_sets_tried=1 new_parameters=0 (gap/clusters/groups inherited from 1491, no search)")
