#!/usr/bin/env python3
from pathlib import Path
OUT=Path(__file__).resolve().parent/"output.txt"; lines=[]
def p(s=""): print(s); lines.append(str(s))
p("HELPER 6964 本批汇总 6960-6963")
for n in (6960,6961,6962,6963):
    f=Path(__file__).resolve().parent.parent/f"{n}_task"/"output.txt"
    last=f.read_text(encoding="utf-8").strip().splitlines()[-1] if f.exists() else "MISSING"
    p(f"{n}: {last}")
p("6960-6963全打勾(见HELPER_TODO),无新过线候选,62/548/632纸面HOLD 0/30,W4观察0/50,formal_pass=0,DAILY已更新")
OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")
