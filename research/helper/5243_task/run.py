import os
base=os.path.expanduser("~/workspace")
for n in (5239,5240,5241,5242):
    d=f"{base}/{n}_task"
    for f in ("report.md","run.py","output.txt"):
        p=os.path.join(d,f); print(n,f,os.path.getsize(p) if os.path.exists(p) else "MISSING")
    txt=open(os.path.join(d,"report.md")).read()
    print(n,"formal_pass=0" in txt or "formal_pass = 0" in txt or "formal_pass=0" in open(os.path.join(d,"output.txt")).read())
print("new_passing=0 paper_HOLD 62/548/632 0/30")
