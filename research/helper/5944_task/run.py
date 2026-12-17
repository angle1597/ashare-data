#!/usr/bin/env python3
"""5944: batch summary verify 5940-5943 reports."""
import pathlib
W=pathlib.Path.home()/"workspace"
checks={5940:["0.0631","0.1819","formal_pass=0"],5941:["-0.81","-3.13","formal_pass=0"],
        5942:["20.2472","1.0883","formal_pass=0"],5943:["0/30","HOLD","formal_pass=0"]}
for n,keys in checks.items():
    r=(W/f"{n}_task/report.md").read_text(); o=(W/f"{n}_task/output.txt").read_text()
    assert "P2 固定表" in r and f"DONE {n}" in o,n
    for k in keys: assert k in r,(n,k)
    print(n,"OK",keys)
print("D5944 VERDICT 5940-5943 done, no new passing candidate, 62/548/632 paper HOLD 0/30, DAILY updated formal_pass=0")
print("DONE 5944")
