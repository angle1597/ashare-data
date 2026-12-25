#!/usr/bin/env python3
"""7495 gate check: verify no new paper inputs since 2026-12-25 12:17 CST and ledger state.
Read-only: does not re-pull EM, does not modify ledger, does not book legs."""
import csv, hashlib, pathlib, datetime, collections
base = pathlib.Path.home() / "workspace/goals/goal-4/hidden_files"
cutoff = datetime.datetime(2026, 12, 25, 12, 17)
new_files = []
for d in ("paper-formal", "disclosure-wiring"):
    for p in (base / d).rglob("*"):
        if p.is_file() and datetime.datetime.fromtimestamp(p.stat().st_mtime) > cutoff:
            new_files.append(str(p))
ledger = base / "paper-formal/formal_ledger.csv"
rows = list(csv.DictReader(open(ledger, encoding="utf-8-sig")))
slots = list(csv.DictReader(open(base / "paper-formal/slot_manifest.csv", encoding="utf-8-sig")))
print(f"cutoff=2026-12-25 12:17 new_files_since_cutoff={len(new_files)}")
for f in new_files: print("NEW", f)
print(f"ledger_rows={len(rows)} status={dict(collections.Counter(r['status'] for r in rows))}")
print(f"entry_price_blank={sum(1 for r in rows if not r['entry_price'].strip())}")
print(f"signal_days={len(set(r['signal_date'] for r in rows))} closed={sum(1 for r in rows if r['status']=='closed')}")
print(f"slot_selected={sum(1 for r in slots if r['slot_selected']=='1')}")
print(f"ledger_sha256={hashlib.sha256(ledger.read_bytes()).hexdigest()}")
print("formal_pass=0")
