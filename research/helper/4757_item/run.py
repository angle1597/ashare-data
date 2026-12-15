"""4757 本批汇总核对：只读本地已推报告与TODO副本，输出计数，不测收益。"""
import os, re
BASE = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-0357-1216")
TODO = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-0407-1216/HELPER_TODO.md")
for n in (4753, 4754, 4755, 4756):
    d = os.path.join(BASE, f"{n}_item")
    for f in ("report.md", "run.py", "output.txt"):
        p = os.path.join(d, f)
        print(f"item={n} file={f} exists={os.path.exists(p)} bytes={os.path.getsize(p) if os.path.exists(p) else 0}")
    rep = open(os.path.join(d, "report.md"), encoding="utf-8").read()
    print(f"item={n} formal_pass_0={'formal_pass=0' in rep} p2_table={'样本数' in rep}")
lines = open(TODO, encoding="utf-8").read().splitlines()
items = [l for l in lines if re.match(r"^\d+\.", l)]
print(f"todo_items={len(items)} unchecked={sum(1 for l in items if chr(0x2705) not in l)}")
for n in (4647, 4689, 4703, 4753, 4754, 4755, 4756, 4757):
    hit = [l for l in items if l.startswith(f"{n}.")]
    print(f"todo_{n} found={len(hit)} ticked={bool(hit) and chr(0x2705) in hit[0]}")
print("passing_candidates_new=0 paper_62=0/30 paper_548=0/30 formal_pass=0 trial=0")
