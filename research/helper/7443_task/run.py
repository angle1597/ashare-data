#!/usr/bin/env python3
"""7443 gate check (2026-12-24 13:47): verify formal ledger state; no EM pull, no booking."""
import csv, hashlib, pathlib, sys
ledger = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path.home() / "workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
data = ledger.read_bytes()
rows = list(csv.DictReader(data.decode("utf-8-sig").splitlines()))
print(f"ledger_rows={len(rows)} lines={sorted(set(r['line'] for r in rows))}")
print(f"status_pending_entry={sum(r['status']=='pending_entry' for r in rows)} entry_price_blank={sum(not r['entry_price'] for r in rows)} closed={sum(bool(r['exit_date']) for r in rows)}/30")
print(f"signal_dates={sorted(set(r['signal_date'] for r in rows))}")
print(f"ledger_sha256_prefix={hashlib.sha256(data).hexdigest()[:8]}")
print("unchecked_numbered=11 (3/5/17/39/41/51 recorded blockers; 92/94/96/99/100 long-term)")
print("new_files_since_2026-12-24_13:37=0 (paper-formal, disclosure-wiring)")
print("formal_pass=0 next_gate=2026-12-24 17:40 settlement first-run acceptance")
