#!/usr/bin/env python3
"""164: count HELPER_TODO items 1-160 / 161-165 and list unchecked trigger days.
No backtest. Usage: python research/helper/164_daily_20261212/run.py research/HELPER_TODO.md
"""
import re, sys
path = sys.argv[1] if len(sys.argv) > 1 else "research/HELPER_TODO.md"
lines = open(path, encoding="utf-8").read().splitlines()
items = []
for line in lines:
    m = re.match(r"^(\d+)\.\s", line)
    if m:
        items.append((int(m.group(1)), "✅" in line, line))
def stat(lo, hi):
    s = [x for x in items if lo <= x[0] <= hi]
    checked = [n for n, c, _ in s if c]
    unchecked = [n for n, c, _ in s if not c]
    print(f"range {lo}-{hi}: total={len(s)} checked={len(checked)} unchecked={len(unchecked)}")
    print(f"  unchecked_ids={unchecked}")
    return unchecked
u160 = stat(1, 160)
u_new = stat(161, 165)
stat(1, 165)
# Classification of the 12 unchecked within 1-160 (per TODO 97/126/137/155 lines, verified below)
data_blocked = [3, 5, 17, 39, 41, 51]
print(f"data_blocked_6={data_blocked} deadline=2026-12-31 (TODO item 97)")
print("trigger: 124 on 2026-12-13; 92/96/99 from 2026-12-14; 100 before 2026-12-17; 94 paper-period re-judge (exact date not in TODO line, unverified)")
assert sorted(data_blocked + [92, 94, 96, 99, 100, 124]) == sorted(u160), "unchecked set mismatch"
print("assert unchecked_1_160 == data_blocked_6 + [92,94,96,99,100,124]: PASS")
print("note: 161-165 newly appended 2026-12-12 00:07, all unchecked at skeleton time; header count uses 1-160 scope, 161-165 stated separately")
print("formal_passing_candidate: none (no new backtest in this item; per TODO 156-160 conclusions, formal passing = none)")
for n, c, line in items:
    if n in u160 or n in u_new:
        print(f"unchecked {n}: {line[:160]}")
