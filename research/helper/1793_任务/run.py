# -*- coding: utf-8 -*-
"""
1793 容量-滑点联合约束（只描述，不报过线）
合并 1774 容量上限（成交额占比 1/3/5%）与 1773 滑点曲线（额外单边 0.1/0.3/0.5% 终值中位），
给出条件式可执行本金区间。输入全部为上游已交付数字（硬编码并打印来源），本脚本不重跑回测、不扫阈值选最优。

关键假设/插值（明示）:
1) 占比->滑点 的定量映射上游未核实（1774 局限明示），本项不假设映射：
   联合表是二维条件表——本金<=容量上限(占比,分位档) 且 实际额外滑点落在某档时终值为该档数字。
   不能读作"占比1%必然滑点0.1%"。
2) 容量上限复算: cap_wan = slots * share * bind_amt_wan(分位)，与 1774 output.txt 圆整值核对。
   combo(50/50袖套): total = 2*min(冷门8槽袖套, 恐慌3槽袖套)，沿1774。
3) 滑点终值: 62单票=1773精确复跑(1万/10万)；其余4线=1773对数线性校准估算，未核实，沿用标注。
4) 终值=2 / =1 的滑点交叉点: 相邻给定点间对数线性插值 ln(term) 对 s 线性；
   62单票无0滑点锚(真实费基线终值未在1773输入中给出)，只在0.1-0.5%点间插值；
   其余线含0额外滑点锚点。交叉点在给定区间外只报">0.5%未核实/锚点已<2"，不外推。
5) 2倍仅为上游1773既有参照线（0.3%起全<2），本项不新设门槛、不据此选线/选占比。
6) 容量上限约束的是当期单槽仓位，不是初始本金；复利增长后仓位放大，
   初始本金上限需除以路径峰值倍数，该倍数未核实，本项不换算（见report局限）。
"""
import math

# ---- 输入：1774 容量（绑定成交额= min(入场日,离场日) amount，分位 p10/中位，万元）----
# 来源: research/helper/1774_任务/output.txt CAP 行 + report.md 容量表
CAP_IN = {
    # line: slots, bind_p10_wan, bind_med_wan, upstream caps {(q,share): wan} 圆整核对, 口径标注
    "62single": dict(slots=1, bind=dict(p10=1169, med=2579),
                     up={("p10",1):11.7,("p10",3):35.1,("p10",5):58.4,("med",1):25.8,("med",3):77.4,("med",5):128.9},
                     note="复跑成交2940笔(30种子合并)"),
    "W4": dict(slots=1, bind=dict(p10=7518, med=25778),
               up={("p10",1):75.2,("p10",3):225.5,("p10",5):375.9,("med",1):257.8,("med",3):773.3,("med",5):1288.9},
               note="信号重构225,竞价容量未核实,全天额上限"),
    "62_8slot": dict(slots=8, bind=dict(p10=1292, med=2619),
                     up={("p10",1):103.4,("p10",3):310.1,("p10",5):516.8,("med",1):209.5,("med",3):628.5,("med",5):1047.5},
                     note="候选池代理5766,实际成交未核实"),
    "panic": dict(slots=3, bind=dict(p10=2357, med=8754),
                  up={("p10",1):70.7,("p10",3):212.1,("p10",5):353.5,("med",1):262.6,("med",3):787.8,("med",5):1313.1},
                  note="合格池代理,触发63日,选股未核实;冷门候选变体1%上限p10档60.3/中位档118.4万(1774)"),
}
# combo 袖套沿1774: 冷门袖套=62八槽, 恐慌袖套=panic; total=2*min
COMBO_UP = {("p10",1):141.4,("p10",3):424.2,("p10",5):707.0,("med",1):419.0,("med",3):1257.0,("med",5):2095.1}

# ---- 输入：1773 滑点终值中位（额外单边滑点 s）----
# 来源: research/helper/1773_任务/report.md 压力表 + output.txt R1773 行
SLIP_IN = {
    # line: anchor(0额外滑点, None=未给出), {s_pct: terminal}, 标注
    "62single_1wan":  dict(anchor=None,   term={0.1:2.4260, 0.3:1.6144, 0.5:1.1532}, note="1773精确复跑,1万,真实费+整手,p10=1.1156/0.6768/0.4742"),
    "62single_10wan": dict(anchor=None,   term={0.1:2.7549, 0.3:1.8607, 0.5:1.2569}, note="1773精确复跑,10万,p10=1.3184/0.9036/0.5903"),
    "W4":             dict(anchor=3.7996, term={0.1:2.868,  0.3:1.634,  0.5:0.931},  note="1773估算未核实(K~281,761校准;0.5%点0.9315为761实测)"),
    "62_8slot":       dict(anchor=2.1868, term={0.1:1.850,  0.3:1.325,  0.5:0.948},  note="1773估算未核实(K~167,294校准套全修正基)"),
    "panic":          dict(anchor=2.0441, term={0.1:1.887,  0.3:1.608,  0.5:1.370},  note="1773估算未核实(K=80,笔数近似)"),
    "combo":          dict(anchor=1.8793, term={0.1:1.661,  0.3:1.297,  0.5:1.013},  note="1773估算未核实(K=123.5,袖套权重近似)"),
}
# 62单票0.2%点（1773 output.txt）仅作插值自检，不进主表
SLIP_CHECK_02 = {"62single_1wan":1.9305, "62single_10wan":2.2613}

SHARES = [1,3,5]          # 成交额占比 %
SLIPS  = [0.1,0.3,0.5]    # 额外单边滑点 %

def cap_wan(line, q, share):
    # 主表直接用1774已交付上限(未圆整绑定额算得); 复算核对见下, 差<=0.1万源于绑定额圆整到整数万
    return CAP_IN[line]["up"][(q, share)]

def cap_recalc(line, q, share):
    d = CAP_IN[line]
    return d["slots"] * share/100.0 * d["bind"][q]

def combo_cap_wan(q, share):
    return COMBO_UP[(q, share)]

def cross_slip(line, target):
    """相邻给定点间对数线性插值求 term=target 的 s(%)；区间外返回说明字符串，不外推。"""
    d = SLIP_IN[line]
    pts = ([(0.0, d["anchor"])] if d["anchor"] is not None else []) + [(s, d["term"][s]) for s in SLIPS]
    if pts[0][1] < target:
        return f"首点{pts[0][0]}%已<{target}({pts[0][1]})"
    for (s0,t0),(s1,t1) in zip(pts, pts[1:]):
        if t0 >= target >= t1:
            s = s0 + (s1-s0) * (math.log(t0)-math.log(target)) / (math.log(t0)-math.log(t1))
            return f"{s:.3f}% (插值{s0}-{s1}%段)"
    return f">0.5%未核实(0.5%点仍{pts[-1][1]})"

print("1793 容量-滑点联合约束 只描述不报过线")
print("SRC cap=1774 output.txt CAP行/report容量表; slip=1773 report压力表/output.txt R1773行; 本脚本不重跑回测")
print("ASSUME 占比->滑点映射未核实,不假设;联合=二维条件表(本金<=cap 且 滑点档->终值);交叉点=相邻点对数线性插值,不外推;2倍=1773既有参照")
print()
print("== 输入打印: 1774绑定成交额(万元)与口径 ==")
for k,d in CAP_IN.items():
    print(f"CAPIN {k} slots={d['slots']} bind_p10={d['bind']['p10']} bind_med={d['bind']['med']} note={d['note']}")
print(f"CAPIN combo 50/50袖套 total=2*min(62_8slot,panic) note=袖套权重近似未核实")
print("== 输入打印: 1773滑点终值中位 ==")
for k,d in SLIP_IN.items():
    print(f"SLIPIN {k} anchor0={d['anchor']} term01={d['term'][0.1]} term03={d['term'][0.3]} term05={d['term'][0.5]} note={d['note']}")
print()
print("== 容量上限复算核对 (slots*share*bind, 万元; 对1774圆整值) ==")
maxdiff = 0.0
for k in CAP_IN:
    for q in ("p10","med"):
        for sh in SHARES:
            c = cap_recalc(k,q,sh); up = CAP_IN[k]["up"][(q,sh)]
            maxdiff = max(maxdiff, abs(round(c,1)-up))
            print(f"CAP {k} q={q} share={sh}% cap_wan={c:.1f} upstream1774={up} match={round(c,1)==up}")
for q in ("p10","med"):
    for sh in SHARES:
        c = 2.0*min(cap_recalc("62_8slot",q,sh), cap_recalc("panic",q,sh)); up = COMBO_UP[(q,sh)]
        bind = "panic" if cap_recalc("panic",q,sh) < cap_recalc("62_8slot",q,sh) else "cold8slot"
        maxdiff = max(maxdiff, abs(round(c,1)-up))
        print(f"CAP combo q={q} share={sh}% cap_wan={c:.1f} upstream1774={up} match={round(c,1)==up} binding_sleeve={bind}")
print(f"CAP_CHECK max_abs_diff_vs_1774_rounded_wan={maxdiff:.2f}")
print()
print("== 滑点交叉点 (对数线性插值, 只描述) ==")
for k in SLIP_IN:
    print(f"CROSS {k} term=2 at slip {cross_slip(k,2.0)} ; term=1 at slip {cross_slip(k,1.0)}")
# 插值自检: 62单票用0.1/0.3点插值预测0.2% vs 1773实测0.2%点
for k,actual in SLIP_CHECK_02.items():
    t01,t03 = SLIP_IN[k]["term"][0.1], SLIP_IN[k]["term"][0.3]
    pred = math.exp((math.log(t01)+math.log(t03))/2)
    print(f"INTERP_CHECK {k} pred_term_at_0.2pct={pred:.4f} actual1773={actual} diff_pct={(pred/actual-1)*100:+.2f}%")
print()
print("== 联合表: 每线 容量上限(万元, p10档/中位档 x 占比1/3/5%) x 滑点终值(0.1/0.3/0.5%) ==")
print("读法: 本金(当期仓位)<=对应cap 且 实际额外滑点=该档 时, 终值中位=该档数字; 占比与滑点无已核实映射, 不可跨格推因果")
JOINT = [  # (显示名, cap线, slip线)
    ("62single_1wan", "62single", "62single_1wan"),
    ("62single_10wan","62single", "62single_10wan"),
    ("W4",            "W4",       "W4"),
    ("62_8slot",      "62_8slot", "62_8slot"),
    ("panic",         "panic",    "panic"),
    ("combo",         None,       "combo"),
]
for name, capline, slipline in JOINT:
    caps = {}
    for q in ("p10","med"):
        caps[q] = [ (combo_cap_wan(q,sh) if capline is None else cap_wan(capline,q,sh)) for sh in SHARES ]
    terms = [SLIP_IN[slipline]["term"][s] for s in SLIPS]
    ge2 = [s for s,t in zip(SLIPS,terms) if t>=2]
    print(f"JOINT {name} cap_p10_wan[1/3/5%]={[round(c,1) for c in caps['p10']]} cap_med_wan={[round(c,1) for c in caps['med']]} "
          f"term[slip0.1/0.3/0.5%]={terms} slip档终值>=2:{ge2 if ge2 else '无'}")
print()
print("== 条件式可执行本金区间 (只描述; 下限除62单票实测本金外未核实) ==")
print("区间形式: (下限, cap] ; cap取占比1%保守档与3%档并列, p10档=90%交易可承接/中位档=典型交易(1774定义)")
for name, capline, slipline in JOINT:
    def C(q,sh): return combo_cap_wan(q,sh) if capline is None else cap_wan(capline,q,sh)
    lower = "1万/10万两档实测(1773)" if name.startswith("62single") else "未核实(原回测flat成本无本金口径)"
    print(f"RANGE {name} lower={lower} upper_share1%_p10/med_wan={C('p10',1):.1f}/{C('med',1):.1f} "
          f"upper_share3%_p10/med_wan={C('p10',3):.1f}/{C('med',3):.1f} upper_share5%_p10/med_wan={C('p10',5):.1f}/{C('med',5):.1f} "
          f"term_slip01/03/05={SLIP_IN[slipline]['term'][0.1]}/{SLIP_IN[slipline]['term'][0.3]}/{SLIP_IN[slipline]['term'][0.5]}")
print()
print("== 62单票实测本金在容量表中的位置 ==")
for prin_wan in (1,10):
    for q in ("p10","med"):
        share_implied = prin_wan / CAP_IN["62single"]["bind"][q] * 100
        print(f"POS62 prin={prin_wan}wan q={q} implied_share_of_bind_amt={share_implied:.3f}% cap1pct_wan={cap_wan('62single',q,1):.1f} within1pct={prin_wan<=cap_wan('62single',q,1)}")
print()
print("SUMMARY slip0.3%起六行终值全<2(1773); slip0.1%仅W4估算2.868与62单票复跑2.4260/2.7549>=2, "
      "但W4竞价容量/带内口径未核实、62单票偶半<2(1773), 全部降级观察不报过线")
print("SUMMARY 容量最紧62单票(1%上限p10档11.7万/中位档25.8万), 最宽combo(141.4/419.0万,袖套近似未核实); "
      "放大本金靠多槽多线而非单票加仓, 且占比放大是否推高滑点未核实")
print("DONE")
