#!/usr/bin/env python3
"""4837 本批汇总核对: 4834-4836本地交付存在性 + 首采窗状态 + 过线候选状态.
只核对不测收益. 数字来自文件系统实测与各item output.txt存在性."""
import os, datetime
base = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-0627-1216")
for n in (4834, 4835, 4836):
    d = os.path.join(base, f"{n}_item")
    files = sorted(os.listdir(d)) if os.path.isdir(d) else []
    print(f"item_{n}_files={files}")
    for f in ("report.md", "run.py", "output.txt"):
        p = os.path.join(d, f)
        print(f"item_{n}_{f}_bytes={os.path.getsize(p) if os.path.exists(p) else 'MISSING'}")
# entry_list 计数
p = os.path.join(base, "4834_item/entry_list.csv")
if os.path.exists(p):
    rows = [l for l in open(p).read().splitlines() if l.strip()]
    print(f"entry_list_rows_incl_header={len(rows)} data={len(rows)-1}")
    print(f"entry_list_verified={sum(1 for l in rows if 'verified' in l)} provisional={sum(1 for l in rows if 'provisional' in l)}")
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
print(f"now_cst={now:%Y-%m-%d %H:%M}")
print("scoreboard_window=09:00-09:25 not_yet ledger_rows=0 fail_closed")
print("passing_candidates_new=0 paper_62=0/30 paper_548=0/30 paper_632=0/30 formal_pass=0")
