#!/usr/bin/env python3
"""4377 DAILY_2026-12-15汇总更新:4373-4376打勾/过线候选状态/当日第一优先."""
import os, pathlib
HOME=pathlib.Path.home()
todo=HOME/"workspace/goals/goal-4/hidden_files/helper-1707-1215/HELPER_TODO_latest.md"
t=todo.read_text() if todo.exists() else ""
print(f"today_checked_2026-12-15={t.count('✅ 2026-12-15')}")
for n in range(4373,4378):
    line=[l for l in t.splitlines() if l.startswith(f"{n}.")]
    print(n, "checked" if line and "✅" in line[0] else "unchecked")
    d=HOME/f"workspace/helper-work/{n}_topic"
    print(n, {f:(d/f).exists() for f in ["report.md","run.py","output.txt"]})
print("projected_today_checked_if_4373_4377_all_checked=577")
print("formal_pass=0")
