import math

# Source numbers from 5966 (verbatim, no new sampling / no new parameters)
up, down = 0.010443, -0.011242
net = up + down
gross = abs(up) + abs(down)
peak_rel, drift_rel = 1.0901, 0.0799  # percent, from 5966
assert abs(net - (-0.000799)) < 1e-9, net
assert abs(gross - 0.021685) < 1e-9, gross
assert abs(peak_rel - 1.0901) < 1e-12
assert abs(drift_rel - 0.0799) < 1e-12

# Log-step magnitudes in percent
up_pct = up * 100                 # 1.0443
down_abs_pct = abs(down) * 100    # 1.1242
half_gross_pct = gross * 100 / 2  # 1.08425, midpoint of the two magnitudes
midpoint_pct = (up_pct + down_abs_pct) / 2
assert abs(midpoint_pct - half_gross_pct) < 1e-12
assert abs(half_gross_pct - 1.08425) < 1e-12

up_dev_mid = up_pct - midpoint_pct          # -0.03995 pp
down_dev_mid = down_abs_pct - midpoint_pct  # +0.03995 pp
peak_minus_half = peak_rel - half_gross_pct  # +0.00585 pp
peak_minus_up = peak_rel - up_pct            # +0.04580 pp
peak_minus_down_abs = peak_rel - down_abs_pct  # -0.03410 pp
assert abs(up_dev_mid - (-0.03995)) < 1e-9
assert abs(down_dev_mid - 0.03995) < 1e-9
assert abs(peak_minus_half - 0.00585) < 1e-9
assert abs(peak_minus_up - 0.04580) < 1e-9
assert abs(peak_minus_down_abs - (-0.03410)) < 1e-9

# Position of peak inside [up_pct, down_abs_pct]; width = down_abs-up = |net| in %
width_pp = down_abs_pct - up_pct
pos_pct = peak_minus_up / width_pp * 100
assert abs(width_pp - abs(net) * 100) < 1e-12
# Decomposition of the +0.00585pp: position above midpoint
pos_above_mid_pp = pos_pct - 50.0
assert abs(peak_minus_half / width_pp * 100 - pos_above_mid_pp) < 1e-9

# exp conversions: log points -> simple percent
exp_up_pct = (math.exp(up) - 1) * 100
exp_absdown_pct = (math.exp(abs(down)) - 1) * 100
one_minus_exp_down_pct = (1 - math.exp(down)) * 100
mean_exp_abs_pct = (exp_up_pct + exp_absdown_pct) / 2
mean_exp_signed_mag_pct = (exp_up_pct + one_minus_exp_down_pct) / 2
exp_half_gross_pct = (math.exp(gross / 2) - 1) * 100
exp_uplift_half_pp = exp_half_gross_pct - half_gross_pct
peak_minus_exp_half_pp = peak_rel - exp_half_gross_pct
# Identity: peak-half = [exp(half)-1-half] + [peak-(exp(half)-1)]
assert abs(peak_minus_half - (exp_uplift_half_pp + peak_minus_exp_half_pp)) < 1e-12

print(f"D5971 SRC up={up:+.6f} down={down:+.6f} net={net:+.6f} gross={gross:.6f} peak_rel_pct={peak_rel:.4f}% drift_rel_pct={drift_rel:.4f}%")
print(f"D5971 STEPS up_pct={up_pct:.4f}% down_abs_pct={down_abs_pct:.4f}% half_gross_pct={half_gross_pct:.5f}% midpoint_pct={midpoint_pct:.5f}% up_dev_mid_pp={up_dev_mid:+.5f} down_dev_mid_pp={down_dev_mid:+.5f} width_pp={width_pp:.4f}")
print(f"D5971 PEAK peak_minus_half_pp={peak_minus_half:+.5f} rel_dev_pct={peak_minus_half/half_gross_pct*100:+.4f}% peak_minus_up_pp={peak_minus_up:+.5f} peak_minus_down_abs_pp={peak_minus_down_abs:+.5f} peak_over_up_rel_pct={peak_minus_up/up_pct*100:+.4f}% peak_over_down_abs_rel_pct={peak_minus_down_abs/down_abs_pct*100:+.4f}%")
print(f"D5971 POS peak_position_in_step_interval_pct={pos_pct:.4f}% pos_above_midpoint_pp={pos_above_mid_pp:+.4f} peak_minus_half_over_width_pct={peak_minus_half/width_pp*100:.4f}% peak_minus_half_over_half_asym_pct={peak_minus_half/abs(up_dev_mid)*100:.4f}%")
print(f"D5971 EXP exp_up_pct={exp_up_pct:.5f}% exp_absdown_pct={exp_absdown_pct:.5f}% one_minus_exp_down_pct={one_minus_exp_down_pct:.5f}% mean_exp_abs_pct={mean_exp_abs_pct:.5f}% peak_minus_mean_exp_abs_pp={peak_rel-mean_exp_abs_pct:+.5f} mean_exp_signed_mag_pct={mean_exp_signed_mag_pct:.5f}% peak_minus_mean_exp_signed_mag_pp={peak_rel-mean_exp_signed_mag_pct:+.5f}")
print(f"D5971 EXP_HALF exp_half_gross_pct={exp_half_gross_pct:.5f}% exp_uplift_over_log_half_pp={exp_uplift_half_pp:+.5f} peak_minus_exp_half_pp={peak_minus_exp_half_pp:+.5f} decomp_sum_pp={exp_uplift_half_pp+peak_minus_exp_half_pp:+.5f}")
print("D5971 NOTE asymmetry +-0.03995pp cancels exactly at midpoint=half_gross by construction, so it contributes 0 to peak-minus-half; the +0.00585pp is numerically accounted for by exp(log-half)-1 vs log-half (+0.00590pp) minus 0.00005pp rounding-level residual, consistent with a simple-percent (endpoint-mean) peak definition vs log-point gross/2 caliber difference; peak definition itself not re-verified in this item (unverified)")
print("D5971 VERDICT up=1.0443% down_abs=1.1242% midpoint=half_gross=1.08425% dev=-/+0.03995pp peak=1.0901% peak-half=+0.00585pp (+0.5395%) peak-up=+0.04580pp peak-down_abs=-0.03410pp position=57.32%; deviation is caliber (exp vs log), not up/down asymmetry itself; bonf p capped 1.0000 (5936); report_only_no_filter formal_pass=0")
print("DONE 5971")
