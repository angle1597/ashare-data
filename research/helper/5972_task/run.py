# 5972: composition of the 5967 asymmetry ratio (x+dx)/(x-dx) at dx=0.01 and dx=0.001
# for the two opposite-sign pairs (5967 source numbers, verbatim). Post-hoc accounting only;
# no filter, formal_pass=0.
pairs = [
    # name, x=net/gross, f(%) from 5967
    ("3->4", 0.759672, 131.6358),
    ("4->5", 0.084861, 1178.3976),
]
dxs = [0.01, 0.001]
results = {}
for name, x, f_src in pairs:
    f = 100.0 / x
    slope = -100.0 / x**2
    assert abs(f - f_src) < 5e-4, (name, f, f_src)
    results[name] = {}
    for dx in dxs:
        r = dx / x                       # relative perturbation
        ratio = (x + dx) / (x - dx)      # 5967 asymmetry ratio
        # identities: ratio = (1+r)/(1-r); ratio-1 = 2r/(1-r)
        assert abs(ratio - (1.0 + r) / (1.0 - r)) < 1e-12
        assert abs((ratio - 1.0) - 2.0 * r / (1.0 - r)) < 1e-12
        # reuse 5967 gap formula: gap(d) = exact(d) - slope*d = 100*d^2/(x^2*(x+d)) > 0
        gap, exact = {}, {}
        for sgn in (+1, -1):
            d = sgn * dx
            exact[sgn] = 100.0 / (x + d) - f
            gap[sgn] = exact[sgn] - slope * d
            assert abs(gap[sgn] - 100.0 * d**2 / (x**2 * (x + d))) < 1e-9
            assert gap[sgn] > 0
        gap_ratio = abs(gap[-1]) / abs(gap[+1])      # curvature-gap down/up ratio
        exact_ratio = abs(exact[-1]) / abs(exact[+1])  # exact-change down/up abs ratio
        # identity: both equal (x+dx)/(x-dx) at either dx
        # 1e-9: gap is a small difference of exact and linear terms (cancellation), cf. 5967
        assert abs(gap_ratio - ratio) < 1e-9
        assert abs(exact_ratio - ratio) < 1e-12
        results[name][dx] = dict(r=r, ratio=ratio, excess=ratio - 1.0,
                                 gap_ratio=gap_ratio, exact_ratio=exact_ratio,
                                 gap=gap, exact=exact)
        print(f"D5972 PAIR {name} x={x:.6f} f={f:.4f}% dx={dx:.3f} dx_over_x={r:.6f} "
              f"asym_ratio_(x+dx)/(x-dx)={ratio:.6f} ratio_minus_1={ratio-1.0:.6f} "
              f"2r/(1-r)={2.0*r/(1.0-r):.6f}")
        print(f"D5972 CHECK {name} dx={dx:.3f} gap_down_over_up={gap_ratio:.6f} "
              f"exact_abs_down_over_up={exact_ratio:.6f} gap+={gap[+1]:+.6f}pp gap-={gap[-1]:+.6f}pp "
              f"exact+={exact[+1]:+.6f}pp exact-={exact[-1]:+.6f}pp")
    # dx shrinks 10x: excess ratio = 10*(1-r_small)/(1-r_big), ->10 only as r->0
    e_big = results[name][0.01]["excess"]
    e_small = results[name][0.001]["excess"]
    shrink = e_big / e_small
    r_big, r_small = results[name][0.01]["r"], results[name][0.001]["r"]
    assert abs(shrink - 10.0 * (1.0 - r_small) / (1.0 - r_big)) < 1e-12
    results[name]["shrink"] = shrink
    print(f"D5972 SHRINK {name} excess_dx0.01_over_excess_dx0.001={shrink:.6f} "
          f"identity_10*(1-r0.001)/(1-r0.01)={10.0*(1.0-r_small)/(1.0-r_big):.6f}")
    # 5967 anchor: dx=0.01 ratio reproduces 1.0267 / 1.2672 (4dp)
    anchor = 1.0267 if name == "3->4" else 1.2672
    assert abs(results[name][0.01]["ratio"] - anchor) < 5e-4

a, b = results["3->4"], results["4->5"]
for dx in dxs:
    # cross-pair: excess ratio between pairs = (r_b/(1-r_b))/(r_a/(1-r_a)); r_b/r_a = x_a/x_b
    er = b[dx]["excess"] / a[dx]["excess"]
    assert abs(er - (b[dx]["r"] / (1.0 - b[dx]["r"])) / (a[dx]["r"] / (1.0 - a[dx]["r"]))) < 1e-12
    print(f"D5972 CROSS dx={dx:.3f} excess_4->5_over_excess_3->4={er:.6f} "
          f"r_ratio={b[dx]['r']/a[dx]['r']:.6f} x_ratio={0.759672/0.084861:.6f}")
print(f"D5972 VERDICT asymmetry ratio (x+dx)/(x-dx)=(1+r)/(1-r) with r=dx/x and ratio-1=2r/(1-r) exactly "
      f"(asserted, and equal to both curvature-gap down/up ratio and exact-change abs ratio at dx=0.01 and dx=0.001): "
      f"3->4 x=0.759672 r={a[0.01]['r']:.6f}/{a[0.001]['r']:.6f} ratio={a[0.01]['ratio']:.6f}/{a[0.001]['ratio']:.6f} "
      f"excess={a[0.01]['excess']:.6f}/{a[0.001]['excess']:.6f}; "
      f"4->5 x=0.084861 r={b[0.01]['r']:.6f}/{b[0.001]['r']:.6f} ratio={b[0.01]['ratio']:.6f}/{b[0.001]['ratio']:.6f} "
      f"excess={b[0.01]['excess']:.6f}/{b[0.001]['excess']:.6f}; "
      f"shrinking dx 10x shrinks the excess {a['shrink']:.4f}x/{b['shrink']:.4f}x (not 10x, correction "
      f"10*(1-r_small)/(1-r_big), larger at small x); the whole asymmetry is a function of dx/x alone, "
      f"post-hoc accounting of the reciprocal-of-cancellation form, not effect magnitude; report only, no filter, formal_pass=0")
print("DONE 5972")
