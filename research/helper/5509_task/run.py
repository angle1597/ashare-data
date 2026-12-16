# 5509 本批汇总: 核 5505-5508 三文件齐全与 formal_pass
import os
for n in (5505,5506,5507,5508):
    d=f"/home/hatch/workspace/{n}_task"
    files=sorted(os.listdir(d))
    assert files==['output.txt','report.md','run.py'], (n,files)
    rep=open(f"{d}/report.md").read()
    print(n, "files_ok", "formal_pass=0" in rep, len(rep))
print("5505-5508 all delivered, no new formal pass candidate")
print("62/548/632 paper HOLD 0/30 (unchanged)")
print("formal_pass=0")
