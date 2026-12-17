import math

# Source numbers reused from 6015/6020: three segment compression ratios -> r.
lo, mid, hi = 15.6852 / 4.2567, 40.0906 / 8.3049, 24.4054 / 4.0483
t = []
for a, b in [(lo, mid), (mid, hi)]:
    u = 0.5 * math.log(b / a)
    corr = (1 - math.tanh(u) / u) / (u * u / 3)
    approx = 1 - 2 * u * u / 5
    t.append(math.log(corr / approx))

r = t[1] / t[0]
f = lambda x: (1 - x) / (1 + x)  # net/gross as a function of r
d1 = -2 / (1 + r) ** 2           # f'(r)
d2 = 4 / (1 + r) ** 3            # f''(r)
d4 = 48 / (1 + r) ** 5           # f''''(r)
d6 = 1440 / (1 + r) ** 7         # f^(6)(r) = 2*6!/(1+r)^7
h = 0.01

# Taylor (6020): |f(r-h)-f(r)| - |f(r+h)-f(r)|
#   = f''h^2 + f''''h^4/12 + f^(6)h^6/360 + O(h^8)
# This item: each term's share of the measured asymmetry.
each_second_pp = 0.5 * d2 * h**2 * 100
both_second_pp = d2 * h**2 * 100
asymmetry_pp = (abs(f(r - h) - f(r)) - abs(f(r + h) - f(r))) * 100
residual_pp = asymmetry_pp - both_second_pp
fourth_pp = d4 * h**4 / 12 * 100
sixth_pp = d6 * h**6 / 360 * 100

each_share = each_second_pp / asymmetry_pp
both_share = both_second_pp / asymmetry_pp
fourth_share = fourth_pp / asymmetry_pp
residual_share = residual_pp / asymmetry_pp
sixth_share = sixth_pp / asymmetry_pp
remainder_pp = asymmetry_pp - both_second_pp - fourth_pp - sixth_pp

assert abs(r - 0.458297) < 1e-6
assert abs(f(r) * 100 - 37.146250) < 1e-6
assert abs(d1 - (-0.940455)) < 1e-6
assert abs(d2 - 1.289798) < 1e-6
assert abs(each_second_pp - 0.006449) < 1e-6
assert abs(both_second_pp - 0.012898) < 1e-6
assert abs(asymmetry_pp - 0.012899) < 1e-6
assert abs(residual_pp - 0.000000607) < 1e-9
assert abs(d4 - 7.277981) < 1e-6
assert abs(fourth_pp - 0.000000606) < 1e-9
assert abs(d6 - 102.669175) < 1e-6
assert abs(sixth_pp - 2.851922e-11) < 1e-15
# Shares (6025 core): second-order dominates, fourth-order is the residual.
assert abs(each_share * 100 - 49.997649) < 1e-6
assert abs(both_share * 100 - 99.995298) < 1e-6
assert abs(fourth_share * 100 - 0.004702) < 1e-6
assert abs(residual_share * 100 - 0.004702) < 1e-6
assert abs(sixth_share * 100 - 0.000000221) < 1e-9
assert abs((both_share + fourth_share + sixth_share) - 1.0) < 1e-12
assert abs(remainder_pp) < 1e-15

print(f"r={r:.6f} net_over_gross={f(r):.6%} deriv={d1:.6f} second_deriv={d2:.6f}")
print(f"h={h} each_side_second_order_pp={each_second_pp:.6f} both_sides_pp={both_second_pp:.6f}")
print(f"asymmetry_pp={asymmetry_pp:.6f} residual_pp={residual_pp:.9f}")
print(f"fourth_deriv={d4:.6f} fourth_order_pp={fourth_pp:.9f} sixth_order_pp={sixth_pp:.12f}")
print(f"each_side_share={each_share:.6%} both_second_share={both_share:.6%}")
print(f"fourth_share={fourth_share:.6%} residual_share={residual_share:.6%} sixth_share={sixth_share:.9%}")
print(f"shares_sum={(both_share + fourth_share + sixth_share):.9%} remainder_pp={remainder_pp:.3e}")
print("formal_pass=0")
