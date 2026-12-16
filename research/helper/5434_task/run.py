import os
for n in range(5430,5434):
    d=f"/home/hatch/workspace/{n}_task"
    for f in ("report.md","run.py","output.txt"):
        p=os.path.join(d,f); assert os.path.getsize(p)>0,p
        print(n,f,os.path.getsize(p))
    assert "formal_pass=0" in open(os.path.join(d,"report.md"),encoding="utf-8").read()
print("5430-5433 three files each, formal_pass=0 all")
print("no new passing candidate; 62/548/632 paper HOLD 0/30")
print("formal_pass=0")
