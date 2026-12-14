#!/usr/bin/env python3
import pathlib, re
HERE=pathlib.Path(__file__).resolve().parent
todo=(pathlib.Path.home()/"workspace/helper2846_2850/HELPER_TODO_new.md").read_text(encoding="utf-8")
done=set(); undone=[]
for line in todo.splitlines():
    m=re.match(r"^(\d+)\.\s",line)
    if not m: continue
    n=int(m.group(1))
    if "✅ 2026-12-14" in line: done.add(n)
    elif "✅" not in line: undone.append(n)
out=(f"today_done_measured={len(done)} max_done={max(done)}\nthis_batch=2851-2855 projected={len(done)+5}\n"
     f"undone={undone}\nformal_pass=0 paper=0/30 fail_closed=1\n"
     "verdict=DAILY夜间十八更正式过线0,fail-closed纸面0/30,明日isST补数+BLOCKED台账首行第一\n")
(HERE/"output.txt").write_text(out,encoding="utf-8"); print(out,end="")
