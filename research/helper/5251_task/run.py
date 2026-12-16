#!/usr/bin/env python3
"""5251 548/632篮子端lnB档间降幅构成审计(续5246). 只审计, formal_pass=0, 新增试验0.
输入沿5246记录值(四舍五入4位,不重跑引擎): 同窗2021-01-04~2026-11-30,1431交易日;
等权净0.25/0.5/1%档1.3227/1.2836/1.2087; 篮子中位548 2.0577/1.9259/1.6865(中位29笔),
632 1.6237/1.5274/1.3511(中位26笔).
模型(审计标尺,非新策略): 若每笔近全仓扣一次成本率c, lnB(c)=lnB_gross+N*ln(1-c),
则档间降幅 -dlnB = N_eff * (-dln(1-c)), N_eff=等效全仓扣费次数(换手基数).
只识别 N_eff 乘积: 买卖两侧各扣c/2 与一笔扣c 一阶等价,三档中位数不能分离,未核实.
检验: (1)逐档降幅与档宽成比例? (2)N_eff vs 中位笔数; (3)548 vs 632降幅差来源;
(4)等权端同口径N_eff对照. 中位终值是重抽序列中位数,笔数分布未核实,
N_eff<中位笔数不能读成仓位<100%(中位数非线性/中位序列笔数可异于笔数中位)."""
import math
ND, YR = 1431, 252; YEARS = ND / YR
COSTS = (0.0025, 0.005, 0.01)
EW = {0.0025: 1.3227, 0.005: 1.2836, 0.01: 1.2087}
POOLS = {"548": dict(basket={0.0025: 2.0577, 0.005: 1.9259, 0.01: 1.6865}, inv=145, nev=153, ntr=29),
         "632": dict(basket={0.0025: 1.6237, 0.005: 1.5274, 0.01: 1.3511}, inv=130, nev=35, ntr=26)}
# 5246对账锚
ANCHOR_R = {"548": (1.5557, 1.5004, 1.3953), "632": (1.2276, 1.1899, 1.1178)}
ANCHOR_LNB = {"548": (0.7216, 0.6554, 0.5227), "632": (0.4847, 0.4236, 0.3009)}
ANCHOR_DLNB = {"548": -0.1989, "632": -0.1838}   # 5246档间 1%档-0.25%档
ANCHOR_DLNE = -0.0901
PAIRS = [(0.0025, 0.005), (0.005, 0.01), (0.0025, 0.01)]

def neff(ln_hi, ln_lo, c_hi, c_lo):
    return (ln_lo - ln_hi) / (math.log(1 - c_lo) - math.log(1 - c_hi))

print(f"WINDOW 2021-01-04..2026-11-30 days={ND} years={YEARS:.4f} | lnB(c)=lnB_gross+N_eff*ln(1-c) 审计标尺")
lnE = {c: math.log(EW[c]) for c in COSTS}
assert abs(round(lnE[0.01] - lnE[0.0025], 4) - ANCHOR_DLNE) < 5e-5
res = {}
for tag, p in POOLS.items():
    lnB = {c: math.log(p["basket"][c]) for c in COSTS}
    for c, ar, al in zip(COSTS, ANCHOR_R[tag], ANCHOR_LNB[tag]):
        assert abs(round(p["basket"][c] / EW[c], 4) - ar) < 5e-5          # 复现5246 R
        assert abs(round(lnB[c], 4) - al) < 5e-5                          # 复现5246 lnB
        assert abs(lnB[c] - lnE[c] - math.log(p["basket"][c] / EW[c])) < 1e-15
    assert abs(round(lnB[0.01] - lnB[0.0025], 4) - ANCHOR_DLNB[tag]) < 5e-5  # 复现5246 dlnB
    print(f"POOL {tag} events={p['nev']} trades_med={p['ntr']} inv_days={p['inv']} idle_days={ND-p['inv']} "
          f"lnB=" + "/".join(f"{lnB[c]:+.4f}" for c in COSTS))
    drops = {}
    for c1, c2 in PAIRS:
        drop = lnB[c1] - lnB[c2]; n = neff(lnB[c1], lnB[c2], c1, c2)
        per_q = drop / ((c2 - c1) / 0.0025)          # 每+0.25pp成本的lnB降幅
        drops[(c1, c2)] = (drop, n, per_q)
        print(f"POOL {tag} DROP {c1*100:g}%->{c2*100:g}% dlnB={-drop:+.4f} B {p['basket'][c1]:.4f}->{p['basket'][c2]:.4f}"
              f"({(p['basket'][c2]/p['basket'][c1]-1)*100:+.2f}%) | 每+0.25pp降幅={per_q:.4f} "
              f"N_eff={n:.2f} (中位笔数{p['ntr']},比={n/p['ntr']:.3f}) 每中位笔降幅={drop/p['ntr']:.4f}")
    d1, d2 = drops[(0.0025, 0.005)][0], drops[(0.005, 0.01)][0]
    n_tot = drops[(0.0025, 0.01)][1]
    # 线性检验: 用两端按ln(1-c)插值预测中档
    w = (math.log(1-0.005)-math.log(1-0.0025)) / (math.log(1-0.01)-math.log(1-0.0025))
    pred_mid = lnB[0.0025] + w * (lnB[0.01] - lnB[0.0025])
    resid = lnB[0.005] - pred_mid
    assert abs(resid) < 1e-4  # 与4位四舍五入量级一致
    # 若N=中位笔数的预测降幅 vs 实际
    pred_drop = p["ntr"] * (math.log(1-0.0025) - math.log(1-0.01))
    # 模型外推c=0(标尺,非观测毛终值)
    lnB0 = lnB[0.0025] - n_tot * math.log(1-0.0025)
    print(f"POOL {tag} PROP 第二档降幅/第一档={d2/d1:.4f}(档宽比=2.0000) N_eff三段="
          f"{drops[(0.0025,0.005)][1]:.2f}/{drops[(0.005,0.01)][1]:.2f}/{n_tot:.2f} "
          f"中档插值残差={resid:+.5f}(B预测{math.exp(pred_mid):.4f} vs 记录{p['basket'][0.005]:.4f}) | "
          f"N=中位笔数预测总降幅={pred_drop:.4f} vs 实际{drops[(0.0025,0.01)][0]:.4f}"
          f"(比={drops[(0.0025,0.01)][0]/pred_drop:.3f}) | 总降幅/lnB@0.25%={drops[(0.0025,0.01)][0]/lnB[0.0025]*100:.1f}% "
          f"模型外推c=0: lnB0={lnB0:+.4f} B0={math.exp(lnB0):.4f}(标尺未核实)")
    res[tag] = dict(lnB=lnB, drops=drops, n_eff=n_tot, ntr=p["ntr"])
# 等权端同口径
for c1, c2 in PAIRS:
    drop = lnE[c1] - lnE[c2]; n = neff(lnE[c1], lnE[c2], c1, c2)
    print(f"EW DROP {c1*100:g}%->{c2*100:g}% dlnE={-drop:+.4f} 每+0.25pp降幅={drop/((c2-c1)/0.0025):.4f} "
          f"N_eff={n:.2f} (={n/ND*100:.2f}%/日等效全仓换手,1431日)")
n_ew = neff(lnE[0.0025], lnE[0.01], 0.0025, 0.01)
print(f"EW PROP 第二档/第一档={(lnE[0.005]-lnE[0.01])/(lnE[0.0025]-lnE[0.005]):.4f} N_eff={n_ew:.2f} "
      f"篮子/等权N_eff比 548={res['548']['n_eff']/n_ew:.2f} 632={res['632']['n_eff']/n_ew:.2f}")
# 跨池降幅差构成
a, b = res["548"], res["632"]
ddrop = a["drops"][(0.0025, 0.01)][0] - b["drops"][(0.0025, 0.01)][0]
per_a = a["drops"][(0.0025, 0.01)][0] / a["ntr"]; per_b = b["drops"][(0.0025, 0.01)][0] / b["ntr"]
cnt_term = (a["ntr"] - b["ntr"]) * per_b            # 笔数差项(以632每笔降幅计)
rate_term = a["ntr"] * (per_a - per_b)              # 每笔降幅差项
assert abs(cnt_term + rate_term - ddrop) < 1e-12
assert abs((a["n_eff"] - b["n_eff"]) * (math.log(1-0.0025)-math.log(1-0.01)) - ddrop) < 1e-12
print(f"CROSS 总降幅差548-632={ddrop:+.4f} = 笔数差项({a['ntr']}-{b['ntr']}笔x632每笔{per_b:.4f}){cnt_term:+.4f} "
      f"+ 每笔降幅差项(548每笔{per_a:.4f} vs 632每笔{per_b:.4f}){rate_term:+.4f} | "
      f"N_eff差={a['n_eff']-b['n_eff']:+.2f}(中位笔数差+3) "
      f"每+0.25pp降幅差={a['drops'][(0.0025,0.01)][2]-b['drops'][(0.0025,0.01)][2]:+.4f}")
# 四舍五入敏感度: B末位+-0.00005 -> lnB误差上界, N_eff误差上界
for tag, p in POOLS.items():
    err = sum(0.00005 / p["basket"][c] for c in (0.0025, 0.01))
    print(f"SENS {tag} B四舍五入+-0.00005 => 总降幅误差<={err:.5f}, N_eff误差<={err/(math.log(1-0.0025)-math.log(1-0.01)):.3f}")
print("CAVEAT 降幅与档宽近严格成比例(第二/第一档=2.005~2.006,中档残差<0.0001)只说明三档中位数与"
      "lnB=lnB_gross+N_eff*ln(1-c)标尺自洽,不新增证据;N_eff为等效全仓扣费次数,买卖拆分/实际仓位/笔数分布未核实,"
      "N_eff约中位笔数91%~94%不能读成仓位比例(中位终值非线性).548绝对降幅大于632源于笔数/N_eff更多,"
      "但相对侵蚀632更重(总降幅/lnB@0.25% 37.9% vs 27.6%,分母lnB更小).篮子N_eff约等权2.0~2.2倍:"
      "篮子约九成天数闲置却每笔近全仓扣费,等权全窗暴露但日均漂移换手小.含暴露/时点差,非alpha;"
      "多重检验(试次548/632)、2022簇/样本薄、无真OOS、纸面HOLD 0/30保留")
print("formal_pass=0 新增试验=0 (只审计篮子端lnB档间降幅构成,无新候选,不升级548/632,不报alpha)")
