import csv, collections, hashlib, os, datetime
ledger="/home/hatch/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
data=open(ledger,'rb').read()
print("ledger_sha256",hashlib.sha256(data).hexdigest())
rows=list(csv.DictReader(open(ledger)))
print("rows",len(rows))
print("status",dict(collections.Counter(r['status'] for r in rows)))
print("line",dict(collections.Counter(r['line'] for r in rows)))
print("signal_dates",sorted(set(r['signal_date'] for r in rows)))
print("entry_price_blank",sum(1 for r in rows if not r['entry_price']))
print("closed",sum(1 for r in rows if r['status']=='closed'))
for d in ["/home/hatch/workspace/goals/goal-4/hidden_files/paper-formal","/home/hatch/workspace/goals/goal-4/hidden_files/disclosure-wiring"]:
    for f in sorted(os.listdir(d)):
        p=os.path.join(d,f)
        if os.path.isfile(p):
            print(d.split('/')[-1],f,datetime.datetime.fromtimestamp(os.path.getmtime(p)).isoformat())
print("formal_pass=0")
