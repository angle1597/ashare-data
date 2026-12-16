#!/usr/bin/env python3
"""5517 632余5删一跌破构成审计(续5512,只审计不改冻结,formal_pass=0):
5512两组余5(删sz000035/删sz002367)任删一笔余正(第16/17/18笔)临界全跌破
冻结0.5%档,本项逐笔拆这6个跌破情形的构成。
口径同5512:F(c)=sum_i log(1+f_i*(r_i-c)),临界c*为F(c*)=0机械二分根;
clin=F(0)/S(0),S(c)=sum f_i/(1+f_i*(r_i-c)),曲率=c*-clin。
新分解(恒等式,非规则):
(1)@0.5%桥:F4(0.5%)=F5(0.5%)-net_k(0.5%),被删笔净log对余5@0.5%余量的
   消耗倍数net_k/F5(0.5%);跌破缺口=-F4(0.5%)=net_k-F5(0.5%)。
   保留份额=F5(0.5%)/net_k:被删笔@0.5%净log只许保留该份额才恰守0.5%档。
(2)临界跌幅桥:crit4-crit5=(clin4-clin5)+(curv4-curv5);
   clin4-clin5=-g_k/S4(0) [分子:移走毛log] + F5(0)*a_k(0)/(S4(0)*S5(0))
   [分母:斜率池缩小对正净毛log的放大]。
(3)余4构成:正池(余2正)/负池(1大回吐)/零毛1笔的毛log、抵消比、净/绝对、
   HHI/有效笔数、余正集中度;@crit4逐笔净log/拖累/斜率权重;@0.5%逐笔净log。
(4)修复缺口:守0.5%档需补毛log=-F4(0.5%)(@0.5%口径),占余4正池比、
   等价统一r上抬约-F4(0.5%)/S4(0.5%)(一阶),与0.5%-crit4对照。
删笔为事后机械审计,非删笔/择笔规则/过滤/救活,不改冻结。
数据:6笔f/r高精度值沿5512(源冻结脚本~/workspace/18w-work/
632_bidincseq_lowcold.py build(5)事件表逐笔唯一匹配,沿5507);
与5512锚点断言核对:crit5 +0.543666%/+0.510302%、F5@0.5% +0.002079/+0.000489、
6个crit4/F4@0.5%(容差1e-7临界/1e-6 log,锚点为5512六位小数打印值);
不新增数据,经济量未重跑标未核实(见report)。"""
import math

# step, 入场日, 代码, f(整手仓位), 毛r(持5日) —— 沿5512
T = [
    (15, "2024-08-27", "sz000035", 0.9798, -0.028169014084507116),
    (16, "2025-03-13", "sh603619", 0.8960, +0.030691964285714190),
    (17, "2025-04-09", "sz002061", 0.9698, +0.016085790884718510),
    (18, "2025-04-22", "sh600720", 0.9372, +0.010243277848911658),
    (20, "2026-06-16", "sz002096", 0.9630, +0.000000000000000000),
    (22, "2026-11-20", "sz002367", 0.9920, -0.026209677419354870),
]
ALL = list(range(6))
POS = [1, 2, 3]  # 余正三笔 第16/17/18
# 5512锚点(六位小数打印值)
ANCH_CRIT5 = {15: +0.00543666, 22: +0.00510302}
ANCH_F5_05 = {15: +0.002079, 22: +0.000489}
ANCH_CRIT4 = {  # (先删步, 再删余正步) -> crit4
    (15, 16): -0.00033907, (15, 17): +0.00273033, (15, 18): +0.00426193,
    (22, 16): -0.00076686, (22, 17): +0.00230325, (22, 18): +0.00384287,
}
ANCH_F4_05 = {
    (15, 16): -0.020680, (15, 17): -0.008615, (15, 18): -0.002823,
    (22, 16): -0.022270, (22, 17): -0.010204, (22, 18): -0.004413,
}
ANCH_F4_0 = {
    (15, 16): -0.001310, (15, 17): +0.010339, (15, 18): +0.016264,
    (22, 16): -0.002954, (22, 17): +0.008695, (22, 18): +0.014620,
}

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

for j in (0, 5):  # 组A删第15笔sz000035 / 组B删第22笔sz002367
    step_j, sym_j = T[j][0], T[j][2]
    idx5 = [i for i in ALL if i != j]
    c5 = solve_crit(idx5); F50, S50 = F(0.0, idx5), S(0.0, idx5)
    clin5 = F50 / S50; curv5 = c5 - clin5; F5_05 = F(0.005, idx5)
    pos5 = sum(gross_i(i) for i in idx5 if gross_i(i) > 0)
    assert abs(c5 - ANCH_CRIT5[step_j]) < 1e-7, (step_j, c5)
    assert abs(F5_05 - ANCH_F5_05[step_j]) < 1e-6, (step_j, F5_05)
    assert c5 > 0.005 and F5_05 > 0  # 余5守档前提
    print(f"GROUP5 drop_step={step_j} {sym_j} crit5={c5:.6%} clin5={clin5:.6%} "
          f"curv5={curv5:+.6%} margin_over_0.5pct={c5-0.005:+.6%} "
          f"F5_at_0={F50:+.6f} F5_at_0.5pct={F5_05:+.6f} pos_pool5={pos5:+.6f} "
          f"S5_at_0={S50:.6f}")
    for k in POS:  # 任删一笔余正
        step_k, sym_k = T[k][0], T[k][2]
        idx4 = [i for i in idx5 if i != k]
        c4 = solve_crit(idx4); F40, S40 = F(0.0, idx4), S(0.0, idx4)
        clin4 = F40 / S40; curv4 = c4 - clin4
        F4_05 = F(0.005, idx4); Sc4 = S(c4, idx4)
        gk = gross_i(k); netk05 = net_i(k, 0.005)
        # 锚点与跌破判定
        assert abs(c4 - ANCH_CRIT4[(step_j, step_k)]) < 1e-7, (step_j, step_k, c4)
        assert abs(F4_05 - ANCH_F4_05[(step_j, step_k)]) < 1e-6
        assert abs(F40 - ANCH_F4_0[(step_j, step_k)]) < 1e-6
        assert c4 < 0.005 and F4_05 < 0, (step_j, step_k)  # 任删余正必跌破
        # 恒等式(1)@0.5%桥
        assert abs(F4_05 - (F5_05 - netk05)) < 1e-15
        gap05 = -F4_05
        assert abs(gap05 - (netk05 - F5_05)) < 1e-15
        consume = netk05 / F5_05            # 消耗余量倍数
        retain = F5_05 / netk05             # 恰守档可保留份额
        # 恒等式(2)临界跌幅桥
        num_eff = -gk / S40
        den_eff = F50 * a_i(k, 0.0) / (S40 * S50)
        assert abs((clin4 - clin5) - (num_eff + den_eff)) < 1e-15
        assert abs((c4 - c5) - ((clin4 - clin5) + (curv4 - curv5))) < 1e-15
        # 余4构成
        pos4 = sum(gross_i(i) for i in idx4 if gross_i(i) > 0)
        neg4 = sum(gross_i(i) for i in idx4 if gross_i(i) < 0)
        abs4 = sum(abs(gross_i(i)) for i in idx4)
        assert abs(pos4 + neg4 - F40) < 1e-15
        assert abs(pos4 - (pos5 - gk)) < 1e-15
        hhi4 = sum((abs(gross_i(i)) / abs4) ** 2 for i in idx4)
        rem_pos = [i for i in idx4 if gross_i(i) > 0]
        max_pos_share = max(gross_i(i) for i in rem_pos) / pos4
        # @crit4恒等式
        assert abs(sum(net_i(i, c4) for i in idx4)) < 1e-12
        assert abs(sum(net_i(i, c4) - gross_i(i) for i in idx4) + F40) < 1e-12
        assert abs(sum(a_i(i, c4) / Sc4 for i in idx4) - 1.0) < 1e-12
        assert abs(sum(net_i(i, 0.005) for i in idx4) - F4_05) < 1e-15
        print(f"DROP_POS drop_step={step_j} drop_pos_step={step_k} {sym_k} "
              f"gross_log_dropped={gk:+.6f} share_of_pos5={gk/pos5:.4f} "
              f"net_dropped_at_0.5pct={netk05:+.6f} "
              f"crit4={c4:.6%} crit4_minus_0.5pct={c4-0.005:+.6%} "
              f"crit4_minus_crit5={c4-c5:+.6%} clin4={clin4:.6%} curv4={curv4:+.6%} "
              f"F4_at_0={F40:+.6f} " +
              " ".join(f"F4@{c:.2%}={F(c,idx4):+.6f}" for c in (0.0025, 0.005, 0.01)))
        print(f"BRIDGE05 drop_step={step_j} drop_pos_step={step_k} "
              f"F5_at_0.5pct_margin={F5_05:+.6f} net_dropped_at_0.5pct={netk05:+.6f} "
              f"F4_at_0.5pct={F4_05:+.6f} gap_to_0.5pct={gap05:+.6f} "
              f"margin_consumed_x={consume:.4f} retain_share_to_hold_0.5pct={retain:.4f} "
              f"gap_share_of_net_dropped={gap05/netk05:.4f} "
              f"gap_share_of_pos4={gap05/pos4:.4f} "
              f"equiv_uniform_r_uplift_1st={gap05/S(0.005,idx4):+.6%} "
              f"shortfall_0.5pct_minus_crit4={0.005-c4:+.6%} S4_at_0.5pct={S(0.005,idx4):.6f}")
        print(f"BRIDGECRIT drop_step={step_j} drop_pos_step={step_k} "
              f"d_crit={c4-c5:+.6%} d_clin={clin4-clin5:+.6%} "
              f"numerator_effect_-gk_over_S4={num_eff:+.6%} "
              f"denominator_effect={den_eff:+.6%} d_curvature={curv4-curv5:+.6%} "
              f"lin_contrib_dropped_in5={gk/S50:+.6%}")
        print(f"POOL4 drop_step={step_j} drop_pos_step={step_k} "
              f"pos4={pos4:+.6f} neg4={neg4:+.6f} net4={F40:+.6f} abs4={abs4:.6f} "
              f"neg_offset_ratio_of_pos4={abs(neg4)/pos4:.4f} "
              f"net_share_of_abs4={F40/abs4:+.4f} hhi4={hhi4:.4f} eff_n4={1/hhi4:.4f} "
              f"rem_pos_max_share={max_pos_share:.4f} "
              f"pos_net_at_crit4={sum(net_i(i,c4) for i in idx4 if net_i(i,c4)>0):+.6f} "
              f"neg_net_at_crit4={sum(net_i(i,c4) for i in idx4 if net_i(i,c4)<0):+.6f} "
              f"drag_total_at_crit4={-F40:+.6f}")
        for i in idx4:
            g = gross_i(i)
            print(f"TRADE4 drop_step={step_j} drop_pos_step={step_k} step={T[i][0]} "
                  f"{T[i][1]} {T[i][2]} f={T[i][3]:.4f} gross_r={T[i][4]:+.6%} "
                  f"gross_log={g:+.6f} share_of_abs4={abs(g)/abs4:.4f} "
                  f"lin_crit_contrib4={g/S40:+.6%} net_log_at_crit4={net_i(i,c4):+.6f} "
                  f"drag_at_crit4={net_i(i,c4)-g:+.6f} "
                  f"slope_weight_dc_dr={a_i(i,c4)/Sc4:.4f} "
                  f"net_log_at_0.5pct={net_i(i,0.005):+.6f}")

print("ASSERT5517 crit5=+0.543666%/+0.510302% F5@0.5pct=+0.002079/+0.000489 "
      "crit4_6cases_match_5512 all6_crit4_below_0.5pct F4@0.5pct_all_negative "
      "bridge05_identity bridgecrit_identity pool4_identity net_at_crit4_sum0 "
      "weights_sum1 OK (tol 1e-7 crit / 1e-6 log)")
print("formal_pass=0 audit_only no_filter no_freeze_change no_pass_report")
