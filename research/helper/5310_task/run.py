#!/usr/bin/env python3
"""5310 本批汇总:5306-5309打勾情况/过线候选状态,更新DAILY. 只汇总,formal_pass=0."""
import os
for n in (5306,5307,5308,5309):
    for f in ("report.md","run.py","output.txt"):
        p=f"/home/hatch/workspace/{n}_task/{f}"
        assert os.path.exists(p) and os.path.getsize(p)>0, p
    assert "formal_pass=0" in open(f"/home/hatch/workspace/{n}_task/output.txt").read()
print("5306-5309 all present, formal_pass=0, no new passing candidate, paper HOLD 0/30")
