#!/usr/bin/env python3
"""Count HELPER_TODO numbered items. Usage: python3 run.py [path/to/HELPER_TODO.md]"""
import re,sys,pathlib
p=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else "research/HELPER_TODO.md")
items={}
for line in p.read_text(encoding="utf-8").splitlines():
    m=re.match(r"^(\d+)\.\s",line)
    if m: items[int(m.group(1))]=line
checked=[k for k,v in items.items() if "\u2705" in v]
unchecked=[k for k,v in items.items() if "\u2705" not in v]
print(f"total={len(items)} checked={len(checked)} unchecked={len(unchecked)}")
print(f"unchecked_ids={unchecked}")
print(f"max_item={max(items) if items else 0}")
