#!/usr/bin/env python3
"""7459 门核验: 只读核账本与新文件, 不改账不入账不下单。"""
import csv, hashlib, pathlib, collections
base = pathlib.Path.home() / "workspace/goals/goal-4/hidden_files"
ledger = base / "paper-formal/formal_ledger.csv"
rows = list(csv.DictReader(open(ledger, encoding="utf-8")))
print(f"ledger_rows={len(rows)}")
print("status", dict(collections.Counter(r["status"] for r in rows)))
print("line", dict(collections.Counter(r["line"] for r in rows)))
print("signal_dates", sorted(set(r["signal_date"] for r in rows)))
print("entry_price_blank", sum(1 for r in rows if not r["entry_price"]))
print("closed", sum(1 for r in rows if r["status"] == "closed"))
print("sha256", hashlib.sha256(ledger.read_bytes()).hexdigest())
for d in ["paper-formal", "disclosure-wiring"]:
    newest = max((p.stat().st_mtime for p in (base/d).rglob("*") if p.is_file()), default=0)
    print(d, "newest_mtime_epoch", int(newest))
print("formal_pass=0")
print("next_gate=2026-12-24 17:40 settlement first-run acceptance")
