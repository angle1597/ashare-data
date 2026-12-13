#!/usr/bin/env python3
"""1498 composition of the sign-robust domain bounds from 1493.

Constants and endpoint-affine convention inherited verbatim from 1493 run.py
(originally 1488/1483/1478): (cost_pct, ratio, front, back). front/back are
affine in cost x (percentage points), pinned at the 0.25% and 1.00%
endpoints; rational(x) = back_affine(x) / front_affine(x).

1493 registered the sign-robust domain (cost >= 0, ratio strictly positive
under all 2^4 = 16 simultaneous 4dp rounding perturbations of the front/back
endpoint values, each +-0.00005) as k1 [0,16.42)% and k2 [0,11.71)%, and the
numerator (back) zero perturbation intervals k1 [16.42,21.69]% (width
5.27pp) and k2 [11.71,13.29]% (width 1.58pp); denominator (front) zero
interval widths 8.93pp / 3.51pp. This item only decomposes those bounds:
which perturbation corner sets each robust upper bound, where the numerator
zero sits at that corner, how the bound relates to the numerator zero
interval (which end it is, what the other end means), and what sets the
lower bound 0 (sign at cost 0). Ex-post description, not tradable; the
domain above the measured 1% cost is pure extrapolation; zero locations
unverified under 4dp rounding; no pass.
"""
import itertools

# Constants verbatim from 1493 run.py: (cost_pct, ratio, front, back).
data = {1: [(0.25, 0.4547, 0.0379, 0.0172), (0.50, 0.4512, 0.0376, 0.0170),
            (1.00, 0.4440, 0.0371, 0.0165)],
        2: [(0.25, 0.3576, 0.0683, 0.0244), (0.50, 0.3532, 0.0677, 0.0239),
            (1.00, 0.3443, 0.0666, 0.0229)]}
EPS = 0.00005  # max rounding error of a 4dp constant (1493)


def affine(x0, v0, x2, v2):
    s = (v2 - v0) / (x2 - x0)
    return v0 - s * x0, s  # intercept, slope per 1pp cost


def corners(rows, idx):
    """All 4 endpoint-perturbation corners: (e0, e2, intercept, slope, zero)."""
    x0, x2 = rows[0][0], rows[2][0]
    out = []
    for e0, e2 in itertools.product((-EPS, EPS), repeat=2):
        a, s = affine(x0, rows[0][idx] + e0, x2, rows[2][idx] + e2)
        assert s < 0  # perturbed slope stays negative (1493)
        out.append((e0, e2, a, s, -a / s))
    return out


def sgn(e):
    return "+0.00005" if e > 0 else "-0.00005"


for k, rows in data.items():
    x0, x2 = rows[0][0], rows[2][0]
    back = corners(rows, 3)   # numerator corners
    front = corners(rows, 2)  # denominator corners
    a_b, s_b = affine(x0, rows[0][3], x2, rows[2][3])
    zb_nom = -a_b / s_b
    back_sorted = sorted(back, key=lambda c: c[4])
    b_lo, b_hi = back_sorted[0], back_sorted[-1]
    f_lo = min(front, key=lambda c: c[4])
    # Uniqueness of the binding (minimum-zero) numerator corner.
    assert back_sorted[1][4] > b_lo[4] and back_sorted[-2][4] < b_hi[4]
    robust_upper = min(b_lo[4], f_lo[4])
    assert robust_upper == b_lo[4]  # numerator binds, as in 1493

    for rank, (e0, e2, a, s, z) in enumerate(back_sorted):
        role = ("min_robust_upper" if rank == 0 else
                "max_interval_other_end" if rank == 3 else "interior")
        print(f"BACKCORNER1498 k={k} eb0={sgn(e0)} eb2={sgn(e2)} "
              f"back_zero_pct={z:.2f} intercept={a:.6f} slope={s:.6f} role={role}")
    print(f"FRONTMIN1498 k={k} ef0={sgn(f_lo[0])} ef2={sgn(f_lo[1])} "
          f"front_zero_min_pct={f_lo[4]:.2f} "
          f"gap_above_robust_upper_pp={f_lo[4] - robust_upper:.2f} "
          f"(denominator does not bind)")

    # At the robust upper bound: binding numerator corner is exactly zero;
    # every denominator corner is still strictly positive there, so the
    # sign flip just above the bound is a numerator sign flip for any of
    # the 4 front corners paired with the binding back corner (4 of 16).
    front_at_upper = [a + s * robust_upper for _, _, a, s, _ in front]
    back_at_upper = [a + s * robust_upper for _, _, a, s, _ in back]
    assert min(front_at_upper) > 0
    assert abs(min(back_at_upper)) < 1e-12 and sorted(back_at_upper)[1] > 0
    print(f"UPPER1498 k={k} robust_upper_pct={robust_upper:.2f} "
          f"binding_back_corner=(eb0={sgn(b_lo[0])},eb2={sgn(b_lo[1])}) "
          f"numerator_zero_at_binding_corner_pct={b_lo[4]:.2f} "
          f"back_at_upper_range=[{min(back_at_upper):.6f},{max(back_at_upper):.6f}] "
          f"front_at_upper_range=[{min(front_at_upper):.6f},{max(front_at_upper):.6f}] "
          f"combos_attaining_bound=4of16(any_front_corner) upper_exclusive=yes")

    # Relation to the numerator zero perturbation interval (1493).
    print(f"INTERVAL1498 k={k} numerator_zero_interval_pct=[{b_lo[4]:.2f},{b_hi[4]:.2f}] "
          f"width_pp={b_hi[4] - b_lo[4]:.2f} nominal_pct={zb_nom:.2f} "
          f"robust_upper_is=interval_lower_end "
          f"nominal_minus_lower_pp={zb_nom - b_lo[4]:.2f} "
          f"upper_minus_nominal_pp={b_hi[4] - zb_nom:.2f} "
          f"other_end_corner=(eb0={sgn(b_hi[0])},eb2={sgn(b_hi[1])}) "
          f"other_end_meaning=latest_zero_best_case_corner_not_robust "
          f"indeterminate_zone_pct=({b_lo[4]:.2f},{b_hi[4]:.2f})")

    # Lower bound 0: sign at cost 0 under all 16 simultaneous perturbations.
    back0 = [a for _, _, a, _, _ in back]    # intercepts = value at cost 0
    front0 = [a for _, _, a, _, _ in front]
    ratios0 = [ab / af for ab in back0 for af in front0]
    assert min(back0) > 0 and min(front0) > 0 and min(ratios0) > 0
    print(f"LOWER1498 k={k} cost0_back_intercept_range=[{min(back0):.6f},{max(back0):.6f}] "
          f"cost0_front_intercept_range=[{min(front0):.6f},{max(front0):.6f}] "
          f"cost0_ratio_range_all16=[{min(ratios0):.6f},{max(ratios0):.6f}] "
          f"sign_at_cost0=positive_all16 "
          f"lower_bound_0=domain_truncation_cost_ge0_not_a_zero "
          f"math_interval=(-inf,{robust_upper:.2f})")

print("NOTE1498 robust upper bounds 16.42%/11.71% are the lower ends of the "
      "numerator zero perturbation intervals, set by a single back corner "
      "each (any front corner); the interval upper ends 21.69%/13.29% are "
      "the opposite best-case corners, and between the ends the sign depends "
      "on the unknown unrounded constants. Lower bound 0 is cost>=0 "
      "truncation, not a sign change: both intercepts stay positive under "
      "all 16 perturbations. Everything above measured 1% cost is "
      "extrapolation of an ex-post affine form. Not tradable, zero "
      "locations unverified, no pass.")
