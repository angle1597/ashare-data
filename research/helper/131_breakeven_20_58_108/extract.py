#!/usr/bin/env python3
"""131: extract existing cost-terminal points for items 20/58/108 only.
No backtest. Points copied verbatim from repo report/output (see SOURCES).
Breakeven = roundtrip cost (%) where terminal = 1.
Method: log-linear in cost between bracketing points = interpolation;
outside [0.25,1.0] only a verified bound is claimed, extrapolated
log-linear value printed as reference and labelled unverified.
"""
import math

# (item, strategy, [(cost_pct, terminal), ...], source file)
DATA = [
 ("20","S1 东吴聪明动量降级版",[(0.25,1.1174),(0.5,0.9513),(1.0,0.6887)],"research/helper/20_public_repro/report.md"),
 ("20","S2 源达规模因子",[(0.25,4.5800),(0.5,4.4823),(1.0,4.2926)],"research/helper/20_public_repro/report.md"),
 ("20","S3 Ceta小盘价值",[(0.25,2.1710),(0.5,2.1448),(1.0,2.0933)],"research/helper/20_public_repro/report.md"),
 ("58","S1 方正高股息降级版",[(0.25,1.2036),(0.5,1.1917),(1.0,1.1683)],"research/helper/58_public_retest/report.md"),
 ("58","S2 低波动十分位",[(0.25,1.5819),(0.5,1.5336),(1.0,1.4412)],"research/helper/58_public_retest/report.md"),
 ("58","S3 reversal_5",[(0.25,0.1906),(0.5,0.0969),(1.0,0.0249)],"research/helper/58_public_retest/report.md"),
 ("58","S4 failed-squeeze",[(0.25,0.0200),(0.5,0.0198),(1.0,0.0199)],"research/helper/58_public_retest/report.md"),
 ("58","S5 低PE高ROE",[(0.25,0.7984),(0.5,0.7696),(1.0,0.7150)],"research/helper/58_public_retest/report.md"),
 ("108","K=1 合成50中位",[(0.25,3.724),(0.5,2.664),(1.0,1.365)],"research/helper/108_synthesis/output.txt"),
 ("108","K=3 合成50中位",[(0.25,2.394),(0.5,1.875),(1.0,1.176)],"research/helper/108_synthesis/output.txt"),
]

def loglin_be(p1,p2):
    (c1,t1),(c2,t2)=p1,p2
    slope=(math.log(t2)-math.log(t1))/(c2-c1)
    return c1-math.log(t1)/slope if slope!=0 else float('nan')

for item,name,pts,src in DATA:
    pts_s="/".join(f"{c}%:{t}" for c,t in pts)
    bracket=None
    for a,b in zip(pts,pts[1:]):
        if (a[1]-1)*(b[1]-1)<=0 and a[1]!=b[1]:
            bracket=(a,b)
    if bracket:
        be=loglin_be(*bracket)
        verdict=f"插值(对数线性,{bracket[0][0]}-{bracket[1][0]}%括号内) 平衡成本={be:.4f}%"
    elif all(t>1 for _,t in pts):
        ref=loglin_be(pts[1],pts[2])
        verdict=f"1%档仍>1,平衡成本>1%(已核实下界);对数线性外推参考={ref:.4f}% 未核实(区间外)"
    elif all(t<1 for _,t in pts):
        if pts[2][1]>pts[1][1]:  # non-monotonic, cash exhausted
            verdict="三档全<1且非单调,无正平衡成本可插值 未核实/不适用"
        else:
            ref=loglin_be(pts[1],pts[2])
            verdict=f"0.25%档已<1,平衡成本<0.25%(已核实上界);对数线性外推参考={ref:.4f}% 未核实(区间外,负值=模型内零成本亦<1)"
    else:
        verdict="未核实"
    print(f"{item} {name} | {pts_s} | {verdict} | 源:{src}")

print("108原文自报: BREAKEVEN-approx K=1 syn50: med_eq1=0.0123 med_eq_bench=0.0101; K=3 syn50: med_eq1=0.0117 med_eq_bench=0.0086 (research/helper/108_synthesis/output.txt, log-linear extrap)")
print("20原文自报: S1盈亏平衡成本约0.35%往返 (research/helper/20_public_repro/report.md H-f) -- 与三档点对数线性插值0.4224%不一致,见report.md")
