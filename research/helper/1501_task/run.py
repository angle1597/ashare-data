#!/usr/bin/env python3
"""1501: cold Q1 old-segment gap inside/outside age overlap-coefficient registry.
Rows (seed,age,lag,depth), gap (-0.0754,-0.0621) and group definitions
(fast lag<=61, slow lag>=166; inside = gap interior; outside fast-above /
slow-below / slow-above) inherited verbatim from 1496 (source rows: 1491).
For inside-gap 5 samples' age range vs each outside group's age range:
intersection length, union length, Jaccard (inter/union), overlap
coefficient (inter/min range length), share of inside ages falling in the
group range and reverse share of group ages falling in the inside range,
with per-group composition. Range length = max-min (continuous span).
Registry only, no upgrade, no pass. Seeds not independent.
New parameters: 0. Offline, self-contained.
"""

# Source: 1496_task/run.py rows (seed,age,lag,depth), verbatim (origin 1491).
rows=[(2, 202, 51, -0.0413), (12, 202, 57, -0.0713), (18, 202, 60, -0.0618), (24, 218, 60, -0.0622), (28, 205, 60, -0.0598), (1, 219, 61, -0.0514), (8, 203, 166, -0.0741), (0, 202, 181, -0.0825), (3, 205, 181, -0.0651), (5, 202, 181, -0.1005), (10, 205, 181, -0.0884), (13, 219, 181, -0.0829), (15, 203, 181, -0.0835), (23, 205, 181, -0.1035), (7, 203, 182, -0.0592), (9, 218, 182, -0.0973), (11, 199, 182, -0.0639), (17, 205, 182, -0.0979), (21, 205, 182, -0.1078), (22, 205, 182, -0.0459), (25, 199, 182, -0.0481), (27, 200, 182, -0.0797), (29, 203, 182, -0.1024), (20, 205, 196, -0.0956), (4, 205, 206, -0.144), (19, 202, 206, -0.0792), (6, 205, 208, -0.0998), (14, 199, 208, -0.0881)]

GAP_LO, GAP_HI = -0.0754, -0.0621  # inherited from 1496/1491


def cluster(r):
    return "fast" if r[2] <= 61 else ("slow" if r[2] >= 166 else "mid")


def zone(r):
    if GAP_LO < r[3] < GAP_HI:
        return "inside"
    return "below" if r[3] <= GAP_LO else "above"


inside = sorted([r for r in rows if zone(r) == "inside"], key=lambda r: r[3])
outside = [r for r in rows if zone(r) != "inside"]
groups = {
    "outside_fast_above": [r for r in outside if cluster(r) == "fast" and zone(r) == "above"],
    "outside_slow_below": [r for r in outside if cluster(r) == "slow" and zone(r) == "below"],
    "outside_slow_above": [r for r in outside if cluster(r) == "slow" and zone(r) == "above"],
}

in_ages = sorted(r[1] for r in inside)
in_lo, in_hi = min(in_ages), max(in_ages)
in_len = in_hi - in_lo

print(f"N1501 total={len(rows)} n_inside={len(inside)} n_outside={len(outside)} "
      f"gap=({GAP_LO:.4f},{GAP_HI:.4f}) source=1496_rows")
print(f"INSIDE1501 n={len(inside)} ages={in_ages} age_range=[{in_lo},{in_hi}] range_len={in_len} "
      f"seeds_by_age={sorted((r[1], r[0]) for r in inside)}")

for label, group in groups.items():
    ages = sorted(r[1] for r in group)
    g_lo, g_hi = min(ages), max(ages)
    g_len = g_hi - g_lo
    inter_lo, inter_hi = max(in_lo, g_lo), min(in_hi, g_hi)
    inter_len = max(0, inter_hi - inter_lo)
    union_lo, union_hi = min(in_lo, g_lo), max(in_hi, g_hi)
    union_len = union_hi - union_lo
    jaccard = inter_len / union_len if union_len else float("nan")
    overlap = inter_len / min(in_len, g_len) if min(in_len, g_len) else float("nan")
    inside_in = sorted(r[1] for r in inside if g_lo <= r[1] <= g_hi)
    inside_out = sorted((r[1], r[0]) for r in inside if not (g_lo <= r[1] <= g_hi))
    group_in = sorted(r[1] for r in group if in_lo <= r[1] <= in_hi)
    group_out = sorted((r[1], r[0]) for r in group if not (in_lo <= r[1] <= in_hi))
    print(f"GROUP1501 {label} n={len(group)} ages={ages} age_range=[{g_lo},{g_hi}] range_len={g_len}")
    print(f"OVERLAP1501 vs={label} inter_range=[{inter_lo},{inter_hi}] inter_len={inter_len} "
          f"union_range=[{union_lo},{union_hi}] union_len={union_len} "
          f"jaccard={inter_len}/{union_len}={jaccard:.4f} "
          f"overlap_coef={inter_len}/{min(in_len, g_len)}={overlap:.4f}")
    print(f"FALLIN1501 vs={label} inside_in_group_range={len(inside_in)}/{len(inside)}="
          f"{len(inside_in)/len(inside):.4f} inside_ages_in={inside_in} "
          f"inside_out_age_seed={inside_out} "
          f"group_in_inside_range={len(group_in)}/{len(group)}={len(group_in)/len(group):.4f} "
          f"group_ages_in={group_in} group_out_age_seed={group_out}")

print("NOTE1501 seeds not independent (same year-end, n_fast=6, n_inside=5); "
      "range length=max-min continuous span; overlap registry only, no upgrade, no pass.")
print("TRIALS1501 parameter_sets_tried=1 new_parameters=0 (rows/gap/groups inherited from 1496, no search)")
