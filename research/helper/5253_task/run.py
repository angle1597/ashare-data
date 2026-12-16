import os
base=os.path.expanduser("~/workspace")
for n in (5249,5250,5251,5252):
    d=f"{base}/{n}_task"
    for f in ("report.md","run.py","output.txt"):
        p=os.path.join(d,f); print(n,f,os.path.getsize(p) if os.path.exists(p) else "MISSING")
        assert os.path.exists(p) and os.path.getsize(p)>0
    txt=open(os.path.join(d,"report.md")).read()
    ok="formal_pass=0" in txt
    print(n,"formal_pass0",ok); assert ok
print("new_passing=0 paper_HOLD 62/548/632 0/30")
