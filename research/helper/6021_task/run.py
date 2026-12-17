# adjusted p = min(1, m*p_raw); capped reading 1.0000 implies m*p_raw >= 1,
# i.e. p_raw in [1/m, 1] (p_raw domain [0,1]); width = 1 - 1/m.
# Item 6021: itemised width composition, m=3 interval vs m=1 singleton.
from fractions import Fraction

results = {}
for m in (1, 3):
    lo = Fraction(1, m)          # threshold 1/m, exact
    hi = Fraction(1, 1)          # p_raw upper bound
    width = hi - lo              # interval width, exact
    share = width / Fraction(1, 1)  # share of full p domain [0,1] (width 1)
    results[m] = (lo, hi, width, share)
    print(
        f"m={m} capped_p=1.0000 implies p_raw in [{float(lo):.6f},{float(hi):.6f}] "
        f"width={float(width):.6f} share_of_p_domain={float(share):.6f} "
        f"({share.numerator}/{share.denominator}); exact p_raw unverified"
    )

lo3, hi3, w3, s3 = results[3]
lo1, hi1, w1, s1 = results[1]
diff = w3 - w1
print(f"width_diff m=3 minus m=1 = {float(w3):.6f} - {float(w1):.6f} = {float(diff):.6f}")
print("width difference comes entirely from the m assumption, not from data")
print("actual m convention unverified; do not relax threshold from width/capped value")
print("report percentiles only, no filter; paper 0/30 HOLD")
print("formal_pass=0")

# --- asserts (exact fractions + 6-decimal readings) ---
assert (lo3, hi3) == (Fraction(1, 3), Fraction(1, 1))
assert w3 == Fraction(2, 3) and s3 == Fraction(2, 3)
assert f"{float(lo3):.6f}" == "0.333333" and f"{float(w3):.6f}" == "0.666667"
assert (lo1, hi1) == (Fraction(1, 1), Fraction(1, 1))
assert w1 == 0 and s1 == 0
assert diff == Fraction(2, 3) and f"{float(diff):.6f}" == "0.666667"
# capped reading check: any p_raw in the interval maps to 1 under min(1, m*p_raw)
for m in (1, 3):
    lo, hi, _, _ = results[m]
    for p in (lo, (lo + hi) / 2, hi):
        assert min(Fraction(1), m * p) == 1
print("asserts passed")
