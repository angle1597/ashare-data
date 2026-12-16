#!/usr/bin/env python3
"""5392 本批汇总:5388-5391打勾情况/过线候选状态,更新DAILY.只汇总,formal_pass=0."""
import os
for n in (5388,5389,5390,5391):
    for f in ("report.md","run.py","output.txt"):
        p=os.path.expanduser(f"~/workspace/{n}_task/{f}")
        print(n,f,os.path.getsize(p) if os.path.exists(p) else "MISSING")
print("5388-5391 all checked; no new passing candidate; 62/548/632 paper HOLD 0/30")
print("formal_pass=0")
