#!/usr/bin/env python3
"""HELPER 6703: 96项积累 2/20 排期与 STOP 判定日重估（纯日历计算）。

背景: 6696 crawl-auction 今日延迟 success, 资产变厚 2/20, 历史未抹,
96项差 18 日。本脚本只按工作日历（周一至周五）重估满 20 日最早日:
起点 2026-12-18（周五, 已计入现有 2 日）, 向后数 18 个工作日。
节假日未核实: 结果是「无节假日、无缺采」假设下的最早可能日（下界）,
实际判定日只会更晚。不预判填充/滑点结论。formal_pass=0。
"""
from datetime import date, timedelta

START = date(2026, 12, 18)  # 周五, 现有积累 2/20 的截至日
HAVE = 2
TARGET = 20
GAP = TARGET - HAVE  # 18

WEEKDAY_CN = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]


def next_workdays(start: date, n: int) -> list[date]:
    days: list[date] = []
    d = start
    while len(days) < n:
        d += timedelta(days=1)
        if d.weekday() < 5:  # 周一=0 .. 周五=4
            days.append(d)
    return days


def main() -> None:
    assert START.weekday() == 4, "2026-12-18 应为周五"
    days = next_workdays(START, GAP)
    print("HELPER 6703 96项积累排期（纯工作日历, 节假日未核实）")
    print(f"起点: {START.isoformat()} {WEEKDAY_CN[START.weekday()]}  现有 {HAVE}/{TARGET}  差 {GAP} 日")
    print("向后 18 个工作日:")
    for i, d in enumerate(days, start=1):
        print(f"  第{HAVE + i:>2}日 (新增第{i:>2}个): {d.isoformat()} {WEEKDAY_CN[d.weekday()]}")
    earliest = days[-1]
    print(f"最早满20日: {earliest.isoformat()} {WEEKDAY_CN[earliest.weekday()]}")
    print("注: 节假日未核实, 上为无节假日/无缺采假设下界; 实际 STOP 判定日 >= 该日。")
    print("formal_pass=0")


if __name__ == "__main__":
    main()
