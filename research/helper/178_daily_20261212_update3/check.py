#!/usr/bin/env python3
"""178: recount HELPER_TODO 1-175 checked/unchecked, extract 171-175 lines.
Usage: python3 check.py [path/to/HELPER_TODO.md]  (default: research/HELPER_TODO.md, fallback ./todo.md)
"""
import re, sys, pathlib
p = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("research/HELPER_TODO.md")
if not p.exists():
    p = pathlib.Path(__file__).with_name("todo.md")
text = p.read_text(encoding="utf-8")
items = {}
for line in text.splitlines():
    m = re.match(r"^\s*(\d{1,3})\.\s", line)
    if m:
        n = int(m.group(1))
        if 1 <= n <= 175 and n not in items:
            items[n] = line.strip()
missing = [n for n in range(1, 176) if n not in items]
checked = [n for n, l in sorted(items.items()) if "✅" in l]
unchecked = [n for n, l in sorted(items.items()) if "✅" not in l]
print(f"source={p}")
print(f"range=1-175 total={len(items)} checked={len(checked)} unchecked={len(unchecked)} missing={missing}")
print(f"unchecked_ids={unchecked}")
for lo, hi in [(1,160),(1,165),(1,170),(161,165),(166,170),(171,175)]:
    sub=[n for n in range(lo,hi+1) if n in items]
    c=sum(1 for n in sub if "✅" in items[n])
    print(f"range_{lo}_{hi} checked={c}/{len(sub)}")
for n in range(171,176):
    print(f"item_{n}={items.get(n,'未核实')}")
print("formal_passing=none backtest_run=no")
