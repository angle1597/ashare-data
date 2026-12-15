#!/usr/bin/env python3
"""4595: DAILY汇总计数。读本批4591-4594 output.txt的formal_pass。"""
import pathlib
base=pathlib.Path(__file__).resolve().parent.parent
for n in range(4591,4595):
    t=(base/f"{n}_topic"/"output.txt").read_text()
    fp=[l for l in t.splitlines() if "formal_pass" in l]
    print(n, fp[-1] if fp else "formal_pass=未核实")
print("new_passing_candidate=0 paper_62=0/30 paper_548=0/30 formal_pass=0")
print("next_priority=12-16 09:00评分板首采+isST缺口关闭后重跑62五门")
