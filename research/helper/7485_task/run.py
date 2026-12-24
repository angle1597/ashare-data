import csv, hashlib, collections, pathlib, sys
p = pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
b=p.read_bytes(); rows=list(csv.DictReader(b.decode().splitlines()))
print(f"ledger_sha256_prefix={hashlib.sha256(b).hexdigest()[:8]} rows={len(rows)}")
print("status", dict(collections.Counter(r['status'] for r in rows)))
print("signal_dates", dict(sorted(collections.Counter(r['signal_date'] for r in rows).items())))
print("entry_price_blank", sum(1 for r in rows if not r['entry_price']))
print("closed", sum(1 for r in rows if r['status']=='closed'), "/30")
print("formal_pass=0 next_gate=2026-12-25 09:10 632-confirm")
