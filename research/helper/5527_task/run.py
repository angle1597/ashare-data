#!/usr/bin/env python3
"""5527 632余4成本档负池构成审计(续5522,只审计不改冻结,formal_pass=0):
5522六个余4情形毛口径抵消比0.6183~1.1180,@0.5%零毛笔sz002096转负
(净log-0.004827)、负池由1笔变2笔、抵消比升至1.0844~2.4280。本项逐笔/
三档(0.25%/0.5%/1%)拆该构成:每档正/负池、零毛笔与大负笔份额、逐笔
成本拖累drag_i(c)=net_i(c)-gross_i、毛->0.5%抵消比增量恒等分解
(负池膨胀项+正池缩水项),及两个机械反事实(剔零毛笔出负池/仅加零毛笔)
判零毛笔是否决定性。口径同5522:net_i(c)=log(1+f_i*(r_i-c)),
pos_c=sum正net,neg_c=sum负net,ratio_c=|neg_c|/pos_c。
数据:6笔f/r高精度值沿5522(源5517/5512,本项未重跑宇宙/事件表、未核实);
锚点为5522 output.txt的CASE5522毛池与COSTPOOL05行(六位/四位小数),
断言容差1e-6 log / 1e-4 ratio。删笔与反事实均为事后机械审计,
非删笔/择笔规则/过滤/救活,不改冻结,不报过线,不扫阈值。"""
import math

# step, 入场日, 代码, f(整手仓位), 毛r(持5日) —— 沿5522
T = [
    (15, "2024-08-27", "sz000035", 0.9798, -0.028169014084507116),
    (16, "2025-03-13", "sh603619", 0.8960, +0.030691964285714190),
    (17, "2025-04-09", "sz002061", 0.9698, +0.016085790884718510),
    (18, "2025-04-22", "sh600720", 0.9372, +0.010243277848911658),
    (20, "2026-06-16", "sz002096", 0.9630, +0.000000000000000000),
    (22, "2026-11-20", "sz002367", 0.9920, -0.026209677419354870),
]
ALL = list(range(6))
POS = [1, 2, 3]          # 余正三笔 第16/17/18
ZERO = 4                 # 零毛笔 第20笔 sz002096
TIERS = [0.0025, 0.005, 0.01]   # 三档成本;毛口径c=0仅作分解参照
# 5522锚点:(先删步,再删余正步)->(pos4,neg4,net4,ratio_gross,
#                                  pos05,neg05,net05,ratio05)
ANCH = {
    (15, 16): (+0.025034, -0.026344, -0.001310, 1.0523,
               +0.015596, -0.036276, -0.020680, 2.3260),
    (15, 17): (+0.036683, -0.026344, +0.010339, 0.7182,
               +0.027661, -0.036276, -0.008615, 1.3114),
    (15, 18): (+0.042608, -0.026344, +0.016264, 0.6183,
               +0.033453, -0.036276, -0.002823, 1.0844),
    (22, 16): (+0.025034, -0.027988, -0.002954, 1.1180,
               +0.015596, -0.037865, -0.022270, 2.4280),
    (22, 17): (+0.036683, -0.027988, +0.008695, 0.7630,
               +0.027661, -0.037865, -0.010204, 1.3689),
    (22, 18): (+0.042608, -0.027988, +0.014620, 0.6569,
               +0.033453, -0.037865, -0.004413, 1.1319),
}

def net_i(i, c): return math.log(1 + T[i][3] * (T[i][4] - c))

def pool(idx, c):
    v = {i: net_i(i, c) for i in idx}
    pos = sum(x for x in v.values() if x > 0)
    neg = sum(x for x in v.values() if x < 0)
    return v, pos, neg, abs(neg) / pos

cases = {}
for j in (0, 5):  # 组A删第15笔sz000035 / 组B删第22笔sz002367
    step_j, sym_j = T[j][0], T[j][2]
    for k in POS:  # 任删一笔余正 -> 余4
        step_k, sym_k = T[k][0], T[k][2]
        idx4 = [i for i in ALL if i not in (j, k)]
        big = [i for i in idx4 if net_i(i, 0) < 0]
        assert len(big) == 1 and ZERO in idx4
        big = big[0]
        tiers = {}
        for c in [0.0] + TIERS:
            v, pos, neg, ratio = pool(idx4, c)
            n_pos = sum(1 for x in v.values() if x > 0)
            n_neg = sum(1 for x in v.values() if x < 0)
            n_zero = sum(1 for x in v.values() if x == 0)
            if c == 0.0:
                assert (n_pos, n_neg, n_zero) == (2, 1, 1)
            else:  # 三档恒2正2负:零毛笔转负,余正两笔仍正(含1%档sh600720)
                assert (n_pos, n_neg, n_zero) == (2, 2, 0), (step_j, step_k, c)
                assert v[ZERO] < 0
            # 逐负笔对抵消比的加性贡献 |net_i|/pos 之和恒=ratio
            contrib = {i: abs(v[i]) / pos for i in idx4 if v[i] < 0}
            assert abs(sum(contrib.values()) - ratio) < 1e-15
            pos_vals = sorted((x for x in v.values() if x > 0), reverse=True)
            max_share = pos_vals[0] / pos
            eff_n = 1 / sum((x / pos) ** 2 for x in pos_vals)
            tiers[c] = dict(v=v, pos=pos, neg=neg, ratio=ratio,
                            max_share=max_share, eff_n=eff_n)
            print(f"TIER5527 drop_step={step_j}({sym_j}) drop_pos_step={step_k}({sym_k}) "
                  f"cost={c:.4f} pos={pos:+.6f} neg={neg:+.6f} net={pos+neg:+.6f} "
                  f"ratio={ratio:.4f} over100={'YES' if ratio > 1 else 'no'} "
                  f"n_pos={n_pos} n_neg={n_neg} n_zero={n_zero} "
                  f"big_neg={T[big][2]} big_share_of_neg={abs(v[big])/abs(neg):.4f} "
                  f"zero_net={v[ZERO]:+.6f} zero_share_of_neg="
                  f"{abs(v[ZERO])/abs(neg) if c else 0.0:.4f} "
                  f"pos_max_share={max_share:.4f} eff_n_pos={eff_n:.4f}")
        # 5522锚点复现:毛池 + @0.5%池
        a = ANCH[(step_j, step_k)]
        g0, g5 = tiers[0.0], tiers[0.005]
        for got, want in [(g0["pos"], a[0]), (g0["neg"], a[1]),
                          (g0["pos"] + g0["neg"], a[2]),
                          (g5["pos"], a[4]), (g5["neg"], a[5]),
                          (g5["pos"] + g5["neg"], a[6])]:
            assert abs(got - want) < 1e-6, (step_j, step_k, got, want)
        assert abs(g0["ratio"] - a[3]) < 1e-4 and abs(g5["ratio"] - a[7]) < 1e-4
        # 档间单调:成本升->pos缩/neg胀/ratio升
        cs = [0.0] + TIERS
        for c1, c2 in zip(cs, cs[1:]):
            assert tiers[c2]["pos"] < tiers[c1]["pos"]
            assert tiers[c2]["neg"] < tiers[c1]["neg"]
            assert tiers[c2]["ratio"] > tiers[c1]["ratio"]
            print(f"STEP5527 drop_step={step_j} drop_pos_step={step_k} "
                  f"cost {c1:.4f}->{c2:.4f} ratio {tiers[c1]['ratio']:.4f}"
                  f"->{tiers[c2]['ratio']:.4f} "
                  f"ratio_inc={tiers[c2]['ratio']-tiers[c1]['ratio']:+.4f} "
                  f"net_inc={(tiers[c2]['pos']+tiers[c2]['neg'])-(tiers[c1]['pos']+tiers[c1]['neg']):+.6f}")
        # 毛->0.5%抵消比增量恒等分解:
        # r5-r0 = (|neg5|-|neg0|)/pos5  [负池膨胀项]
        #       + |neg0|*(1/pos5-1/pos0) [正池缩水项]
        # 负池膨胀再拆:大负笔drag + 零毛笔转负;正池缩水=两余正drag之和
        pos0, neg0, r0 = g0["pos"], g0["neg"], g0["ratio"]
        pos5, neg5, r5 = g5["pos"], g5["neg"], g5["ratio"]
        num_part = (abs(neg5) - abs(neg0)) / pos5
        den_part = abs(neg0) * (1 / pos5 - 1 / pos0)
        assert abs((r5 - r0) - (num_part + den_part)) < 1e-15
        drag = {i: g5["v"][i] - g0["v"][i] for i in idx4}
        assert all(d < 0 for d in drag.values())  # 4笔成本拖累全负
        neg_expand = abs(neg5) - abs(neg0)
        pos_shrink = pos0 - pos5
        assert abs(neg_expand - (abs(drag[big]) + abs(g5["v"][ZERO]))) < 1e-15
        assert abs(pos_shrink - sum(abs(drag[i]) for i in idx4
                                    if g0["v"][i] > 0)) < 1e-15
        total_drag = sum(abs(d) for d in drag.values())
        assert abs((pos5 + neg5) - (pos0 + neg0) + total_drag) < 1e-15
        # 机械反事实(只审计,非规则):(i)@0.5%剔零毛笔出负池,其余照付成本
        # (ii)仅把零毛笔@0.5%加入毛池,其余毛口径
        ratio_nozero = abs(g5["v"][big]) / pos5
        ratio_zeroonly = (abs(neg0) + abs(g5["v"][ZERO])) / pos0
        assert abs(ratio_nozero + abs(g5["v"][ZERO]) / pos5 - r5) < 1e-15
        cases[(step_j, step_k)] = dict(
            tiers=tiers, big=big, drag05=drag, num_part=num_part,
            den_part=den_part, ratio_nozero=ratio_nozero,
            ratio_zeroonly=ratio_zeroonly, total_drag05=total_drag,
            zero_share_expand=abs(g5["v"][ZERO]) / neg_expand)
        print(f"DECOMP5527 drop_step={step_j} drop_pos_step={step_k} "
              f"ratio_gross={r0:.4f} ratio05={r5:.4f} inc={r5-r0:+.4f} "
              f"neg_expand_part={num_part:+.4f}({num_part/(r5-r0):.2%}) "
              f"pos_shrink_part={den_part:+.4f}({den_part/(r5-r0):.2%}) "
              f"neg_expand_log={neg_expand:.6f}({neg_expand/abs(neg0):.2%} of |neg0|) "
              f"pos_shrink_log={pos_shrink:.6f}({pos_shrink/pos0:.2%} of pos0) "
              f"zero_share_of_expand={abs(g5['v'][ZERO])/neg_expand:.4f} "
              f"bigdrag_share_of_expand={abs(drag[big])/neg_expand:.4f} "
              f"zero_contrib_ratio05={abs(g5['v'][ZERO])/pos5:.4f} "
              f"big_contrib_ratio05={ratio_nozero:.4f} "
              f"ratio05_nozero_counterfactual={ratio_nozero:.4f} "
              f"ratio_zeroonly_counterfactual={ratio_zeroonly:.4f} "
              f"zero_share_of_total_drag05={abs(drag[ZERO])/total_drag:.4f}")
        # 逐笔三档表
        for i in idx4:
            role = ("pos" if g0["v"][i] > 0 else
                    "big_neg" if i == big else "zero_gross")
            cells = " ".join(
                f"net@{c:.4f}={tiers[c]['v'][i]:+.6f}"
                f"/drag{tiers[c]['v'][i]-g0['v'][i]:+.6f}" for c in TIERS)
            share05 = (g5["v"][i] / pos5 if g5["v"][i] > 0
                       else abs(g5["v"][i]) / abs(neg5))
            print(f"TRADE5527 drop_step={step_j} drop_pos_step={step_k} "
                  f"step={T[i][0]} {T[i][1]} {T[i][2]} f={T[i][3]:.4f} "
                  f"gross_r={T[i][4]:+.6%} gross_log={g0['v'][i]:+.6f} role={role} "
                  f"{cells} share_of_own_pool05={share05:.4f} "
                  f"drag05_share_of_total={abs(drag[i])/total_drag:.4f}")

# ---- 六情形三档汇总与判读断言 ----
for c in TIERS:
    rs = [cases[k]["tiers"][c]["ratio"] for k in cases]
    over = sum(1 for r in rs if r > 1)
    zs = [abs(cases[k]["tiers"][c]["v"][ZERO]) / abs(cases[k]["tiers"][c]["neg"])
          for k in cases]
    bs = [abs(cases[k]["tiers"][c]["v"][cases[k]["big"]])
          / abs(cases[k]["tiers"][c]["neg"]) for k in cases]
    print(f"TIERSUM5527 cost={c:.4f} ratio_range={min(rs):.4f}~{max(rs):.4f} "
          f"over100={over}/6 zero_share_of_neg={min(zs):.4f}~{max(zs):.4f} "
          f"big_share_of_neg={min(bs):.4f}~{max(bs):.4f} "
          f"pos_max_share={min(cases[k]['tiers'][c]['max_share'] for k in cases):.4f}"
          f"~{max(cases[k]['tiers'][c]['max_share'] for k in cases):.4f} "
          f"eff_n_pos={min(cases[k]['tiers'][c]['eff_n'] for k in cases):.4f}"
          f"~{max(cases[k]['tiers'][c]['eff_n'] for k in cases):.4f}")
r025 = [cases[k]["tiers"][0.0025]["ratio"] for k in cases]
r05 = [cases[k]["tiers"][0.005]["ratio"] for k in cases]
r10 = [cases[k]["tiers"][0.01]["ratio"] for k in cases]
# 题目数字复现:@0.5%抵消1.0844~2.4280六情形全越线
assert round(min(r05), 4) == 1.0844 and round(max(r05), 4) == 2.4280
assert all(r > 1 for r in r05)
assert round(min(r025), 4) == 0.8230 and round(max(r025), 4) == 1.6201
assert sum(1 for r in r025 if r > 1) == 3  # 0.25%档3/6越线
assert round(min(r10), 4) == 1.9071 and round(max(r10), 4) == 7.8186
assert all(r > 1 for r in r10)
# 零毛笔决定性:剔零毛笔@0.5%仍>1者4/6(两组删sh603619/删sz002061),
# 仅两组删sh600720跌回<1(0.9401/0.9876)——零毛笔只在该档边际决定
nz_over = sorted(k for k in cases if cases[k]["ratio_nozero"] > 1)
nz_under = sorted(k for k in cases if cases[k]["ratio_nozero"] < 1)
assert nz_under == [(15, 18), (22, 18)] and len(nz_over) == 4
assert round(cases[(15, 18)]["ratio_nozero"], 4) == 0.9401
assert round(cases[(22, 18)]["ratio_nozero"], 4) == 0.9876
# 仅加零毛笔(其余毛口径)>1者恰为毛口径已>1的两组删sh603619
zo_over = sorted(k for k in cases if cases[k]["ratio_zeroonly"] > 1)
assert zo_over == [(15, 16), (22, 16)]
# 零毛笔占负池膨胀48.60%(组A)/48.87%(组B),占总拖累约四分之一
for k in cases:
    want = 0.4860 if k[0] == 15 else 0.4887
    assert abs(cases[k]["zero_share_expand"] - want) < 1e-4
    zshare = abs(cases[k]["drag05"][ZERO]) / cases[k]["total_drag05"]
    assert 0.24 < zshare < 0.26
print(f"SUMMARY5527 ratio025={min(r025):.4f}~{max(r025):.4f} over100_025=3/6 "
      f"ratio05={min(r05):.4f}~{max(r05):.4f} over100_05=6/6 "
      f"ratio10={min(r10):.4f}~{max(r10):.4f} over100_10=6/6 "
      f"zero_net025={net_i(ZERO,0.0025):+.6f} zero_net05={net_i(ZERO,0.005):+.6f} "
      f"zero_net10={net_i(ZERO,0.01):+.6f} "
      f"nozero05_still_over100={len(nz_over)}/6 {nz_over} "
      f"nozero05_under={nz_under} zeroonly_over={zo_over}")
print("ASSERT5527 gross_and_05_pools_match_5522 ratio05_range_1.0844~2.4280 "
      "tiers_2pos2neg_all6 ratio_monotone_in_cost contrib_sum_eq_ratio "
      "decomp_identity neg_expand_eq_bigdrag_plus_zero "
      "pos_shrink_eq_pos_drags nozero_decisive_only_drop_sh600720 "
      "zeroonly_over_eq_gross_over OK (tol 1e-6 log / 1e-4 ratio)")
print("formal_pass=0 audit_only no_filter no_freeze_change no_pass_report")
