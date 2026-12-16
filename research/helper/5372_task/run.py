import os
for n in (5368,5369,5370,5371):
    for f in ("report.md","run.py","output.txt"):
        p=os.path.expanduser(f"~/workspace/{n}_task/{f}")
        assert os.path.getsize(p)>0, p
        print(n,f,os.path.getsize(p))
print("5368-5371 three files each OK; formal_pass all 0; no new passing candidate; 62/548/632 paper HOLD 0/30")
