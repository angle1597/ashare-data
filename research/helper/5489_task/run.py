# 5489 本批汇总: 核 5485-5488 三文件齐全与 formal_pass
import os
for n in (5485,5486,5487,5488):
    d=f"/home/hatch/workspace/{n}_task"
    files=sorted(os.listdir(d))
    assert files==['output.txt','report.md','run.py'], (n,files)
    rep=open(f"{d}/report.md").read()
    print(n, "files_ok", "formal_pass=0" in rep or "formal_pass = 0" in rep or "formal_pass全0" in rep, len(rep))
print("5485-5488 all delivered, no new formal pass candidate")
print("62/548/632 paper HOLD 0/30 (unchanged, per 5484 batch)")
print("formal_pass=0")
