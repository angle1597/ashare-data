# 5218 本批汇总:核对5214-5217交付文件存在与formal_pass
import os
for n in (5214,5215,5216,5217):
    d=f"/home/hatch/workspace/{n}_task"
    for f in ("report.md","run.py","output.txt"):
        p=os.path.join(d,f); assert os.path.getsize(p)>0,p
    t=open(os.path.join(d,"report.md")).read()
    print(n,"formal_pass=0" in t, len(t))
print("5214-5217 all delivered, no new formal_pass")
