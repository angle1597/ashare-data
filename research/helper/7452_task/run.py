#!/usr/bin/env python3
"""7452 gate check: verify no new input since 7451 (2026-12-24 15:29 CST).
Reads only; does not modify ledger, does not fetch external data."""
import csv, hashlib, pathlib, collections, datetime
HOME = pathlib.Path.home()
LEDGER = HOME / "workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
WATCH_DIRS = [
    HOME / "workspace/goals/goal-4/hidden_files/paper-formal",
    HOME / "workspace/goals/goal-4/hidden_files/disclosure-wiring",
]
CUTOFF = datetime.datetime(2026, 12, 24, 15, 29, tzinfo=datetime.timezone(datetime.timedelta(hours=8)))
b = LEDGER.read_bytes()
rows = list(csv.DictReader(b.decode("utf-8-sig").splitlines()))
print(f"ledger_sha256_prefix={hashlib.sha256(b).hexdigest()[:8]}")
print(f"ledger_rows={len(rows)}")
print(f"status={dict(collections.Counter(r['status'] for r in rows))}")
print(f"signal_dates={dict(sorted(collections.Counter(r['signal_date'] for r in rows).items()))}")
print(f"entry_price_blank={sum(1 for r in rows if not r['entry_price'].strip())}")
print(f"net_ret_blank={sum(1 for r in rows if not r['net_ret'].strip())}")
print(f"closed={sum(1 for r in rows if r['status']=='closed')}")
new_files = []
for d in WATCH_DIRS:
    for f in d.rglob("*"):
        if f.is_file():
            m = datetime.datetime.fromtimestamp(f.stat().st_mtime, tz=datetime.timezone(datetime.timedelta(hours=8)))
            if m > CUTOFF:
                new_files.append(str(f))
print(f"new_files_after_1529={len(new_files)}")
for f in new_files:
    print(f"  {f}")
print("formal_pass=0")
print("next_gate=2026-12-24 17:40 settlement first-run acceptance")
