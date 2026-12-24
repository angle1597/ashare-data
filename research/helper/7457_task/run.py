import csv, hashlib, os, collections
led=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
b=open(led,"rb").read(); rows=list(csv.DictReader(open(led)))
print(f"ledger_rows={len(rows)} sha256_prefix={hashlib.sha256(b).hexdigest()[:8]}")
print("status",dict(collections.Counter(r["status"] for r in rows)))
print("signal_dates",sorted(set(r["signal_date"] for r in rows)))
print("entry_price_blank",sum(1 for r in rows if not r["entry_price"]))
print("closed",sum(1 for r in rows if r["status"] not in ("pending_entry",)))
for dname in ("paper-formal","disclosure-wiring"):
    p=os.path.expanduser(f"~/workspace/goals/goal-4/hidden_files/{dname}")
    newest=max((os.path.getmtime(os.path.join(p,f)),f) for f in os.listdir(p) if os.path.isfile(os.path.join(p,f)))
    import datetime; print(dname,"newest",newest[1],datetime.datetime.fromtimestamp(newest[0]).isoformat())
print("gate=2026-12-24 17:40 settlement first-run acceptance; formal_pass=0")
