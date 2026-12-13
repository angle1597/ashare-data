#!/usr/bin/env python3
"""1493 rounding intervals for numerator/denominator zeros and sign robustness.

Constants and endpoint-affine convention inherited verbatim from 1488 run.py
(originally 1483/1478): (cost_pct, ratio, front, back). front/back are affine
in cost x (percentage points), pinned at the 0.25% and 1.00% endpoints;
rational(x) = back_affine(x) / front_affine(x).

4dp rounding perturbation: each front/back endpoint value is perturbed by
its maximum rounding error +-0.00005. Numerator (back) and denominator
(front) zero intervals use the 4 endpoint-sign combinations each; the
simultaneous-perturbation ratio range at measured costs uses all
2^4 = 16 combinations of (front0, front2, back0, back2).

Sign-robust domain: the maximal contiguous cost interval containing the
measured domain [0.25, 1.00] on which the ratio is strictly positive under
ALL 16 simultaneous perturbations. All perturbed slopes stay negative and
both nominal zeros are positive with back zero < front zero, so the upper
end is min(min perturbed back zero, min perturbed front zero), exclusive
(ratio = 0 or undefined there); mathematically the interval extends to
-inf, truncated to [0, upper) for cost >= 0. Everything outside the
measured 0.25-1% domain is extrapolation of an ex-post view: not tradable,
zero locations unverified under 4dp rounding, no pass.
"""
import itertools

data = {1: [(0.25, 0.4547, 0.0379, 0.0172), (0.50, 0.4512, 0.0376, 0.0170),
            (1.00, 0.4440, 0.0371, 0.0165)],
        2: [(0.25, 0.3576, 0.0683, 0.0244), (0.50, 0.3532, 0.0677, 0.0239),
            (1.00, 0.3443, 0.0666, 0.0229)]}
EPS = 0.00005  # max rounding error of a 4dp constant


def affine(x0, v0, x2, v2):
    s = (v2 - v0) / (x2 - x0)
    return v0 - s * x0, s  # intercept, slope per 1pp cost


def zero_interval(rows, idx):
    """Nominal zero and worst-case interval under endpoint +-EPS."""
    x0, x2 = rows[0][0], rows[2][0]
    a, s = affine(x0, rows[0][idx], x2, rows[2][idx])
    zeros = []
    for e0, e2 in itertools.product((-EPS, EPS), repeat=2):
        ap, sp = affine(x0, rows[0][idx] + e0, x2, rows[2][idx] + e2)
        assert sp < 0  # perturbed slope stays negative
        zeros.append(-ap / sp)
    return -a / s, min(zeros), max(zeros)


for k, rows in data.items():
    x0, x2 = rows[0][0], rows[2][0]
    zb, zb_lo, zb_hi = zero_interval(rows, 3)  # numerator (back)
    zf, zf_lo, zf_hi = zero_interval(rows, 2)  # denominator (front, cf. 1488)
    print(f"NUMZERO1493 k={k} back_zero_nominal_pct={zb:.2f} "
          f"range_pct=[{zb_lo:.2f},{zb_hi:.2f}] width_pp={zb_hi - zb_lo:.2f} "
          f"(4 combos, 4dp rounding, location unverified)")
    print(f"DENZERO1493 k={k} front_zero_nominal_pct={zf:.2f} "
          f"range_pct=[{zf_lo:.2f},{zf_hi:.2f}] width_pp={zf_hi - zf_lo:.2f} "
          f"(4 combos, inherited from 1488)")
    # Simultaneous numerator+denominator perturbation at measured costs.
    a_f, s_f = affine(x0, rows[0][2], x2, rows[2][2])
    a_b, s_b = affine(x0, rows[0][3], x2, rows[2][3])
    for x in (0.25, 0.50, 1.00):
        ratios = []
        for ef0, ef2, eb0, eb2 in itertools.product((-EPS, EPS), repeat=4):
            af, sf = affine(x0, rows[0][2] + ef0, x2, rows[2][2] + ef2)
            ab, sb = affine(x0, rows[0][3] + eb0, x2, rows[2][3] + eb2)
            ratios.append((ab + sb * x) / (af + sf * x))
        nominal = (a_b + s_b * x) / (a_f + s_f * x)
        print(f"RATIO1493 k={k} cost_pct={x:.2f} nominal_affine={nominal:.6f} "
              f"range=[{min(ratios):.6f},{max(ratios):.6f}] "
              f"width={max(ratios) - min(ratios):.6f} "
              f"sign_positive_all16={'yes' if min(ratios) > 0 else 'no'}")
    # Sign-robust domain containing the measured domain.
    nominal_upper = min(zb, zf)
    robust_upper = min(zb_lo, zf_lo)
    binding = "back" if zb_lo <= zf_lo else "front"
    print(f"SIGNDOMAIN1493 k={k} nominal_positive_cost_ge0=[0,{nominal_upper:.2f}) "
          f"robust_all16_cost_ge0=[0,{robust_upper:.2f}) binding={binding}_zero_min "
          f"robust_upper_beyond_max_measured_pp={robust_upper - x2:.2f} "
          f"math_interval=(-inf,{robust_upper:.2f}) upper_exclusive=yes")
print("NOTE1493 measured-domain ratio sign is positive under all 16 simultaneous "
      "4dp perturbations, but both zero locations are unverified (interval widths "
      "above) and the sign-robust domain beyond measured 0.25-1% cost is pure "
      "extrapolation of an ex-post affine form. Not tradable, no pass.")
