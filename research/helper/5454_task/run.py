import os
for n in (5450,5451,5452,5453):
    for f in ("report.md","run.py","output.txt"):
        p=f"/home/hatch/workspace/{n}_task/{f}"
        assert os.path.getsize(p)>0, p
        print(n,f,os.path.getsize(p))
print("5450-5453 three files each OK; formal_pass=0; no new passing candidate; paper HOLD 0/30")
