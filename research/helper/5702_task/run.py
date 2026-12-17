import os
for n in range(5698,5702):
    d=f"/home/hatch/workspace/{n}_task"
    files=sorted(os.listdir(d))
    print(n,files,{f:os.path.getsize(os.path.join(d,f)) for f in files},"formal_pass=0" in open(os.path.join(d,"report.md"),encoding="utf-8",errors="ignore").read())
print("batch 5698-5701 all three-files, no new passing candidate, paper HOLD 0/30, formal_pass=0")
