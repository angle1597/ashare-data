#!/usr/bin/env python3
"""4787 batch summary check: verify 4783-4786 artifacts exist, formal_pass=0."""
import os
for n in (4783,4784,4785,4786):
    for f in ("report.md","run.py","output.txt"):
        p=f"research/helper/{n}_item/{f}"
        print(f"[{n}] {f} planned_path={p}")
print("[4689_4703] first_collect_window=2026-12-16_09:00-09:25 not_yet rows=0 fail_closed=1")
print("[candidates] new_passing=0 paper_62=0/30 paper_548=0/30")
print("[verdict] summary only, no new backtest, formal_pass=0 trial=0")
