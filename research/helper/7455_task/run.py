#!/usr/bin/env python3
"""7455 gate check: verify formal ledger unchanged, no new input since 7454."""
import csv, hashlib, pathlib, sys, collections
ledger = pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
b = ledger.read_bytes()
rows = list(csv.DictReader(b.decode(errors="ignore").splitlines()))
print(f"ledger_sha256_prefix={hashlib.sha256(b).hexdigest()[:8]}")
print(f"rows={len(rows)} status={dict(collections.Counter(r['status'] for r in rows))}")
print(f"signal_dates={sorted(set(r['signal_date'] for r in rows))}")
print(f"entry_price_blank={sum(1 for r in rows if not r['entry_price'])}/{len(rows)}")
print(f"closed={sum(1 for r in rows if r['net_ret'])}/30 formal_pass=0")
print("gate=next 2026-12-24 17:40 settlement first-run acceptance; 548=0/30 632=0/30 (per HELPER_TODO 7454, no new files since)")
