# 5967: curvature composition of f(x)=100/x at the two opposite-sign pairs (5962 source numbers, verbatim).
# Post-hoc accounting only; no filter, formal_pass=0.
pairs = [
    # name, x=net/gross, f(%), slope, second deriv, exact dx=+0.01/-0.01, curvature gap dx=+0.01/-0.01
    ("3->4", 0.759672, 131.6358, -173.2797, 456.1962, -1.7103, 1.7559, 0.0225, 0.0231),
    ("4->5", 0.084861, 1178.3976, -13886.2094, 327269.5205, -124.2236, 157.4114, 14.6385, 18.5493),
]
dx = 0.01
results = {}
for name, x, f_src, slope_src, d2_src, ex_p_src, ex_m_src, gap_p_src, gap_m_src in pairs:
    f = 100.0 / x
    slope = -100.0 / x**2
    d2 = 200.0 / x**3
    # source numbers reproduced (4dp rounding in 5962)
    assert abs(f - f_src) < 5e-4, (name, f, f_src)
    assert abs(slope - slope_src) < 5e-4, (name, slope, slope_src)
    assert abs(d2 - d2_src) < 5e-4, (name, d2, d2_src)
    exact, gap = {}, {}
    for sgn in (+1, -1):
        d = sgn * dx
        exact[sgn] = 100.0 / (x + d) - f
        gap[sgn] = exact[sgn] - slope * d  # exact - linear
        # identity: curvature gap = 100*dx^2 / (x^2*(x+dx)) > 0 for x+dx>0 (convex)
        assert abs(gap[sgn] - 100.0 * d**2 / (x**2 * (x + d))) < 1e-9
        assert gap[sgn] > 0
    assert abs(exact[+1] - ex_p_src) < 5e-4 and abs(exact[-1] - ex_m_src) < 5e-4
    assert abs(gap[+1] - gap_p_src) < 5e-4 and abs(gap[-1] - gap_m_src) < 5e-4
    gap_asym = abs(gap[-1]) / abs(gap[+1])          # |dx=-0.01 gap| / |dx=+0.01 gap|
    exact_asym = abs(exact[-1]) / abs(exact[+1])    # x-down / x-up exact-change abs ratio
    # identity: both asymmetry ratios equal (x+dx)/(x-dx)
    assert abs(gap_asym - (x + dx) / (x - dx)) < 1e-12
    assert abs(exact_asym - (x + dx) / (x - dx)) < 1e-12
    second = 0.5 * d2 * dx**2  # second-order approx of curvature gap, same for both signs
    share = {sgn: second / gap[sgn] for sgn in (+1, -1)}
    # identity: share = (x+sgn*dx)/x = 1 + sgn*dx/x
    for sgn in (+1, -1):
        assert abs(share[sgn] - (1.0 + sgn * dx / x)) < 1e-12
    results[name] = dict(x=x, f=f, slope=slope, d2=d2, exact=exact, gap=gap,
                         gap_asym=gap_asym, exact_asym=exact_asym, second=second, share=share)
    print(f"D5967 PAIR {name} x={x:.6f} f={f:.4f}% slope={slope:.4f} second_deriv={d2:.4f}")
    print(f"D5967 PERT {name} dx=+0.010 exact={exact[+1]:+.4f}pp gap={gap[+1]:+.4f}pp "
          f"dx=-0.010 exact={exact[-1]:+.4f}pp gap={gap[-1]:+.4f}pp")
    print(f"D5967 ASYM {name} gap_abs_ratio_down_over_up={gap_asym:.4f} "
          f"exact_abs_ratio_down_over_up={exact_asym:.4f} identity_(x+dx)/(x-dx)={(x+dx)/(x-dx):.4f}")
    print(f"D5967 SECOND {name} approx_0.5_d2_dx2={second:.4f}pp share_of_gap_dx+0.01={share[+1]:.4f} "
          f"share_of_gap_dx-0.01={share[-1]:.4f}")

x1, x2 = results["3->4"]["x"], results["4->5"]["x"]
x_ratio = x1 / x2
slope_ratio = abs(results["4->5"]["slope"]) / abs(results["3->4"]["slope"])
d2_ratio = results["4->5"]["d2"] / results["3->4"]["d2"]
assert abs(x_ratio - 8.9520) < 5e-4
assert abs(slope_ratio - 80.1375) < 5e-4
assert abs(slope_ratio - x_ratio**2) < 1e-9
assert abs(d2_ratio - x_ratio**3) < 1e-9  # second-deriv ratio = (x ratio)^3
print(f"D5967 RATIO x_ratio={x_ratio:.4f} slope_abs_ratio={slope_ratio:.4f}=(x_ratio)^2 "
      f"second_deriv_ratio={d2_ratio:.4f}=(x_ratio)^3={(x_ratio**3):.4f}")
print("D5967 VERDICT curvature 200/x^3 ratio 717.3877x=(x ratio 8.9520)^3; curvature gap always positive (convex f=100/x) "
      "and asymmetric down/up 1.0267x at x=0.759672 vs 1.2672x at x=0.084861 (exact-change abs ratio identical, both=(x+dx)/(x-dx)); "
      "second-order approx 0.5*f''*dx^2 is 0.0228pp/16.3635pp, i.e. 101.32%/111.78% of dx=+0.01 gap and 98.68%/88.22% of dx=-0.01 gap; "
      "small-x asymmetry amplification is still post-hoc accounting of the reciprocal-of-cancellation form, not effect magnitude; report only, no filter, formal_pass=0")
print("DONE 5967")
