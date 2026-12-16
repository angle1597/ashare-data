# 5290 summary: verify 5286-5289 local deliverables exist
import os
for n in (5286,5287,5288,5289):
    for f in ("report.md","run.py","output.txt"):
        p=f"/home/hatch/workspace/{n}_task/{f}"
        print(n,f,os.path.getsize(p) if os.path.exists(p) else "MISSING")
print("formal_pass=0 all; no new passing candidate; paper HOLD 0/30")
