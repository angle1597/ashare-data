import math
# Source numbers from 5961 (verbatim, no new sampling)
up, down = 0.010443, -0.011242
net = up + down
gross = abs(up) + abs(down)
assert abs(net - (-0.000799)) < 1e-9, net
assert abs(gross - 0.021685) < 1e-9, gross
c = abs(net) / gross                 # cancellation ratio
inv_c = 1.0 / c                      # = gross/|net|
peak_rel, drift_rel, range_rel = 1.0901, 0.0799, 1.1260  # percent, from 5961
peak_over_drift = peak_rel / drift_rel
ratio = peak_over_drift / inv_c
gross_pct = gross * 100
half_gross_pct = gross_pct / 2
peak_minus_half = peak_rel - half_gross_pct
peak_over_half = peak_rel / half_gross_pct
exp_net_pct = (math.exp(net) - 1) * 100
print(f"D5966 STEP up={up:+.6f} down={down:+.6f} net={net:+.6f} gross={gross:.6f} c_abs_net_over_gross={c:.6f} net_over_gross_4dp={c:.4f} gross_over_abs_net={inv_c:.4f} inv_c={inv_c:.4f}")
print(f"D5966 PEAK peak_rel_pct={peak_rel:.4f}% drift_rel_pct={drift_rel:.4f}% peak_over_drift={peak_over_drift:.4f} range_pct={range_rel:.4f}% range_over_drift={range_rel/drift_rel:.4f}")
print(f"D5966 FUNC peak_over_drift_over_inv_c={ratio:.4f} inv_c_over_2={inv_c/2:.4f} peak_over_drift_minus_inv_c_over_2={peak_over_drift-inv_c/2:+.4f} peak_over_drift_over_inv_c_over_2={peak_over_drift/(inv_c/2):.6f}")
print(f"D5966 HALF gross_pct={gross_pct:.4f}% half_gross_pct={half_gross_pct:.5f}% peak_minus_half_gross_pp={peak_minus_half:+.5f} peak_over_half_gross={peak_over_half:.6f} rel_dev_pct={(peak_over_half-1)*100:+.4f}%")
print(f"D5966 DRIFT abs_net_pct={abs(net)*100:.4f}% drift_minus_abs_net_pp={drift_rel-abs(net)*100:+.6f} exp_net_minus_1_pct={exp_net_pct:.5f}% drift_minus_abs_exp_net_pp={drift_rel-abs(exp_net_pct):+.5f}")
# Identity check given drift_rel == |net| in percent at quoted precision:
# peak/drift = [peak/(gross_pct/2)] * (gross/(2|net|)) = peak_over_half * inv_c/2
assert abs(peak_over_drift - peak_over_half * inv_c / 2) < 1e-9
print("D5966 IDENTITY peak_over_drift = peak_over_half_gross * (1/c)/2 holds exactly at quoted precision because drift_rel=|net| in percent (0.0799%); deviation from (1/c)/2 is solely peak vs gross/2 (+0.5395%)")
print("D5966 VERDICT c=0.036846, 1/c=27.1402, peak/drift=13.6433 = 0.5027*(1/c) approx (1/c)/2=13.5701, off by +0.0732 (+0.5395%) because peak 1.0901% vs gross/2 1.08425% (+0.00585pp); both ratios same-source near-cancellation, not independent evidence; bonf p capped 1.0000 (5936); report_only_no_filter formal_pass=0")
print("DONE 5966")
