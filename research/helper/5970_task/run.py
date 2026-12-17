#!/usr/bin/env python3
"""5970: 548 mid-segment multiples group-ratio + compression ordering constitution.
Source numbers embedded verbatim from 5965 run.py actual computation.
Descriptive n=3 accounting only; no filter, formal_pass=0.
"""
import math

# (name, range-diff rd, sum-diff sd, segment-diff share %)
SEGS = [
    ("k6-k5", 4.2567, 15.6852, 24.31),
    ("k5-k7", -8.3049, -40.0906, 72.59),
    ("k7-k8", 4.0483, 24.4054, 3.09),
]
d = {n: (rd, sd, sh) for n, rd, sd, sh in SEGS}
comp = {n: abs(sd) / abs(rd) for n, rd, sd, sh in SEGS}

# compression ratios vs 5965 rounded values + ordering k6-k5 < k5-k7 < k7-k8
assert abs(comp["k6-k5"] - 3.6848) < 5e-5, comp["k6-k5"]
assert abs(comp["k5-k7"] - 4.8273) < 5e-5, comp["k5-k7"]
assert abs(comp["k7-k8"] - 6.0286) < 5e-5, comp["k7-k8"]
assert comp["k6-k5"] < comp["k5-k7"] < comp["k7-k8"]

rd_a, sd_a, sh_a = d["k6-k5"]   # positive segment A
rd_b, sd_b, sh_b = d["k7-k8"]   # positive segment B
rd_m, sd_m, sh_m = d["k5-k7"]   # mid segment (negative)

# mid-segment multiples vs each positive segment (task-stated 2.5560/1.9510, 1.6427/2.0515)
mid_vs_a_sd = abs(sd_m) / abs(sd_a)
mid_vs_a_rd = abs(rd_m) / abs(rd_a)
mid_vs_b_sd = abs(sd_m) / abs(sd_b)
mid_vs_b_rd = abs(rd_m) / abs(rd_b)
assert abs(mid_vs_a_sd - 2.5560) < 1e-4, mid_vs_a_sd
assert abs(mid_vs_a_rd - 1.9510) < 1e-4, mid_vs_a_rd
assert abs(mid_vs_b_sd - 1.6427) < 1e-4, mid_vs_b_sd
assert abs(mid_vs_b_rd - 2.0515) < 1e-4, mid_vs_b_rd

# opposite ordering of the two multiple sets: sd multiple larger vs A, rd multiple smaller vs A
assert mid_vs_a_sd > mid_vs_b_sd
assert mid_vs_a_rd < mid_vs_b_rd

# group ratios (vs-A set / vs-B set) == two-positive-segment multiples (k7-k8/k6-k5)
group_sd = mid_vs_a_sd / mid_vs_b_sd
group_rd = mid_vs_a_rd / mid_vs_b_rd
pos_sd_mult = abs(sd_b) / abs(sd_a)
pos_rd_mult = abs(rd_b) / abs(rd_a)
assert abs(group_sd - pos_sd_mult) < 1e-12
assert abs(group_rd - pos_rd_mult) < 1e-12
assert abs(group_sd - 1.5560) < 1e-4, group_sd
assert abs(group_rd - 0.9510) < 1e-4, group_rd
# inverses
assert abs(mid_vs_b_sd / mid_vs_a_sd - 1 / pos_sd_mult) < 1e-12
assert abs(mid_vs_b_rd / mid_vs_a_rd - 1 / pos_rd_mult) < 1e-12

# mid compression ratios vs each positive segment + their ratio identity
mid_comp_vs_a = mid_vs_a_sd / mid_vs_a_rd
mid_comp_vs_b = mid_vs_b_sd / mid_vs_b_rd
assert abs(mid_comp_vs_a - comp["k5-k7"] / comp["k6-k5"]) < 1e-12
assert abs(mid_comp_vs_b - comp["k5-k7"] / comp["k7-k8"]) < 1e-12
assert abs(mid_comp_vs_a - 1.3101) < 1e-4, mid_comp_vs_a
assert abs(mid_comp_vs_b - 0.8007) < 1e-4, mid_comp_vs_b
assert mid_comp_vs_a > 1 > mid_comp_vs_b  # mid compression strictly between the two positives
comp_ratio_ratio = mid_comp_vs_a / mid_comp_vs_b
assert abs(comp_ratio_ratio - comp["k7-k8"] / comp["k6-k5"]) < 1e-12
assert abs(comp_ratio_ratio - group_sd / group_rd) < 1e-12
assert abs(comp_ratio_ratio - 1.6360) < 1e-4, comp_ratio_ratio

# compression gaps along the ordering
gap_mid_a = comp["k5-k7"] - comp["k6-k5"]
gap_b_mid = comp["k7-k8"] - comp["k5-k7"]
assert abs((gap_mid_a + gap_b_mid) - (comp["k7-k8"] - comp["k6-k5"])) < 1e-12

for n, rd, sd, sh in SEGS:
    print(f"D5970 seg={n} rd={rd:.4f} sd={sd:.4f} share_pct={sh:.2f} compression={comp[n]:.4f}")
print(f"D5970 mid_vs_k6k5 sd_mult={mid_vs_a_sd:.4f} rd_mult={mid_vs_a_rd:.4f} comp_ratio={mid_comp_vs_a:.4f}")
print(f"D5970 mid_vs_k7k8 sd_mult={mid_vs_b_sd:.4f} rd_mult={mid_vs_b_rd:.4f} comp_ratio={mid_comp_vs_b:.4f}")
print(f"D5970 group_ratio_sd_vsA_over_vsB={group_sd:.4f} pos_sd_mult_k7k8_over_k6k5={pos_sd_mult:.4f} identity_ok=1")
print(f"D5970 group_ratio_rd_vsA_over_vsB={group_rd:.4f} pos_rd_mult_k7k8_over_k6k5={pos_rd_mult:.4f} identity_ok=1")
print(f"D5970 group_ratio_inverse sd={mid_vs_b_sd/mid_vs_a_sd:.4f} rd={mid_vs_b_rd/mid_vs_a_rd:.4f}")
print(f"D5970 mult_order sd_vsA_gt_vsB=1 rd_vsA_lt_vsB=1 sd_mult_diff={mid_vs_a_sd-mid_vs_b_sd:+.4f} rd_mult_diff={mid_vs_a_rd-mid_vs_b_rd:+.4f}")
print(f"D5970 compression_order k6k5={comp['k6-k5']:.4f} lt k5k7={comp['k5-k7']:.4f} lt k7k8={comp['k7-k8']:.4f} gap_mid_minus_a={gap_mid_a:+.4f} gap_b_minus_mid={gap_b_mid:+.4f}")
print(f"D5970 mid_comp_ratio_vsA={mid_comp_vs_a:.4f} vsB={mid_comp_vs_b:.4f} ratio_of_ratios={comp_ratio_ratio:.4f} group_sd_over_group_rd={group_sd/group_rd:.4f} identity_ok=1")
print("VERDICT 5970 mid multiples group ratios equal positive-segment multiples sd 1.5560 rd 0.9510, opposite sd/rd ordering puts mid compression 4.8273 strictly between 3.6848 and 6.0286 (ratios 1.3101/0.8007); n=3 descriptive, report only, no filter, formal_pass=0")
print("DONE 5970")
