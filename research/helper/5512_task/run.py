#!/usr/bin/env python3
"""5512 632删大负后余5笔构成审计(续5507,只审计不改冻结,formal_pass=0):
删sz000035(第15笔)/sz002367(第22笔)后两组余5笔的毛log/临界成本逐笔构成。
口径同5507/5502:F(c)=sum_i log(1+f_i*(r_i-c)),临界c*为F(c*)=0机械二分根;
余6笔=共同22笔谷后9笔除最大三正笔外第15/16/17/18/20/22笔,均incl=30/30。
本项:对两组余5笔逐笔拆 (1)毛log及正/负池占比 (2)临界成本线性贡献
gross_log_i/S5(0)(求和=clin5=F5(0)/S5(0),与真临界差=曲率) (3)@c5*净log/
成本拖累/斜率权重w_i=a_i(c5*)/S5(c5*)=dc*/dr_i (4)单笔自临界=gross_r
(5)集中度(HHI/有效笔数/抵消比) (6)余5内再删一临界(构成敏感性,非规则)。
删笔为事后机械审计,非删笔规则/过滤/救活,不改冻结。
数据:6笔f/r高精度值沿5507(源冻结脚本~/workspace/18w-work/
632_bidincseq_lowcold.py build(5)事件表逐笔唯一匹配),与5507临界锚点
+0.543666%/+0.510302%断言核对(容差1e-7);不新增数据。"""
import math

# step, 入场日, 代码, f(整手仓位), 毛r(持5日) —— 沿5507
T = [
    (15, "2024-08-27", "sz000035", 0.9798, -0.028169014084507116),
    (16, "2025-03-13", "sh603619", 0.8960, +0.030691964285714190),
    (17, "2025-04-09", "sz002061", 0.9698, +0.016085790884718510),
    (18, "2025-04-22", "sh600720", 0.9372, +0.010243277848911658),
    (20, "2026-06-16", "sz002096", 0.9630, +0.000000000000000000),
    (22, "2026-11-20", "sz002367", 0.9920, -0.026209677419354870),
]
ALL = list(range(6))
ANCH_C6 = -0.00037776
ANCH_CRIT5 = {15: +0.00543666, 22: +0.00510302}   # 5507两翻正临界
ANCH_F5 = {15: +0.025818, 22: +0.024174}          # 5507 F5(0)
ANCH_S5C = {15: 4.761277, 22: 4.748777}           # 5507 S5@c5*

def net_i(i, c): return math.log(1 + T[i][3] * (T[i][4] - c))
def gross_i(i): return net_i(i, 0.0)
def a_i(i, c): return T[i][3] / (1 + T[i][3] * (T[i][4] - c))
def F(c, idx): return sum(net_i(i, c) for i in idx)
def S(c, idx): return sum(a_i(i, c) for i in idx)
def solve_crit(idx, lo=-0.05, hi=0.05):
    assert F(lo, idx) > 0 and F(hi, idx) < 0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if F(mid, idx) > 0: lo = mid
        else: hi = mid
        if hi - lo < 1e-14: break
    return 0.5 * (lo + hi)

c6 = solve_crit(ALL)
assert abs(c6 - ANCH_C6) < 1e-7 and abs(F(c6, ALL)) < 1e-12
print(f"BASE6 crit6={c6:.6%} F_at_0={F(0.0,ALL):+.6f} S_at_0={S(0.0,ALL):.6f} "
      f"F_at_0.5pct={F(0.005,ALL):+.6f}")

for j in (0, 5):  # 删第15笔sz000035 / 第22笔sz002367
    step_j, sym_j = T[j][0], T[j][2]
    idx = [i for i in ALL if i != j]
    c5 = solve_crit(idx); F0, S0 = F(0.0, idx), S(0.0, idx)
    clin5 = F0 / S0; curv = c5 - clin5; Sc = S(c5, idx)
    assert abs(c5 - ANCH_CRIT5[step_j]) < 1e-7, (step_j, c5)
    assert abs(F0 - ANCH_F5[step_j]) < 1e-4 and abs(Sc - ANCH_S5C[step_j]) < 1e-4
    assert abs(F(c5, idx)) < 1e-12
    pos_g = sum(gross_i(i) for i in idx if gross_i(i) > 0)
    neg_g = sum(gross_i(i) for i in idx if gross_i(i) < 0)
    abs_g = sum(abs(gross_i(i)) for i in idx)
    assert abs(pos_g + neg_g - F0) < 1e-15
    hhi = sum((abs(gross_i(i)) / abs_g) ** 2 for i in idx)
    # 逐笔线性临界贡献求和=clin5;@c5净log求和=0;拖累求和=-F0;权重求和=1
    assert abs(sum(gross_i(i) / S0 for i in idx) - clin5) < 1e-15
    assert abs(sum(net_i(i, c5) for i in idx)) < 1e-12
    assert abs(sum(net_i(i, c5) - gross_i(i) for i in idx) + F0) < 1e-12
    assert abs(sum(a_i(i, c5) / Sc for i in idx) - 1.0) < 1e-12
    print(f"GROUP drop_step={step_j} {sym_j} crit5={c5:.6%} clin5={clin5:.6%} "
          f"curvature={curv:+.6%} F5_at_0={F0:+.6f} S5_at_0={S0:.6f} S5_at_crit5={Sc:.6f} "
          f"margin_over_frozen_0.5pct={c5-0.005:+.6%} " +
          " ".join(f"F5@{c:.2%}={F(c,idx):+.6f}" for c in (0.0025, 0.005, 0.01)))
    print(f"POOL drop_step={step_j} pos_gross_log={pos_g:+.6f} neg_gross_log={neg_g:+.6f} "
          f"net_gross_log={F0:+.6f} abs_gross_log={abs_g:.6f} "
          f"neg_offset_ratio_of_pos={abs(neg_g)/pos_g:.4f} net_share_of_abs={F0/abs_g:.4f} "
          f"hhi_abs_gross={hhi:.4f} eff_n={1/hhi:.4f} "
          f"pos_net_at_crit5={sum(net_i(i,c5) for i in idx if net_i(i,c5)>0):+.6f} "
          f"neg_net_at_crit5={sum(net_i(i,c5) for i in idx if net_i(i,c5)<0):+.6f} "
          f"drag_total_at_crit5={-F0:+.6f}")
    for i in idx:
        g = gross_i(i)
        pool_share = (g / pos_g) if g > 0 else (g / neg_g if g < 0 else 0.0)
        print(f"TRADE5 drop_step={step_j} step={T[i][0]} {T[i][1]} {T[i][2]} f={T[i][3]:.4f} "
              f"gross_r_standalone_crit={T[i][4]:+.6%} gross_log={g:+.6f} "
              f"share_of_own_pool={pool_share:.4f} share_of_abs={abs(g)/abs_g:.4f} "
              f"lin_crit_contrib={g/S0:+.6%} net_log_at_crit5={net_i(i,c5):+.6f} "
              f"drag_at_crit5={net_i(i,c5)-g:+.6f} drag_share={(g-net_i(i,c5))/F0:.4f} "
              f"slope_weight_dc_dr={a_i(i,c5)/Sc:.4f} "
              f"net_log_at_0.5pct={net_i(i,0.005):+.6f} drag_at_0.5pct={net_i(i,0.005)-g:+.6f}")
    # 余5内再删一:构成敏感性(机械审计,非规则)
    for k in idx:
        idx4 = [i for i in idx if i != k]
        c4 = solve_crit(idx4)
        print(f"DROP2 drop_step={step_j} drop2_step={T[k][0]} {T[k][2]} "
              f"gross_log_dropped2={gross_i(k):+.6f} F4_at_0={F(0.0,idx4):+.6f} "
              f"crit4={c4:.6%} crit4_minus_crit5={c4-c5:+.6%} "
              f"F4_at_0.5pct={F(0.005,idx4):+.6f}")
    # 剩余大负笔/最大正笔的抵消结构
    big_neg = min(idx, key=gross_i); big_pos = max(idx, key=gross_i)
    print(f"STRUCT drop_step={step_j} remaining_big_neg_step={T[big_neg][0]} {T[big_neg][2]} "
          f"gross_log={gross_i(big_neg):+.6f} offset_share_of_pos={abs(gross_i(big_neg))/pos_g:.4f} "
          f"big_pos_step={T[big_pos][0]} {T[big_pos][2]} gross_log={gross_i(big_pos):+.6f} "
          f"share_of_pos={gross_i(big_pos)/pos_g:.4f} "
          f"big_neg_over_big_pos={abs(gross_i(big_neg))/gross_i(big_pos):.4f} "
          f"zero_trade_drag_at_crit5={net_i(4,c5):+.6f} "
          f"lin_crit_pos_pool={pos_g/S0:+.6%} lin_crit_neg_pool={neg_g/S0:+.6%}")

print("ASSERT5512 crit_drop_sz000035=+0.543666% crit_drop_sz002367=+0.510302% "
      "match_5507 lin_contrib_sum_eq_clin5 net_at_crit5_sum0 drag_sum_eq_-F5 "
      "weights_sum1 OK (tol 1e-7 crit / 1e-4 log)")
print("formal_pass=0 audit_only no_filter no_freeze_change")
