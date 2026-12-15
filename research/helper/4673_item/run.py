#!/usr/bin/env python3
"""4673 主板等权终值K2重算三档成本（本地子样本）。

口径: 每日主板等权日收益 = mean(close/prev_close - 1)，过滤 isST==0 且 close>=3
（isST 缺失 NaN 时 fail-closed 排除）。逐日复利终值。
本地只有 2023-12-12~2026-12-15 子样本，无 2021-23 段：2021-01~2026-11 全段终值未核实；
另给截尾至 2026-11-30 的子样本版。
成本三档 0.25%/0.5%/1%，两种年换手假设各算一版（假设明示，c=全仓换手一次的总成本率，
买卖合计已含、非单边）:
  A 日再平衡全换手: 每日净值因子 (1+r)*(1-c) —— 极端上界，真实等权日再平衡换手远小于全仓，未核实。
  B 年换手100%: 每日因子 (1+r)*(1-c)^(1/252)，即每年扣一次 c。
年化按交易日/252 年。按周t: ISO 周内日收益复利成周收益，t=mean/(sd/sqrt(n))（样本sd）。
注: close>=3 用当日收盘过滤，含轻微同日信息，仅按题面口径执行并标注。
"""
import csv, gzip, math, statistics
from collections import defaultdict

PATH = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
COSTS = [0.0025, 0.005, 0.01]

def load():
    per_day = {}          # date -> [sum_ret, n]
    codes = set()
    rows = kept = 0
    excl_st = excl_price = excl_bad = excl_nan_st = 0
    nan_st_dates = set()
    with gzip.open(PATH, "rt", newline="") as f:
        for row in csv.DictReader(f):
            rows += 1
            codes.add(row["code"])
            d = row["date"]
            isst = row["isST"].strip()
            if isst == "" or isst.lower() == "nan":
                excl_nan_st += 1; nan_st_dates.add(d); continue
            try:
                st = float(isst); close = float(row["close"]); prev = float(row["prev_close"])
            except ValueError:
                excl_bad += 1; continue
            if st != 0:
                excl_st += 1; continue
            if not (close > 0 and prev > 0):
                excl_bad += 1; continue
            if close < 3:
                excl_price += 1; continue
            kept += 1
            acc = per_day.setdefault(d, [0.0, 0])
            acc[0] += close / prev - 1.0; acc[1] += 1
    days = sorted(per_day)
    daily = [(d, per_day[d][0] / per_day[d][1], per_day[d][1]) for d in days]
    funnel = dict(rows=rows, codes=len(codes), kept=kept, excl_st=excl_st,
                  excl_price=excl_price, excl_bad=excl_bad, excl_nan_st=excl_nan_st,
                  nan_st_dates=sorted(nan_st_dates))
    return daily, funnel

def variant_factor(r, c, model):
    if c == 0: return 1 + r
    if model == "A_daily_full": return (1 + r) * (1 - c)
    if model == "B_annual100": return (1 + r) * (1 - c) ** (1 / 252)
    raise ValueError(model)

def stats(daily, c=0.0, model="gross"):
    """daily: [(date, ret, n)] -> terminal, ann, maxdd"""
    nav = peak = 1.0; mdd = 0.0
    for _, r, _ in daily:
        nav *= variant_factor(r, c, model)
        peak = max(peak, nav); mdd = min(mdd, nav / peak - 1)
    n = len(daily)
    ann = nav ** (252 / n) - 1 if n and nav > 0 else float("nan")
    return nav, ann, mdd

def weekly_t(daily, c=0.0, model="gross"):
    weeks = defaultdict(float)  # iso (y,w) -> log growth
    for d, r, _ in daily:
        y, m, dd = map(int, d.split("-"))
        import datetime
        iso = datetime.date(y, m, dd).isocalendar()
        weeks[(iso[0], iso[1])] += math.log(variant_factor(r, c, model))
    wr = [math.expm1(v) for _, v in sorted(weeks.items())]
    if len(wr) < 2: return len(wr), float("nan"), float("nan")
    mu = statistics.mean(wr); sd = statistics.stdev(wr)
    return len(wr), mu, mu / (sd / math.sqrt(len(wr)))

def show(label, daily):
    print(f"\n[{label}] 交易日={len(daily)} 区间={daily[0][0]}~{daily[-1][0]}")
    nav, ann, mdd = stats(daily)
    print(f"  毛(无成本)        终值={nav:.4f} 年化={ann*100:+.2f}% 最大回撤={mdd*100:.2f}%")
    for model, name in [("A_daily_full", "A日再平衡全换手"), ("B_annual100", "B年换手100%   ")]:
        for c in COSTS:
            nav, ann, mdd = stats(daily, c, model)
            print(f"  {name} 成本{c*100:.2f}% 终值={nav:.4f} 年化={ann*100:+.2f}% 最大回撤={mdd*100:.2f}%")

def main():
    daily, fn = load()
    print("4673 主板等权终值K2重算三档成本（本地子样本，2021全段未核实）")
    print(f"漏斗: 总行={fn['rows']} 码数={fn['codes']} 入选行={fn['kept']} "
          f"排除ST={fn['excl_st']} 排除close<3={fn['excl_price']} 排除坏值={fn['excl_bad']} "
          f"排除isST缺失(fail-closed)={fn['excl_nan_st']}")
    if fn["nan_st_dates"]:
        print(f"isST缺失日期: {fn['nan_st_dates'][0]}~{fn['nan_st_dates'][-1]} 共{len(fn['nan_st_dates'])}日（整日无入选则不在序列内）")
    ns = [n for _, _, n in daily]
    print(f"日序列: {daily[0][0]}~{daily[-1][0]} 交易日={len(daily)} "
          f"日均入选={statistics.mean(ns):.0f} min={min(ns)} max={max(ns)}")
    print("成本假设: c=全仓换手一次总成本率(买卖合计); A每日扣c(极端上界,真实换手未核实); B每年扣c按日摊")

    trunc = [x for x in daily if x[0] <= "2026-11-30"]
    show("子样本全段 2023-12-12~2026-12-15", daily)
    show("子样本截尾至2026-11-30", trunc)

    print("\n[逐年] 毛终值 / B年换手100%成本0.5%终值 / 毛最大回撤 / 交易日")
    for y in sorted({d[:4] for d, _, _ in daily}):
        seg = [x for x in daily if x[0].startswith(y)]
        nav, _, mdd = stats(seg); navb, _, _ = stats(seg, 0.005, "B_annual100")
        print(f"  {y}: 毛={nav:.4f} B0.5%={navb:.4f} 最大回撤={mdd*100:.2f}% 交易日={len(seg)}")

    print("\n[两段 本地可分段] (2021-23段本地无数据，未核实)")
    show("2024段", [x for x in daily if x[0].startswith("2024")])
    show("2025-26段", [x for x in daily if x[0] >= "2025-01-01"])
    show("2023残段(12-12起)", [x for x in daily if x[0].startswith("2023")])

    print("\n[按周等权t]")
    for label, seg in [("子样本全段", daily), ("截尾至2026-11-30", trunc),
                       ("2024段", [x for x in daily if x[0].startswith("2024")]),
                       ("2025-26段", [x for x in daily if x[0] >= "2025-01-01"])]:
        nw, mu, t = weekly_t(seg)
        nw2, mu2, t2 = weekly_t(seg, 0.005, "B_annual100")
        print(f"  {label}: 周数={nw} 毛周均={mu*100:+.3f}% 毛t={t:.2f} | B0.5%周均={mu2*100:+.3f}% t={t2:.2f}")

    print("\nformal_pass=0（基准等权本身非策略候选；2021-01~2026-11全段终值未核实，本地无2021-23数据）")

if __name__ == "__main__":
    main()
