#!/usr/bin/env python3
"""5965: 548 two positive segments sd/rd multiples constitution + mid segment contrast.
Source numbers embedded verbatim from 5960 run.py actual computation.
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

# compression ratios vs task-stated rounded values
assert abs(comp["k6-k5"] - 3.6848) < 5e-5, comp["k6-k5"]
assert abs(comp["k5-k7"] - 4.8273) < 5e-5, comp["k5-k7"]
assert abs(comp["k7-k8"] - 6.0286) < 5e-5, comp["k7-k8"]

rd_a, sd_a, sh_a = d["k6-k5"]   # positive segment A
rd_b, sd_b, sh_b = d["k7-k8"]   # positive segment B
rd_m, sd_m, sh_m = d["k5-k7"]   # mid segment (negative)

# two positive segments: k7-k8 vs k6-k5 multiples
sd_mult = abs(sd_b) / abs(sd_a)
rd_mult = abs(rd_b) / abs(rd_a)
assert abs(sd_mult - 1.5559) < 1e-4, sd_mult   # task-stated 1.5559 (rounded; actual 1.5560 to 4dp)
assert abs(rd_mult - 0.9511) < 1e-4, rd_mult   # task-stated 0.9511 (rounded; actual 0.9510 to 4dp)

# identity: ratio of multiples == ratio of compression ratios
mult_ratio = sd_mult / rd_mult
comp_ratio = comp["k7-k8"] / comp["k6-k5"]
assert abs(mult_ratio - comp_ratio) < 1e-12
assert abs(comp_ratio - 1.6360) < 1e-4, comp_ratio

# itemwise differences (pp)
sd_diff = sd_b - sd_a
rd_diff = rd_b - rd_a
sh_diff = sh_b - sh_a
comp_diff = comp["k7-k8"] - comp["k6-k5"]

# log decomposition consistency with 5960 (89.80 / 10.20)
log_sd = math.log(sd_mult)
log_rd = -math.log(rd_mult)
assert abs(log_sd + log_rd - math.log(comp_ratio)) < 1e-12
sd_share = log_sd / (log_sd + log_rd) * 100
rd_share = log_rd / (log_sd + log_rd) * 100
assert abs(sd_share - 89.80) < 0.01, sd_share
assert abs(rd_share - 10.20) < 0.01, rd_share

# mid segment contrast: sign opposite to both positive segments
assert sd_m < 0 < sd_a and sd_m < 0 < sd_b
assert rd_m < 0 < rd_a and rd_m < 0 < rd_b
mid_vs_a_sd = abs(sd_m) / abs(sd_a)
mid_vs_a_rd = abs(rd_m) / abs(rd_a)
mid_vs_b_sd = abs(sd_m) / abs(sd_b)
mid_vs_b_rd = abs(rd_m) / abs(rd_b)
# accounting sum check: |mid| ~= sum of two positive segments (sd exact at 4dp, rd off 0.0001 rounding)
assert abs(abs(sd_m) - (abs(sd_a) + abs(sd_b))) < 1e-9
assert abs(abs(rd_m) - (abs(rd_a) + abs(rd_b))) < 2e-4

for n, rd, sd, sh in SEGS:
    print(f"D5965 seg={n} rd={rd:.4f} sd={sd:.4f} share_pct={sh:.2f} compression={comp[n]:.4f}")
print(f"D5965 pos_sd_mult_k7k8_over_k6k5={sd_mult:.4f} task_stated=1.5559")
print(f"D5965 pos_rd_mult_k7k8_over_k6k5={rd_mult:.4f} task_stated=0.9511")
print(f"D5965 mult_ratio={mult_ratio:.4f} comp_ratio={comp_ratio:.4f} identity_ok=1")
print(f"D5965 pos_diff_pp sd={sd_diff:+.4f} rd={rd_diff:+.4f} share={sh_diff:+.2f} compression_diff={comp_diff:+.4f}")
print(f"D5965 log_decomp sd_pct={sd_share:.2f} rd_pct={rd_share:.2f}")
print(f"D5965 mid_vs_k6k5 sd_mult={mid_vs_a_sd:.4f} rd_mult={mid_vs_a_rd:.4f} comp_ratio={comp['k5-k7']/comp['k6-k5']:.4f}")
print(f"D5965 mid_vs_k7k8 sd_mult={mid_vs_b_sd:.4f} rd_mult={mid_vs_b_rd:.4f} comp_ratio={comp['k5-k7']/comp['k7-k8']:.4f}")
print(f"D5965 mid_sign=negative_vs_both_positive abs_sd_sum_check={abs(sd_a)+abs(sd_b):.4f} abs_rd_sum_check={abs(rd_a)+abs(rd_b):.4f} mid_abs_rd={abs(rd_m):.4f}")
print("VERDICT 5965 compression gap mainly from sd multiple 1.5560>1 not rd multiple 0.9510<1 (log 89.80/10.20); n=3 descriptive, report only, no filter, formal_pass=0")
print("DONE 5965")
