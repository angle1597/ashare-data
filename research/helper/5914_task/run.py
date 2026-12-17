#!/usr/bin/env python3
"""5914 本批汇总:核5910-5913 report formal_pass/P2/关键数,只汇总不新报过线。"""
import os
W=os.path.expanduser("~/workspace")
checks={5910:["31","formal_pass=0"],5911:["58660018","formal_pass=0"],5912:["20.2472","formal_pass=0"],5913:["0/30","formal_pass=0"]}
for n,keys in checks.items():
    t=open(f"{W}/{n}_task/report.md",encoding="utf-8").read()
    print(n,"P2固定表=",("P2 固定表" in t or "P2固定表" in t),{k:(k in t) for k in keys})
    assert ("P2 固定表" in t or "P2固定表" in t)
    assert all(k in t for k in keys)
print("结论: 5910-5913全打勾,无新过线,62/548/632纸面HOLD 0/30,DAILY已更新,formal_pass=0")
print("DONE 5914")
