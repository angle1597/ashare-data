import csv, hashlib, os, re, pathlib, datetime
ledger=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
rows=list(csv.DictReader(open(ledger)))
print("ledger_rows",len(rows))
from collections import Counter
print("status",Counter(r['status'] for r in rows))
print("line",Counter(r['line'] for r in rows))
print("signal_days",sorted(set(r['signal_date'] for r in rows)))
print("entry_price_blank",sum(1 for r in rows if not r['entry_price'].strip()))
print("closed",sum(1 for r in rows if r['status'] not in ('pending_entry',) and r['net_ret'].strip()))
print("sha256_8",hashlib.sha256(ledger.read_bytes()).hexdigest()[:8])
# new files since 2026-12-24 12:57 CST (epoch approx via local)
cut=datetime.datetime(2026,12,24,12,57).timestamp()
for d in ["paper-formal","disclosure-wiring"]:
    base=pathlib.Path.home()/f"workspace/goals/goal-4/hidden_files/{d}"
    new=[str(p) for p in base.rglob("*") if p.is_file() and p.stat().st_mtime>cut]
    print(d,"new_since_1257",new)
print("formal_pass=0")
