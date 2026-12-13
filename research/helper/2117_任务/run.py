#!/usr/bin/env python3
"""2117 纸面改执行对账预注册:二项比例样本量+交易日换算+Wilson判停决策表。
只算规划数字,不判收益显著性、不报过线。频率源于2113/2085(见report注明)。
"""
import math

Z = 1.96  # 95%正态近似(规划用;报告区间用Wilson)

def n_binom(p, E):
    return math.ceil(Z**2 * p * (1 - p) / E**2)

def wilson(k, n, z=Z):
    if n == 0:
        return (0.0, 1.0)
    ph = k / n
    d = 1 + z**2 / n
    c = (ph + z**2 / (2 * n)) / d
    h = z * math.sqrt(ph * (1 - ph) / n + z**2 / (4 * n**2)) / d
    return (max(0.0, c - h), min(1.0, c + h))

# 信号频率(笔/交易日):2113历史排程2021-01-04..2026-11-30共1431日
LEGS = [
    ("62cold_entry", 98 / 1431, "2113:98笔/种子/1431日"),
    ("W4_sequential", 150 / 1431, "2113:150笔/种子/1431日(单票顺序)"),
    ("W4_band_all", 247 / 1431, "2113:band全信号247/1431日(同日多只相关)"),
    ("PANIC_entry", 120 / 1431, "2113:120入场/1431日(41入场日同日多笔相关)"),
    ("formal0932", 1.0, "每日09:32一票规则假设;2085实测仅1笔,频率未核实"),
]

print("TRIALS2117 trials=1 preregistration_only no_return_significance no_pass_claim")
print("FORMULA n=ceil(1.96^2*p*(1-p)/E^2) normal_approx_planning; reporting_interval=Wilson95")
print("\n[SAMPLE_SIZE binomial proportion]")
for p in (0.5, 0.8, 0.9, 0.95):
    row = " ".join(f"E={E:.2f}:n={n_binom(p, E)}" for E in (0.15, 0.10, 0.05))
    print(f"p={p:.2f} {row}")
print("PRIMARY worst_case_p0.5: +-10pp n=97 (judgment), +-5pp n=385 (extended), +-15pp n=43 (early_look)")
print("EXPECTED_p0.9: +-10pp n=35, +-5pp n=139 (only if true rate near 0.9; not assumed for judgment gate)")

print("\n[TRADING_DAYS = n / freq_per_day; years=days/242 assumption]")
for name, f, src in LEGS:
    cells = " ".join(
        f"n{n}:{n/f:.1f}d/{n/f/242:.2f}y" for n in (35, 43, 97, 139, 385))
    print(f"{name} freq={f:.6f}/day src={src} {cells}")
print("NOTE clustered legs (W4_band_all/PANIC same-day multiples) effective_n<nominal; days are lower bounds, design effect unverified")
print("NOTE 62 exit legs lag entry by hold10; entry-signal n is primary unit, exit fill tracked as separate stratum")

print("\n[WILSON DECISION TABLE at preset milestones only: 30/43/97/385]")
print("stop_if Wilson95 upper < threshold; execution_ok_if Wilson95 lower >= threshold; else inconclusive_continue")
for thr in (0.90, 0.95):
    for n in (30, 43, 97, 385):
        stop_max = max([k for k in range(n + 1) if wilson(k, n)[1] < thr], default=-1)
        ok_min = min([k for k in range(n + 1) if wilson(k, n)[0] >= thr], default=None)
        print(f"thr={thr:.2f} n={n} stop_if_success<={stop_max} ({stop_max/n:.3f}) "
              f"ok_if_success>={ok_min} ({(ok_min/n if ok_min is not None else float('nan')):.3f})")

print("\n[SLIPPAGE companion: exceedance rate P(single_side_slippage>0.15%) is binomial]")
print("median>0.15% <=> exceedance>50% approx; estimating exceedance +-10pp worst-case n=97 valid legs, +-5pp n=385")
print("1665 gate retained: judgment at >=30 valid legs and buy>=10 and sell>=10, median>0.15% downgrade; 30-leg median is coarse, exceedance CI reported alongside")

# ---- checks ----
checks = []
def chk(name, cond):
    checks.append((name, bool(cond)))
    print(f"CHECK {name} {'PASS' if cond else 'FAIL'}")

chk("n_worst_10pp_97", n_binom(0.5, 0.10) == 97)
chk("n_worst_5pp_385", n_binom(0.5, 0.05) == 385)
chk("n_worst_15pp_43", n_binom(0.5, 0.15) == 43)
chk("n_p09_10pp_35", n_binom(0.9, 0.10) == 35)
chk("n_p09_5pp_139", n_binom(0.9, 0.05) == 139)
chk("days_62_n97_1416", abs(97 / (98 / 1431) - 1416.4) < 0.1)
chk("days_W4band_n97_562", abs(97 / (247 / 1431) - 562.0) < 0.1)
chk("days_panic_n385_4591", abs(385 / (120 / 1431) - 4591.1) < 0.1)
chk("wilson_bounds_ordered", all(0.0 <= wilson(k, 97)[0] <= wilson(k, 97)[1] <= 1.0 for k in range(98)))
chk("wilson_narrower_at_385", (wilson(347, 385)[1] - wilson(347, 385)[0]) < (wilson(87, 97)[1] - wilson(87, 97)[0]))
chk("stop_region_below_ok_region", all(
    max([k for k in range(n + 1) if wilson(k, n)[1] < 0.90], default=-1) <
    min([k for k in range(n + 1) if wilson(k, n)[0] >= 0.90], default=n + 1)
    for n in (30, 43, 97, 385)))
chk("freq_order_band_gt_seq", 247 / 1431 > 150 / 1431 > 98 / 1431)
npass = sum(c for _, c in checks)
print(f"\nCHECKS {npass}/{len(checks)}")
assert npass == len(checks)
print("SUM2117 primary_n97_pm10pp extended_n385_pm5pp days62=1416/5622 W4band=562/2231 panic=1157/4591 formal0932=97/385 no_return_test no_pass")
