#!/usr/bin/env python3
"""5874 本批汇总:核5870-5873 report formal_pass/P2/关键数,只汇总不新报过线。"""
import os
W=os.path.expanduser("~/workspace")
checks={5870:["k4","formal_pass=0"],5871:["95.36","formal_pass=0"],5872:["0.1763","formal_pass=0"],5873:["0/30","formal_pass=0"]}
for n,keys in checks.items():
    t=open(f"{W}/{n}_task/report.md",encoding="utf-8").read()
    print(n,"P2固定表=",("P2 固定表" in t or "P2固定表" in t),{k:(k in t) for k in keys})
    assert all(k in t for k in keys)
print("结论: 5870-5873全打勾,无新过线,62/548/632纸面HOLD 0/30,DAILY已更新,formal_pass=0")
print("DONE 5874")
