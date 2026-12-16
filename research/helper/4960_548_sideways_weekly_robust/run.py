#!/usr/bin/env python3
"""4960 548 震荡段 134 笔周 t 稳健性审计（续 4953）。

机制一句：同周多笔入场共享同一市场冲击、并非独立样本，4953 的周 t=+3.10
若只靠少数簇化周撑起，逐一剔除一周后应明显塌陷；留一周法与簇化分布
就是检验这 30 周里有没有单周主导。

冻结口径（跑前定版，不扫阈值、不立过滤）：
- 数据：4953 regime_trades.csv，只读；筛 candidate_id=548 且 regime=sideways。
- 周键：入场日 ISO 年-周（isocalendar）；周收益 = 该周全部笔 net_ret_05
  等权 mean（4953 同口径）；周 t = 周均值 / (周 sd(ddof=1)/sqrt(周数))。
- 对账断言：134 笔 / 30 周 / 周 t 四舍五入 2 位 = +3.10（4953 报告值）。
- 留一周法：逐一剔除 30 周中的一周，对剩余 29 周重算周 t 与周均值，
  报 min/max/中位/四分位及极值周、t<2 与 t<1.96 的剔除次数。
- 簇化：每周围笔数分布、>=3/>=5/>=10 笔周的周占比与笔占比、最大周、
  前 1/3/5 大周笔数占比、笔数 HHI 与有效周数 1/HHI。
- 只审计不立过滤，formal_pass=0；不改台账、不重构入离场。
"""
import csv
import math
import statistics
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

SRC = Path.home() / "workspace/goals/goal-4/hidden_files/helper-1007-1216/4953_regime_ledger_rerun/regime_trades.csv"


def weekly_t(week_means):
    n = len(week_means)
    m = statistics.fmean(week_means)
    sd = statistics.stdev(week_means)  # ddof=1
    return m, sd, m / (sd / math.sqrt(n))


def quantile(sorted_vals, q):
    # 线性插值分位（与 numpy 默认 linear 一致）
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    pos = q * (len(sorted_vals) - 1)
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return sorted_vals[int(pos)]
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def main():
    rows = list(csv.DictReader(SRC.open()))
    print(f"源台账总行数={len(rows)}")
    sel = [r for r in rows if r["candidate_id"] == "548" and r["regime"] == "sideways"]
    print(f"筛 548+sideways 笔数={len(sel)}")
    assert len(sel) == 134, len(sel)

    by_week = defaultdict(list)
    for r in sel:
        d = date.fromisoformat(r["entry_date"])
        iso = d.isocalendar()
        key = f"{iso[0]}-W{iso[1]:02d}"
        by_week[key].append((r["entry_date"], r["code"], float(r["net_ret_05"])))
    weeks = sorted(by_week)
    print(f"周数={len(weeks)} 入场区间={min(r['entry_date'] for r in sel)}..{max(r['entry_date'] for r in sel)}")
    assert len(weeks) == 30, len(weeks)

    week_mean = {w: statistics.fmean(v[2] for v in by_week[w]) for w in weeks}
    means = [week_mean[w] for w in weeks]
    m, sd, t = weekly_t(means)
    trade_mean = statistics.fmean(float(r["net_ret_05"]) for r in sel)
    print(f"对账: 笔mean={trade_mean:+.4f} 周均值={m:+.4f} 周sd={sd:.4f} 周t={t:+.4f} (2位={t:+.2f})")
    assert round(t, 2) == 3.10, t
    print("对账断言通过: 134笔/30周/周t=+3.10")

    # ---- 留一周法 ----
    loo = []
    for w in weeks:
        rest = [week_mean[x] for x in weeks if x != w]
        mm, ssd, tt = weekly_t(rest)
        loo.append((w, len(by_week[w]), week_mean[w], mm, tt))
    ts = sorted(x[4] for x in loo)
    loo_means = sorted(x[3] for x in loo)
    w_min = min(loo, key=lambda x: x[4])
    w_max = max(loo, key=lambda x: x[4])
    print("\n== 留一周法 (逐一剔除一周, 剩余29周) ==")
    print(f"周t区间 min={ts[0]:+.4f} max={ts[-1]:+.4f} 中位={quantile(ts,0.5):+.4f} "
          f"p25={quantile(ts,0.25):+.4f} p75={quantile(ts,0.75):+.4f}")
    print(f"周均值区间 min={loo_means[0]:+.4f} max={loo_means[-1]:+.4f} 中位={quantile(loo_means,0.5):+.4f}")
    print(f"t最低剔除周: {w_min[0]} 笔数={w_min[1]} 该周mean={w_min[2]:+.4f} 剔后周均值={w_min[3]:+.4f} 剔后t={w_min[4]:+.4f}")
    print(f"t最高剔除周: {w_max[0]} 笔数={w_max[1]} 该周mean={w_max[2]:+.4f} 剔后周均值={w_max[3]:+.4f} 剔后t={w_max[4]:+.4f}")
    print(f"剔后t<2 次数={sum(1 for x in ts if x < 2)}/30  t<1.96 次数={sum(1 for x in ts if x < 1.96)}/30  "
          f"t<0 次数={sum(1 for x in ts if x < 0)}/30")
    print("剔后t最低5周: " + "; ".join(
        f"{w}(n={n},周mean={wm:+.4f},剔后t={tt:+.2f})"
        for w, n, wm, _, tt in sorted(loo, key=lambda x: x[4])[:5]))
    print("剔后t最高5周: " + "; ".join(
        f"{w}(n={n},周mean={wm:+.4f},剔后t={tt:+.2f})"
        for w, n, wm, _, tt in sorted(loo, key=lambda x: x[4])[-5:][::-1]))

    # ---- 簇化 ----
    sizes = {w: len(by_week[w]) for w in weeks}
    dist = Counter(sizes.values())
    print("\n== 同周簇化 ==")
    print("每周笔数分布 (笔数:周数): " + ", ".join(f"{k}:{dist[k]}" for k in sorted(dist)))
    print(f"单笔周={dist.get(1,0)}/30 ({dist.get(1,0)/30:.1%})  多笔周={30-dist.get(1,0)}/30 ({(30-dist.get(1,0))/30:.1%})")
    for k in (3, 5, 10):
        wk = sum(1 for s in sizes.values() if s >= k)
        tr = sum(s for s in sizes.values() if s >= k)
        print(f">={k}笔周: 周数={wk}/30 ({wk/30:.1%}) 含笔数={tr}/134 ({tr/134:.1%})")
    ranked = sorted(sizes.items(), key=lambda kv: -kv[1])
    print(f"最大周: {ranked[0][0]} {ranked[0][1]}笔 ({ranked[0][1]/134:.1%}) 周mean={week_mean[ranked[0][0]]:+.4f}")
    for k in (1, 3, 5):
        tr = sum(s for _, s in ranked[:k])
        print(f"前{k}大周笔数={tr}/134 ({tr/134:.1%}) 周=" +
              ",".join(f"{w}({s})" for w, s in ranked[:k]))
    hhi = sum((s / 134) ** 2 for s in sizes.values())
    print(f"笔数HHI={hhi:.4f} 有效周数1/HHI={1/hhi:.2f} (名义30周, 均匀分布HHI={1/30:.4f})")
    print(f"每周笔数 mean={statistics.fmean(sizes.values()):.2f} 中位={statistics.median(sizes.values()):.1f} max={max(sizes.values())}")
    # 大周的周mean方向: >=5笔周 vs <5笔周 的周mean均值 (描述性)
    big = [week_mean[w] for w in weeks if sizes[w] >= 5]
    small = [week_mean[w] for w in weeks if sizes[w] < 5]
    if big and small:
        print(f">=5笔周({len(big)}周)周mean均值={statistics.fmean(big):+.4f}  "
              f"<5笔周({len(small)}周)周mean均值={statistics.fmean(small):+.4f}")
    print("\nformal_pass=0 只审计不立过滤")


if __name__ == "__main__":
    main()
