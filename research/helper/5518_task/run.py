#!/usr/bin/env python3
"""5518 恐慌腿顺序归属构成审计(续5513):顺序A去一槽分母效应为0/顺序B计入
与代表同额的逐槽构成,只审计,formal_pass=0,不报过线。

口径沿5513/5508:原双计分母T=2g+rr,去重分母D=g+rr;g=P2镜像对(base/mean
4月槽1,强制)逐槽低档毛缺口,rr=其余低档P5(base 4月槽2,强制)缺口,
高档/单档9槽缺口按定义0。顺序A=先去分子(分母仍T)后缩分母;
顺序B=先缩分母(分子仍原)后去分子;对称为两顺序平均(Shapley记账约定)。
本项新分解:逐12槽分子/分母/中间份额/顺序摆幅(B-A)/交互项归属,
及各顺序分母效应池内的逐槽占比。纯算术记账;顺序归属非可观测真值,
去重独立样本含义/修复真值未核实,不作修正结论、不选优、不立过滤、不扫阈值。
数据自带:g/rr为5513冻结引擎重算的高精度值(5513报告舍入g=0.005530、
rr=0.000423),本脚本不读外部数据;锚点数字沿5513 P2固定表断言复现。"""

# ---- 自带数据(沿5513) ----
g = 0.005530207824368888    # P2镜像对逐槽缺口(base/mean 4月槽1各一)
rr = 0.00042334305883964113  # 其余低档P5缺口(base 4月槽2)
T = 2 * g + rr               # 原双计分母
D = g + rr                   # 去重分母(只计一槽代表)
k = g / rr
assert abs(round(T, 6) - 0.011484) < 5e-7 and abs(round(D, 6) - 0.005954) < 5e-7
assert abs(round(g, 6) - 0.005530) < 5e-7 and abs(round(rr, 6) - 0.000423) < 5e-7
assert abs(round(k, 4) - 13.0632) < 5e-5

# 12槽:(名称,同分/强制,角色,原缺口x,去重缺口xp);顺序同5513 SLOT5513行
SLOTS = [
    ("3月对 base槽1", "同分", "高档/单档(缺口0)", 0.0, 0.0),
    ("3月对 base槽0", "同分", "高档/单档(缺口0)", 0.0, 0.0),
    ("3月对 zero槽0", "同分", "高档/单档(缺口0)", 0.0, 0.0),
    ("3月对 zero槽1", "同分", "高档/单档(缺口0)", 0.0, 0.0),
    ("3月对 mean槽1", "同分", "高档/单档(缺口0)", 0.0, 0.0),
    ("3月对 mean槽0", "同分", "高档/单档(缺口0)", 0.0, 0.0),
    ("4月对 base槽2", "强制", "其余低档P5(保留)", rr, rr),
    ("4月对 base槽1", "强制", "P2代表(保留)", g, g),
    ("4月对 zero槽1", "同分", "高档/单档(缺口0)", 0.0, 0.0),
    ("4月对 zero槽2", "同分", "高档/单档(缺口0)", 0.0, 0.0),
    ("4月对 mean槽1", "强制", "P2去一槽(移除)", g, 0.0),
    ("4月对 mean槽2", "强制", "高档/单档(缺口0)", 0.0, 0.0),
]
assert len(SLOTS) == 12
assert sum(1 for s in SLOTS if s[2].startswith("高档")) == 9

rows = []
for name, tied, role, x, xp in SLOTS:
    s_o, s_d = x / T, xp / D
    # 顺序A:先分子(x->xp,分母T)后分母(T->D);中间份额=xp/T
    numA = (xp - x) / T; denA = xp / D - xp / T; midA = xp / T
    # 顺序B:先分母(T->D,分子x)后分子(x->xp);中间份额=x/D
    denB = x / D - x / T; numB = (xp - x) / D; midB = x / D
    numS = (numA + numB) / 2; denS = (denA + denB) / 2
    # 交互项 I=(xp-x)*(1/D-1/T):顺序B相对A,分子效应多I、分母效应多-I
    inter = (xp - x) * (1 / D - 1 / T)
    assert abs(numA + denA - (s_d - s_o)) < 1e-12
    assert abs(numB + denB - (s_d - s_o)) < 1e-12
    assert abs(numS + denS - (s_d - s_o)) < 1e-12
    assert abs((numB - numA) - inter) < 1e-12 and abs((denB - denA) + inter) < 1e-12
    assert abs(midA - (s_o + numA)) < 1e-12 and abs(midB - (s_o + denB)) < 1e-12
    rows.append(dict(name=name, tied=tied, role=role, x=x, xp=xp, s_o=s_o, s_d=s_d,
                     numA=numA, denA=denA, midA=midA, denB=denB, numB=numB, midB=midB,
                     numS=numS, denS=denS, inter=inter))

rep = [r for r in rows if r["role"].startswith("P2代表")][0]
rem = [r for r in rows if r["role"].startswith("P2去一槽")][0]
rest = [r for r in rows if r["role"].startswith("其余")][0]
zero = [r for r in rows if r["role"].startswith("高档")]
tot = lambda key: sum(r[key] for r in rows)

# ---- 题目/5513数字断言复现 ----
# 顺序A去一槽分母效应为0;顺序B计入与代表同额+44.7325pp;对称+22.3662pp
assert rem["denA"] == 0.0
assert abs(round(rem["denB"] * 100, 4) - 44.7325) < 5e-5
assert abs(rem["denB"] - rep["denA"]) < 1e-12 and abs(rem["denB"] - rep["denB"]) < 1e-12
assert abs(round(rem["denS"] * 100, 4) - 22.3662) < 5e-5
assert abs(round(rep["denS"] * 100, 4) - 44.7325) < 5e-5
assert abs(round((rep["denS"] + rem["denS"]) * 100, 4) - 67.0987) < 5e-5
assert abs(round(rest["denS"] * 100, 4) - 3.4243) < 5e-5
assert abs(round(tot("denS") * 100, 4) - 70.5230) < 5e-5
assert all(r["numA"] == r["numB"] == r["denA"] == r["denB"] == r["inter"] == 0.0 for r in zero)
# 保留槽顺序不变(分子恒0、分母两顺序恒同);只有去一槽有摆幅/交互项
for r in (rep, rest):
    assert r["numA"] == r["numB"] == 0.0 and abs(r["denA"] - r["denB"]) < 1e-12
    assert r["inter"] == 0.0
assert sum(1 for r in rows if abs(r["inter"]) > 0) == 1  # 12槽中仅去一槽
# 去一槽全效应:份额48.1568%->0,变化-48.1568pp;两顺序分子/分母拆法
assert abs(round(rem["s_o"] * 100, 4) - 48.1568) < 5e-5 and rem["s_d"] == 0.0
assert abs(round(rem["numA"] * 100, 4) - (-48.1568)) < 5e-5
assert abs(round(rem["numB"] * 100, 4) - (-92.8892)) < 5e-5
assert abs(round(rem["numS"] * 100, 4) - (-70.5230)) < 5e-5
assert abs(round(rem["inter"] * 100, 4) - (-44.7325)) < 5e-5
assert abs(rem["inter"] + g * g / (T * D)) < 1e-12
# 摆幅:去一槽分母B-A=+44.7325pp、分子B-A=-44.7325pp,恰相消(总变化顺序不变)
assert abs(round((rem["denB"] - rem["denA"]) * 100, 4) - 44.7325) < 5e-5
assert abs(round((rem["numB"] - rem["numA"]) * 100, 4) - (-44.7325)) < 5e-5
# 各顺序分母效应池合计:A=+48.1568pp(=g/T)、B=+92.8892pp(=g/D)、对称+70.5230pp
assert abs(tot("denA") - g / T) < 1e-12 and abs(tot("denB") - g / D) < 1e-12
assert abs(round(tot("denA") * 100, 4) - 48.1568) < 5e-5
assert abs(round(tot("denB") * 100, 4) - 92.8892) < 5e-5
assert abs(tot("numA") + tot("denA")) < 1e-12 and abs(tot("numB") + tot("denB")) < 1e-12
assert abs(sum(r["s_d"] - r["s_o"] for r in rows)) < 1e-12
# 中间份额合计:A=D/T=51.8432%(先去分子未缩分母,合计<100%);
# B=T/D=192.8892%(先缩分母未去分子,合计>100%);两中间量均非归一份额
assert abs(tot("midA") - D / T) < 1e-12 and abs(tot("midB") - T / D) < 1e-12
assert abs(round(tot("midA") * 100, 4) - 51.8432) < 5e-5
assert abs(round(tot("midB") * 100, 4) - 192.8892) < 5e-5
assert abs(round((rep["midB"] + rem["midB"]) * 100, 4) - 185.7785) < 5e-5
# 各顺序分母池内占比:A代表92.8892%/去一槽0%/其余7.1108%;
# B代表48.1568%/去一槽48.1568%/其余3.6865%;对称63.4296%/31.7148%/4.8556%
for key, exp in (("denA", (92.8892, 0.0, 7.1108)),
                 ("denB", (48.1568, 48.1568, 3.6865)),
                 ("denS", (63.4296, 31.7148, 4.8556))):
    pool = tot(key)
    for r, e in zip((rep, rem, rest), exp):
        assert abs(round(r[key] / pool * 100, 4) - e) < 5e-5, (key, r["name"])
# P2组两顺序:den A+44.7325/B+89.4649/对称+67.0987;num A-48.1568/B-92.8892/对称-70.5230
assert abs(round((rep["denA"] + rem["denA"]) * 100, 4) - 44.7325) < 5e-5
assert abs(round((rep["denB"] + rem["denB"]) * 100, 4) - 89.4649) < 5e-5
assert abs(round((rep["numS"] + rem["numS"]) * 100, 4) - (-70.5230)) < 5e-5
assert abs(round(((rep["s_d"] + rem["s_d"]) - (rep["s_o"] + rem["s_o"])) * 100, 4) - (-3.4243)) < 5e-5
# k闭式:交互项=-k^2/((2k+1)(k+1));分母池A=k/(2k+1)、B=k/(k+1)
assert abs(rem["inter"] + k * k / ((2 * k + 1) * (k + 1))) < 1e-12
assert abs(tot("denA") - k / (2 * k + 1)) < 1e-12
assert abs(tot("denB") - k / (k + 1)) < 1e-12

print(f"ORD5518 顺序归属逐槽构成(续5513;T={T:.6f}=2g+rr -> D={D:.6f}=g+rr,"
      f"g={g:.6f},rr={rr:.6f},k={k:.4f};顺序A先去分子后缩分母,顺序B先缩分母后去分子,对称=两顺序平均)")
for r in rows:
    print(f" SLOT5518 {r['name']} {r['tied']} {r['role']}: 缺口{r['x']:.6f}->{r['xp']:.6f} "
          f"份额{r['s_o'] * 100:.4f}%->{r['s_d'] * 100:.4f}% 变化{(r['s_d'] - r['s_o']) * 100:+.4f}pp | "
          f"A分子{r['numA'] * 100:+.4f}/分母{r['denA'] * 100:+.4f}pp(中间{r['midA'] * 100:.4f}%) | "
          f"B分母{r['denB'] * 100:+.4f}/分子{r['numB'] * 100:+.4f}pp(中间{r['midB'] * 100:.4f}%) | "
          f"对称分子{r['numS'] * 100:+.4f}/分母{r['denS'] * 100:+.4f}pp | "
          f"摆幅B-A 分母{(r['denB'] - r['denA']) * 100:+.4f}/分子{(r['numB'] - r['numA']) * 100:+.4f}pp "
          f"交互项{r['inter'] * 100:+.4f}pp")
print(f"POOL5518 分母效应池合计:顺序A{tot('denA') * 100:+.4f}pp(=g/T;代表占{rep['denA'] / tot('denA'):.4%}/"
      f"去一槽占{rem['denA'] / tot('denA'):.4%}/其余占{rest['denA'] / tot('denA'):.4%}/高档9槽0.0000%) "
      f"顺序B{tot('denB') * 100:+.4f}pp(=g/D;代表占{rep['denB'] / tot('denB'):.4%}/"
      f"去一槽占{rem['denB'] / tot('denB'):.4%}/其余占{rest['denB'] / tot('denB'):.4%}) "
      f"对称{tot('denS') * 100:+.4f}pp(代表占{rep['denS'] / tot('denS'):.4%}/"
      f"去一槽占{rem['denS'] / tot('denS'):.4%}/其余占{rest['denS'] / tot('denS'):.4%});"
      f"分子效应池仅去一槽:A{rem['numA'] * 100:+.4f}/B{rem['numB'] * 100:+.4f}/对称{rem['numS'] * 100:+.4f}pp,其余11槽全0")
print(f"MID5518 中间份额合计(非归一,仅记账路径):顺序A{tot('midA') * 100:.4f}%(=D/T,先去分子合计<100%) "
      f"顺序B{tot('midB') * 100:.4f}%(=T/D,先缩分母合计>100%;其中P2两槽各{rep['midB'] * 100:.4f}%、"
      f"合计{(rep['midB'] + rem['midB']) * 100:.4f}%);终点两顺序同归一100.0000%")
print(f"INTER5518 交互项归属:12槽中仅去一槽交互项非零 I=(0-g)*(1/D-1/T)={rem['inter'] * 100:+.4f}pp"
      f"(=-g^2/(T*D)=-k^2/((2k+1)(k+1)));顺序B相对A分子效应多I({(rem['numB'] - rem['numA']) * 100:+.4f}pp)、"
      f"分母效应多-I({(rem['denB'] - rem['denA']) * 100:+.4f}pp,与代表分母效应同额),摆幅恰相消、总变化"
      f"{(rem['s_d'] - rem['s_o']) * 100:+.4f}pp顺序不变;对称把交互项各半分给分子/分母"
      f"(分子{rem['numA'] * 100:+.4f}{rem['inter'] / 2 * 100:+.4f}={rem['numS'] * 100:+.4f}pp、"
      f"分母{rem['denA'] * 100:+.4f}{-rem['inter'] / 2 * 100:+.4f}={rem['denS'] * 100:+.4f}pp),属记账约定非可观测真值")
print(f"GROUP5518 P2组:份额{(rep['s_o'] + rem['s_o']) * 100:.4f}%->{(rep['s_d'] + rem['s_d']) * 100:.4f}% "
      f"变化{((rep['s_d'] + rem['s_d']) - (rep['s_o'] + rem['s_o'])) * 100:+.4f}pp; "
      f"A分子{(rep['numA'] + rem['numA']) * 100:+.4f}+分母{(rep['denA'] + rem['denA']) * 100:+.4f}pp; "
      f"B分母{(rep['denB'] + rem['denB']) * 100:+.4f}+分子{(rep['numB'] + rem['numB']) * 100:+.4f}pp; "
      f"对称分子{(rep['numS'] + rem['numS']) * 100:+.4f}+分母{(rep['denS'] + rem['denS']) * 100:+.4f}pp"
      f"(代表{rep['denS'] * 100:+.4f}+去一槽{rem['denS'] * 100:+.4f},题目+67.0987pp断言复现);"
      f"代表交换(base<->mean)则代表/去一槽两行逐项互换、组级不变,不得选优")
print("UNVERIFIED5518 顺序归属(尤其去一槽对称分母+22.3662pp/对称分子-70.5230pp及交互项各半分)为两顺序"
      "平均的记账约定、非可观测真值,未核实;去重独立样本含义未核实(只计一槽为纯算术权重,非独立样本修正,"
      "不得报为修正后份额);修复真值(zero/mean孰真)未核实、不得选优;低档毛缺口为等比算术量非可实现"
      "反事实、经济含义未核实;构成样本外稳定性未核实;0.25%/1%成本下构成未算(仅@0.5%);周t/差值t未重跑;"
      "槽资本差上游成因/毒格与vr真值/真实成交价滑点/跨版本排序/互换回撤/盯市实现值/下游19项沿5513未核实")
print("formal_pass=0")
print("DONE 5518")
