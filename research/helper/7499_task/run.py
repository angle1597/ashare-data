import csv, hashlib, os, glob, datetime
base=os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
led=f"{base}/paper-formal/formal_ledger.csv"
rows=list(csv.DictReader(open(led)))
print("ledger_rows",len(rows))
print("status_open",sum(r['status']=='open' for r in rows))
print("entry_price_blank",sum(not r['entry_price'] for r in rows))
# selected slots: try columns
print("columns",rows[0].keys() if rows else [])
for col in rows[0].keys():
    vals=set(r[col] for r in rows)
    if len(vals)<=6: print("col",col,sorted(vals))
print("signal_days",len(set(r['signal_date'] for r in rows)),sorted(set(r['signal_date'] for r in rows)))
print("closed",sum(r['status']!='open' for r in rows))
print("sha256",hashlib.sha256(open(led,'rb').read()).hexdigest())
cut=datetime.datetime(2026,12,25,13,7,tzinfo=datetime.timezone(datetime.timedelta(hours=8))).timestamp()
for d in ["paper-formal","disclosure-wiring"]:
    files=sorted(glob.glob(f"{base}/{d}/*"),key=os.path.getmtime,reverse=True)
    print(d,"new_since_1307",[os.path.basename(f) for f in files if os.path.getmtime(f)>cut])
    for f in files[:3]: print(d,os.path.basename(f),datetime.datetime.fromtimestamp(os.path.getmtime(f),datetime.timezone(datetime.timedelta(hours=8))).isoformat())
p=f"{base}/paper-append-log.md"
print("append_log_mtime",datetime.datetime.fromtimestamp(os.path.getmtime(p),datetime.timezone(datetime.timedelta(hours=8))).isoformat() if os.path.exists(p) else "missing")
if os.path.exists(p): print(open(p,encoding='utf-8',errors='replace').read()[-800:])
slots=list(csv.DictReader(open(f"{base}/paper-formal/slot_manifest.csv")))
print("slot_rows",len(slots),"slot_selected",sum(r['slot_selected']=='1' for r in slots))
