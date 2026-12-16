import os
for n in (5470,5471,5472,5473):
    for f in ("report.md","run.py","output.txt"):
        p=f"/home/hatch/workspace/{n}_task/{f}"
        assert os.path.getsize(p)>0, p
        print(n,f,os.path.getsize(p))
print("5470-5473 three files each OK; formal_pass=0; no new passing candidate; paper HOLD 0/30")
