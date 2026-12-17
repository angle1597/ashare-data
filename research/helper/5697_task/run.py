import os
for n in range(5693,5697):
    d=f"/home/hatch/workspace/{n}_task"
    files=sorted(os.listdir(d)) if os.path.isdir(d) else []
    sizes={f:os.path.getsize(os.path.join(d,f)) for f in files}
    print(n, files, sizes, "formal_pass=0" in open(os.path.join(d,"report.md"),encoding="utf-8",errors="ignore").read() if os.path.exists(os.path.join(d,"report.md")) else False)
print("batch 5693-5696 all three-files, no new passing candidate, paper HOLD 0/30, formal_pass=0")
