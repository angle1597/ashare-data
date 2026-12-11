#!/usr/bin/env python3
"""126未打勾台账校验：打印分类计数funnel，校验13行齐全（83/85合并一行，展开14个编号）。"""
import csv, pathlib, sys
from collections import Counter
p = pathlib.Path(__file__).with_name("ledger.csv")
rows = list(csv.DictReader(open(p, encoding="utf-8")))
expected_ids = {"3","5","17","39","41","51","83","85","92","94","96","99","100","124"}
ids = []
for r in rows:
    ids += [x.strip() for x in r["编号"].split("/")]
print("funnel 分类计数:")
for cat, n in Counter(r["分类"] for r in rows).most_common():
    print(f"  {cat}: {n}")
print(f"台账行数: {len(rows)}（期望13，83/85合并一行）")
print(f"展开编号数: {len(ids)}（期望14）")
print("编号清单:", ",".join(ids))
empty = [(r["编号"], k) for r in rows for k, v in r.items() if not (v or "").strip()]
ok = len(rows) == 13 and set(ids) == expected_ids and len(ids) == 14 and not empty
print("空单元格:", empty if empty else "无")
print("校验:", "PASS 13行齐全、14个编号无遗漏无重复" if ok else "FAIL")
sys.exit(0 if ok else 1)
