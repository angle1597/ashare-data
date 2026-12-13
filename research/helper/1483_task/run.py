#!/usr/bin/env python3
"""1483 linear-extrapolation boundary of contrib-view offset ratio.
Constants verbatim from 1478 run.py/output.txt (cost, ratio, front, back).
x = cost in percentage points (0.25, 0.50, 1.00). All extrapolation is
algebraic bookkeeping only: ex-post, not tradable, NOT a forecast.
"""
data = {1: [(0.25, 0.4547, 0.0379, 0.0172), (0.50, 0.4512, 0.0376, 0.0170),
            (1.00, 0.4440, 0.0371, 0.0165)],
        2: [(0.25, 0.3576, 0.0683, 0.0244), (0.50, 0.3532, 0.0677, 0.0239),
            (1.00, 0.3443, 0.0666, 0.0229)]}
meanview = {1: 0.7007, 2: 0.6077}

def ols(xs, ys):
    n = len(xs); mx = sum(xs) / n; my = sum(ys) / n
    s = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return my - s * mx, s  # intercept, slope per 1pp cost

for k, rows in data.items():
    xs = [r[0] for r in rows]; ys = [r[1] for r in rows]
    s1 = (ys[1] - ys[0]) / (xs[1] - xs[0])          # segment 0.25->0.50
    s2 = (ys[2] - ys[1]) / (xs[2] - xs[1])          # segment 0.50->1.00
    send = (ys[2] - ys[0]) / (xs[2] - xs[0])        # endpoint slope
    a_ols, s_ols = ols(xs, ys)
    resid = max(abs(y - (a_ols + s_ols * x)) for x, y in zip(xs, ys))
    print(f"SLOPE1483 k={k} seg1_per1pp={s1:+.4f} seg2_per1pp={s2:+.4f} "
          f"endpoint_per1pp={send:+.4f} ols_intercept={a_ols:.4f} ols_slope_per1pp={s_ols:+.4f} "
          f"ols_max_resid={resid:.4f}")
    # Extrapolations: to 0% anchored at first point with seg1; to 2% anchored
    # at last point with seg2; OLS and endpoint variants as a spread check.
    at0_seg = ys[0] - s1 * xs[0]; at0_ols = a_ols
    at2_seg = ys[2] + s2 * (2.0 - xs[2]); at2_ols = a_ols + s_ols * 2.0
    at2_end = ys[2] + send * (2.0 - xs[2])
    print(f"EXTRAP1483 k={k} at0_seg={at0_seg:.4f} at0_ols={at0_ols:.4f} "
          f"at2_seg={at2_seg:.4f} at2_ols={at2_ols:.4f} at2_endpoint={at2_end:.4f} "
          f"at2_spread={max(at2_seg, at2_ols, at2_end) - min(at2_seg, at2_ols, at2_end):.4f} "
          f"meanview={meanview[k]:.4f} gap_at0_seg={meanview[k] - at0_seg:.4f}")
    # Algebraic boundaries of the linear model: ratio=0 and ratio=1 (OLS line).
    c_zero = -a_ols / s_ols
    c_one = (1.0 - a_ols) / s_ols
    print(f"BOUND1483 k={k} linear_ratio0_at_cost_pct={c_zero:.2f} "
          f"linear_ratio1_at_cost_pct={c_one:.2f} in_0_2pct_range=no")
    # Why linear extrapolation is structurally wrong: ratio = back/front,
    # each approx affine in cost -> ratio is a rational (Mobius) function,
    # not a line. Endpoint-affine fits of numerator/denominator give very
    # different zero crossings (and a denominator singularity), proving the
    # boundary depends on functional form; 4dp rounding makes them unstable.
    for name, idx in (("front", 2), ("back", 3)):
        v0, v2 = rows[0][idx], rows[2][idx]
        sv = (v2 - v0) / (xs[2] - xs[0]); av = v0 - sv * xs[0]
        print(f"AFFINE1483 k={k} {name} intercept={av:.4f} slope_per1pp={sv:+.4f} "
              f"zero_at_cost_pct={-av / sv:.2f}")
    print(f"CHECK1483 k={k} back_over_front_at_025={rows[0][3] / rows[0][2]:.4f} "
          f"ratio_at_025={ys[0]:.4f} (4dp rounding, unverified beyond)")
print("NOTE1483 linear extrapolation to 0%/2% is algebraic only: ratio of two "
      "cost-shrinking contributions is rational not linear, numerator/denominator "
      "zero crossings differ by functional form, costs >=2% / negative costs are "
      "outside any feasible fee schedule, and the underlying view is ex-post. "
      "Not tradable, no pass, do not extrapolate for decisions.")
