import csv, hashlib, os, glob
base=os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
led=f"{base}/paper-formal/formal_ledger.csv"
rows=list(csv.DictReader(open(led)))
print("ledger_rows",len(rows))
print("status_open",sum(r['status']=='open' for r in rows))
print("entry_price_blank",sum(not r['entry_price'] for r in rows))
print("signal_days",len(set(r['signal_date'] for r in rows)),sorted(set(r['signal_date'] for r in rows)))
print("closed",sum(r['status']!='open' for r in rows))
print("sha256",hashlib.sha256(open(led,'rb').read()).hexdigest())
for d in ["paper-formal","disclosure-wiring"]:
    files=sorted(glob.glob(f"{base}/{d}/*"),key=os.path.getmtime,reverse=True)[:3]
    for f in files: print(d,os.path.basename(f),os.path.getmtime(f))
print("append_log_tail_time",os.path.getmtime(f"{base}/paper-append-log.md"))
