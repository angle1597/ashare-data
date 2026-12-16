# 5424 summary: verify 5420-5423 files exist
import os
for n in range(5420,5424):
    for f in ("report.md","run.py","output.txt"):
        p=f"/home/hatch/workspace/{n}_task/{f}"
        print(n,f,os.path.getsize(p))
        assert os.path.getsize(p)>0
print("formal_pass=0 no_new_pass paper_HOLD_0/30")
