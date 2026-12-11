#!/usr/bin/env python3
"""Validate 92-100 plan: 9 items, required fields, paste lines, dead-end refs."""
import pathlib, re, sys
p = pathlib.Path(__file__).with_name("plan.md")
t = p.read_text(encoding="utf-8")
items = re.findall(r"^## (9[2-9]|100)\. (.+)$", t, re.M)
print(f"items_found={len(items)}")
for n, title in items:
    print(f"{n}. {title}")
fields = ["假设/机制", "预声明主格", "达标/证伪判据", "数据可得性", "避死路", "工单粘贴行"]
for f in fields:
    print(f"field[{f}]={t.count(f)}")
paste = re.findall(r"工单粘贴行\*\*：(9[2-9]|100)\. ", t)
print(f"paste_lines={len(paste)} numbers={','.join(paste)}")
dead = sorted(set(re.findall(r"D\d{2}", t)))
print(f"dead_end_refs={','.join(dead)}")
print(f"unverified_marks={t.count('未核实')}")
ok = len(items) == 9 and [n for n, _ in items] == [str(i) for i in range(92, 101)] \
    and all(t.count(f) >= 9 for f in fields) and len(paste) == 9
print("CHECK_OK" if ok else "CHECK_FAIL")
sys.exit(0 if ok else 1)
