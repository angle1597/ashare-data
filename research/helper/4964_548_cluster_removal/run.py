#!/usr/bin/env python3
"""4964 548 震荡簇剔除敏感性（续 4960）。

机制一句：548 是季报披露事件，入场天然挤在披露季少数周；若震荡段
134 笔的正 mean / 周 t 只靠前 5 大披露簇周撑起，整簇剔除后应塌陷，
逐年簇分布则看这种集中是单年偶发还是跨年常态。

冻结口径（跑前定版，不扫阈值、不立过滤）：
- 数据：4953 regime_trades.csv 只读，筛 candidate_id=548 且
  regime=sideways（134 笔 / 30 ISO 周，对账断言同 4960：
  笔 mean +0.0267 / 周 t +3.10）。
- 周键：入场日 ISO 年-周；周收益=该周 net_ret_05 等权 mean；
  周 t=周均值/(周 sd(ddof=1)/sqrt(周数))，与 4953/4960 同口径。
- 前 5 大周：按笔数降序（4960 已定：18/16/15/14/11，无并列）；
  敏感性=依次剔前 1..5 大周（累计），每步报剩余笔数/周数、
  笔 mean/中位/胜率、周均值/周 sd/周 t；另报被剔 5 周整体
  笔 mean 与逐周明细。剔除只按笔数、不按收益方向选周。
- 逐年簇分布：按入场日历年份分组，报笔数/周数/笔 mean/
  周均值/最大周(笔数及占当年笔比)/>=5 笔周含笔占比；
  另报入场月份分布（披露季集中度描述）。
- 只审计不立过滤，formal_pass=0；不重筛宇宙、不重构入离场。
"""
import csv
import math
import statistics
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

SRC = Path.home() / "workspace/goals/goal-4/hidden_files/helper-1007-1216/4953_regime_ledger_rerun/regime_trades.csv"


def weekly_stats(week_means):
    n = len(week_means)
    m = statistics.fmean(week_means)
    sd = statistics.stdev(week_means)
    return m, sd, m / (sd / math.sqrt(n))


def trade_stats(rets):
    return (statistics.fmean(rets), statistics.median(rets),
            sum(1 for x in rets if x > 0) / len(rets))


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
    assert len(weeks) == 30, len(weeks)
    week_mean = {w: statistics.fmean(v[2] for v in by_week[w]) for w in weeks}
    sizes = {w: len(by_week[w]) for w in weeks}

    all_rets = [float(r["net_ret_05"]) for r in sel]
    tm, tmed, twr = trade_stats(all_rets)
    wm, wsd, wt = weekly_stats([week_mean[w] for w in weeks])
    print(f"对账: 134笔/30周 笔mean={tm:+.4f} 笔中位={tmed:+.4f} 胜率={twr:.1%} "
          f"周均值={wm:+.4f} 周sd={wsd:.4f} 周t={wt:+.4f} (2位={wt:+.2f})")
    assert round(wt, 2) == 3.10 and round(tm, 4) == 0.0267
    print("对账断言通过: 134笔/30周/笔mean=+0.0267/周t=+3.10")

    ranked = sorted(sizes.items(), key=lambda kv: (-kv[1], kv[0]))
    top5 = [w for w, _ in ranked[:5]]
    print("\n== 前5大周明细 (按笔数降序) ==")
    for w in top5:
        rets = [v[2] for v in by_week[w]]
        dates = sorted(v[0] for v in by_week[w])
        m_, med_, wr_ = trade_stats(rets)
        print(f"{w}: {sizes[w]}笔 入场{dates[0]}..{dates[-1]} 笔mean={m_:+.4f} "
              f"中位={med_:+.4f} 胜率={wr_:.1%}")
    removed_rets = [v[2] for w in top5 for v in by_week[w]]
    rm, rmed, rwr = trade_stats(removed_rets)
    print(f"被剔5周整体: {len(removed_rets)}笔 ({len(removed_rets)/134:.1%}) "
          f"笔mean={rm:+.4f} 中位={rmed:+.4f} 胜率={rwr:.1%} "
          f"周mean均值={statistics.fmean(week_mean[w] for w in top5):+.4f}")

    print("\n== 累计剔除敏感性 (剔前k大周) ==")
    print("k  剔周(笔数)  剩余笔/周  笔mean  笔中位  胜率  周均值  周sd  周t")
    for k in range(0, 6):
        drop = set(top5[:k])
        rest_weeks = [w for w in weeks if w not in drop]
        rest_rets = [v[2] for w in rest_weeks for v in by_week[w]]
        m_, med_, wr_ = trade_stats(rest_rets)
        wm_, wsd_, wt_ = weekly_stats([week_mean[w] for w in rest_weeks])
        drop_str = ",".join(f"{w}({sizes[w]})" for w in top5[:k]) or "-"
        print(f"{k}  {drop_str}  {len(rest_rets)}笔/{len(rest_weeks)}周  "
              f"笔mean={m_:+.4f} 中位={med_:+.4f} 胜率={wr_:.1%}  "
              f"周均值={wm_:+.4f} 周sd={wsd_:.4f} 周t={wt_:+.4f}")

    # 剔前5后剩余样本的簇化残余
    rest_weeks = [w for w in weeks if w not in set(top5)]
    rest_sizes = [sizes[w] for w in rest_weeks]
    hhi = sum((s / sum(rest_sizes)) ** 2 for s in rest_sizes)
    print(f"\n剔前5后残余簇化: 最大周={max(rest_sizes)}笔 "
          f"({max(rest_sizes)/sum(rest_sizes):.1%}) HHI={hhi:.4f} "
          f"有效周数={1/hhi:.2f} (名义{len(rest_weeks)}周)")

    print("\n== 逐年簇分布 (入场日历年份) ==")
    by_year = defaultdict(list)
    for r in sel:
        by_year[int(r["entry_date"][:4])].append(r)
    for y in sorted(by_year):
        yr = by_year[y]
        yw = defaultdict(list)
        for r in yr:
            d = date.fromisoformat(r["entry_date"])
            iso = d.isocalendar()
            yw[f"{iso[0]}-W{iso[1]:02d}"].append(float(r["net_ret_05"]))
        y_sizes = {w: len(v) for w, v in yw.items()}
        big_w, big_n = max(y_sizes.items(), key=lambda kv: kv[1])
        ge5 = sum(s for s in y_sizes.values() if s >= 5)
        in_top5 = sum(1 for r in yr
                      if f"{date.fromisoformat(r['entry_date']).isocalendar()[0]}"
                         f"-W{date.fromisoformat(r['entry_date']).isocalendar()[1]:02d}" in set(top5))
        m_, med_, wr_ = trade_stats([float(r["net_ret_05"]) for r in yr])
        y_wm = statistics.fmean(statistics.fmean(v) for v in yw.values())
        print(f"{y}: {len(yr)}笔/{len(yw)}周 笔mean={m_:+.4f} 中位={med_:+.4f} 胜率={wr_:.1%} "
              f"周均值={y_wm:+.4f} 最大周={big_w}({big_n}笔,{big_n/len(yr):.1%}) "
              f">=5笔周含笔={ge5}/{len(yr)}({ge5/len(yr):.1%}) 属前5大周笔数={in_top5}")

    print("\n== 入场月份分布 (披露季集中度) ==")
    months = Counter(int(r["entry_date"][5:7]) for r in sel)
    print("月份:笔数 " + ", ".join(f"{m}:{months.get(m,0)}" for m in range(1, 13)))
    for label, ms in [("4月(年报/Q1)", [4]), ("8月(中报)", [8]),
                      ("10-11月(Q3)", [10, 11]), ("4+8+10+11月", [4, 8, 10, 11])]:
        n = sum(months.get(m, 0) for m in ms)
        print(f"{label}: {n}/134 ({n/134:.1%})")

    print("\nformal_pass=0 只审计不立过滤")


if __name__ == "__main__":
    main()
