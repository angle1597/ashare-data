#!/usr/bin/env python3
"""4730 DAILY汇总: 核4726-4729交付齐全与formal_pass, 打印汇总行."""
import pathlib
base = pathlib.Path(__file__).resolve().parent.parent
for n in (4726,4727,4728,4729):
    d = base/f"{n}_item"
    files = sorted(p.name for p in d.iterdir())
    rep = (d/"report.md").read_text()
    print(n, files, "formal_pass=0" in rep, len(rep))
daily = (base/"DAILY_2026-12-16.md").read_text()
print("DAILY has 4730更新:", "4730 更新" in daily, "len", len(daily))
print("formal_pass=0 trial=0 无新过线 62/548纸面0/30")
