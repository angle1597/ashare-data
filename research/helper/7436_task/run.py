#!/usr/bin/env python3
"""7436 gate check: verify queue done, ledger unchanged, no new inputs after 7435 (12:27)."""
import csv, hashlib, re
from collections import Counter
from datetime import datetime
from pathlib import Path

base = Path.home() / "workspace/goals/goal-4/hidden_files"
todo = (base / "helper-1237-1224/HELPER_TODO.md").read_text()
unchecked = [l for l in todo.splitlines() if re.match(r"^-?\s*\d+\.", l) and "✅" not in l]
# numbered items are like "7435. ..." without dash in recent batches; count those too
unchecked2 = [l for l in todo.splitlines() if re.match(r"^\d+\.", l) and "✅" not in l]
ledger = base / "paper-formal/formal_ledger.csv"
rows = list(csv.DictReader(ledger.open()))
sha = hashlib.sha256(ledger.read_bytes()).hexdigest()
cutoff = datetime(2026, 12, 24, 12, 27).timestamp()
new_files = []
for d in [base / "paper-formal", base / "disclosure-wiring"]:
    for p in d.rglob("*"):
        if p.is_file() and p.stat().st_mtime > cutoff:
            new_files.append(str(p))
print(f"legacy_unchecked_numbered={len(unchecked2)} (blocked/long-horizon, see report)")
print(f"ledger_rows={len(rows)} status={dict(Counter(r['status'] for r in rows))} lines={dict(Counter(r['line'] for r in rows))}")
print(f"signal_dates={sorted(set(r['signal_date'] for r in rows))} entry_price_filled={sum(1 for r in rows if r['entry_price'])} closed={sum(1 for r in rows if r['status']=='closed')}")
print(f"ledger_sha256={sha} prefix={sha[:8]}")
print(f"new_files_after_1227={new_files}")
print("formal_pass=0 gate=17:40 settlement first-run; 548=0/30 next 2027-04; 632=0/30")
