#!/usr/bin/env python3
"""7505 gate check: verify 20:30 632 provisional + ledger counts. Read-only."""
import csv, collections, hashlib, pathlib, sys
base = pathlib.Path.home() / "workspace/goals/goal-4/hidden_files"
ledger = base / "paper-formal/formal_ledger.csv"
slots = base / "paper-formal/slot_manifest.csv"
log = base / "paper-append-log.md"
rows = list(csv.DictReader(open(ledger, encoding="utf-8")))
srows = list(csv.DictReader(open(slots, encoding="utf-8")))
sel = [r for r in srows if r["slot_selected"] == "1"]
print("ledger_rows", len(rows))
print("status", dict(collections.Counter(r["status"] for r in rows)))
print("lines", dict(collections.Counter(r["line"] for r in rows)))
print("entry_blank", sum(1 for r in rows if not r["entry_price"]))
print("slot_selected", len(sel), "distinct", len({r["code"] for r in sel}),
      "signal_days", len({r["signal_date"] for r in sel}))
print("closed_selected", sum(1 for r in sel if r["status"] == "closed"))
print("ledger_sha256", hashlib.sha256(ledger.read_bytes()).hexdigest())
tail = log.read_text(encoding="utf-8", errors="replace").split("## 2026-12-25 20:30")[-1]
for key in ["now_shanghai=2026-12-25 20:28:13", "em rows 1169", "classified=50",
            "inc_plan=4", "pending_triggers=4", "candidates rows=0",
            "No 403/429", "provisional preview only"]:
    print(key, key in tail)
print("drop_sequence_count", tail.count("drop_sequence"))
for code in ["601188", "002480", "000615", "600439"]:
    print("drop", code, code in tail)
