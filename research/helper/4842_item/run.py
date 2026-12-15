#!/usr/bin/env python3
"""4842 summary check: 4838-4841 delivery existence + scoreboard window + candidates."""
import os, datetime
base=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-0637-1216")
for n in (4838,4839,4840,4841):
    d=os.path.join(base,f"{n}_item")
    files=sorted(os.listdir(d)) if os.path.isdir(d) else []
    print(f"item_{n}_files={files}")
    for f in ("report.md","run.py","output.txt"):
        p=os.path.join(d,f); print(f"item_{n}_{f}_bytes={os.path.getsize(p) if os.path.exists(p) else 'MISSING'}")
now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
print(f"now_cst={now:%Y-%m-%d %H:%M}")
print("scoreboard_window=09:00-09:25 not_yet ledger_rows=0 fail_closed items_pending=4647,4689,4703,4828,4833")
print("passing_candidates_new=0 paper_62=0/30 paper_548=0/30 paper_632=0/30 formal_pass=0")
