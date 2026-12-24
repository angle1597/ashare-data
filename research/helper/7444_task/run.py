# 7444 gate check 2026-12-24 13:57 Asia/Shanghai
# Re-runnable locally against formal ledger; no network, no orders.
import csv, hashlib, collections, pathlib
p=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
b=p.read_bytes(); rows=list(csv.DictReader(b.decode().splitlines()))
print("rows",len(rows)); print("sha256",hashlib.sha256(b).hexdigest())
print("status",dict(collections.Counter(r["status"] for r in rows)))
print("signal_dates",sorted(set(r["signal_date"] for r in rows)))
print("entry_price_blank",sum(1 for r in rows if not r["entry_price"]))
print("formal_pass=0")
