# 7420 gate check: verify formal ledger unchanged, no closed legs
import csv, collections, os
p=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
rows=list(csv.DictReader(open(p)))
print("rows",len(rows))
print("status",dict(collections.Counter(r["status"] for r in rows)))
print("signal_date",dict(collections.Counter(r["signal_date"] for r in rows)))
print("entry_price_blank",sum(1 for r in rows if not r["entry_price"].strip()))
print("closed",sum(1 for r in rows if r["status"] not in ("pending_entry",)))
print("formal_pass=0")
