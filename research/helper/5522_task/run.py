#!/usr/bin/env python3
"""5522 632余4负池抵消构成审计(续5517,只审计不改冻结,formal_pass=0):
5517六个余4情形(组A删sz000035/组B删sz002367,再删一笔余正)负池抵消正池
61.83%~111.80%,本项逐笔拆抵消构成:负池是单笔大负还是多笔、正池集中度、
抵消>100%与<100%情形对照。口径同5517:gross_log_i=log(1+f_i*r_i),
pos4=sum正gross_log,neg4=sum负gross_log,net4=pos4+neg4,
neg_offset_ratio=|neg4|/pos4。另附@0.5%净log池构成对照(零毛笔在成本下转负)。
数据:6笔f/r高精度值沿5517(源5512/冻结脚本build(5)事件表,本项未重跑、未核实);
锚点为5517_output.txt POOL4行pos4/neg4/net4(六位小数)与
neg_offset_ratio(四位小数),断言容差1e-6 log / 1e-4 ratio(打印舍入)。
删笔为事后机械审计,非删笔/择笔规则/过滤/救活,不改冻结,不报过线。"""
import math

# step, 入场日, 代码, f(整手仓位), 毛r(持5日) —— 沿5517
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
# 5517 POOL4锚点: (先删步, 再删余正步) -> (pos4, neg4, net4, neg_offset_ratio)
ANCH = {
    (15, 16): (+0.025034, -0.026344, -0.001310, 1.0523),
    (15, 17): (+0.036683, -0.026344, +0.010339, 0.7182),
    (15, 18): (+0.042608, -0.026344, +0.016264, 0.6183),
    (22, 16): (+0.025034, -0.027988, -0.002954, 1.1180),
    (22, 17): (+0.036683, -0.027988, +0.008695, 0.7630),
    (22, 18): (+0.042608, -0.027988, +0.014620, 0.6569),
}

def gross_i(i): return math.log(1 + T[i][3] * T[i][4])
def net_i(i, c): return math.log(1 + T[i][3] * (T[i][4] - c))

cases = {}  # (step_j, step_k) -> dict
for j in (0, 5):  # 组A删第15笔sz000035 / 组B删第22笔sz002367
    step_j, sym_j = T[j][0], T[j][2]
    idx5 = [i for i in ALL if i != j]
    for k in POS:  # 任删一笔余正 -> 余4
        step_k, sym_k = T[k][0], T[k][2]
        idx4 = [i for i in idx5 if i != k]
        g = {i: gross_i(i) for i in idx4}
        pos_idx = [i for i in idx4 if g[i] > 0]
        neg_idx = [i for i in idx4 if g[i] < 0]
        zero_idx = [i for i in idx4 if g[i] == 0]
        pos4 = sum(g[i] for i in pos_idx)
        neg4 = sum(g[i] for i in neg_idx)
        net4 = pos4 + neg4
        abs4 = sum(abs(g[i]) for i in idx4)
        ratio = abs(neg4) / pos4
        # 锚点复现(5517 POOL4)
        a_pos, a_neg, a_net, a_ratio = ANCH[(step_j, step_k)]
        assert abs(pos4 - a_pos) < 1e-6, (step_j, step_k, pos4)
        assert abs(neg4 - a_neg) < 1e-6, (step_j, step_k, neg4)
        assert abs(net4 - a_net) < 1e-6, (step_j, step_k, net4)
        assert abs(ratio - a_ratio) < 1e-4, (step_j, step_k, ratio)
        # 构成恒等式与笔数结构
        assert abs(net4 - sum(g.values())) < 1e-15
        assert abs(net4 - pos4 * (1 - ratio)) < 1e-15
        assert (len(pos_idx), len(neg_idx), len(zero_idx)) == (2, 1, 1), \
            (step_j, step_k, len(pos_idx), len(neg_idx), len(zero_idx))
        assert (net4 < 0) == (ratio > 1)  # 抵消>100% <=> 净毛log转负
        # 负池:单笔构成
        neg_big = min(neg_idx, key=lambda i: g[i])
        neg_big_share = abs(g[neg_big]) / abs(neg4)
        assert neg_big_share == 1.0  # 负池恒为单笔,无第二负笔分摊
        # 正池集中度(仅余2正内部)
        pos_sorted = sorted(pos_idx, key=lambda i: -g[i])
        max_pos, min_pos = pos_sorted[0], pos_sorted[-1]
        max_share = g[max_pos] / pos4
        min_share = g[min_pos] / pos4
        hhi_pos = sum((g[i] / pos4) ** 2 for i in pos_idx)
        assert abs(max_share + min_share - 1.0) < 1e-15
        assert 0.5 < max_share < 1.0 and 1.0 < 1 / hhi_pos < 2.0
        # 抵消比乘法分解:|neg|/pos = (|neg|/最大正笔) x (最大正笔/pos)
        neg_over_maxpos = abs(neg4) / g[max_pos]
        assert abs(ratio - neg_over_maxpos * max_share) < 1e-15
        # 逐正笔覆盖:每笔正笔单独能覆盖负池的份额 g_i/|neg|
        cover = {i: g[i] / abs(neg4) for i in pos_idx}
        assert abs(sum(cover.values()) - 1 / ratio) < 1e-15
        n_pos_beats_neg = sum(1 for i in pos_idx if g[i] > abs(neg4))
        # 毛层面归零门槛(机械):正池须放大ratio倍 / 负池须缩到1/ratio
        pos_scale_to_zero = ratio
        neg_scale_to_zero = 1 / ratio
        cushion_share_of_pos = net4 / pos4          # =1-ratio,可正可负
        cushion_share_of_neg = net4 / abs(neg4)     # =1/ratio-1
        assert abs(cushion_share_of_pos - (1 - ratio)) < 1e-15
        assert abs(cushion_share_of_neg - (1 / ratio - 1)) < 1e-15
        # @0.5%净log池对照:零毛笔转负,负池变2笔
        n05 = {i: net_i(i, 0.005) for i in idx4}
        pos05_idx = [i for i in idx4 if n05[i] > 0]
        neg05_idx = [i for i in idx4 if n05[i] < 0]
        pos05 = sum(n05[i] for i in pos05_idx)
        neg05 = sum(n05[i] for i in neg05_idx)
        ratio05 = abs(neg05) / pos05
        assert (len(pos05_idx), len(neg05_idx)) == (2, 2)
        assert zero_idx[0] in neg05_idx and n05[zero_idx[0]] < 0
        assert abs(pos05 + neg05 - sum(n05.values())) < 1e-15
        assert ratio05 > 1 and pos05 + neg05 < 0  # 6情形@0.5%全跌破(沿5517)
        neg05_big_share = max(abs(n05[i]) for i in neg05_idx) / abs(neg05)
        zero_share_neg05 = abs(n05[zero_idx[0]]) / abs(neg05)
        cases[(step_j, step_k)] = dict(
            idx4=idx4, g=g, pos4=pos4, neg4=neg4, net4=net4, ratio=ratio,
            max_share=max_share, hhi_pos=hhi_pos, ratio05=ratio05)
        print(f"CASE5522 drop_step={step_j}({sym_j}) drop_pos_step={step_k}({sym_k}) "
              f"pos4={pos4:+.6f} neg4={neg4:+.6f} net4={net4:+.6f} abs4={abs4:.6f} "
              f"neg_offset_ratio={ratio:.4f} ({ratio:.2%}) "
              f"over100={'YES' if ratio > 1 else 'no'} "
              f"n_pos={len(pos_idx)} n_neg={len(neg_idx)} n_zero={len(zero_idx)}")
        print(f"NEGPOOL drop_step={step_j} drop_pos_step={step_k} "
              f"neg_trade=step{T[neg_big][0]} {T[neg_big][1]} {T[neg_big][2]} "
              f"gross_log={g[neg_big]:+.6f} share_of_neg4={neg_big_share:.4f} "
              f"second_neg=none share_of_abs4={abs(g[neg_big])/abs4:.4f} "
              f"neg_over_max_pos={neg_over_maxpos:.4f} "
              f"neg_over_min_pos={abs(neg4)/g[min_pos]:.4f} "
              f"n_pos_single_beats_neg={n_pos_beats_neg}")
        print(f"POSPOOL drop_step={step_j} drop_pos_step={step_k} "
              f"max_pos=step{T[max_pos][0]} {T[max_pos][2]} gross_log={g[max_pos]:+.6f} "
              f"max_share_of_pos4={max_share:.4f} min_pos=step{T[min_pos][0]} "
              f"{T[min_pos][2]} gross_log={g[min_pos]:+.6f} "
              f"min_share_of_pos4={min_share:.4f} max_over_min={g[max_pos]/g[min_pos]:.4f} "
              f"hhi_pos_only={hhi_pos:.4f} eff_n_pos={1/hhi_pos:.4f} "
              f"cover_neg_by_max={cover[max_pos]:.4f} cover_neg_by_min={cover[min_pos]:.4f} "
              f"cover_sum={sum(cover.values()):.4f}")
        print(f"OFFSET drop_step={step_j} drop_pos_step={step_k} "
              f"ratio={ratio:.4f} decomp_neg_over_maxpos_x_maxshare="
              f"{neg_over_maxpos:.4f}x{max_share:.4f} "
              f"cushion_net_over_pos={cushion_share_of_pos:+.4f} "
              f"cushion_net_over_absneg={cushion_share_of_neg:+.4f} "
              f"pos_scale_to_gross_zero={pos_scale_to_zero:.4f} "
              f"neg_scale_to_gross_zero={neg_scale_to_zero:.4f} "
              f"shortfall_or_cushion_log={net4:+.6f}")
        print(f"COSTPOOL05 drop_step={step_j} drop_pos_step={step_k} "
              f"pos_net05={pos05:+.6f} neg_net05={neg05:+.6f} "
              f"net05={pos05+neg05:+.6f} neg_offset_ratio05={ratio05:.4f} "
              f"n_pos05={len(pos05_idx)} n_neg05={len(neg05_idx)} "
              f"neg05_big_share={neg05_big_share:.4f} "
              f"zero_trade_net05={n05[zero_idx[0]]:+.6f} "
              f"zero_share_of_neg05={zero_share_neg05:.4f}")
        for i in idx4:
            pool = ("pos" if g[i] > 0 else "neg" if g[i] < 0 else "zero")
            share_pool = (g[i] / pos4 if pool == "pos"
                          else abs(g[i]) / abs(neg4) if pool == "neg" else 0.0)
            print(f"TRADE5522 drop_step={step_j} drop_pos_step={step_k} "
                  f"step={T[i][0]} {T[i][1]} {T[i][2]} f={T[i][3]:.4f} "
                  f"gross_r={T[i][4]:+.6%} gross_log={g[i]:+.6f} pool={pool} "
                  f"share_of_own_pool={share_pool:.4f} "
                  f"share_of_abs4={abs(g[i])/abs4:.4f} "
                  f"net_log_at_0.5pct={n05[i]:+.6f}")

# ---- 六情形汇总与对照断言 ----
ratios = [c["ratio"] for c in cases.values()]
assert round(min(ratios), 4) == 0.6183 and round(max(ratios), 4) == 1.1180
over = [k for k, c in cases.items() if c["ratio"] > 1]
under = [k for k, c in cases.items() if c["ratio"] < 1]
assert sorted(over) == [(15, 16), (22, 16)]  # >100%恰为两组删sh603619
assert len(under) == 4 and all(cases[k]["net4"] > 0 for k in under)
assert all(cases[k]["net4"] < 0 for k in over)
# 同删一余正:两组正池相同,抵消比差全部来自负池差(sz000035比sz002367负0.001644)
for step_k in (16, 17, 18):
    a, b = cases[(15, step_k)], cases[(22, step_k)]
    assert abs(a["pos4"] - b["pos4"]) < 1e-15
    assert abs((abs(b["neg4"]) - abs(a["neg4"])) - 0.001644) < 1e-6
    assert abs((b["ratio"] - a["ratio"])
               - (abs(b["neg4"]) - abs(a["neg4"])) / a["pos4"]) < 1e-15
    print(f"ABDIFF drop_pos_step={step_k} pos4_common={a['pos4']:+.6f} "
          f"neg4_A={a['neg4']:+.6f} neg4_B={b['neg4']:+.6f} "
          f"absneg_diff_B_minus_A={abs(b['neg4'])-abs(a['neg4']):+.6f} "
          f"ratio_A={a['ratio']:.4f} ratio_B={b['ratio']:.4f} "
          f"ratio_diff_pp={(b['ratio']-a['ratio'])*100:+.4f}pp")
# 同组内:删的余正越大,余正池越小,抵消比单调升
for step_j in (15, 22):
    r16, r17, r18 = (cases[(step_j, k)]["ratio"] for k in (16, 17, 18))
    assert r16 > r17 > r18
    print(f"MONOTONE drop_step={step_j} ratio_drop16={r16:.4f} "
          f"ratio_drop17={r17:.4f} ratio_drop18={r18:.4f} strictly_decreasing=YES")
print(f"SUMMARY5522 n_cases=6 neg_offset_ratio_min={min(ratios):.4f} "
      f"max={max(ratios):.4f} range_pp={(max(ratios)-min(ratios))*100:.2f}pp "
      f"over100_cases={len(over)} {sorted(over)} under100_cases={len(under)} "
      f"neg_pool_single_trade_all6=YES pos2_neg1_zero1_all6=YES "
      f"max_share_of_pos4_range={min(c['max_share'] for c in cases.values()):.4f}"
      f"~{max(c['max_share'] for c in cases.values()):.4f} "
      f"eff_n_pos_range={min(1/c['hhi_pos'] for c in cases.values()):.4f}"
      f"~{max(1/c['hhi_pos'] for c in cases.values()):.4f} "
      f"ratio05_range={min(c['ratio05'] for c in cases.values()):.4f}"
      f"~{max(c['ratio05'] for c in cases.values()):.4f}")
print("ASSERT5522 pos4_neg4_net4_6cases_match_5517_POOL4 ratio_range_0.6183~1.1180 "
      "pos2_neg1_zero1_all6 neg_single_share1.0 over100_eq_drop_sh603619_both_groups "
      "net_sign_eq_ratio_vs_1 ratio_decomp_identity cover_sum_eq_inv_ratio "
      "AB_ratio_diff_eq_negdiff_over_pos4 monotone_by_dropped_pos "
      "cost05_pos2_neg2_ratio05_gt1_all6 OK (tol 1e-6 log / 1e-4 ratio)")
print("formal_pass=0 audit_only no_filter no_freeze_change no_pass_report")
