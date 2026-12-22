#!/usr/bin/env python3
"""7212 12-22盘中门核验:只读复算正式账本/主文件/DAILY/TODO,不改账不下单。"""
import csv, gzip, re, sys
from collections import Counter
from datetime import datetime, timezone, timedelta

main = sys.argv[1] if len(sys.argv) > 1 else "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
ledger = sys.argv[2] if len(sys.argv) > 2 else "/home/hatch/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
daily = sys.argv[3] if len(sys.argv) > 3 else "/home/hatch/workspace/goals/goal-4/hidden_files/helper-todo-20261222-1147/DAILY_2026-12-22.md"
todo = sys.argv[4] if len(sys.argv) > 4 else "/home/hatch/workspace/goals/goal-4/hidden_files/helper-todo-20261222-1147/HELPER_TODO.md"

cst = timezone(timedelta(hours=8))
print("snapshot_cst", datetime.now(cst).strftime("%Y-%m-%d %H:%M:%S"))

rows = list(csv.DictReader(open(ledger, encoding="utf-8")))
print("ledger_rows", len(rows))
print("ledger_line", dict(Counter(r["line"] for r in rows)))
print("ledger_status", dict(Counter(r["status"] for r in rows)))
print("unique_code", len({r["code"] for r in rows}), "unique_leg", len({r["leg_id"] for r in rows}))
print("entry_price_filled", sum(1 for r in rows if r["entry_price"].strip()))

total = 0; maxdate = ""; d1221 = 0; d1222 = 0; seen = set(); dup = 0
miss = Counter()
with gzip.open(main, "rt", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        total += 1
        d = r["date"]
        if d > maxdate: maxdate = d
        if d == "2026-12-22": d1222 += 1
        if d == "2026-12-21":
            d1221 += 1
            k = (d, r["code"])
            if k in seen: dup += 1
            seen.add(k)
            for fld in ("amount", "isST", "turnover"):
                if not r[fld].strip(): miss[fld] += 1
print("main_total", total, "maxdate", maxdate, "rows_2026-12-21", d1221, "dup_1221", dup,
      "miss_1221", dict(miss), "rows_2026-12-22", d1222)

dtxt = open(daily, encoding="utf-8").read()
secs = re.findall(r"^## (\d+) ", dtxt, re.M)
print("daily_sections", len(secs), secs[:1], secs[-1:] if secs else [])

ttxt = open(todo, encoding="utf-8").read().splitlines()
unc = [int(m.group(1)) for l in ttxt if (m := re.match(r"^(\d+)\.\s", l)) and "✅" not in l]
checked = [int(m.group(1)) for l in ttxt if (m := re.match(r"^(\d+)\.\s", l)) and "✅" in l]
print("todo_unchecked", unc)
print("todo_last_checked", max(checked) if checked else None)
print("formal_pass=0")
