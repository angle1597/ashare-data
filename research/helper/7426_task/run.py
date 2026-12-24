import csv, hashlib, os, collections, datetime
ledger=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
rows=list(csv.DictReader(open(ledger)))
print("ledger_rows",len(rows))
print("status",dict(collections.Counter(r["status"] for r in rows)))
print("line",dict(collections.Counter(r["line"] for r in rows)))
print("signal_dates",sorted(set(r["signal_date"] for r in rows)))
print("entry_price_blank",sum(1 for r in rows if not r["entry_price"].strip()))
print("closed",sum(1 for r in rows if r["status"] not in ("pending_entry","pending","")))
print("sha256",hashlib.sha256(open(ledger,'rb').read()).hexdigest())
print("ledger_mtime_cst",datetime.datetime.fromtimestamp(os.path.getmtime(ledger),datetime.timezone(datetime.timedelta(hours=8))).isoformat())
# new files after 2026-12-24 09:47 CST in paper-formal
cut=datetime.datetime(2026,12,24,9,47,tzinfo=datetime.timezone(datetime.timedelta(hours=8))).timestamp()
for d in [os.path.dirname(ledger)]:
    for f in sorted(os.listdir(d)):
        p=os.path.join(d,f); print("file",f,"mtime_cst",datetime.datetime.fromtimestamp(os.path.getmtime(p),datetime.timezone(datetime.timedelta(hours=8))).strftime("%F %T"),"after_0947",os.path.getmtime(p)>cut)
