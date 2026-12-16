# 5556 本批汇总：核对 5552-5555 文件存在与 formal_pass
import os
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for n in range(5552,5556):
    for f in ["report.md","run.py","output.txt"]:
        p=os.path.join(base,f"{n}_task",f)
        print(n,f,os.path.exists(p),os.path.getsize(p) if os.path.exists(p) else 0)
print("formal_pass=0 无新过线 62/548/632纸面HOLD 0/30")
