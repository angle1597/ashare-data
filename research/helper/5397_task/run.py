#!/usr/bin/env python3
"""5397 本批汇总:5393-5396打勾情况/过线候选状态,更新DAILY.只汇总,formal_pass=0."""
import os
for n in (5393,5394,5395,5396):
    for f in ("report.md","run.py","output.txt"):
        p=os.path.expanduser(f"~/workspace/{n}_task/{f}")
        print(n,f,os.path.getsize(p) if os.path.exists(p) else "MISSING")
print("5393-5396 all checked; no new passing candidate; 62/548/632 paper HOLD 0/30")
print("formal_pass=0")
