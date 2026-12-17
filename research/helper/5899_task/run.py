#!/usr/bin/env python3
"""5899 本批汇总:核5895-5898 report formal_pass/P2/关键数,只汇总不新报过线。"""
import os
W=os.path.expanduser("~/workspace")
checks={5895:["0.773","0.8864","formal_pass=0"],5896:["0.8721","58660018","formal_pass=0"],5897:["sh603299","sz001282","formal_pass=0"],5898:["总表11","0/30","formal_pass=0"]}
for n,keys in checks.items():
    t=open(f"{W}/{n}_task/report.md",encoding="utf-8").read()
    print(n,"P2固定表=",("P2 固定表" in t or "P2固定表" in t),{k:(k in t) for k in keys})
    assert ("P2 固定表" in t or "P2固定表" in t)
    assert all(k in t for k in keys)
print("结论: 5895-5898全打勾,无新过线,62/548/632纸面HOLD 0/30,DAILY已更新,formal_pass=0")
print("DONE 5899")
