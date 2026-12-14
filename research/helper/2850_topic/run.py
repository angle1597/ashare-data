#!/usr/bin/env python3
"""2850 DAILY夜间十七更: 解析TODO副本计数,生成DAILY更新段(脚本只打印计数,DAILY由report同批交付)。"""
import pathlib, re
HERE=pathlib.Path(__file__).resolve().parent
todo=(pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-20261214-2237/HELPER_TODO.md").read_text(encoding="utf-8")
done=set(); undone=[]
for line in todo.splitlines():
    m=re.match(r"^(\d+)\.\s",line)
    if not m: continue
    n=int(m.group(1))
    if "✅ 2026-12-14" in line: done.add(n)
    elif "✅" not in line: undone.append(n)
formal1=len(re.findall(r"formal_pass=1",todo))
lines=[f"today_done_measured={len(done)} max_done={max(done) if done else 0}",
 f"this_batch=2846-2850 projected={len(done)+5}",
 f"undone={undone}",
 f"formal_pass1_lines={formal1} formal_pass=0 paper=0/30 fail_closed=1",
 "verdict=DAILY夜间十七更正式过线0,fail-closed纸面0/30,明日isST补数+BLOCKED台账首行第一"]
out="\n".join(lines)+"\n"; (HERE/"output.txt").write_text(out,encoding="utf-8"); print(out,end="")
