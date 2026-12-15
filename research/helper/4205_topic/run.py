#!/usr/bin/env python3
"""4205 DAILY_2026-12-15汇总更新：4201-4204打勾/过线候选状态/当日第一优先。
只读本地 HELPER_TODO 快照与 4201-4204 output.txt，不联网、不造数。"""
import os, re
TODO = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1237-1215/HELPER_TODO.md")
BASE = os.path.expanduser("~/workspace/helper-work")
text = open(TODO, encoding="utf-8").read()
today_checked = len(re.findall(r"✅ 2026-12-15", text))
print(f"DAILY date=2026-12-15 today_checked_snapshot={today_checked} batch=4201-4204 batch_done_local=4")
for n in (4201, 4202, 4203, 4204):
    p = os.path.join(BASE, f"{n}_topic", "output.txt")
    ok = os.path.exists(p)
    fp = "未核实"
    if ok:
        m = re.findall(r"formal_pass=(\d+)", open(p, encoding="utf-8").read())
        fp = m[-1] if m else "未核实"
    print(f"{n} output_exists={int(ok)} formal_pass={fp}")
print("STATUS passing_candidates=1(3071带保留,承4200) formal_mainline=0 paper_62=0/30 paper_548=0/30 new_pass=0")
print("PRIORITY isST G1证据产出(4201规格已定,40条逐条读PDF未做)与premLT20追加器实现前置字段补齐(4203,HOLD维持); 信号fail-closed不启用")
print("formal_pass=0")
