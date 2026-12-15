#!/usr/bin/env python3
"""4865 扣0.5%成本主板等权基准曲线复核(K2口径),复刻4673。
本地日线实际2023-12-12..2026-12-15;2021-01~2023-12-11无数据,全段1.41-1.44未核实,不造数。
K2: 每日等权日收益 mean(close/prev_close-1),入选=点时isST==0且close>=3,isST缺失fail-closed整行排除。
成本c=全仓换手一次总成本率(买卖合计): A每日扣c(极端上界) / B年换手100%按日摊(1-c)^(1/252)。
基准曲线非单槽策略:T+1/涨跌停不可成交在此仅作诊断计数(封板占比),不作选股信号;formal_pass=0。
"""
import csv, gzip, math, statistics
from collections import defaultdict
from datetime import date

PATH = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
COSTS = [0.0025, 0.005, 0.01]

def stats(rets, dates):
    """rets: list of (gross_r, ) aligned dates. Returns dict per cost model."""
    n = len(rets)
    out = {}
    models = [("毛(无成本)", 0.0, None)]
    for c in COSTS:
        models.append((f"A日再平衡全换手 成本{c:.2%}", c, "A"))
    for c in COSTS:
        models.append((f"B年换手100%    成本{c:.2%}", c, "B"))
    for name, c, kind in models:
        nav = peak = 1.0; mdd = 0.0
        for r in rets:
            f = 1 + r
            if kind == "A": f *= (1 - c)
            elif kind == "B": f *= (1 - c) ** (1/252)
            nav *= f; peak = max(peak, nav); mdd = min(mdd, nav/peak - 1)
        ann = nav ** (252/n) - 1 if n and nav > 0 else float("nan")
        out[name] = (nav, ann, mdd)
    return out

def weekly_t(dates, rets, c=0.0, kind=None):
    wk = defaultdict(float); cnt = defaultdict(int)
    # compound within ISO week: store log factor
    logf = defaultdict(float)
    for d, r in zip(dates, rets):
        f = 1 + r
        if kind == "B": f *= (1 - c) ** (1/252)
        elif kind == "A": f *= (1 - c)
        y, w, _ = d.isocalendar()
        logf[(y, w)] += math.log(f)
    vals = [math.exp(v) - 1 for _, v in sorted(logf.items())]
    n = len(vals)
    if n < 2: return n, float("nan"), float("nan")
    m = statistics.mean(vals); sd = statistics.stdev(vals)
    return n, m, (m / (sd / math.sqrt(n)) if sd > 0 else float("nan"))

def show(label, dates, rets):
    print(f"\n[{label}] 交易日={len(rets)} 区间={dates[0]}~{dates[-1]}")
    for name, (nav, ann, mdd) in stats(rets, dates).items():
        print(f"  {name:<28} 终值={nav:.4f} 年化={ann:+.2%} 最大回撤={mdd:.2%}")

def main():
    total = sel = ex_st = ex_lt3 = ex_bad = ex_miss = 0
    codes = set(); miss_dates = set()
    day_sum = defaultdict(float); day_cnt = defaultdict(int)
    sealed_up = sealed_dn = 0
    dmin = dmax = None
    with gzip.open(PATH, "rt", newline="") as fh:
        for row in csv.DictReader(fh):
            total += 1; codes.add(row["code"])
            d = row["date"]
            dmin = d if dmin is None or d < dmin else dmin
            dmax = d if dmax is None or d > dmax else dmax
            isst = (row.get("isST") or "").strip()
            if isst == "" or isst.lower() in ("nan", "none"):
                ex_miss += 1; miss_dates.add(d); continue
            try: isst_f = float(isst)
            except ValueError:
                ex_miss += 1; miss_dates.add(d); continue
            if isst_f != 0:
                ex_st += 1; continue
            try:
                close = float(row["close"]); prev = float(row["prev_close"])
            except (ValueError, TypeError):
                ex_bad += 1; continue
            if not (math.isfinite(close) and math.isfinite(prev)):
                ex_bad += 1; continue
            if close < 3:
                ex_lt3 += 1; continue
            if prev <= 0 or close <= 0:
                ex_bad += 1; continue
            r = close / prev - 1
            sel += 1; day_sum[d] += r; day_cnt[d] += 1
            if r >= 0.098: sealed_up += 1
            if r <= -0.098: sealed_dn += 1
    days = sorted(day_cnt)
    dates = [date.fromisoformat(d) for d in days]
    rets = [day_sum[d] / day_cnt[d] for d in days]
    print("4865 扣0.5%成本主板等权基准曲线复核(K2口径,复刻4673;本地子样本,2021全段未核实)")
    print(f"数据文件: {PATH} 实际日期 {dmin}~{dmax}")
    print(f"漏斗: 总行={total} 码数={len(codes)} 入选行={sel} 排除ST={ex_st} 排除close<3={ex_lt3} 排除坏值={ex_bad} 排除isST缺失(fail-closed)={ex_miss}")
    md = sorted(miss_dates)
    print(f"isST缺失日期: {md[0]}~{md[-1]} 共{len(md)}日" if md else "isST缺失日期: 无")
    cnts = [day_cnt[d] for d in days]
    print(f"日序列: {days[0]}~{days[-1]} 交易日={len(days)} 日均入选={sum(cnts)/len(cnts):.0f} min={min(cnts)} max={max(cnts)}")
    print(f"涨跌停诊断(入选行中|close/prev_close-1|>=9.8%): 涨停侧={sealed_up}({sealed_up/sel:.2%}) 跌停侧={sealed_dn}({sealed_dn/sel:.2%}); 基准曲线按收盘价记账,封板不可买入未剔除,真实可成交终值未核实")
    print("成本假设: c=全仓换手一次总成本率(买卖合计); A每日扣c(极端上界,真实换手未核实); B每年扣c按日摊(1-c)^(1/252)")

    show("本地全段", dates, rets)
    # 截尾至2026-11-30 (题面终点2026-11)
    idx = [i for i, d in enumerate(dates) if d <= date(2026, 11, 30)]
    show("本地截尾至2026-11-30", [dates[i] for i in idx], [rets[i] for i in idx])

    print("\n[逐年] 毛终值 / B年换手100%成本0.5%终值 / 毛最大回撤 / 交易日")
    for y in sorted({d.year for d in dates}):
        ii = [i for i, d in enumerate(dates) if d.year == y]
        s = stats([rets[i] for i in ii], [dates[i] for i in ii])
        g = s["毛(无成本)"]; b = s["B年换手100%    成本0.50%"]
        print(f"  {y}: 毛={g[0]:.4f} B0.5%={b[0]:.4f} 最大回撤={g[2]:.2%} 交易日={len(ii)}")

    print("\n[两段] 2021-23段本地无数据(2021-01~2023-12-11缺),未核实;以下为本地可分段")
    for label, lo, hi in [("2023残段(12-12起)", date(2023,1,1), date(2023,12,31)),
                          ("2024段", date(2024,1,1), date(2024,12,31)),
                          ("2025-26段", date(2025,1,1), date(2026,12,31)),
                          ("2024-26段(两段之后段)", date(2024,1,1), date(2026,12,31))]:
        ii = [i for i, d in enumerate(dates) if lo <= d <= hi]
        if ii: show(label, [dates[i] for i in ii], [rets[i] for i in ii])

    print("\n[按周等权t] ISO周复利, t=周均/(周sd/sqrt(周数))")
    for label, ii in [("本地全段", list(range(len(dates)))),
                      ("截尾至2026-11-30", idx),
                      ("2024段", [i for i,d in enumerate(dates) if d.year==2024]),
                      ("2025-26段", [i for i,d in enumerate(dates) if d.year>=2025]),
                      ("2024-26段", [i for i,d in enumerate(dates) if d.year>=2024])]:
        ds = [dates[i] for i in ii]; rs = [rets[i] for i in ii]
        n, m, t = weekly_t(ds, rs)
        n2, m2, t2 = weekly_t(ds, rs, 0.005, "B")
        print(f"  {label}: 周数={n} 毛周均={m:+.3%} 毛t={t:.2f} | B0.5%周均={m2:+.3%} t={t2:.2f}")

    # 对账4673 + 题面1.41-1.44隐含前段(纯算术,非核实)
    s_tr = stats([rets[i] for i in idx], [dates[i] for i in idx])
    g_tr = s_tr["毛(无成本)"][0]; b_tr = s_tr["B年换手100%    成本0.50%"][0]
    print("\n[对账]")
    print("  4673报告值: 子样本毛1.1842 回撤-28.64% 周t=0.61 B三档1.1758/1.1673/1.1505 截尾毛1.1828 B0.5%截尾1.1661")
    print(f"  本项复算: 见上本地全段/截尾行(同数据同口径应逐位一致,不一致即数据已变)")
    print(f"  题面全段2021-01~2026-11终值约1.41-1.44: 本地截尾毛={g_tr:.4f} B0.5%={b_tr:.4f}")
    print(f"  若题面为B0.5%口径,隐含2021-01~2023-12-11前段因子={1.41/b_tr:.4f}~{1.44/b_tr:.4f}; 若为毛口径,隐含前段={1.41/g_tr:.4f}~{1.44/g_tr:.4f} (纯除法反推,前段无数据未核实,不得声称复刻1.41-1.44)")
    print("\nformal_pass=0（等权基准对照组本身非策略候选,不跑分半/不报过线;2021-01~2026-11全段终值未核实）")

if __name__ == "__main__":
    main()
