#!/usr/bin/env python3
"""6531 W4账本isST齐全天数销账: 只报计数不看收益.

定义(严格口径): isST齐全日 = 当日全部行 isST 非空(占比=100%).
漏斗另打印 >=99% / >0% 两档作对照, 但可判天数只认100%档(fail-closed,
同6526: 信号日isST缺失不计入). 缺口日 = 非齐全日; 缺口行 = isST为空的行.
W4判别期 = 2026-12-14 起至日线最大日期; 可判天数 = 其中齐全日数.
数据源: 本地日线(默认 ~/workspace/data-3y/..., 可用环境变量 ASHARE_DAILY 覆盖).
"""
import csv, gzip, os, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
PATH = os.environ.get("ASHARE_DAILY", DEFAULT)
W4_START = "2026-12-14"


def main():
    if not os.path.exists(PATH):
        print(f"data_missing={PATH}")
        print("formal_pass=0")
        return 1
    # per-day: [rows, isST_nonempty, amount_nonempty, turnover_nonempty]
    days = defaultdict(lambda: [0, 0, 0, 0])
    total_rows = 0
    opener = gzip.open if PATH.endswith(".gz") else open
    with opener(PATH, "rt", encoding="utf-8", newline="") as f:
        r = csv.DictReader(f)
        assert "isST" in r.fieldnames and "date" in r.fieldnames, r.fieldnames
        for row in r:
            total_rows += 1
            d = days[row["date"]]
            d[0] += 1
            if (row.get("isST") or "").strip() != "":
                d[1] += 1
            if (row.get("amount") or "").strip() != "":
                d[2] += 1
            if (row.get("turnover") or "").strip() != "":
                d[3] += 1
    dates = sorted(days)
    complete = [d for d in dates if days[d][1] == days[d][0]]
    incomplete = [d for d in dates if days[d][1] < days[d][0]]
    ge99 = [d for d in dates if days[d][1] >= 0.99 * days[d][0]]
    any_isst = [d for d in dates if days[d][1] > 0]
    gap_rows = sum(days[d][0] - days[d][1] for d in incomplete)
    # 连续缺口段(按交易日序)
    segs = []
    for d in incomplete:
        if segs and dates.index(d) == dates.index(segs[-1][-1]) + 1:
            segs[-1].append(d)
        else:
            segs.append([d])
    w4_dates = [d for d in dates if d >= W4_START]
    w4_complete = [d for d in w4_dates if d in set(complete)]

    lines = []
    lines.append(f"data={os.path.basename(PATH)}")
    lines.append("definition=isST_complete_day: all rows that day isST non-empty (100%); "
                 "judgeable only at 100% (fail-closed)")
    lines.append(f"total_rows={total_rows}")
    lines.append(f"date_min={dates[0]} date_max={dates[-1]}")
    # 漏斗
    lines.append(f"funnel_total_trading_days={len(dates)}")
    lines.append(f"funnel_days_any_isST_gt0pct={len(any_isst)}")
    lines.append(f"funnel_days_isST_ge99pct={len(ge99)}")
    lines.append(f"funnel_days_isST_complete_100pct={len(complete)}")
    lines.append(f"funnel_days_incomplete={len(incomplete)}")
    lines.append(f"isST_complete_days={len(complete)}/{len(dates)}")
    lines.append(f"gap_rows_isST_empty={gap_rows}")
    lines.append(f"gap_segments={len(segs)}")
    for i, s in enumerate(segs):
        seg_rows = sum(days[d][0] - days[d][1] for d in s)
        seg_total = sum(days[d][0] for d in s)
        lines.append(f"gap_segment_{i+1}={s[0]}..{s[-1]} trading_days={len(s)} "
                     f"rows_total={seg_total} rows_isST_empty={seg_rows}")
    for d in incomplete:
        n, k, a, t = days[d]
        lines.append(f"incomplete_day {d} rows={n} isST_nonempty={k} "
                     f"amount_nonempty={a} turnover_nonempty={t}")
    if complete:
        lines.append(f"last_complete_day={complete[-1]}")
    lines.append(f"w4_period={W4_START}..{dates[-1]} trading_days={len(w4_dates)} "
                 f"judgeable_complete_days={len(w4_complete)}")
    lines.append("w4_days_detail=" + ",".join(
        f"{d}:{'complete' if d in set(complete) else 'incomplete'}"
        f"({days[d][1]}/{days[d][0]})" for d in w4_dates))
    lines.append("note=6526_first_row_isST_complete_days_未核实 -> now verified above; "
                 "count_only returns_not_run")
    lines.append("formal_pass=0")
    out = "\n".join(lines) + "\n"
    with open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8") as f:
        f.write(out)
    print(out, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
