import csv, hashlib, collections, pathlib
p=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
rows=list(csv.DictReader(open(p)))
print("ledger_sha256",hashlib.sha256(p.read_bytes()).hexdigest())
print("rows",len(rows),"status",dict(collections.Counter(r["status"] for r in rows)))
print("signal_dates",sorted(set(r["signal_date"] for r in rows)))
print("entry_price_blank",sum(1 for r in rows if not r["entry_price"].strip()))
print("closed",sum(1 for r in rows if r["status"].startswith("closed")))
