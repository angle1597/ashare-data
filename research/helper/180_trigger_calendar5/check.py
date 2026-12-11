#!/usr/bin/env python3
"""180 trigger calendar refresh 5: recount unchecked HELPER_TODO items, compare vs 173.
Usage: python3 check.py [path/to/HELPER_TODO.md]  (default research/HELPER_TODO.md)
No backtest, no retrying data blockers; unknown dates marked unverified in report.
"""
import re, sys
path = sys.argv[1] if len(sys.argv) > 1 else "research/HELPER_TODO.md"
items = []
for line in open(path, encoding="utf-8"):
    m = re.match(r"^(\d+)\.\s+", line)
    if m:
        items.append((int(m.group(1)), "✅" in line))
total = len(items); checked = sum(c for _, c in items)
unchecked = [n for n, c in items if not c]
orig12 = [n for n in unchecked if n <= 175]          # the long-standing 12 (173 scope 1-170, same set through 175)
new_batch = [n for n in unchecked if n >= 176]       # current self-written batch, in progress
cats = {"data_blocked": [3,5,17,39,41,51], "paper": [92,94,96,99],
        "periodic": [100], "scheduled": [124]}
exp173 = [3,5,17,39,41,51,92,94,96,99,100,124]
print(f"todo total={total} checked={checked} unchecked={len(unchecked)} unchecked_ids={unchecked}")
print(f"orig12={orig12} count={len(orig12)} new_batch_unchecked={new_batch}")
print("categories " + " ".join(f"{k}={len(v)}{v}" for k, v in cats.items()))
print("nearest 124@2026-12-13 92/96/99@2026-12-14 100_by_2026-12-17 data_deadline=2026-12-31")
print(f"change_vs_173={'none' if orig12 == exp173 else 'DIFF'}")
print("formal_passing=none backtest_run=no retry_blockers=no")
assert orig12 == exp173, "orig12 changed vs 173"
