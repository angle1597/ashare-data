#!/usr/bin/env python3
"""137 trigger calendar check: validate calendar.csv against pulled TODO snapshot if present.
No network, no backtest. Source TODO pulled via PAT helper get-file (sha in report.md).
"""
import csv, re, sys
from pathlib import Path

HERE = Path(__file__).parent
EXPECTED = [3, 5, 17, 39, 41, 51, 92, 94, 96, 99, 100, 124]
SOURCE_SHA = "ceff4301b91c5e24e3eb2a63606b911be1c059ff"

rows = list(csv.DictReader(open(HERE / "calendar.csv", encoding="utf-8")))
ids = [int(r["item"]) for r in rows]
print(f"source_sha={SOURCE_SHA}")
print(f"calendar_rows={len(rows)} ids={ids}")
assert ids == EXPECTED, f"ids mismatch {ids} != {EXPECTED}"
for r in rows:
    for k in ["blocker_type", "next_executable_or_trigger", "deadline_action", "no_repeat_retry"]:
        assert r[k].strip(), f"empty {k} item {r['item']}"
print("calendar_fields_ok=12/12")

todo = Path("/tmp/HELPER_TODO.md")
if todo.exists():
    items = []
    for ln in todo.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(\d+)\.\s+", ln)
        if m:
            items.append((int(m.group(1)), ln))
    unchecked = [n for n, ln in items if "✅" not in ln]
    print(f"todo_total={len(items)} checked={len(items)-len(unchecked)} unchecked={len(unchecked)} unchecked_ids={unchecked}")
    assert unchecked == EXPECTED, "unchecked mismatch vs calendar"
    print("todo_crosscheck=OK")
else:
    print("todo_crosscheck=SKIPPED (/tmp/HELPER_TODO.md not present; calendar vs expected only)")

# category counts derived from blocker_type prefixes in calendar (not new data)
from collections import Counter
cats = Counter()
for r in rows:
    b = r["blocker_type"]
    if b.startswith(("数据", "字段")):
        cats["数据/字段卡点"] += 1
    elif b.startswith(("纸面", "实测")):
        cats["纸面/实测等待"] += 1
    elif b.startswith("定期"):
        cats["定期"] += 1
    elif b.startswith("定时"):
        cats["定时"] += 1
    else:
        cats["其他"] += 1
print(f"categories={dict(cats)}")
assert sum(cats.values()) == 12
print("RESULT OK 12 items, no immediate new backtest; next triggers 2026-12-13 (124), 2026-12-14 (92/96/99), 2026-12-17前 (100)")
