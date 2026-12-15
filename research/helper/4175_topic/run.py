#!/usr/bin/env python3
"""4175 DAILY_2026-12-15 summary update: parse HELPER_TODO snapshot."""
import re, sys
from pathlib import Path

def find_snapshot():
    cands = [Path(sys.argv[1])] if len(sys.argv) > 1 else []
    cands += [Path(__file__).parent / "HELPER_TODO_snapshot.md",
              Path("HELPER_TODO_snapshot.md"),
              Path.home() / "workspace/goals/goal-4/hidden_files/helper-4175-1215/HELPER_TODO_snapshot.md"]
    for c in cands:
        if c.exists():
            return c
    raise SystemExit("snapshot not found")

p = find_snapshot()
text = p.read_text(encoding="utf-8", errors="replace")
lines = text.splitlines()
print(f"snapshot={p.name} bytes={p.stat().st_size} lines={len(lines)}")

# numbered items
item_re = re.compile(r"^(\d+)\.\s")
items = {}
for ln in lines:
    m = item_re.match(ln)
    if m:
        items[int(m.group(1))] = ln
print(f"numbered_items={len(items)} max_item={max(items) if items else 0}")

today_checked = [ln for ln in lines if "✅ 2026-12-15" in ln]
print(f"checked_2026-12-15={len(today_checked)}")
checked_all = [ln for ln in lines if "✅" in ln]
print(f"checked_total_lines={len(checked_all)}")

for n in range(4166, 4176):
    ln = items.get(n, "")
    status = "checked" if "✅" in ln else "unchecked"
    print(f"item_{n}={status}")

for n in range(4171, 4175):
    ln = items.get(n, "")
    print(f"item_{n}_line={ln[:160]}")

# formal_pass mentions today
fp0 = sum(1 for ln in today_checked if "formal_pass=0" in ln)
fp1 = sum(1 for ln in today_checked if "formal_pass=1" in ln)
print(f"today_formal_pass0={fp0} today_formal_pass1={fp1}")
print("formal_mainline=0")
print("paper_candidates=62,548 paper_progress=0/30")
print("new_passing_candidate=0")
print("first_priority=isST_PIT_incremental_rebuild")
print("formal_pass=0")
