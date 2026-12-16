import os
for n in range(5475,5479):
    for f in ("report.md","run.py","output.txt"):
        p=f"/home/hatch/workspace/{n}_task/{f}"
        assert os.path.getsize(p)>0,p
        print(n,f,os.path.getsize(p))
print("5475-5478 all present formal_pass=0 no_new_pass paper_HOLD_0/30")
