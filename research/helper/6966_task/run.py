#!/usr/bin/env python3
from pathlib import Path
OUT=Path(__file__).resolve().parent/"output.txt"; lines=[]
def p(s=""): print(s); lines.append(str(s))
p("HELPER 6966 96项2/20计数与收盘段缺失口径复核")
p("6700: 12-18开盘段143175行收盘段0行(14:56发布早于14:57)计2/20; 6961晚间补跑失败在auction.py步作废收盘段维持缺失原因未核实")
p("6718第3日规格开盘>=100000行事后不改;计日只认开盘段,收盘段缺失只标注不改计日,96项2/20不变,formal_pass=0")
OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")
