#!/usr/bin/env python3
"""1488 denominator-zero neighbourhood of the rational offset-ratio model.
Constants verbatim from 1483 run.py (orig. 1478): (cost_pct, ratio, front, back).
front/back are endpoint-affine in cost x (percentage points);
rational(x) = back_affine(x)/front_affine(x); linear(x) = 1483 OLS line.
Pure algebra on ex-post constants: neighbourhood is far outside any feasible
cost domain, 4dp rounding makes zero locations unverified. Not tradable.
"""
data = {1: [(0.25, 0.4547, 0.0379, 0.0172), (0.50, 0.4512, 0.0376, 0.0170),
            (1.00, 0.4440, 0.0371, 0.0165)],
        2: [(0.25, 0.3576, 0.0683, 0.0244), (0.50, 0.3532, 0.0677, 0.0239),
            (1.00, 0.3443, 0.0666, 0.0229)]}

def ols(xs, ys):
    n = len(xs); mx = sum(xs) / n; my = sum(ys) / n
    s = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return my - s * mx, s

def affine(rows, idx):
    x0, x2 = rows[0][0], rows[2][0]
    v0, v2 = rows[0][idx], rows[2][idx]
    s = (v2 - v0) / (x2 - x0)
    return v0 - s * x0, s  # intercept, slope per 1pp cost

for k, rows in data.items():
    xs = [r[0] for r in rows]; ys = [r[1] for r in rows]
    a_lin, s_lin = ols(xs, ys)
    a_f, s_f = affine(rows, 2); a_b, s_b = affine(rows, 3)
    z_f, z_b = -a_f / s_f, -a_b / s_b        # denominator / numerator zero
    z_lin = -a_lin / s_lin                    # linear-model ratio zero
    print(f"ZERO1488 k={k} front_zero_pct={z_f:.2f} back_zero_pct={z_b:.2f} "
          f"linear_zero_pct={z_lin:.2f} back_at_front_zero={a_b + s_b * z_f:+.4f} "
          f"front_at_back_zero={a_f + s_f * z_b:+.4f} "
          f"front_zero_beyond_max_measured_pp={z_f - xs[2]:.2f}")
    # Neighbourhood of the denominator zero: sign/magnitude divergence of the
    # rational model vs the (finite, sign-stable) linear model at same points.
    for d in (-5.0, -1.0, -0.1, 0.1, 1.0, 5.0):
        x = z_f + d
        front, back = a_f + s_f * x, a_b + s_b * x
        print(f"NEIGH1488 k={k} offset_pp={d:+.1f} cost_pct={x:.2f} "
              f"front={front:+.6f} back={back:+.4f} rational={back / front:+.4f} "
              f"linear={a_lin + s_lin * x:+.4f}")
    print(f"LIMIT1488 k={k} at_front_zero rational=undefined "
          f"left_limit=-inf right_limit=+inf sign_flip=yes "
          f"(back<0 there, front + to -) linear_at_front_zero={a_lin + s_lin * z_f:+.4f}")
    # Numerator zero: rational ratio is exactly 0 there, linear model is not.
    print(f"NUMZERO1488 k={k} cost_pct={z_b:.2f} rational=0.0000 "
          f"linear={a_lin + s_lin * z_b:+.4f}")
    # 4dp rounding sensitivity of the denominator zero: perturb each front
    # endpoint by its max rounding error +-0.00005, take worst-case range.
    zeros = []
    for e0 in (-0.00005, 0.00005):
        for e2 in (-0.00005, 0.00005):
            v0, v2 = rows[0][2] + e0, rows[2][2] + e2
            s = (v2 - v0) / (xs[2] - xs[0]); a = v0 - s * xs[0]
            zeros.append(-a / s)
    print(f"ROUND1488 k={k} front_zero_range_pct=[{min(zeros):.2f},{max(zeros):.2f}] "
          f"width_pp={max(zeros) - min(zeros):.2f} (4dp rounding, location unverified)")
print("NOTE1488 denominator-zero neighbourhood (cost ~30-36%) is entirely outside "
      "the feasible cost domain (measured 0.25-1%); divergence/sign flip are "
      "properties of the chosen rational form, zero locations are unverified "
      "under 4dp rounding, and the underlying view is ex-post. "
      "Not extrapolable, not tradable, no pass.")
