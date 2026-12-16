#!/usr/bin/env python3
"""5507 632删大负笔临界翻正构成审计(续5502,只审计不改冻结,formal_pass=0):
删任一笔大负笔临界翻正至+0.543666%/+0.510302%的逐笔构成。
口径同5502:F(c)=sum_i log(1+f_i*(r_i-c)),临界c*为F(c*)=0机械二分根;
余6笔=共同22笔谷后9笔除最大三正笔外第15/16/17/18/20/22笔,均incl=30/30。
本项:6笔逐笔删一全算临界,核两翻正笔身份/其余删一临界,并把临界位移
分解为毛log分子项与笔数(斜率)分母项:0点切线线性化c_lin=F(0)/S(0),
S(0)=sum f_i/(1+f_i*r_i);两序分解(先分子/先分母)+Shapley均分+曲率残差
(真位移-线性位移)三者桥闭合。删笔为机械审计,非删笔规则/过滤/救活。
数据:6笔f/r高精度值取自冻结脚本~/workspace/18w-work/632_bidincseq_lowcold.py
build(5)事件表(2026-12-17提取,每笔date+sym唯一匹配),与5502 report/output
逐笔f(4dp)/毛r(6dp)/毛log(6dp)及临界锚点断言核对;不新增数据。"""
import math

# step, 入场日, 代码, f(整手仓位), 毛r(持5日)
T = [
    (15, "2024-08-27", "sz000035", 0.9798, -0.028169014084507116),
    (16, "2025-03-13", "sh603619", 0.8960, +0.030691964285714190),
    (17, "2025-04-09", "sz002061", 0.9698, +0.016085790884718510),
    (18, "2025-04-22", "sh600720", 0.9372, +0.010243277848911658),
    (20, "2026-06-16", "sz002096", 0.9630, +0.000000000000000000),
    (22, "2026-11-20", "sz002367", 0.9920, -0.026209677419354870),
]
ALL = list(range(6))
# 5502锚点:余6临界/逐笔删一临界/F5(0)/S5@c5/毛log(6dp)
ANCH_C6 = -0.00037776
ANCH = {  # step: (crit5, F5_at_0, S5_at_crit5, gross_log_dropped)
    15: (+0.00543666, +0.025818, 4.761277, -0.027988),
    16: (-0.00603092, -0.029298, 4.843782, +0.027129),
    17: (-0.00369157, -0.017649, 4.772470, +0.015480),
    18: (-0.00243720, -0.011724, 4.804702, +0.009554),
    20: (-0.00045386, -0.002170, 4.779221, +0.000000),
    22: (+0.00510302, +0.024174, 4.748777, -0.026344),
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

c6 = solve_crit(ALL); F0, S0 = F(0.0, ALL), S(0.0, ALL); clin6 = F0 / S0
assert abs(c6 - ANCH_C6) < 1e-7 and abs(F(c6, ALL)) < 1e-12
assert abs(F0 - (-0.002170)) < 1e-4 and abs(S0 - 5.744302) < 1e-4  # 5502/5497
assert abs(F(0.005, ALL) - (-0.030960)) < 1e-4  # 余6净@0.5%
print(f"BASE6 crit6={c6:.6%} F_at_0={F0:+.6f} S_at_0={S0:.6f} clin6={clin6:.6%} "
      f"F_at_0.5pct={F(0.005, ALL):+.6f} title_check_-0.037776%=OK")
for i in ALL:
    print(f"TRADE6 step={T[i][0]} {T[i][1]} {T[i][2]} f={T[i][3]:.4f} "
          f"gross_r={T[i][4]:+.6f} gross_log={gross_i(i):+.6f} a_at_0={a_i(i,0.0):.6f}")

rows = []
for j in ALL:
    idx = [i for i in ALL if i != j]
    c5 = solve_crit(idx); F5, S5 = F(0.0, idx), S(0.0, idx); clin5 = F5 / S5
    g = gross_i(j); shift = c5 - c6; dlin = clin5 - clin6; curv = shift - dlin
    # 两序分解(线性化内精确):A先分子后分母 / B先分母后分子
    numA, denA = -g / S0, F5 / S5 - F5 / S0
    denB, numB = F0 / S5 - F0 / S0, -g / S5
    shap_num, shap_den = 0.5 * (numA + numB), 0.5 * (denA + denB)
    assert abs(numA + denA - dlin) < 1e-15 and abs(denB + numB - dlin) < 1e-15
    assert abs(shap_num + shap_den + curv - shift) < 1e-15
    ac, aF, aS, ag = ANCH[T[j][0]]
    assert abs(c5 - ac) < 1e-7, (T[j][0], c5)          # 5502删一临界6dp
    assert abs(F5 - aF) < 1e-4 and abs(g - ag) < 1e-4
    assert abs(S(c5, idx) - aS) < 1e-4 and abs(F(c5, idx)) < 1e-12
    pos5 = sum(net_i(i, c5) for i in idx if net_i(i, c5) > 0)
    neg5 = sum(net_i(i, c5) for i in idx if net_i(i, c5) < 0)
    assert abs(pos5 + neg5) < 1e-12
    rows.append(dict(j=j, idx=idx, c5=c5, F5=F5, S5=S5, g=g, shift=shift,
                     dlin=dlin, curv=curv, numA=numA, denA=denA, denB=denB,
                     numB=numB, shap_num=shap_num, shap_den=shap_den,
                     pos5=pos5, neg5=neg5))
    print(f"DROP_ONE drop_step={T[j][0]} {T[j][1]} {T[j][2]} gross_log_dropped={g:+.6f} "
          f"F5_at_0={F5:+.6f} S5_at_0={S5:.6f} crit5={c5:.6%} shift={shift:+.6%} "
          f"sign={'pos' if c5>0 else 'neg'} F5_at_0.5pct={F(0.005,idx):+.6f} "
          f"margin_over_frozen_0.5pct={c5-0.005:+.6%}")
    print(f"DECOMP drop_step={T[j][0]} dlin={dlin:+.6%} numA_first={numA:+.6%} "
          f"denA_second={denA:+.6%} denB_first={denB:+.6%} numB_second={numB:+.6%} "
          f"shapley_num={shap_num:+.6%} shapley_den={shap_den:+.6%} "
          f"shapley_num_share_of_dlin={(shap_num/dlin if dlin else float('nan')):.4f} "
          f"shapley_den_share_of_dlin={(shap_den/dlin if dlin else float('nan')):.4f} "
          f"curvature_resid={curv:+.6%} bridge_close={shap_num+shap_den+curv-shift:+.2e}")
    print(f"TIER5 drop_step={T[j][0]} " + " ".join(
        f"F5@{c:.2%}={F(c,idx):+.6f}" for c in (0.0, 0.0025, 0.005, 0.01)) +
        f" pos_net_at_crit5={pos5:+.6f} neg_net_at_crit5={neg5:+.6f} "
        f"drag_at_crit5={F(c5,idx)-F5:+.6f}")

flips = [r for r in rows if r["c5"] > 0]
assert [T[r["j"]][0] for r in flips] == [15, 22]  # 仅两笔大负笔翻正
assert abs(flips[0]["c5"] - 0.00543666) < 1e-7 and abs(flips[1]["c5"] - 0.00510302) < 1e-7
for r in flips:  # 翻正后余5逐笔构成@c5
    idx, c5 = r["idx"], r["c5"]; Sc = S(c5, idx)
    for i in idx:
        print(f"FLIP_TRADE drop_step={T[r['j']][0]} step={T[i][0]} {T[i][1]} {T[i][2]} "
              f"gross_log={gross_i(i):+.6f} net_log_at_crit5={net_i(i,c5):+.6f} "
              f"drag_at_crit5={net_i(i,c5)-gross_i(i):+.6f} slope_weight={a_i(i,c5)/Sc:.4f}")
    print(f"FLIP_SUM drop_step={T[r['j']][0]} crit5={c5:.6%} pos_net={r['pos5']:+.6f} "
          f"neg_net={r['neg5']:+.6f} drag_total={-r['F5']:+.6f} S_at_crit5={Sc:.6f} "
          f"shapley_num_share_of_shift={r['shap_num']/r['shift']:.4f} "
          f"shapley_den_share_of_shift={r['shap_den']/r['shift']:.4f} "
          f"curv_share_of_shift={r['curv']/r['shift']:.4f}")
d = flips[0]["c5"] - flips[1]["c5"]
print(f"FLIP_DIFF crit_drop15_minus_drop22={d:+.6%} gross_log_diff="
      f"{flips[0]['g']-flips[1]['g']:+.6f} F5_at_0_diff={flips[0]['F5']-flips[1]['F5']:+.6f} "
      f"S5_at_0_drop15={flips[0]['S5']:.6f} S5_at_0_drop22={flips[1]['S5']:.6f}")
zero = rows[4]  # 删毛r=0笔:纯分母效应基准
assert T[zero["j"]][0] == 20 and abs(zero["shap_num"]) < 1e-15
print(f"DENOM_BENCH drop_step=20 gross_log=0 shapley_num={zero['shap_num']:+.6%} "
      f"shapley_den={zero['shap_den']:+.6%} shift={zero['shift']:+.6%} (pure denominator)")
print("ASSERT5507 anchors crit6=-0.037776% crit_drop15=+0.543666% crit_drop22=+0.510302% "
      "six_drop_one_crits_match_5502 decomp_bridge_close OK (tol 1e-7 crit / 1e-4 log)")
print("formal_pass=0 audit_only no_filter no_freeze_change")
