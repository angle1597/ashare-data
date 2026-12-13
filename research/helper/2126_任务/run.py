#!/usr/bin/env python3
"""HELPER 2126: 62仓位两难裁定一页 (满仓/上限f=0.3225/停腿影子).

只汇总 2118/2121/2119 已报数字做风险-终值对照, 不跑新回测、不扫参、
不改规则、不报过线。常数逐字抄自三份 report.md (源 output.txt), 本脚本
只做派生算术并自检与原报告一致。trials=0 个新策略比较。

选项定义 (跑前写死):
 A 满仓: 纸面 f=1.0 单票 (2118/2121 FULL f=1)。
 B 上限: 纸面 f=0.3225 余现金 (2121 FULL f=0.3225; 已分半降级观察)。
 C 停腿影子: 纸面权重 0 (现金, 利息未核实按 0), 影子按 A 原规则记录
    不下单; 影子终值=A 数字, 仅信息量。注意 != 2119 门控停腿月权重0
    (其余月仍持仓, 62腿终值1.6023/回撤-33.52%), 附注对照防混。
"""
import math

# --- 常数: 2118/2121 FULL (0.5%成本, 30种子, 2021-01-04~2026-11-30) ---
A = dict(term=2.3442, p10=1.1194, p90=4.0664, dd=-0.4215, dd_worst=-0.6058,
         c025=2.9899, c100=1.4380, seg=(1.3698, 1.6807), wt=1.387,
         ew=1.3631, diff_t=0.881)
B = dict(term=1.3847, p10=1.1102, p90=1.7432, dd=-0.1533, dd_worst=-0.2429,
         c025=1.4981, c100=1.1827, seg=(1.1313, 1.2252), wt=1.291,
         ew=1.3631, diff_t=-0.130, f=0.3225)
# 2121 分半 B
BH = dict(odd_term=1.3677, even_term=1.3370, odd_ew=1.3569, even_ew=1.3691,
          odd_dd=-0.1831, even_dd=-0.1469, odd_dd_ratio=0.3894,
          even_dd_ratio=0.3563, odd_ret=0.6261, even_ret=0.6920,
          odd_p1_acct=0.0549, even_p1_acct=0.0678,
          odd_p10=1.1191, even_p10=1.1420, odd_p10_full=1.2187,
          even_p10_full=1.2360, odd_diff_t=-0.183, even_diff_t=-0.235)
# 2118 逐笔/整手/连亏 (满仓口径)
T = dict(win=0.5136, mean=0.0111, p1=-0.1551, p5=-0.0920, worst=-0.2280,
         lot_fill_full=0.9542, lot_buyable_cap=0.9684,
         run4_prob=0.9605, run4_cum=-0.1722, trig20_prob=0.9881)
# 2119 门控停腿 (附注, 非选项C)
G = dict(term62_stop0=1.6023, dd62_stop0=-0.3352,
         combo=(2.2409, 2.6265, 2.9536), combo_dd=(-0.1352, -0.1528, -0.1859))
C = dict(term=1.0, dd=0.0)  # 纸面现金; 影子=A

checks = []
def chk(name, cond):
    checks.append((name, bool(cond)))

# 派生
ret_B = B["term"] / A["term"]                 # 终值保留率 FULL
dd_ratio_B = B["dd"] / A["dd"]
ew_gap_B = B["term"] - B["ew"]; ew_gap_B_rel = B["term"] / B["ew"] - 1
ew_gap_A_rel = A["term"] / A["ew"] - 1
p1_acct_B = B["f"] * abs(T["p1"])             # 全宇宙构造值
worst_acct_B = B["f"] * abs(T["worst"])
run4_acct_B = B["f"] * abs(T["run4_cum"])     # 线性近似, 标注
p90_sacrifice = B["p90"] / A["p90"]
opp_cost_C = A["term"] - C["term"]            # 影子中位机会成本 (信息量)
log_gap_share_B = math.log(B["term"]) / math.log(A["term"])

print("HELPER2126 62仓位两难裁定一页  trials=0新策略比较 不改规则 不报过线")
print(f"A_FULL term={A['term']:.4f} p10={A['p10']:.4f} p90={A['p90']:.4f} "
      f"dd={A['dd']:.4f} dd_worst={A['dd_worst']:.4f} ew={A['ew']:.4f} "
      f"term_vs_ew_rel={ew_gap_A_rel:.4f} diff_t={A['diff_t']:.3f}")
print(f"B_CAP f={B['f']:.4f} term={B['term']:.4f} p10={B['p10']:.4f} "
      f"p90={B['p90']:.4f} dd={B['dd']:.4f} dd_worst={B['dd_worst']:.4f} "
      f"retention={ret_B:.4f} dd_ratio={dd_ratio_B:.4f} "
      f"log_gap_share={log_gap_share_B:.4f} p90_ratio={p90_sacrifice:.4f}")
print(f"B_VS_EW gap={ew_gap_B:+.4f} rel={ew_gap_B_rel:+.4f} diff_t={B['diff_t']:.3f} "
      f"odd_gap={BH['odd_term']-BH['odd_ew']:+.4f} even_gap={BH['even_term']-BH['even_ew']:+.4f}")
print(f"RISK_A p1={T['p1']:.4f} p5={T['p5']:.4f} worst={T['worst']:.4f} "
      f"run4_prob={T['run4_prob']:.4f} run4_cum={T['run4_cum']:.4f} "
      f"trig20_prob={T['trig20_prob']:.4f} lot_fill={T['lot_fill_full']:.4f}")
print(f"RISK_B p1_acct_full={p1_acct_B:.4f} p1_acct_odd={BH['odd_p1_acct']:.4f} "
      f"p1_acct_even={BH['even_p1_acct']:.4f} budget=0.0500 "
      f"worst_acct_full={worst_acct_B:.4f} run4_acct_linear_approx={run4_acct_B:.4f} "
      f"lot_buyable={T['lot_buyable_cap']:.4f}")
print(f"HALVES_B ret_odd={BH['odd_ret']:.4f} ret_even={BH['even_ret']:.4f} "
      f"dd_ratio_odd={BH['odd_dd_ratio']:.4f} dd_ratio_even={BH['even_dd_ratio']:.4f} "
      f"L1=FAIL/FAIL L3=FAIL/FAIL (2121预注册五线, 降级观察)")
print(f"C_SHADOW paper_term={C['term']:.4f} paper_dd={C['dd']:.4f} "
      f"shadow_term_median={A['term']:.4f} opp_cost_median={opp_cost_C:.4f} "
      f"paper_vs_ew_rel={C['term']/A['ew']-1:.4f}")
print(f"NOTE2119_GATED_STOP0_62 term={G['term62_stop0']:.4f} dd={G['dd62_stop0']:.4f} "
      f"(门控停腿月权重0, 非全停影子; 组合三档term={G['combo']} dd={G['combo_dd']})")

chk("B_retention_matches_2121_0.5907", abs(ret_B - 0.5907) < 5e-4)
chk("B_dd_ratio_matches_2121_0.3636", abs(dd_ratio_B - 0.3636) < 5e-4)
chk("B_p1_acct_full_is_budget_0.0500", abs(p1_acct_B - 0.0500) < 5e-4)
chk("B_p1_halves_breach_budget", BH["odd_p1_acct"] > 0.05 and BH["even_p1_acct"] > 0.05)
chk("B_term_approx_ew_within_2pct", abs(ew_gap_B_rel) < 0.02 and B["diff_t"] < 0)
chk("A_term_materially_above_ew", ew_gap_A_rel > 0.5 and A["diff_t"] > 0)
chk("B_p10_not_above_A", B["p10"] < A["p10"] and BH["odd_p10"] < BH["odd_p10_full"]
    and BH["even_p10"] < BH["even_p10_full"])
chk("C_paper_flat_shadow_equals_A", C["term"] == 1.0 and C["dd"] == 0.0)
chk("gated_stop0_distinct_from_C", G["term62_stop0"] != C["term"])

for n, ok in checks:
    print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
npass = sum(ok for _, ok in checks)
print(f"CHECKS2126 {npass}/{len(checks)} PASS")
print("VERDICT2126 材料: A唯一终值显著>等权但回撤-42.15%; "
      "B回撤-15.33%但终值≈等权且分半L1/L3 FAIL降级观察; "
      "C纸面零风险零进展、影子保留信息; 裁定权在用户, 不改规则")
assert npass == len(checks)
