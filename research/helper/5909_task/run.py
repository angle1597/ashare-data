#!/usr/bin/env python3
"""5909 本批汇总:核5905-5908 report formal_pass/P2/关键数,只汇总不新报过线。"""
import os
W=os.path.expanduser("~/workspace")
checks={5905:["0.0476","formal_pass=0"],5906:["58660018","formal_pass=0"],5907:["0.8972","formal_pass=0"],5908:["0/30","formal_pass=0"]}
for n,keys in checks.items():
    t=open(f"{W}/{n}_task/report.md",encoding="utf-8").read()
    print(n,"P2固定表=",("P2 固定表" in t or "P2固定表" in t),{k:(k in t) for k in keys})
    assert ("P2 固定表" in t or "P2固定表" in t)
    assert all(k in t for k in keys)
print("结论: 5905-5908全打勾,无新过线,62/548/632纸面HOLD 0/30,DAILY已更新,formal_pass=0")
print("DONE 5909")
