# adjusted p = min(1, m*p_raw); capped reading 1.0000 implies m*p_raw >= 1,
# i.e. p_raw in [1/m, 1] (p_raw domain [0,1]); width w(m) = 1 - 1/m.
# Item 6026: sensitivity composition of w(m) for m=1/2/3/4:
# itemised width, discrete increment w(m)-w(m-1), and derivative
# of the continuous extension dw/dm = 1/m^2. Percentiles only, no filter.
from fractions import Fraction

results = {}
prev_width = None
for m in (1, 2, 3, 4):
    lo = Fraction(1, m)            # threshold 1/m, exact
    hi = Fraction(1, 1)            # p_raw upper bound
    width = hi - lo                # 1 - 1/m, exact
    deriv = Fraction(1, m * m)     # d/dm (1 - 1/m) = 1/m^2, exact
    increment = None if prev_width is None else width - prev_width
    results[m] = (lo, hi, width, increment, deriv)
    inc_str = "n/a" if increment is None else f"{float(increment):.6f} ({increment.numerator}/{increment.denominator})"
    print(
        f"m={m} capped_p=1.0000 implies p_raw in [{float(lo):.6f},{float(hi):.6f}] "
        f"width={float(width):.6f} ({width.numerator}/{width.denominator}) "
        f"increment_vs_m-1={inc_str} "
        f"derivative_1/m^2={float(deriv):.6f} ({deriv.numerator}/{deriv.denominator}); "
        f"exact p_raw unverified"
    )
    prev_width = width

# Sensitivity reading: increments and derivative both shrink as m grows,
# so width is most sensitive to the m assumption at small m.
print("width sensitivity to m declines with m: increments 1/2 > 1/6 > 1/12, "
      "derivative 1 > 1/4 > 1/9 > 1/16")
print("width differences come entirely from the m assumption, not from data")
print("actual m convention unverified; do not relax threshold from width/capped value")
print("report percentiles only, no filter; paper 0/30 HOLD")
print("formal_pass=0")

# --- asserts (exact fractions + 6-decimal readings) ---
expected = {
    1: (Fraction(1, 1), Fraction(0, 1), None, Fraction(1, 1)),
    2: (Fraction(1, 2), Fraction(1, 2), Fraction(1, 2), Fraction(1, 4)),
    3: (Fraction(1, 3), Fraction(2, 3), Fraction(1, 6), Fraction(1, 9)),
    4: (Fraction(1, 4), Fraction(3, 4), Fraction(1, 12), Fraction(1, 16)),
}
for m, (lo_exp, w_exp, inc_exp, d_exp) in expected.items():
    lo, hi, width, increment, deriv = results[m]
    assert lo == lo_exp and hi == Fraction(1, 1)
    assert width == Fraction(1, 1) - Fraction(1, m) == w_exp
    assert increment == inc_exp
    assert deriv == Fraction(1, m * m) == d_exp
    # discrete increment closed form: w(m)-w(m-1) = 1/(m*(m-1)) for m>=2
    if m >= 2:
        assert increment == Fraction(1, m * (m - 1))
    # capped reading check: any p_raw in the interval maps to 1 under min(1, m*p_raw)
    for p in (lo, (lo + hi) / 2, hi):
        assert min(Fraction(1), m * p) == 1

assert f"{float(results[1][2]):.6f}" == "0.000000"
assert f"{float(results[2][2]):.6f}" == "0.500000"
assert f"{float(results[3][2]):.6f}" == "0.666667"
assert f"{float(results[4][2]):.6f}" == "0.750000"
assert f"{float(results[2][3]):.6f}" == "0.500000"
assert f"{float(results[3][3]):.6f}" == "0.166667"
assert f"{float(results[4][3]):.6f}" == "0.083333"
assert f"{float(results[1][4]):.6f}" == "1.000000"
assert f"{float(results[2][4]):.6f}" == "0.250000"
assert f"{float(results[3][4]):.6f}" == "0.111111"
assert f"{float(results[4][4]):.6f}" == "0.062500"
# monotonic width, strictly declining increments and derivative
widths = [results[m][2] for m in (1, 2, 3, 4)]
assert widths == sorted(widths) and len(set(widths)) == 4
increments = [results[m][3] for m in (2, 3, 4)]
assert increments[0] > increments[1] > increments[2] > 0
derivs = [results[m][4] for m in (1, 2, 3, 4)]
assert derivs[0] > derivs[1] > derivs[2] > derivs[3] > 0
print("asserts passed")
