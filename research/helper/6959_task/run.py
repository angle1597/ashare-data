#!/usr/bin/env python3
from pathlib import Path
OUT=Path(__file__).resolve().parent/"output.txt"; lines=[]
def p(s=""): print(s); lines.append(str(s))
p("HELPER 6955-6959 本批汇总 2026-12-19 00:07")
p("6955 fetch-daily仍未出现记延迟6712/6725不打勾; 6956 W4 16只12-21纸面预注册冻结分母16; 6957 isST缺口25526不变62/548/632 HOLD 0/30; 6958 评分榜12-18版50行<60主板36与W4重叠0")
p("无新过线候选 formal_pass=0 DAILY_2026-12-18已补记本批")
OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")
