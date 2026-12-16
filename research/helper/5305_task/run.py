#!/usr/bin/env python3
"""5305 本批汇总: 核对5301-5304三文件存在且report含formal_pass=0."""
import os
for n in (5301,5302,5303,5304):
    for f in ("report.md","run.py","output.txt"):
        p=f"/home/hatch/workspace/{n}_task/{f}"
        assert os.path.getsize(p)>0, p
    assert "formal_pass=0" in open(f"/home/hatch/workspace/{n}_task/report.md").read()
print("5301-5304 all present, formal_pass=0, no new passing candidate, paper HOLD 0/30")
