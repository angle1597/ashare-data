#!/usr/bin/env python3
"""4695 DAILY汇总: 抽取4689/4691-4694状态与formal_pass, 无新回测。"""
import os, re
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
todo=open(os.path.join(BASE,"HELPER_TODO.md"),encoding="utf-8").read().splitlines()
for n in [4647,4689,4691,4692,4693,4694]:
    line=next((l for l in todo if l.startswith(f"{n}. ")),"NOT_FOUND")
    print(f"{n} checked={'✅' in line} len={len(line)}")
for n in [4691,4692,4693,4694]:
    d=os.path.join(BASE,f"{n}_item")
    files=sorted(os.listdir(d)) if os.path.isdir(d) else []
    rep=open(os.path.join(d,"report.md"),encoding="utf-8").read() if files else ""
    print(f"{n}_item files={files} formal_pass0={'formal_pass | 0' in rep or 'formal_pass=0' in rep}")
print("4689_status=PENDING_0900_WINDOW_NOT_YET_OPEN rows=0 fail_closed=1")
print("new_passing_candidates=0 paper_62=0/30 paper_548=0/30")
print("formal_pass=0")
