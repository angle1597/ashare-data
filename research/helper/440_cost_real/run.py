#!/usr/bin/env python3
"""440 真实成本分项账: 佣金+印花税+过户费+冲击, 1万/10万 x W4单票/62八槽.

纯算术情景测算, 不加载任何行情数据 (不 unpickle).
费率假设 (任务给定, 本轮未联网核实, 标未核实):
  佣金 万2.5 (0.025%/边), 最低 5 元/笔/边; 另算免五情景.
  印花税 卖出 0.05%; 过户费 0.001%/边.
冲击: 平方根模型 per-side impact = k * sqrt(participation),
  participation = 单笔金额 / 执行窗口成交额, 窗口成交额 = f * 日成交额(ADV).
  k = Y * sigma_daily: 中央 k=1% (如 Y=0.4, sigma=2.5%), 敏感性 k in {0.5,1,2}%.
中央情景 (未核实, 仅为量级锚点, 敏感性表覆盖其邻域):
  W4: ADV=1亿, 买入=开盘竞价窗口 f=3%, 卖出窗口 f=20%.
  62: ADV=5000万 (冷门), 买卖窗口各 f=20%.
另给全天参与率口径 (f=100%, 冲击下界).
"""
import math

COMM_RATE = 0.00025      # 万2.5 / 边
COMM_MIN = 5.0           # 元 / 笔 / 边
STAMP = 0.0005           # 卖出 0.05%
TRANSFER = 0.00001       # 0.001% / 边
TIERS = [0.0025, 0.005, 0.01]

STRUCTS = [  # (名称, 槽数, 中央ADV元, f_buy, f_sell)
    ("W4单票", 1, 1e8, 0.03, 0.20),
    ("62八槽", 8, 5e7, 0.20, 0.20),
]
CAPITALS = [10_000, 100_000]


def explicit(order, min_comm=True):
    """单槽往返显性成本 (元, 明细dict). 买卖金额近似相等=order."""
    c_buy = max(order * COMM_RATE, COMM_MIN) if min_comm else order * COMM_RATE
    c_sell = c_buy
    stamp = order * STAMP
    transfer = 2 * order * TRANSFER
    return c_buy + c_sell + stamp + transfer, dict(
        comm_buy=c_buy, comm_sell=c_sell, stamp=stamp, transfer=transfer)


def impact_rt(order, adv, f_buy, f_sell, k):
    """往返冲击 (% of order): 买卖两边平方根模型相加."""
    pb, ps = order / (f_buy * adv), order / (f_sell * adv)
    return k * (math.sqrt(pb) + math.sqrt(ps)), pb, ps


def pct(x):
    return f"{x*100:.4f}%"


print("== 1. 显性成本分项 (往返, % of 本金; 买卖金额近似相等) ==")
print(f"{'结构':<8}{'本金':>8}{'单槽':>9}{'佣金买':>9}{'佣金卖':>9}{'印花税':>9}"
      f"{'过户费':>9}{'显性合计':>10}{'显性元':>9}  最低佣金绑定?")
for name, slots, adv, fb, fs in STRUCTS:
    for cap in CAPITALS:
        order = cap / slots
        tot, d = explicit(order)
        # 组合口径: 每槽同额, % 与单槽相同, 元数 x 槽数
        print(f"{name:<8}{cap:>8}{order:>9.0f}"
              f"{pct(d['comm_buy']/order):>10}{pct(d['comm_sell']/order):>10}"
              f"{pct(d['stamp']/order):>10}{pct(d['transfer']/order):>10}"
              f"{pct(tot/order):>11}{tot*slots:>9.2f}  "
              f"{'是' if order*COMM_RATE < COMM_MIN else '否'}"
              f" (万2.5应收{order*COMM_RATE:.2f}元)")
print()
print("免五情景显性合计 (%):")
for name, slots, adv, fb, fs in STRUCTS:
    for cap in CAPITALS:
        order = cap / slots
        tot, _ = explicit(order, min_comm=False)
        print(f"  {name} 本金{cap}: {pct(tot/order)}")

print()
print("== 2. 中央情景总成本 = 显性 + 冲击 (k=1%, 窗口参与率) ==")
print(f"{'结构':<8}{'本金':>8}{'显性':>10}{'参与率买':>11}{'参与率卖':>11}"
      f"{'冲击往返':>11}{'总成本':>10}  vs 0.25/0.5/1%档")
for name, slots, adv, fb, fs in STRUCTS:
    for cap in CAPITALS:
        order = cap / slots
        ex, _ = explicit(order)
        ex /= order
        imp, pb, ps = impact_rt(order, adv, fb, fs, 0.01)
        tot = ex + imp
        vs = "/".join(f"{'低于' if tot < t else '高于'}{t*100:g}%" for t in TIERS)
        print(f"{name:<8}{cap:>8}{pct(ex):>11}{pct(pb):>12}{pct(ps):>12}"
              f"{pct(imp):>12}{pct(tot):>11}  {vs}")

print()
print("== 3. 全天参与率口径 (f=100%双边, k=1%, 冲击下界) 总成本 ==")
for name, slots, adv, fb, fs in STRUCTS:
    for cap in CAPITALS:
        order = cap / slots
        ex, _ = explicit(order); ex /= order
        imp, pb, ps = impact_rt(order, adv, 1.0, 1.0, 0.01)
        print(f"  {name} 本金{cap}: 参与率/边={pct(pb)} 冲击往返={pct(imp)} "
              f"总={pct(ex+imp)}")

print()
print("== 4. 冲击参数敏感性: 总成本 (%) , 中央ADV/窗口, k in {0.5,1,2}% ==")
print("   k=Y*sigma: k=0.5%~(Y0.25,sigma2% / Y0.5,sigma1%); "
      "k=1%~(Y0.4,sigma2.5%); k=2%~(Y0.8,sigma2.5% / Y0.5,sigma4%)")
for name, slots, adv, fb, fs in STRUCTS:
    for cap in CAPITALS:
        order = cap / slots
        ex, _ = explicit(order); ex /= order
        row = []
        for k in (0.005, 0.01, 0.02):
            imp, _, _ = impact_rt(order, adv, fb, fs, k)
            row.append(f"k={k*100:g}%:{pct(ex+imp)}")
        print(f"  {name} 本金{cap}: " + "  ".join(row))

print()
print("== 5. ADV 敏感性: 总成本 (%), k=1%, 中央窗口 f ==")
advs = [2e7, 5e7, 1e8, 2e8, 5e8]
print(f"{'结构/本金':<16}" + "".join(f"{'ADV'+format(a/1e8,'g')+'亿':>12}" for a in advs))
for name, slots, adv0, fb, fs in STRUCTS:
    for cap in CAPITALS:
        order = cap / slots
        ex, _ = explicit(order); ex /= order
        cells = []
        for adv in advs:
            imp, _, _ = impact_rt(order, adv, fb, fs, 0.01)
            cells.append(f"{pct(ex+imp):>12}")
        print(f"{name+'/'+str(cap):<16}" + "".join(cells))

print()
print("== 6. W4 竞价窗口 f_buy 敏感性: 总成本 (%), k=1%, ADV=1亿, f_sell=20% ==")
for cap in CAPITALS:
    order = cap
    ex, _ = explicit(order); ex /= order
    cells = []
    for fb in (0.01, 0.02, 0.03, 0.05, 0.10, 1.0):
        imp, pb, _ = impact_rt(order, 1e8, fb, 0.20, 0.01)
        cells.append(f"f={fb*100:g}%:{pct(ex+imp)}(参与率{pct(pb)})")
    print(f"  W4 本金{cap}: " + "  ".join(cells))

print()
print("== 7. 档位余量: 显性成本占档位比例 & 冲击预算 (档位-显性, pp) ==")
for name, slots, adv, fb, fs in STRUCTS:
    for cap in CAPITALS:
        order = cap / slots
        ex, _ = explicit(order); ex /= order
        imp, _, _ = impact_rt(order, adv, fb, fs, 0.01)
        print(f"  {name} 本金{cap}: 显性={pct(ex)} 中央冲击={pct(imp)}; " +
              "; ".join(f"{t*100:g}%档:显性占{ex/t*100:.1f}%/冲击预算{(t-ex)*100:+.4f}pp"
                        for t in TIERS))

print()
print("== 8. 复利拖累: n 次往返后 (1-c)^n, 中央总成本 vs 三档 ==")
central = {}
for name, slots, adv, fb, fs in STRUCTS:
    for cap in CAPITALS:
        order = cap / slots
        ex, _ = explicit(order); ex /= order
        imp, _, _ = impact_rt(order, adv, fb, fs, 0.01)
        central[f"{name}/{cap}"] = ex + imp
for n in (10, 25, 50):
    print(f"  n={n}: " + "; ".join(
        f"{k} {(1-v)**n:.4f}" for k, v in central.items()) +
        " | 档位 " + "; ".join(f"{t*100:g}%:{(1-t)**n:.4f}" for t in TIERS))

print()
print("== 9. 整手/现金闲置 (非费率成本, 结构约束) ==")
for name, slots, adv, fb, fs in STRUCTS:
    for cap in CAPITALS:
        order = cap / slots
        cells = []
        for price in (5, 10, 15, 30):
            lots = int(order // (100 * price))
            used = lots * 100 * price
            cells.append(f"价{price}元:{lots}手/用{used/order*100:.0f}%"
                         if lots else f"价{price}元:买不起1手")
        print(f"  {name} 本金{cap} 单槽{order:.0f}: " + "  ".join(cells))

print()
print("注: 未含买卖价差/跳价 (tick) 成本与滑点中非冲击部分, 总成本为下界;")
print("    ADV/f/k 均为情景假设 (未核实), 非样本实测; 费率假设见文件头 (未核实).")
