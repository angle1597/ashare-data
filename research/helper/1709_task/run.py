#!/usr/bin/env python3
"""1709 DAILY增量1700-1704校验. 只读同目录 todo.md/daily.md(快照,不推送)与
../../helper-1527-1213/170{0..4}_task 的 report.md/output.txt. 不改TODO,不写DAILY终版,不报过线."""
import os,re,sys
HERE=os.path.dirname(os.path.abspath(__file__))
SRC=os.path.normpath(os.path.join(HERE,"..","..","helper-1527-1213"))
todo=open(os.path.join(HERE,"todo.md"),encoding="utf-8").read()
daily=open(os.path.join(HERE,"daily.md"),encoding="utf-8").read()
reports={n:open(os.path.join(SRC,f"{n}_task","report.md"),encoding="utf-8").read() for n in range(1700,1705)}
outputs={n:open(os.path.join(SRC,f"{n}_task","output.txt"),encoding="utf-8").read() for n in range(1700,1705)}
RKEY={1700:["7.43","-0.0866","0.6870","-0.0117","+0.0237","只描述","不报过线"],
1701:["801","236","0.9189","0.4381","行业未核实","只描述","不报过线"],
1702:["70.10%","54.93%","+15.17pp","机械成分","只描述","不挑月份","不报过线"],
1703:["4项","missing","空≠0","not_captured","只记录","未核实"],
1704:["1695-1699","checks89","新增过线宣称0项","尚未并入","增量稿，非22:00终版"]}
OKEY={1700:["7.43","-0.0866","-0.0117","mean=0.0237","no passing verdict"],
1701:["801","236","0.9189","0.4381","no passing verdict"],
1702:["0.7010","0.5493","+0.1517","no passing verdict"],
1703:["checks 10/10 PASS","空≠0","not_captured"],
1704:["SUMMARY checks=89 fails=0","OVERLINE_CLAIM_COUNT 0"]}
checks=fails=0
def ck(name,ok):
 global checks,fails; checks+=1; fails+=0 if ok else 1; print(f"CHECK {name} {'PASS' if ok else 'FAIL'}")
concl={}; overline=0
for n in range(1700,1705):
 lines=[l for l in todo.splitlines() if re.match(rf"^{n}\.\s",l)]
 ck(f"{n}_todo_line_unique",len(lines)==1); line=lines[0] if lines else ""
 ck(f"{n}_has_checkmark","✅" in line)
 c=line.split("✅",1)[1].strip() if "✅" in line else ""; concl[n]=c; print(f"CONCL {n}: {c}")
 ck(f"{n}_concl_verbatim_in_todo",bool(c) and c in todo)
 for k in RKEY[n]: ck(f"{n}_report_key[{k}]",k in reports[n])
 for k in OKEY[n]: ck(f"{n}_output_key[{k}]",k in outputs[n])
 pos=bool(re.search(r"过线候选|新增过线宣称[1-9]",c)) or bool(re.search(r"(?<!不)报过线",c.replace("不报过线","")))
 overline+=int(pos); ck(f"{n}_no_positive_overline_claim",not pos)
ck("daily_is_prewrite_not_final","预写版" in daily and "22:00" in daily)
ck("daily_formal_overline_zero","正式过线候选仍为 0" in daily)
ck("daily_title_prewrite",daily.splitlines()[0].endswith("（预写版，22:00 前终版更新）"))
for n in range(1700,1705): ck(f"daily_not_yet_contains_{n}",str(n) not in daily)
ck("overline_claim_count_eq_0",overline==0); print(f"OVERLINE_CLAIM_COUNT {overline}")
rep=open(os.path.join(HERE,"report.md"),encoding="utf-8").read()
for n in range(1700,1705): ck(f"{n}_concl_verbatim_in_1709_report",concl[n] in rep)
ck("1709_report_increment_not_final","增量稿，非22:00终版" in rep)
ck("1709_report_no_new_overline","新增过线宣称0项" in rep)
ck("1709_report_daily_gap_marked","尚未并入" in rep and "未核实" in rep)
print(f"SUMMARY checks={checks} fails={fails} items=5/5 overline={overline}")
sys.exit(1 if fails else 0)
