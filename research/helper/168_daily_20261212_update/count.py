#!/usr/bin/env python3
"""Recount HELPER_TODO items 1-165. Usage: python3 count.py <HELPER_TODO.md>"""
import re, sys
path = sys.argv[1] if len(sys.argv) > 1 else "research/HELPER_TODO.md"
text = open(path, encoding="utf-8").read()
items = {}
dups = []
for line in text.splitlines():
    m = re.match(r"^(\d+)\.\s", line)
    if not m:
        continue
    n = int(m.group(1))
    if n in items:
        dups.append(n)
    items[n] = line
for lo, hi in [(1, 160), (161, 165), (1, 165)]:
    ids = [n for n in range(lo, hi + 1) if n in items]
    checked = [n for n in ids if "✅" in items[n]]
    unchecked = [n for n in ids if "✅" not in items[n]]
    print(f"range {lo}-{hi}: total={len(ids)} checked={len(checked)} unchecked={len(unchecked)}")
    print(f"  unchecked_ids={unchecked}")
    if lo == 161:
        print(f"  checked_ids={checked}")
missing = [n for n in range(1, 166) if n not in items]
print(f"missing_1_165={missing}")
print(f"duplicate_ids={dups}")
ids = list(range(1, 166))
checked = sum(1 for n in ids if n in items and "✅" in items[n])
unchecked = [n for n in ids if n in items and "✅" not in items[n]]
print(f"claimed_1_165: checked=153 unchecked=12")
print(f"recount_1_165: checked={checked} unchecked={len(unchecked)} match={checked == 153 and len(unchecked) == 12}")
for n in range(161, 166):
    line = items.get(n, "MISSING")
    # print conclusion after the check mark, verbatim from TODO
    concl = line.split("✅", 1)[1].strip() if "✅" in line else "(no check mark)"
    print(f"item_{n}_checked={'✅' in line} conclusion={concl}")
print("formal_passing_candidate: none (161/165 state no candidate; 163/164 state formal passing none; 162 is index check, no backtest)")
