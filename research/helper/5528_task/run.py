#!/usr/bin/env python3
"""5528 恐慌腿分母因子构成审计(续5523):分母因子 F=1/D-1/T=80.8875
全槽相同与 dx 决定 I 非零的逐槽构成,只审计,formal_pass=0,不报过线。

口径沿5523/5518/5513:原双计分母 T=2g+rr(舍入0.011484),去重分母
D=g+rr(舍入0.005954);g=P2镜像对(base/mean 4月槽1,强制)逐槽低档
毛缺口(舍入0.005530),rr=其余低档P5(base 4月槽2,强制)缺口
(舍入0.000423),高档/单档9槽缺口按定义0。交互项 I=(xp-x)*F,
F=1/D-1/T;顺序A分母效应=xp*F,顺序B分母效应=x*F,对称=两顺序平均。
本项只审计 F 本身的构成与逐槽作用:F 由聚合分母 T/D 定义、不存在
槽级分母,故全槽相同是定义性的、非经验发现;槽间差异只经 dx(对 I)
与 x/xp(对分母效应)进入。纯算术记账:修复真值(zero/mean孰真)
未核实、去重独立样本含义未核实,不作修正结论、不选优、不立过滤、
不扫阈值、不改冻结。数据自带:g/rr为5513冻结引擎重算的高精度值
(5518/5523同源),本脚本不读外部数据;锚点数字沿5523断言复现。"""

# ---- 自带源量(沿5523;舍入锚点 T=0.011484,g=0.005530,rr=0.000423) ----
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

# ---- 分母因子 F 的构成(题目数字断言复现) ----
F = 1 / D - 1 / T
assert abs(round(F, 4) - 80.8875) < 5e-5            # 题目数字
assert abs(round(1 / D, 4) - 167.9670) < 5e-5
assert abs(round(1 / T, 4) - 87.0795) < 5e-5
assert F > 0                                        # D<T 故 F 为正
# 四式等价:(T-D)/(T*D)=g/(T*D);(1/T)*(g/D);(1/D)*(g/T);
# (1/rr)*k/((k+1)*(2k+1))(因 T=rr*(2k+1),D=rr*(k+1))
assert abs(F - (T - D) / (T * D)) < 1e-9
assert abs(F - g / (T * D)) < 1e-9
assert abs(F - (1 / T) * (g / D)) < 1e-9
assert abs(F - (1 / D) * (g / T)) < 1e-9
assert abs(F - (1 / rr) * k / ((k + 1) * (2 * k + 1))) < 1e-9
assert abs(round(1 / rr, 4) - 2362.1505) < 5e-5
assert abs(round(k / ((k + 1) * (2 * k + 1)), 8) - 0.03424315) < 5e-9
# 分子 T-D=g 的构成:T=2g+rr,D=g+rr,rr 相消、一份 g(代表槽)相消,
# 只剩去一槽的一份 g——F 的分子算术上 100% 来自去一槽缺口
assert abs((T - D) - g) < 1e-15
assert abs(((2 * g + rr) - (g + rr)) - g) < 1e-15
# 相对量级:D 是 T 的 51.8432%(收缩 48.1568%=g/T);
# 1/D 比 1/T 高 92.8892%(=g/D),T/D=1.9289
assert abs(round(D / T * 100, 4) - 51.8432) < 5e-5
assert abs(round((1 - D / T) * 100, 4) - 48.1568) < 5e-5
assert abs(round(g / T * 100, 4) - 48.1568) < 5e-5
assert abs(round((T / D - 1) * 100, 4) - 92.8892) < 5e-5
assert abs(round(g / D * 100, 4) - 92.8892) < 5e-5
assert abs(round(T / D, 4) - 1.9289) < 5e-5
# 尺度翻译(纯算术,非阈值扫描):dx 每 0.001,I 变动 8.0887pp
assert abs(round(0.001 * F * 100, 4) - 8.0887) < 5e-5

# 12槽:(名称,同分/强制,角色,原缺口x,去重缺口xp);顺序同5523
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
# 聚合分母即逐槽缺口之和:T=sum(x),D=sum(xp)——F 无槽级对应物
assert abs(sum(s[3] for s in SLOTS) - T) < 1e-15
assert abs(sum(s[4] for s in SLOTS) - D) < 1e-15

rows = []
for name, tied, role, x, xp in SLOTS:
    f_i = 1 / D - 1 / T          # 每槽面对同一聚合 F,定义性相同
    dx = xp - x                  # 分子因子
    inter = dx * f_i             # 交互项 I
    denA = xp * f_i              # 顺序A分母效应=xp/D-xp/T
    denB = x * f_i               # 顺序B分母效应=x/D-x/T
    denS = (denA + denB) / 2     # 对称分母效应
    assert abs(denA - (xp / D - xp / T)) < 1e-12
    assert abs(denB - (x / D - x / T)) < 1e-12
    # F>0 非零:I 非零 <=> dx 非零;sign(I)=sign(dx)
    assert (abs(inter) > 0) == (dx != 0.0)
    if dx != 0.0:
        assert (inter > 0) == (dx > 0)
    # 分母效应摆幅 denB-denA=(x-xp)*F=-I,逐槽成立
    assert abs((denB - denA) + inter) < 1e-12
    rows.append(dict(name=name, tied=tied, role=role, x=x, xp=xp, dx=dx,
                     f=f_i, inter=inter, denA=denA, denB=denB, denS=denS))

rep = [r for r in rows if r["role"].startswith("P2代表")][0]
rem = [r for r in rows if r["role"].startswith("P2去一槽")][0]
rest = [r for r in rows if r["role"].startswith("其余")][0]
zero = [r for r in rows if r["role"].startswith("高档")]
tot = lambda key: sum(r[key] for r in rows)

# ---- F 全槽相同:逐槽 F 极差/方差为 0(定义性,非经验发现) ----
assert max(r["f"] for r in rows) - min(r["f"] for r in rows) == 0.0
assert all(r["f"] == F for r in rows)

# ---- dx 决定 I 非零:仅去一槽 dx=-g,I=-44.7325pp(沿5523) ----
assert sum(1 for r in rows if r["dx"] != 0.0) == 1
assert sum(1 for r in rows if abs(r["inter"]) > 0) == 1
assert rem["dx"] == -g
assert abs(round(rem["inter"] * 100, 4) - (-44.7325)) < 5e-5
assert all(r["inter"] == 0.0 for r in rows if r is not rem)
# dx=0 的两类:保留2槽 xp=x>0;高档/单档9槽 x=xp=0
assert rep["dx"] == 0.0 and rep["x"] == g and rest["dx"] == 0.0 and rest["x"] == rr
assert all(r["x"] == 0.0 and r["xp"] == 0.0 for r in zero)

# ---- F 相同不等于分母效应相同:分母效应=x/xp 乘 F,逐槽分化 ----
# 保留槽 I=0 但分母效应非零:代表 +44.7325pp、其余低档 +3.4243pp(A=B=S)
assert abs(round(rep["denS"] * 100, 4) - 44.7325) < 5e-5
assert rep["denA"] == rep["denB"] == rep["denS"]
assert abs(round(rest["denS"] * 100, 4) - 3.4243) < 5e-5
assert rest["denA"] == rest["denB"] == rest["denS"]
# 去一槽:denA=0(xp=0)、denB=+44.7325pp(x=g)、denS=+22.3662pp
assert rem["denA"] == 0.0
assert abs(round(rem["denB"] * 100, 4) - 44.7325) < 5e-5
assert abs(round(rem["denS"] * 100, 4) - 22.3662) < 5e-5
# 高档/单档9槽:x=xp=0,F 再大也乘出 0
assert all(r["denA"] == r["denB"] == r["denS"] == 0.0 for r in zero)
# 代表与去一槽 denB 同额(g*F):F 的分子来自去一槽 g,作用却及于代表槽
assert abs(rep["denB"] - rem["denB"]) < 1e-15
assert abs(g * F + rem["inter"]) < 1e-12  # g*F=-I

# ---- 合计闭环:sum(denB)=T*F=g/D,sum(denA)=D*F=g/T,差=g*F=-I合计 ----
assert abs(tot("denB") - T * F) < 1e-12
assert abs(tot("denB") - g / D) < 1e-12
assert abs(round(tot("denB") * 100, 4) - 92.8892) < 5e-5
assert abs(tot("denA") - D * F) < 1e-12
assert abs(tot("denA") - g / T) < 1e-12
assert abs(round(tot("denA") * 100, 4) - 48.1568) < 5e-5
assert abs(round(tot("denS") * 100, 4) - 70.5230) < 5e-5
assert abs((tot("denB") - tot("denA")) - g * F) < 1e-12
assert abs((tot("denB") - tot("denA")) + tot("inter")) < 1e-12
assert abs(round(tot("inter") * 100, 4) - (-44.7325)) < 5e-5

# ---- 恒等式判读(算术恒等,非观测/非参数扫描) ----
# F=0(即 D=T)时任一 dx 都给 I=0;dx=0 时任一 F 都给 I=0。
# 本例 F 非零由 T-D=g>0 保证,故 I 的逐槽区分完全落在 dx 上。
assert (0.0 * rem["dx"]) == 0.0 and (F * 0.0) == 0.0
assert T - D > 0 and F > 0
# 代表交换(base<->mean):T/D/F 不变,dx 非零槽身份互换,I 量级不变
assert abs((-g) * F - rem["inter"]) < 1e-15

print(f"DENF5528 分母因子构成审计(续5523;T={T:.6f}=2g+rr -> D={D:.6f}=g+rr,"
      f"g={g:.6f},rr={rr:.6f},k={k:.4f};F=1/D-1/T={1 / D:.4f}-{1 / T:.4f}={F:.4f},"
      f"对全12槽相同且为正,I=dx*F)")
for r in rows:
    print(f" SLOT5528 {r['name']} {r['tied']} {r['role']}: F={r['f']:.4f} "
          f"x={r['x']:.6f} xp={r['xp']:.6f} dx={r['dx']:+.6f} "
          f"I=dx*F={r['inter'] * 100:+.4f}pp | 分母效应 A=xp*F={r['denA'] * 100:+.4f}/"
          f"B=x*F={r['denB'] * 100:+.4f}/对称={r['denS'] * 100:+.4f}pp")
print(f"COMPOSE5528 F四式等价:F=(T-D)/(T*D)=g/(T*D)={F:.4f} =(1/T)*(g/D)="
      f"{1 / T:.4f}*92.8892% =(1/D)*(g/T)={1 / D:.4f}*48.1568% "
      f"=(1/rr)*k/((k+1)*(2k+1))={1 / rr:.4f}*0.03424315;"
      f"分子T-D=g:T=2g+rr与D=g+rr中rr相消、代表槽一份g相消,只剩去一槽一份g"
      f"(F分子算术上100%来自去一槽,作用却及全槽);D/T=51.8432%(收缩48.1568%=g/T),"
      f"1/D较1/T高92.8892%(=g/D),T/D=1.9289;dx每0.001对应I变动8.0887pp(纯尺度翻译)")
print(f"DX5528 dx决定I非零:F>0非零故I非零<=>dx非零、sign(I)=sign(dx);"
      f"12槽仅去一槽dx=-g={rem['dx']:+.6f},I={rem['inter'] * 100:+.4f}pp;"
      f"保留2槽dx=0(xp=x>0)、高档/单档9槽dx=0(x=xp=0),I全+0.0000pp;"
      f"F全槽极差0.0000——F由聚合分母T=sum(x)/D=sum(xp)定义、无槽级分母,"
      f"全槽相同是定义性的、非经验发现,槽间差异只经dx(对I)与x/xp(对分母效应)进入")
print(f"DENEFF5528 F相同不等于分母效应相同:代表I=0但分母效应A=B=对称="
      f"{rep['denS'] * 100:+.4f}pp,其余低档I=0但分母效应{rest['denS'] * 100:+.4f}pp,"
      f"去一槽A{rem['denA'] * 100:+.4f}/B{rem['denB'] * 100:+.4f}/对称{rem['denS'] * 100:+.4f}pp,"
      f"高档/单档9槽全0;代表与去一槽B分母效应同额g*F={g * F * 100:.4f}pp=-I;"
      f"合计sum(B)=T*F=g/D={tot('denB') * 100:+.4f}pp,sum(A)=D*F=g/T="
      f"{tot('denA') * 100:+.4f}pp,sum(对称)={tot('denS') * 100:+.4f}pp,"
      f"差g*F=-I合计{tot('inter') * 100:+.4f}pp闭环")
print("IDENT5528 恒等式判读:F=0(D=T)时任一dx给I=0、dx=0时任一F给I=0(算术恒等,"
      "非观测/非参数扫描);本例T-D=g>0保证F非零,故I逐槽区分完全落在dx上;"
      "代表交换T/D/F不变、dx非零槽身份互换、I量级不变,不得据此选优")
print("UNVERIFIED5528 F=80.8875为聚合缺口倒数差的算术量,其经济含义未核实;"
      "F分子100%来自去一槽为算术归属、非因果归属,未核实;修复真值(zero/mean孰真)"
      "未核实、不得选优;去重独立样本含义未核实(只计一槽为纯算术权重,非独立样本修正,"
      "不得报为修正后份额);低档毛缺口为等比算术量非可实现反事实、经济含义未核实;"
      "构成样本外稳定性未核实;0.25%/1%成本下构成未算(仅@0.5%);周t/差值t未重跑;"
      "槽资本差上游成因/毒格与vr真值/真实成交价滑点/跨版本排序/互换回撤/"
      "盯市实现值/下游19项沿5523/5518未核实")
print("formal_pass=0")
print("DONE 5528")
