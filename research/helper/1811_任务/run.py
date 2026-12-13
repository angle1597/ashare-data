#!/usr/bin/env python3
"""1811 gate不在场定价: 关门日现金(0)相对等权 / 候选篮子两口径逐年定价与分歧.

只从已交付报告转录数字复算, 不重跑引擎、不调gate、不扫阈值、不报过线.
来源:
 - 1796 (helper-1807-1213/1796_task/report.md+output.txt):
   (B)逐年会计 gate空仓项(log点中位)与gate现金日; (C2/BASKET1796)信号日篮子
   前瞻10日: 篮子log均值/等权前瞻log均值/超额均值, 按gate开/关分年.
 - 1801 (helper-1807-1213/1801_task): 逐年配对差中位/等权log/gate开占比/天数.
 - 1806 (helper-1827-1213/1806_任务): 前5正月关门日等权log合计、候选篮子
   (当日口径 log1p(mean Rc)逐日求和)关门日合计、配对差.
两篮子定义不同, 不可混: 1796=信号日后10日等权平均个股log收益(窗重叠);
1806=当日可交易候选等权log1p(mean Rc)逐日和(日频再平衡无成本).
定价恒等式: 现金vs篮子 = -篮子 = (-等权) - 超额, 即 现金vs等权 - 选股超额.
推不出的逐年量(全部关门日等权log和、1806当日篮子逐年和)标未核实, 不编.
"""
# ---- 转录: 1796(B) gate空仓项 / gate现金日 / 持仓日; 1801逐年 ----
YEARS = [2021, 2022, 2023, 2024, 2025, 2026]
gate_cash_term = {2021: -0.0763, 2022: 0.0210, 2023: -0.0150,
                  2024: 0.1930, 2025: -0.0614, 2026: 0.1382}   # 1796(B), 全段0.1996
gate_cash_days = {2021: 61, 2022: 56, 2023: 81, 2024: 79, 2025: 33, 2026: 91}  # 全段401
ew_log_year = {2021: 0.2261, 2022: -0.0572, 2023: 0.0274,
               2024: 0.0165, 2025: 0.2669, 2026: -0.1699}       # 1796(B)/1801
paired_med = {2021: -0.6636, 2022: -0.1461, 2023: -0.1233,
              2024: 0.4994, 2025: -0.0104, 2026: 0.3226}        # 1801/1796(A)
ndays = {2021: 243, 2022: 242, 2023: 242, 2024: 242, 2025: 243, 2026: 219}  # 1801
gate_open_share = {2021: 0.6914, 2022: 0.5785, 2023: 0.4669,
                   2024: 0.4917, 2025: 0.7325, 2026: 0.4521}    # 1801
# ---- 转录: 1796 BASKET 前瞻10日 (n, basket_fwd10_mean, ew_fwd10_mean, excess_mean) ----
basket_closed = {2021: (42, 0.0334, 0.0130, 0.0203), 2022: (81, 0.0254, 0.0103, 0.0151),
                 2023: (111, 0.0070, -0.0036, 0.0106), 2024: (103, -0.0117, -0.0118, 0.0001),
                 2025: (58, 0.0203, 0.0145, 0.0058), 2026: (80, -0.0167, -0.0175, 0.0008),
                 "ALL": (475, 0.0061, -0.0017, 0.0077)}
basket_open = {2021: (122, 0.0072, 0.0101, -0.0029), 2022: (131, 0.0058, 0.0000, 0.0058),
               2023: (109, 0.0114, 0.0026, 0.0089), 2024: (105, 0.0043, 0.0021, 0.0022),
               2025: (175, 0.0261, 0.0134, 0.0128), 2026: (94, 0.0100, -0.0021, 0.0121),
               "ALL": (736, 0.0120, 0.0053, 0.0068)}
# ---- 转录: 1806 前5正月 (月, 天数, 开门日, 关门日等权log, 关门日篮子log当日口径,
#      篮子覆盖日数basket_n, 配对中位) ----
top5 = [("2022-04", 19, 4, -0.1335, -0.2258, 10, 0.2517),
        ("2026-06", 21, 0, -0.0820, -0.1139, 16, 0.2235),
        ("2024-01", 22, 4, -0.1535, 0.1494, 15, 0.2190),
        ("2024-02", 15, 5, 0.0126, -0.0500, 1, 0.1493),
        ("2024-06", 19, 0, -0.1020, -0.1204, 19, 0.1468)]

checks = []
def chk(name, cond):
    checks.append((name, bool(cond)))
    print(f"CHECK1811 {name}={bool(cond)}")

print("FUNNEL1811 trials=0_param_search cells=transcribed_recalc_only "
      "src=1796B+1796C2+1801year+1806top5 descriptive_no_gate_tuning")

# (A) 口径一: 现金 vs 等权 (会计口径, gate现金日实现收益)
print("== A cash_vs_EW accounting (1796B gate空仓项 = 现金0 - 等权, 仅gate现金日) ==")
tot_term = sum(gate_cash_term.values()); tot_days = sum(gate_cash_days.values())
for y in YEARS:
    closed_days = ndays[y] - round(ndays[y] * gate_open_share[y])
    print(f"PRICE1811_A {y} ndays={ndays[y]} gate_open_share={gate_open_share[y]:.4f} "
          f"closed_days_derived={closed_days} gate_cash_days={gate_cash_days[y]} "
          f"cash_vs_EW_sum={gate_cash_term[y]:+.4f} per_cash_day={gate_cash_term[y]/gate_cash_days[y]:+.6f} "
          f"implied_EW_log_on_cash_days={-gate_cash_term[y]:+.4f} ew_log_year={ew_log_year[y]:+.4f} "
          f"paired_med_ref={paired_med[y]:+.4f} all_closed_EW_sum=NA_unverified")
print(f"PRICE1811_A ALL gate_cash_days={tot_days} cash_vs_EW_sum={tot_term:+.4f} "
      f"reported1796=+0.1996 per_cash_day={tot_term/tot_days:+.6f}")
chk("A_sum_vs_1796_0.1996_tol2e-4", abs(tot_term - 0.1996) <= 0.0002)
chk("A_cash_days_401", tot_days == 401)
# 容差0.02: 开占比只报4位小数, 乘天数舍入可达~0.012
chk("A_closed_days_integer", all(abs(ndays[y]*gate_open_share[y]
    - round(ndays[y]*gate_open_share[y])) < 0.02 for y in YEARS))
pos_y = [y for y in YEARS if gate_cash_term[y] > 0]
print(f"PRICE1811_A pos_years={pos_y} neg_years={[y for y in YEARS if gate_cash_term[y]<0]} "
      f"pos_sum={sum(gate_cash_term[y] for y in pos_y):+.4f} "
      f"neg_sum={sum(gate_cash_term[y] for y in YEARS if gate_cash_term[y]<0):+.4f}")

# (B) 口径二: 现金 vs 候选篮子 (信号日关门, 前瞻10日, 逐信号均值, 窗重叠不可求和)
print("== B cash_vs_basket signal-day fwd10 (1796C2; per-signal mean, overlap, do NOT sum) ==")
for y in YEARS + ["ALL"]:
    n, b, ew, ex = basket_closed[y]
    no, bo, ewo, exo = basket_open[y]
    print(f"PRICE1811_B {y} closed_signals={n} cash_vs_EW_fwd10={-ew:+.4f} "
          f"minus_excess={ex:+.4f} cash_vs_basket_fwd10={-b:+.4f} "
          f"identity_resid={(-ew-ex)-(-b):+.4f} | open_signals={no} "
          f"open_excess={exo:+.4f} closed_minus_open_excess={ex-exo:+.4f}")
chk("B_identity_tol2e-4_all_years", all(
    abs((-basket_closed[y][2]-basket_closed[y][3]) - (-basket_closed[y][1])) <= 0.0002
    for y in YEARS + ["ALL"]))
chk("B_closed_excess_ALL_0.0077_ge_open_0.0068",
    basket_closed["ALL"][3] == 0.0077 and basket_open["ALL"][3] == 0.0068
    and basket_closed["ALL"][3] >= basket_open["ALL"][3])
chk("B_signal_counts", sum(basket_closed[y][0] for y in YEARS) == 475
    and sum(basket_open[y][0] for y in YEARS) == 736)
flips = [y for y in YEARS if (-basket_closed[y][2]) * (-basket_closed[y][1]) < 0]
print(f"PRICE1811_B sign_flip_years_cashEW_vs_cashBasket={flips} "
      f"ALL_cash_vs_EW={-basket_closed['ALL'][2]:+.4f} ALL_cash_vs_basket={-basket_closed['ALL'][1]:+.4f}")

# (C) 1806前5月: 关门日现金 vs 等权 / vs 当日篮子 (覆盖日数不同, 明示)
print("== C 1806 top5 months closed-day cash pricing (daily basket def, coverage differs) ==")
s_ew = s_bk = s_pair = 0.0; s_closed = 0
for m, nd, op, ew_c, bk_c, bk_n, pair in top5:
    closed = nd - op; s_ew += ew_c; s_bk += bk_c; s_pair += pair; s_closed += closed
    print(f"PRICE1811_C {m} closed_days={closed} cash_vs_EW={-ew_c:+.4f} "
          f"per_closed_day={-ew_c/closed:+.6f} cash_vs_basket_daily={-bk_c:+.4f} "
          f"basket_coverage_days={bk_n} divergence_basket_minus_EW={bk_c-ew_c:+.4f} "
          f"paired_med_ref={pair:+.4f}")
print(f"PRICE1811_C TOP5 closed_days={s_closed} cash_vs_EW_sum={-s_ew:+.4f} "
      f"cash_vs_basket_sum={-s_bk:+.4f} divergence={s_bk-s_ew:+.4f} paired_sum={s_pair:+.4f} "
      f"reported1806_basket_closed=-0.3607")
chk("C_basket_closed_sum_vs_1806", abs(s_bk - (-0.3607)) <= 0.0002)
chk("C_paired_sum_0.9904", abs(s_pair - 0.9904) <= 0.0002)
chk("C_2024_01_sign_flip", top5[2][3] < 0 < top5[2][4])

# (D) 两口径逐年对照 (A实现会计 vs B前瞻信号; 日集/时距不同, 只并列不相减定价)
print("== D yearly side-by-side (A: realized cash days; B: fwd10 closed signals) ==")
for y in YEARS:
    n, b, ew, ex = basket_closed[y]
    print(f"PRICE1811_D {y} A_cash_vs_EW_sum={gate_cash_term[y]:+.4f} "
          f"A_per_day={gate_cash_term[y]/gate_cash_days[y]:+.6f} "
          f"B_cash_vs_EW_fwd10={-ew:+.4f} B_cash_vs_basket_fwd10={-b:+.4f} "
          f"B_excess_forgone={ex:+.4f} paired_med={paired_med[y]:+.4f} "
          f"daily_basket_year_sum=NA_unverified all_closed_EW_sum=NA_unverified")
print("NOTE1811 description only: no gate tuning, no threshold scan, 0 parameter search; "
      "cash=0; A uses gate-cash days only (401d, subset of ~614 closed days, rest unverified); "
      "B fwd10 windows overlap, per-signal means must not be summed/annualized; "
      "1796 basket (fwd10) != 1806 basket (same-day), coverage days differ in C "
      "(2024-02 basket_n=1); medians across seeds do not add; pseudo-OOS, true OOS "
      "from 2026-12-14 unverified; no split-half, no passing verdict (292).")
print(f"CHECKS1811 {sum(c for _, c in checks)}/{len(checks)} passed")
assert all(c for _, c in checks)
