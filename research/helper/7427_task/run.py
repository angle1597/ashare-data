import csv, hashlib, os, collections, datetime, re
CST=datetime.timezone(datetime.timedelta(hours=8))
ledger=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
rows=list(csv.DictReader(open(ledger)))
print("ledger_rows",len(rows))
print("status",dict(collections.Counter(r["status"] for r in rows)))
print("line",dict(collections.Counter(r["line"] for r in rows)))
print("signal_dates",sorted(set(r["signal_date"] for r in rows)))
print("entry_price_blank",sum(1 for r in rows if not r["entry_price"].strip()))
print("closed",sum(1 for r in rows if r["status"] not in ("pending_entry","pending","")))
print("sha256",hashlib.sha256(open(ledger,'rb').read()).hexdigest())
print("ledger_mtime_cst",datetime.datetime.fromtimestamp(os.path.getmtime(ledger),CST).isoformat())
cut=datetime.datetime(2026,12,24,10,17,tzinfo=CST).timestamp()
for dname in ["paper-formal","disclosure-wiring"]:
    d=os.path.expanduser(f"~/workspace/goals/goal-4/hidden_files/{dname}")
    new=[]
    for root,dirs,files in os.walk(d):
        for f in files:
            p=os.path.join(root,f)
            if os.path.getmtime(p)>cut: new.append(os.path.relpath(p,d))
    print(dname,"new_after_1017",sorted(new))
todo=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1027-1224/HELPER_TODO.md")
lines=open(todo,errors='replace').read().splitlines()
numbered=[l for l in lines if re.match(r'^\d+\.\s',l)]
print("todo_last_numbered",numbered[-1][:120] if numbered else None)
print("todo_last_checked",bool(numbered and '✅' in numbered[-1]))
