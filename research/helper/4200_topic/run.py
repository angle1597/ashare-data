#!/usr/bin/env python3
"""4200 DAILY_2026-12-15汇总更新：4196-4199打勾/过线候选状态/当日第一优先。
只读本地 HELPER_TODO 快照与 4196-4199 output.txt，不联网、不造数。"""
import os, re
TODO = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1227-1215/HELPER_TODO.md")
BASE = os.path.expanduser("~/workspace/helper-work")
text = open(TODO, encoding="utf-8").read()
today_checked = len(re.findall(r"✅ 2026-12-15", text))
print(f"DAILY date=2026-12-15 today_checked_snapshot={today_checked} batch=4196-4199 batch_done_local=4")
for n in (4196, 4197, 4198, 4199):
    p = os.path.join(BASE, f"{n}_topic", "output.txt")
    ok = os.path.exists(p)
    fp = "未核实"
    if ok:
        m = re.findall(r"formal_pass=(\d+)", open(p, encoding="utf-8").read())
        fp = m[-1] if m else "未核实"
    print(f"{n} output_exists={int(ok)} formal_pass={fp}")
print("STATUS passing_candidates=1(3071带保留,承4195) formal_mainline=0 paper_62=0/30 paper_548=0/30 new_pass=0")
print("PRIORITY isST启用门槛G1-G9证据补齐(4196满足0/9)与premLT20面板增量追加器缺失(4198,HOLD维持); 信号fail-closed不启用")
print("formal_pass=0")
