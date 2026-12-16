#!/usr/bin/env python3
"""5523 恐慌腿交互项构成审计(续5518):唯一交互项 I=-44.7325pp 对称各半
分给分子/分母的逐槽构成,只审计,formal_pass=0,不报过线。

口径沿5518/5513:原双计分母T=2g+rr(舍入0.011484),去重分母D=g+rr;
g=P2镜像对(base/mean 4月槽1,强制)逐槽低档毛缺口(舍入0.005530),
rr=其余低档P5(base 4月槽2,强制)缺口(舍入0.000423),高档/单档9槽
缺口按定义0。顺序A=先去分子(分母仍T)后缩分母;顺序B=先缩分母
(分子仍原)后去分子;对称=两顺序平均。
本项只审计交互项本身:I=(xp-x)*(1/D-1/T)。顺序B相对A,分子效应多I、
分母效应多-I,摆幅相消;对称口径把I各半分——分子加I/2、分母减I/2
(即分子-22.3662pp、分母+22.3662pp,符号相反、量级各半)。
纯算术记账:各半分是记账约定、非可观测真值;修复真值(zero/mean孰真)
未核实、去重独立样本含义未核实,不作修正结论、不选优、不立过滤、
不扫阈值、不改冻结。数据自带:g/rr为5513冻结引擎重算的高精度值
(5518同源),本脚本不读外部数据;锚点数字沿5518断言复现。"""

# ---- 自带源量(沿5518;舍入锚点 T=0.011484,g=0.005530,rr=0.000423) ----
g = 0.005530207824368888    # P2镜像对逐槽缺口(base/mean 4月槽1各一)
rr = 0.00042334305883964113  # 其余低档P5缺口(base 4月槽2)
T = 2 * g + rr               # 原双计分母
D = g + rr                   # 去重分母(只计一槽代表)
k = g / rr
assert abs(round(T, 6) - 0.011484) < 5e-7
assert abs(round(g, 6) - 0.005530) < 5e-7
assert abs(round(rr, 6) - 0.000423) < 5e-7
assert abs(round(D, 6) - 0.005954) < 5e-7 and abs(D - (g + rr)) < 1e-15
assert abs(round(k, 4) - 13.0632) < 5e-5
assert abs((T - D) - g) < 1e-15  # 分母收缩量恰为一槽缺口g

# 12槽:(名称,同分/强制,角色,原缺口x,去重缺口xp);顺序同5518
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

# 分母因子对全12槽相同且非零:1/D-1/T=(T-D)/(T*D)=g/(T*D)
den_factor = 1 / D - 1 / T
assert den_factor > 0 and abs(den_factor - g / (T * D)) < 1e-9

rows = []
for name, tied, role, x, xp in SLOTS:
    dx = xp - x                      # 分子因子
    inter = dx * den_factor          # 交互项 I
    # 顺序A/B与对称(沿5518定义)
    numA = dx / T;        denA = xp / D - xp / T
    denB = x / D - x / T; numB = dx / D
    numS = (numA + numB) / 2; denS = (denA + denB) / 2
    # 摆幅:B-A 分子=I、分母=-I,逐槽相消,总变化顺序不变
    swing_num = numB - numA; swing_den = denB - denA
    assert abs(swing_num - inter) < 1e-12 and abs(swing_den + inter) < 1e-12
    assert abs(swing_num + swing_den) < 1e-12
    assert abs((numA + denA) - (numB + denB)) < 1e-12
    # 对称各半:分子=numA+I/2,分母=denA-I/2
    assert abs(numS - (numA + inter / 2)) < 1e-12
    assert abs(denS - (denA - inter / 2)) < 1e-12
    rows.append(dict(name=name, tied=tied, role=role, x=x, xp=xp, dx=dx,
                     inter=inter, numA=numA, denA=denA, numB=numB, denB=denB,
                     numS=numS, denS=denS,
                     swing_num=swing_num, swing_den=swing_den))

rep = [r for r in rows if r["role"].startswith("P2代表")][0]
rem = [r for r in rows if r["role"].startswith("P2去一槽")][0]
rest = [r for r in rows if r["role"].startswith("其余")][0]
zero = [r for r in rows if r["role"].startswith("高档")]
tot = lambda key: sum(r[key] for r in rows)

# ---- 题目数字断言复现:I=-44.7325pp、对称各半22.3662pp ----
assert abs(round(rem["inter"] * 100, 4) - (-44.7325)) < 5e-5
assert abs(round(rem["inter"] / 2 * 100, 4) - (-22.3662)) < 5e-5   # 分子得I/2
assert abs(round(-rem["inter"] / 2 * 100, 4) - 22.3662) < 5e-5      # 分母得-I/2
# 对称落点沿5518:去一槽分子-70.5230pp/分母+22.3662pp
assert abs(round(rem["numS"] * 100, 4) - (-70.5230)) < 5e-5
assert abs(round(rem["denS"] * 100, 4) - 22.3662) < 5e-5
assert abs(round(rem["numA"] * 100, 4) - (-48.1568)) < 5e-5 and rem["denA"] == 0.0
assert abs(round(rem["numB"] * 100, 4) - (-92.8892)) < 5e-5
assert abs(round(rem["denB"] * 100, 4) - 44.7325) < 5e-5

# ---- 12槽逐槽交互项构成:仅去一槽非零,其余11槽I=0 ----
assert sum(1 for r in rows if abs(r["inter"]) > 0) == 1
assert all(r["inter"] == 0.0 for r in zero)                 # 高档/单档9槽
assert rep["inter"] == 0.0 and rest["inter"] == 0.0         # 保留2槽
# I=0的原因统一是分子因子dx=0(保留槽xp=x、高档槽x=xp=0);
# 分母因子对全槽同为非零正数,不构成区分
assert all(r["dx"] == 0.0 for r in rows if r is not rem)
assert rem["dx"] == -g
# I=0槽对称=A=B(各半分到的是0);去一槽三口径互不相同
for r in rows:
    if r is not rem:
        assert abs(r["numS"] - r["numA"]) < 1e-15 and abs(r["denS"] - r["denA"]) < 1e-15
        assert abs(r["numB"] - r["numA"]) < 1e-15 and abs(r["denB"] - r["denA"]) < 1e-15
# 全槽合计:I合计=-44.7325pp,摆幅合计相消,对称各半合计∓22.3662pp
assert abs(round(tot("inter") * 100, 4) - (-44.7325)) < 5e-5
assert abs(tot("swing_num") + tot("swing_den")) < 1e-12
assert abs(round(tot("swing_num") * 100, 4) - (-44.7325)) < 5e-5
assert abs(round(tot("swing_den") * 100, 4) - 44.7325) < 5e-5
# P2组交互项=去一槽一项(代表为0),组对称分母+67.0987pp沿5518
assert abs((rep["inter"] + rem["inter"]) - rem["inter"]) < 1e-15
assert abs(round((rep["denS"] + rem["denS"]) * 100, 4) - 67.0987) < 5e-5

# ---- I的因子分解(同一数的四种写法,逐项断言等价) ----
# (1) 定义式:I=(0-g)*(1/D-1/T)
assert abs(rem["inter"] - (-g) * (1 / D - 1 / T)) < 1e-12
# (2) 闭式:I=-g^2/(T*D)=-k^2/((2k+1)(k+1))
assert abs(rem["inter"] + g * g / (T * D)) < 1e-12
assert abs(rem["inter"] + k * k / ((2 * k + 1) * (k + 1))) < 1e-12
# (3) 份额乘积:I=-(g/T)*(g/D)=-(原份额48.1568%)*(去重代表份额92.8892%)
assert abs(rem["inter"] + (g / T) * (g / D)) < 1e-12
assert abs(round(g / T * 100, 4) - 48.1568) < 5e-5
assert abs(round(g / D * 100, 4) - 92.8892) < 5e-5
# (4) 与顺序量关系:I=-去一槽B分母效应=-代表分母效应(同额反号)
assert abs(rem["inter"] + rem["denB"]) < 1e-12
assert abs(rem["inter"] + rep["denS"]) < 1e-12
# 量级比:|I|/|去一槽总变化-48.1568pp|=g/D=92.8892%;|I|/B分母池92.8892pp=g/T
assert abs(abs(rem["inter"]) / abs(rem["numA"] + rem["denA"]) - g / D) < 1e-12
assert abs(abs(rem["inter"]) / tot("denB") - g / T) < 1e-12

# ---- 分配约定审计:分子=numA+λI、分母=denA-λI;λ=0即A、λ=1即B、λ=1/2对称 ----
# 只核三点,不扫λ:任一λ下总变化恒-48.1568pp,拆法随约定而变,无观测可裁
for lam, exp_num, exp_den in ((0.0, -48.1568, 0.0),
                              (0.5, -70.5230, 22.3662),
                              (1.0, -92.8892, 44.7325)):
    num_l = rem["numA"] + lam * rem["inter"]
    den_l = rem["denA"] - lam * rem["inter"]
    assert abs(round(num_l * 100, 4) - exp_num) < 5e-5
    assert abs(round(den_l * 100, 4) - exp_den) < 5e-5
    assert abs((num_l + den_l) - (rem["numA"] + rem["denA"])) < 1e-12
# 代表交换(base<->mean):I随去一槽身份走、量级不变,组级不变,不得选优
assert abs((-g) * den_factor - rem["inter"]) < 1e-15

print(f"INTER5523 交互项构成审计(续5518;T={T:.6f}=2g+rr -> D={D:.6f}=g+rr,"
      f"g={g:.6f},rr={rr:.6f},k={k:.4f};I=(xp-x)*(1/D-1/T),分母因子1/D-1/T={den_factor:.4f}"
      f"=g/(T*D)对全12槽相同且非零)")
for r in rows:
    print(f" SLOT5523 {r['name']} {r['tied']} {r['role']}: 分子因子dx={r['dx']:+.6f} "
          f"I=dx*(1/D-1/T)={r['inter'] * 100:+.4f}pp | 对称各半 分子得I/2={(r['inter'] / 2 * 100) or 0.0:+.4f}pp/"
          f"分母得-I/2={(-r['inter'] / 2 * 100) or 0.0:+.4f}pp | 对称分子{r['numS'] * 100:+.4f}/"
          f"分母{r['denS'] * 100:+.4f}pp | 摆幅B-A 分子{r['swing_num'] * 100:+.4f}/"
          f"分母{r['swing_den'] * 100:+.4f}pp(相消)")
print(f"FACTOR5523 唯一非零I(去一槽)四式等价:I=(0-g)*(1/D-1/T)={rem['inter'] * 100:+.4f}pp "
      f"=-g^2/(T*D)=-k^2/((2k+1)(k+1)) =-(g/T)*(g/D)=-({g / T * 100:.4f}%)*({g / D * 100:.4f}%) "
      f"=-去一槽B分母效应=-代表分母效应;|I|/|总变化{rem['numA'] * 100:+.4f}pp|={g / D:.4%}(=g/D),"
      f"|I|/B分母池{tot('denB') * 100:+.4f}pp={g / T:.4%}(=g/T)")
print(f"HALF5523 对称各半:分子{rem['numA'] * 100:+.4f}{rem['inter'] / 2 * 100:+.4f}={rem['numS'] * 100:+.4f}pp、"
      f"分母{rem['denA'] * 100:+.4f}{-rem['inter'] / 2 * 100:+.4f}={rem['denS'] * 100:+.4f}pp;"
      f"其余11槽I=0(分子因子dx=0:保留2槽xp=x、高档/单档9槽x=xp=0),各半分到0、对称=A=B;"
      f"12槽I合计{tot('inter') * 100:+.4f}pp,P2组I同此一项(代表I=0),组对称分母"
      f"{(rep['denS'] + rem['denS']) * 100:+.4f}pp沿5518")
print(f"SWING5523 顺序摆幅:仅去一槽 分子B-A={rem['swing_num'] * 100:+.4f}pp(=I)、"
      f"分母B-A={rem['swing_den'] * 100:+.4f}pp(=-I),恰相消;12槽摆幅合计 分子"
      f"{tot('swing_num') * 100:+.4f}/分母{tot('swing_den') * 100:+.4f}pp相消,"
      f"每槽总变化顺序不变(去一槽恒{(rem['numA'] + rem['denA']) * 100:+.4f}pp)")
print("LAMBDA5523 分配约定:分子=numA+λI、分母=denA-λI,λ=0即顺序A(-48.1568/+0.0000pp)、"
      "λ=1/2对称(-70.5230/+22.3662pp)、λ=1即顺序B(-92.8892/+44.7325pp),三点总变化恒-48.1568pp;"
      "各半分(λ=1/2)是记账约定、非可观测真值,无观测可裁λ,未核实")
print("UNVERIFIED5523 交互项各半分及对称分子-70.5230pp/分母+22.3662pp为两顺序平均的记账约定、"
      "非可观测真值,未核实;修复真值(zero/mean孰真)未核实、不得选优;去重独立样本含义未核实"
      "(只计一槽为纯算术权重,非独立样本修正,不得报为修正后份额);低档毛缺口为等比算术量非可实现"
      "反事实、经济含义未核实;构成样本外稳定性未核实;0.25%/1%成本下构成未算(仅@0.5%);"
      "周t/差值t未重跑;槽资本差上游成因/毒格与vr真值/真实成交价滑点/跨版本排序/互换回撤/"
      "盯市实现值/下游19项沿5518未核实")
print("formal_pass=0")
print("DONE 5523")
