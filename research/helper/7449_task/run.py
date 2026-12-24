import csv, hashlib, os, re
from collections import Counter
from datetime import datetime
base=os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
ledger=os.path.join(base,"paper-formal/formal_ledger.csv")
rows=list(csv.DictReader(open(ledger,encoding="utf-8")))
print("ledger_rows",len(rows))
print("status",dict(Counter(r["status"] for r in rows)))
print("line",dict(Counter(r["line"] for r in rows)))
print("signal_dates",sorted(set(r["signal_date"] for r in rows)))
print("entry_price_blank",sum(1 for r in rows if not r["entry_price"].strip()))
print("closed",sum(1 for r in rows if r["status"]=="closed"))
print("ledger_sha256",hashlib.sha256(open(ledger,"rb").read()).hexdigest())
cut=datetime(2026,12,24,14,57).timestamp()
new=[]
for d in ["paper-formal","disclosure-wiring"]:
    for root,_,files in os.walk(os.path.join(base,d)):
        for f in files:
            p=os.path.join(root,f)
            if os.path.getmtime(p)>cut: new.append(p)
print("new_files_after_1457",len(new),new)
todo=open(os.path.join(base,"helper-20261224-1507/HELPER_TODO.md"),encoding="utf-8",errors="replace").read().splitlines()
items=[l for l in todo if re.match(r"^\d+\.",l)]
print("todo_items",len(items),"unchecked",sum(1 for l in items if "✅" not in l))
print("formal_pass=0")
