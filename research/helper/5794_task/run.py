#!/usr/bin/env python3
"""5794 batch summary: verify 5790-5793 deliverables, formal_pass=0, no new pass."""
import pathlib
W=pathlib.Path.home()/"workspace"
for n in (5790,5791,5792,5793):
    d=W/f"{n}_task"
    files={f:(d/f).exists() and (d/f).stat().st_size>0 for f in ("report.md","run.py","output.txt")}
    fp="formal_pass=0" in (d/"report.md").read_text(encoding="utf-8",errors="replace")
    print(n,files,"formal_pass=0" if fp else "MISSING")
    assert all(files.values()) and fp
print("5790-5793 all delivered, formal_pass all 0, no new passing candidate, paper HOLD 0/30")
print("5790 dedup A10d 116 trades terminal@1% 0.9995, B20d 106 trades 1.0391, opposite signs")
print("5791 del 2-day cluster: terminal@1% unchanged 2.1157 pct 99.80, cluster never filled")
print("5792 del top1: 25 trades terminal@1% 1.2427 pct 80.80, same-day substitute refills")
print("5793 del 2022: merged terminal@1% 1.4299->1.1270 below ew proxy 1.4411 diff t -0.55")
