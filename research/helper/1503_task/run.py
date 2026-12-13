#!/usr/bin/env python3
"""1503 composition of the sign-indeterminate zone width from 1498/1493.

Constants and endpoint-affine convention inherited verbatim from 1498 run.py
(originally 1493/1488/1483/1478): (cost_pct, ratio, front, back). front/back
are affine in cost x (percentage points), pinned at the 0.25% and 1.00%
endpoints; rational(x) = back_affine(x) / front_affine(x).

1498 registered the sign-robust domain k1 [0,16.42)% / k2 [0,11.71)% and the
numerator (back) zero perturbation intervals k1 [16.42,21.69]% (width
5.27pp) / k2 [11.71,13.29]% (width 1.58pp) under all 2^4 = 16 simultaneous
4dp rounding perturbations (+-0.00005 per front/back endpoint). This item
only decomposes the indeterminate zone between those interval ends: which
back corner (eb0/eb2 signs) sets each end, how the width is composed
(end difference and the three sub-widths between the four sorted back-corner
zeros), where the nominal zero sits inside the zone, how the zone compares
with the robust domain [0, lower end), and how the sign flips corner by
corner inside the zone (midpoint and sub-interval positive/negative corner
counts). Ex-post description, not tradable; everything above the measured
1% cost is pure extrapolation; zero locations unverified; no pass.
"""
import itertools

# Constants verbatim from 1498 run.py: (cost_pct, ratio, front, back).
data = {1: [(0.25, 0.4547, 0.0379, 0.0172), (0.50, 0.4512, 0.0376, 0.0170),
            (1.00, 0.4440, 0.0371, 0.0165)],
        2: [(0.25, 0.3576, 0.0683, 0.0244), (0.50, 0.3532, 0.0677, 0.0239),
            (1.00, 0.3443, 0.0666, 0.0229)]}
EPS = 0.00005  # max rounding error of a 4dp constant (1493/1498)


def affine(x0, v0, x2, v2):
    s = (v2 - v0) / (x2 - x0)
    return v0 - s * x0, s  # intercept, slope per 1pp cost


def corners(rows, idx):
    """All 4 endpoint-perturbation corners: (e0, e2, intercept, slope, zero)."""
    x0, x2 = rows[0][0], rows[2][0]
    out = []
    for e0, e2 in itertools.product((-EPS, EPS), repeat=2):
        a, s = affine(x0, rows[0][idx] + e0, x2, rows[2][idx] + e2)
        assert s < 0  # perturbed slope stays negative (1493/1498)
        out.append((e0, e2, a, s, -a / s))
    return out


def sgn(e):
    return "+0.00005" if e > 0 else "-0.00005"


def sign_counts(back, front, x):
    """Positive/negative back-corner counts and 16-combo ratio counts at x."""
    bvals = [a + s * x for _, _, a, s, _ in back]
    fvals = [a + s * x for _, _, a, s, _ in front]
    bpos = sum(1 for v in bvals if v > 0)
    bneg = sum(1 for v in bvals if v < 0)
    assert bpos + bneg == 4  # x is not exactly a corner zero
    assert min(fvals) > 0  # denominator positive throughout the zone
    return bpos, bneg, bpos * 4, bneg * 4, min(fvals), max(fvals)


for k, rows in data.items():
    x0, x2 = rows[0][0], rows[2][0]
    back = corners(rows, 3)   # numerator corners
    front = corners(rows, 2)  # denominator corners
    a_b, s_b = affine(x0, rows[0][3], x2, rows[2][3])
    zb_nom = -a_b / s_b
    back_sorted = sorted(back, key=lambda c: c[4])
    b_lo, b_hi = back_sorted[0], back_sorted[-1]
    lo, hi = b_lo[4], b_hi[4]
    width = hi - lo
    # Ends are unique and are opposite diagonal corners.
    assert back_sorted[1][4] > lo and back_sorted[-2][4] < hi
    assert (b_lo[0], b_lo[1]) == (EPS, -EPS)
    assert (b_hi[0], b_hi[1]) == (-EPS, EPS)
    assert lo < zb_nom < hi
    # Denominator zero stays above the whole zone, so ratio sign = back sign.
    f_lo = min(front, key=lambda c: c[4])
    assert f_lo[4] > hi

    print(f"ENDS1503 k={k} zone_pct=[{lo:.2f},{hi:.2f}) "
          f"lower_end_pct={lo:.2f} lower_corner=(eb0={sgn(b_lo[0])},eb2={sgn(b_lo[1])}) "
          f"lower_slope={b_lo[3]:.6f} lower_intercept={b_lo[2]:.6f} "
          f"upper_end_pct={hi:.2f} upper_corner=(eb0={sgn(b_hi[0])},eb2={sgn(b_hi[1])}) "
          f"upper_slope={b_hi[3]:.6f} upper_intercept={b_hi[2]:.6f} "
          f"ends_are_opposite_diagonal_corners=yes")

    # Width composition: end difference = sum of the three sub-widths
    # between consecutive sorted back-corner zeros.
    zeros = [c[4] for c in back_sorted]
    subs = [zeros[i + 1] - zeros[i] for i in range(3)]
    assert abs(sum(subs) - width) < 1e-12
    sub_str = "+".join(f"{s:.4f}" for s in subs)
    print(f"WIDTH1503 k={k} width_pp={width:.2f} width_pp_exact={width:.4f} "
          f"end_difference={hi:.4f}-{lo:.4f} "
          f"sorted_back_zeros_pct=[{zeros[0]:.2f},{zeros[1]:.2f},"
          f"{zeros[2]:.2f},{zeros[3]:.2f}] "
          f"sub_widths_pp={sub_str} sub_width_sum_pp={sum(subs):.4f} "
          f"sub_width_shares_pct=" + "/".join(f"{100*s/width:.2f}" for s in subs))

    # Nominal zero position inside the zone.
    frac = (zb_nom - lo) / width
    print(f"NOMINAL1503 k={k} nominal_zero_pct={zb_nom:.2f} "
          f"nominal_zero_exact={zb_nom:.4f} "
          f"distance_from_lower_pp={zb_nom - lo:.2f} "
          f"distance_to_upper_pp={hi - zb_nom:.2f} "
          f"position_fraction_from_lower={frac:.4f} "
          f"position_pct_from_lower={100*frac:.2f} "
          f"zone_midpoint_pct={(lo + hi) / 2:.2f} "
          f"nominal_minus_midpoint_pp={zb_nom - (lo + hi) / 2:.2f}")

    # Comparison with the robust domain [0, lower end): adjacent, no gap,
    # no overlap; robust width is the lower end itself.
    robust_width = lo - 0.0
    print(f"ROBUST1503 k={k} robust_domain_pct=[0,{lo:.2f}) "
          f"robust_width_pp={robust_width:.2f} zone_pct=[{lo:.2f},{hi:.2f}) "
          f"zone_width_pp={width:.2f} "
          f"zone_width_over_robust_width={width / robust_width:.4f} "
          f"zone_width_pct_of_robust={100*width/robust_width:.2f} "
          f"adjacent_at_lower_end=yes gap_pp=0.00 overlap_pp=0.00 "
          f"front_zero_min_pct={f_lo[4]:.2f} "
          f"front_zero_min_minus_zone_upper_pp={f_lo[4] - hi:.2f}")

    # Sign flip inside the zone: each sub-interval between consecutive
    # corner zeros flips exactly one more back corner negative; the
    # midpoint and the nominal zero give concrete counts. Front corners
    # stay positive, so each back corner carries 4 of the 16 combos.
    for i in range(3):
        x = (zeros[i] + zeros[i + 1]) / 2
        bpos, bneg, cpos, cneg, fmin, fmax = sign_counts(back, front, x)
        assert bneg == i + 1 and bpos == 3 - i
        print(f"SUBZONE1503 k={k} sub_interval_pct=({zeros[i]:.2f},{zeros[i+1]:.2f}) "
              f"sample_mid_pct={x:.2f} back_pos_corners={bpos}of4 "
              f"back_neg_corners={bneg}of4 ratio_pos_combos={cpos}of16 "
              f"ratio_neg_combos={cneg}of16 front_pos_corners=4of4")
    mid = (lo + hi) / 2
    bpos, bneg, cpos, cneg, fmin, fmax = sign_counts(back, front, mid)
    print(f"MIDPOINT1503 k={k} midpoint_pct={mid:.2f} midpoint_exact={mid:.4f} "
          f"back_pos_corners={bpos}of4 back_neg_corners={bneg}of4 "
          f"ratio_pos_combos={cpos}of16 ratio_neg_combos={cneg}of16 "
          f"front_at_midpoint_range=[{fmin:.6f},{fmax:.6f}] "
          f"sign_at_midpoint=corner_dependent")
    bpos, bneg, cpos, cneg, fmin, fmax = sign_counts(back, front, zb_nom)
    print(f"ATNOMINAL1503 k={k} nominal_zero_pct={zb_nom:.2f} "
          f"back_pos_corners={bpos}of4 back_neg_corners={bneg}of4 "
          f"ratio_pos_combos={cpos}of16 ratio_neg_combos={cneg}of16 "
          f"front_at_nominal_range=[{fmin:.6f},{fmax:.6f}]")

print("NOTE1503 indeterminate zones k1 [16.42,21.69)% / k2 [11.71,13.29)% are "
      "enclosed by opposite diagonal back corners (lower eb0=+0.00005,"
      "eb2=-0.00005 steepest slope; upper eb0=-0.00005,eb2=+0.00005 "
      "shallowest slope); inside, back corners flip negative one at a time "
      "and the ratio sign depends on the unknown unrounded constants, while "
      "front corners stay positive throughout. Everything above measured 1% "
      "cost is extrapolation of an ex-post affine form. Not tradable, zero "
      "locations unverified, no pass.")
