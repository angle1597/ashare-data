# 4967 batch q summary: verify 4963-4966 local deliverables exist
import pathlib
base=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-20261216-1027"
for n in [4963,4964,4965,4966]:
    files=sorted(p.name for p in (base/str(n)).iterdir())
    print(n, files, "ok" if {"report.md","run.py","output.txt"}<=set(files) else "MISSING")
print("new_passing_candidate=none; 62/548/632 paper 0/30; formal_pass=0")
