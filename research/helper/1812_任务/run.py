#!/usr/bin/env python3
"""1812 分层容量重算: 1807分层冲击回代1774容量上限, 给分层本金区间, 覆盖不足未核实.
转录输入(不重跑回测/不读分钟数据):
 1807: 成交额五桶尾盘30分 f p10/p50/p90 + 1797桶sigma + p=1% Y=0.5冲击中位
       0.208/0.242/0.309/0.404/0.575% 全越交叉0.195%(62单票1万尾盘);
       涨停次日开盘5分 f中位0.1841 冲击中位0.338% 越W4交叉0.228%.
 1774: 容量上限=槽数 x 占比p x 绑定额分位; 62单票绑定额p10/中位=1169/2579万,
       1%上限11.7/25.8万; W4绑定额7518/25778万, 1%上限75.2/257.8万.
机械反解(假设明示未核实): impact%=Y*sigma%*sqrt(p/f), p=本金/成交额(单槽),
 固定成交额/f/sigma/Y/交叉时 impact 比例于 sqrt(本金/成交额);
 令impact=交叉得占比上限 p*=f*(cross/(Y*sigma))^2 = 1%*(cross/impact@p=1%)^2.
双口径本金区间:
 (A)1774锚定: 1774的1%上限(p10档/中位档) x (p*/1%) -- 绑定额固定在1774分位,
    只换该层sigma/f, 高额桶下是假设对照非该桶股票实际额;
 (B)桶额口径: p* x 成交额桶界[lo,hi)万 -- 该层股票额在桶内时的绝对本金,
    [0,1500)下界0/[30000,inf)上界不存在记N/A.
交叉随本金档变化(1793: 62单票10万交叉0.263%非0.195%)未建模, 反解持交叉固定未核实;
sigma/f不随本金变、桶迁移、Y=0.5主口径均未核实. 覆盖73/3446=2.12%未核实.
只描述降级观察不报过线, 不扫阈值救活.
"""
import math

# label, n, amt_lo_wan, amt_hi_wan(None=inf), tail30 f p10/p50/p90, sigma%, impact_med转录%
BUCKETS = [
    ("[0,1500)",     4052, 0,     1500,  0.0933, 0.1539, 0.2448, 1.628, 0.208),
    ("[1500,3500)", 12342, 1500,  3500,  0.0973, 0.1457, 0.2192, 1.849, 0.242),
    ("[3500,10000)",27961, 3500,  10000, 0.0933, 0.1390, 0.2081, 2.301, 0.309),
    ("[10000,30000)",25750,10000, 30000, 0.0862, 0.1294, 0.1965, 2.904, 0.404),
    ("[30000,inf)", 23392, 30000, None,  0.0768, 0.1176, 0.1782, 3.944, 0.575),
]
CROSS_TAIL = 0.195          # 62单票1万交叉% (1793/1807)
CAP62_1PCT = (11.7, 25.8)   # 1774 62单票1%上限万 p10档/中位档
BIND62 = (1169, 2579)       # 1774 62单票绑定额万 p10/中位
# 涨停次日: n, open5 f p10/p50/p90, sigma, impact_med转录, cross, W4 1%上限, W4绑定额
LU = dict(n=1639, f=(0.1045, 0.1841, 0.4418), sigma=2.904, impact_med=0.338,
          cross=0.228, cap1=(75.2, 257.8), bind=(7518, 25778))

def impact(sigma, f, Y=0.5, p=0.01):
    return Y * sigma * math.sqrt(p / f)

def p_star(sigma, f, cross, Y=0.5):
    """占比上限(小数): impact=cross 反解."""
    return f * (cross / (Y * sigma)) ** 2

print("INPUT 1807五桶尾盘冲击中位0.208/0.242/0.309/0.404/0.575% cross=0.195; "
      "涨停次日0.338% cross_W4=0.228; 1774上限62单票1%=11.7/25.8万 W4=75.2/257.8万")
print(f"COVERAGE pilot=73/3446={73/3446*100:.2f}% 未核实 (1807)")
print("== 1 成交额五桶尾盘: p*反解 + 本金区间双口径 (Y=0.5, f中位) ==")
for label, n, lo, hi, f10, f50, f90, sigma, imp_tr in BUCKETS:
    imp = impact(sigma, f50)
    ps = p_star(sigma, f50, CROSS_TAIL)
    scale = ps / 0.01
    a_lo, a_hi = CAP62_1PCT[0] * scale, CAP62_1PCT[1] * scale
    b_lo = ps * lo
    b_hi = ps * hi if hi is not None else None
    print(f"BUCKET AMT{label} n={n} f_p50={f50:.4f} sigma={sigma} "
          f"impact_recalc={imp:.3f} impact_1807={imp_tr:.3f} vs_cross=ABOVE "
          f"p_star%={ps*100:.3f} scale_vs_1pct={scale:.3f}")
    print(f"  PRINCIPAL_A_1774anchored_wan p10档={a_lo:.1f} 中位档={a_hi:.1f} "
          f"(绑定额固定{BIND62[0]}/{BIND62[1]}万假设对照)")
    print(f"  PRINCIPAL_B_bucketamt_wan [{b_lo:.1f}, {b_hi:.1f})" if b_hi is not None
          else f"  PRINCIPAL_B_bucketamt_wan [{b_lo:.1f}, N/A) 上界不存在")
    # 敏感性: f p10/p90 与 Y=0.3/1.0 下的 p* 与 A口径中位档
    for tag, ps_s in [("f_p10", p_star(sigma, f10, CROSS_TAIL)),
                      ("f_p90", p_star(sigma, f90, CROSS_TAIL)),
                      ("Y03", p_star(sigma, f50, CROSS_TAIL, Y=0.3)),
                      ("Y10", p_star(sigma, f50, CROSS_TAIL, Y=1.0))]:
        print(f"  SENS {tag} p_star%={ps_s*100:.3f} A中位档万={CAP62_1PCT[1]*ps_s/0.01:.1f}")
    print(f"  CHECK_IMPACT diff_recalc_minus_1807={imp-imp_tr:+.3f} (转录圆整)")

print("== 2 涨停次日开盘5分 W4: p*反解 + 1774 W4锚定本金区间 (Y=0.5, f中位) ==")
imp = impact(LU["sigma"], LU["f"][1])
ps = p_star(LU["sigma"], LU["f"][1], LU["cross"])
scale = ps / 0.01
print(f"LU_NEXT n={LU['n']} f_p50={LU['f'][1]:.4f} sigma={LU['sigma']} "
      f"impact_recalc={imp:.3f} impact_1807={LU['impact_med']:.3f} cross={LU['cross']} vs_cross=ABOVE "
      f"p_star%={ps*100:.3f} scale_vs_1pct={scale:.3f}")
print(f"  PRINCIPAL_A_1774W4anchored_wan p10档={LU['cap1'][0]*scale:.1f} 中位档={LU['cap1'][1]*scale:.1f} "
      f"(绑定额{LU['bind'][0]}/{LU['bind'][1]}万, 全天额口径竞价容量未核实)")
print("  PRINCIPAL_B_bucketamt_wan N/A (1807未给涨停次日成交额分布, 仅x桶计数薄层)")
for tag, ps_s in [("f_p10", p_star(LU["sigma"], LU["f"][0], LU["cross"])),
                  ("f_p90", p_star(LU["sigma"], LU["f"][2], LU["cross"])),
                  ("Y03", p_star(LU["sigma"], LU["f"][1], LU["cross"], Y=0.3)),
                  ("Y10", p_star(LU["sigma"], LU["f"][1], LU["cross"], Y=1.0))]:
    print(f"  SENS {tag} p_star%={ps_s*100:.3f} A中位档万={LU['cap1'][1]*ps_s/0.01:.1f}")
print(f"  CHECK_IMPACT diff_recalc_minus_1807={imp-LU['impact_med']:+.3f} (转录圆整)")

print("== 3 checks ==")
tot = sum(b[1] for b in BUCKETS)
print(f"CHECK_AMT_SUM n={tot} vs 1807 f_nonnull=93497 diff={tot-93497}")
# 1774上限复算: 占比1% x 绑定额
print(f"CHECK_CAP62 1%*bind={0.01*BIND62[0]:.1f}/{0.01*BIND62[1]:.1f} vs 1774 {CAP62_1PCT[0]}/{CAP62_1PCT[1]}")
print(f"CHECK_CAPW4 1%*bind={0.01*LU['bind'][0]:.1f}/{0.01*LU['bind'][1]:.1f} vs 1774 {LU['cap1'][0]}/{LU['cap1'][1]}")
# 反解自检: p=p* 时 impact 应=交叉
for label, n, lo, hi, f10, f50, f90, sigma, imp_tr in BUCKETS:
    ps = p_star(sigma, f50, CROSS_TAIL)
    print(f"CHECK_PSTAR AMT{label} impact_at_pstar={impact(sigma, f50, p=ps):.3f} cross={CROSS_TAIL}")
ps = p_star(LU["sigma"], LU["f"][1], LU["cross"])
print(f"CHECK_PSTAR LU impact_at_pstar={impact(LU['sigma'], LU['f'][1], p=ps):.3f} cross={LU['cross']}")
print("NOTE 覆盖不足未核实: 试点73/3446=2.12%非冷门池/非各线成交股; 交叉持固定未核实"
      "(1793交叉随本金档变); sigma/f/Y/平方根律沿1797-1807假设未校准, 代理冲击!=真实滑点; "
      "只描述降级观察不报过线")
