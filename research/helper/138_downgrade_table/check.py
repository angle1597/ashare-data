#!/usr/bin/env python3
"""138 降级总表自检：CSV 结构 + 关键原文数字在 report/table 中齐全。不跑回测。"""
import csv, pathlib, sys
d = pathlib.Path(__file__).parent
rows = list(csv.DictReader(open(d / "table.csv", encoding="utf-8")))
report = (d / "report.md").read_text(encoding="utf-8")
table = (d / "table.csv").read_text(encoding="utf-8")
keys = ["0.906", "3.0256", "2.5349", "0.9317", "0.912%", "0.352%",
        "2.6853", "+0.1504", "-0.2248", "-0.2157", "0.5852",
        "0.89%", "0.41%", "0.59%", "38.81%", "60.14%",
        "43", "15", "28", "0.4224%", "1.23%", "1.17%",
        "不得升级", "只作风险提示", "已降级", "未核实"]
cats = {}
for r in rows:
    cats[r["类别"]] = cats.get(r["类别"], 0) + 1
    assert all(r[k].strip() for k in r), f"empty cell: {r}"
missing = [k for k in keys if k not in report and k not in table]
print(f"rows={len(rows)} cats={cats}")
print(f"keys_checked={len(keys)} missing={missing}")
assert len(rows) == 18, len(rows)
assert not missing
print("CHECK OK")
