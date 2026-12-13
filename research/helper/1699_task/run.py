#!/usr/bin/env python3
"""1699 DAILY增量1690-1694校验. 只读 todo.md/daily.md(PAT快照,不推送)与../169{0..4}_task report/output. 不改TODO,不写DAILY终版."""
import os,re,sys
HERE=os.path.dirname(os.path.abspath(__file__)); SRC=os.path.join(HERE,"..")
todo=open(os.path.join(HERE,"todo.md"),encoding="utf-8").read()
daily=open(os.path.join(HERE,"daily.md"),encoding="utf-8").read()
reports={n:open(os.path.join(SRC,f"{n}_task","report.md"),encoding="utf-8").read() for n in range(1690,1695)}
outputs={n:open(os.path.join(SRC,f"{n}_task","output.txt"),encoding="utf-8").read() for n in range(1690,1695)}
RKEY={1690:["198日","-0.9191","-0.1144","+0.8046","0.8769","0.9636","47日","不报过线"],
1691:["45日","0.4001","0.9839","去掉最大5日池化即转正","不立规则","不报过线"],
1692:["32/71","32/62","39.72%","+0.3567","不挑月份","不报过线"],
1693:["24条","上游传导6","盘前9","源表未单列10","只记录","不判定就绪"],
1694:["1685-1689","checks101","新增过线宣称0项","预写版","增量稿，非22:00终版"]}
OKEY={1690:["total_log=-0.9191","slog mean=-0.1144","xlog mean=0.8046","0.8769","0.9636"],
1691:["days=45","pool_weight=0.4001","share_of_gap=0.9839","no passing verdict"],
1692:["pos_months_mean=32","sum_month_mean=0.3567","no passing verdict"],
1693:["checks 12/12 PASS","不判定就绪"],
1694:["SUMMARY checks=101 fails=0","OVERLINE_CLAIM_COUNT 0"]}
checks=fails=0
def ck(name,ok):
 global checks,fails; checks+=1; fails+=0 if ok else 1; print(f"CHECK {name} {'PASS' if ok else 'FAIL'}")
concl={}; overline=0
for n in range(1690,1695):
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
for n in range(1690,1695): ck(f"daily_not_yet_contains_{n}",str(n) not in daily)
ck("overline_claim_count_eq_0",overline==0); print(f"OVERLINE_CLAIM_COUNT {overline}")
rep=open(os.path.join(HERE,"report.md"),encoding="utf-8").read()
for n in range(1690,1695): ck(f"{n}_concl_verbatim_in_1699_report",concl[n] in rep)
ck("1699_report_increment_not_final","增量稿，非22:00终版" in rep)
ck("1699_report_no_new_overline","新增过线宣称0项" in rep)
ck("1699_report_daily_gap_marked","尚未并入" in rep and "未核实" in rep)
print(f"SUMMARY checks={checks} fails={fails} items=5/5 overline={overline}")
sys.exit(1 if fails else 0)
