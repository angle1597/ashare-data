#!/usr/bin/env python3
import re
from pathlib import Path
SRC=Path("/home/hatch/workspace/goals/goal-4/hidden_files/score-board-20261218.md")
OUT=Path(__file__).resolve().parent/"output.txt"; lines=[]
def p(s=""): print(s); lines.append(str(s))
CAND=set("603668,000635,002696,000566,600396,002617,000955,002682,002320,002693,002119,605188,603163,603069,002163,000572".split(","))
MAIN=("600","601","603","605","000","001","002","003")
rows=[]
for line in SRC.read_text(encoding="utf-8").splitlines():
    m=re.match(r"^(\d+)\s+\S+\s+(\d{6})\s+([\d.]+)\s",line)
    if m: rows.append((int(m.group(1)),m.group(2),float(m.group(3))))
p(f"HELPER 6958 评分榜12-18版排除线落盘核对 rows={len(rows)}")
low=[r for r in rows if r[2]<60]; lowmain=[r for r in low if r[1].startswith(MAIN)]
p(f"score<60={len(low)} score<60_mainboard={len(lowmain)}")
ov=[r for r in rows if r[1] in CAND]; ovlow=[r for r in ov if r[2]<60]
p(f"W4_16_overlap_in_board={len(ov)} {ov} overlap_and_<60={len(ovlow)}")
p("12-18版已落盘(50行),排除线仅对12-18当日有效,12-21须新版不借旧版;W4观察16只与该版重叠见上,formal_pass=0")
OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")
