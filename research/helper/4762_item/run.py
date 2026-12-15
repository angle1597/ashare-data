import os,re
BASE=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-0407-1216")
for n in (4758,4759,4760,4761):
 d=os.path.join(BASE,f"{n}_item")
 for f in ("report.md","run.py","output.txt"):
  p=os.path.join(d,f); print(f"item={n} file={f} exists={os.path.exists(p)} bytes={os.path.getsize(p) if os.path.exists(p) else 0}")
 rep=open(os.path.join(d,"report.md"),encoding="utf-8").read()
 print(f"item={n} formal_pass_0={'formal_pass=0' in rep} p2={'样本数' in rep}")
print("passing_candidates_new=0 paper_62=0/30 paper_548=0/30 formal_pass=0 trial=0 score_first_collect=pending_0900")
