"""734: 0% reference-point isolation composition, recomputed from 729/724 frozen peaks.

Source: research/helper/729_drought_tier_gap/{report.md,output.txt}
(TIER724 tier=0.00%_ref line, PEAK719/REPRO719 peak costs, TIER729 lines),
fetched via PAT get-file 2026-12-12. Peak costs below are the 4dp values as
printed in 729; ratios recomputed from them differ from 729's unrounded
ratios by <=0.013 (rounding, printed as ROUND734). No panel re-run, no new
parameters, descriptive only, no rule.
"""
import math

# 719/724/729 frozen peak costs (% cost), 2022 n=1 peak NA excluded
PEAK = {2018: 1.3762, 2019: -5.7417, 2020: -5.1985, 2021: 0.0237,
        2023: -1.1852, 2024: -2.4188, 2025: 0.5468, 2026: 1.5950}
POINTS = [0.0, 0.25, 0.5, 1.0]          # 0 = reference, not a tier
ANCHOR_RATIO = {0.0: 23.059, 0.25: 1.311, 0.5: 10.187, 1.0: 1.205}  # 724/729 printed

rows = {}
for p in POINTS:
    dists = sorted((abs(v - p), y, v) for y, v in PEAK.items())
    (d1, y1, v1), (d2, y2, v2), (d3, y3, v3) = dists[0], dists[1], dists[2]
    side = "same_side" if (v1 - p) * (v2 - p) > 0 else "straddle"
    rows[p] = dict(d1=d1, y1=y1, v1=v1, d2=d2, y2=y2, v2=v2, d3=d3, y3=y3,
                   ratio=d2 / d1, gap=d2 - d1, side=side, dists=dists)
    label = "0.00%_ref_not_a_tier" if p == 0 else f"{p:.2f}%"
    print(f"POINT734 point={label} nearest_year={y1} nearest_dist={d1:.4f}pp_cost peak1={v1:+.4f}% "
          f"second_year={y2} second_dist={d2:.4f}pp_cost peak2={v2:+.4f}% "
          f"ratio_second_over_nearest={d2/d1:.3f} gap={d2-d1:.4f}pp_cost geometry={side} "
          f"third_year={y3} third_dist={d3:.4f} all_dist_asc={[(y, round(d,4)) for d,y,_ in dists]}")
    # anchor check within 4dp-rounding tolerance
    assert abs(d2 / d1 - ANCHOR_RATIO[p]) < 0.02, (p, d2 / d1)
    print(f"ROUND734 point={label} ratio_from_4dp_peaks={d2/d1:.3f} anchor729_printed={ANCHOR_RATIO[p]:.3f} "
          f"diff={d2/d1-ANCHOR_RATIO[p]:+.3f} (unrounded peaks 未核实 in this recompute)")

rank = sorted(POINTS, key=lambda p: -rows[p]["ratio"])
print(f"RANK734 isolation_ratio_desc={[(p, round(rows[p]['ratio'],3)) for p in rank]} "
      f"ref_over_0.5tier={rows[0.0]['ratio']/rows[0.5]['ratio']:.3f} "
      f"ref_gap_over_0.5tier_gap={rows[0.0]['gap']/rows[0.5]['gap']:.3f}")
print(f"GAP734 abs_gap_desc={sorted(((p, round(rows[p]['gap'],4)) for p in POINTS), key=lambda x:-x[1])} "
      f"second_dist_desc={sorted(((p, round(rows[p]['d2'],4)) for p in POINTS), key=lambda x:-x[1])} "
      f"nearest_dist_asc={sorted(((p, round(rows[p]['d1'],4)) for p in POINTS), key=lambda x:x[1])}")

# Identity: at the 0% point the nearest distance IS the 2021 peak贴0 distance,
# the second distance IS the 2025 peak magnitude; both peaks positive (same side),
# so gap = peak difference exactly.
r0, r5 = rows[0.0], rows[0.5]
assert abs(r0["d1"] - abs(PEAK[2021])) < 1e-9 and abs(r0["d2"] - abs(PEAK[2025])) < 1e-9
assert abs(r0["gap"] - (PEAK[2025] - PEAK[2021])) < 1e-9
print(f"IDENT734 nearest_dist==|2021_peak|={abs(PEAK[2021]):.4f} second_dist==|2025_peak|={abs(PEAK[2025]):.4f} "
      f"gap==peak_diff_2025_minus_2021={PEAK[2025]-PEAK[2021]:.4f} both_peaks_positive={PEAK[2021]>0 and PEAK[2025]>0}")
# Same peak pair (2021,2025) is top-2 at 0 / 0.25 / 0.5 points; at 0.5 they straddle
# the tier, so gap = peak_diff - 2*nearest_dist; at 0 same side, gap = peak_diff.
for p in POINTS:
    r = rows[p]
    print(f"GEOM734 point={p:.2f}% top2_years=({r['y1']},{r['y2']}) geometry={r['side']} "
          f"dist_sum={r['d1']+r['d2']:.4f} gap={r['gap']:.4f}")
assert abs((r5["d1"] + r5["d2"]) - (PEAK[2025] - PEAK[2021])) < 1e-9  # straddle: sum = peak diff

# Multiplicative decomposition of ref ratio vs 0.5% tier ratio
num_f = r0["d2"] / r5["d2"]            # second-distance factor
den_f = r5["d1"] / r0["d1"]            # inverse nearest-distance (贴0) factor
tot = r0["ratio"] / r5["ratio"]
assert abs(num_f * den_f - tot) < 1e-9
print(f"DECOMP734 ref_ratio_over_0.5tier_ratio={tot:.3f} = second_dist_factor({r0['d2']:.4f}/{r5['d2']:.4f}={num_f:.3f}) "
      f"x inverse_nearest_factor({r5['d1']:.4f}/{r0['d1']:.4f}={den_f:.3f}) "
      f"log_share_nearest={math.log(den_f)/math.log(tot)*100:.1f}% log_share_second={math.log(num_f)/math.log(tot)*100:.1f}%")
# Descriptive counterfactual arithmetic only (no parameter search)
print(f"COUNTER734 if_nearest_were_0.5tier_nearest_{r5['d1']:.4f} ratio={r0['d2']/r5['d1']:.3f} "
      f"if_second_were_0.5tier_second_{r5['d2']:.4f} ratio={r5['d2']/r0['d1']:.3f} "
      f"third_over_second={r0['d3']/r0['d2']:.3f} third_over_nearest={r0['d3']/r0['d1']:.3f}")
print("JUDGE734_INPUT ref isolation denominator is identically the 2021 peak贴0 distance; "
      "numerator is the next peak magnitude (2025); same-side geometry makes gap=peak diff; descriptive only, no rule")
print("TRIALS734 1 descriptive recompute of frozen 729/724 peaks (8 peak years x 4 points incl. 0% ref = 32 distances, "
      "nearest/second/ratio/gap/geometry + 1 multiplicative decomposition vs 0.5% tier, all printed); "
      "0 new parameter cells, 0 threshold chosen, 0 new filters/rules.")
print("NOTE734 based on 729 printed 4dp peaks only (panel not re-run; unrounded peaks/seed variation/slippage/delisted 未核实); "
      "2022 n=1 peak NA excluded; 2026 incomplete year; 0% is a reference point, not a cost tier; descriptive only, no rule, paper only.")
print("DONE734")
