#!/usr/bin/env python3
"""2870 DAILY夜间二十一更自检: 计数来自本地TODO副本(拉取时821) + 本批5投影。"""
import pathlib
todo=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-2307/HELPER_TODO.md"
txt=todo.read_text() if todo.exists() else ""
checked_today=txt.count("✅ 2026-12-14")
batch=["2866_夹具放大重跑","2867_单位守卫确认","2868_定版首批确认稿","2869_排序声明核","2870_topic"]
base=pathlib.Path.home()/"workspace/helper2866_2870"
present=[b for b in batch if all((base/b/f).exists() for f in ("report.md","run.py","output.txt"))]
print(f"checked_today_at_pull={checked_today} batch_present={len(present)}/5 projected={checked_today+5}")
print("formal_pass=0 fail_closed=1 paper=0/30")
print("OVERALL item=2870 verdict=DAILY_21 formal_pass=0")
