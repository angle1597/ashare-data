import csv, hashlib, os, glob, datetime
base=os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
led=os.path.join(base,"paper-formal/formal_ledger.csv")
rows=list(csv.DictReader(open(led)))
print("ledger_rows",len(rows),"open",sum(r['status']=='open' for r in rows),
      "entry_blank",sum(not r['entry_price'] for r in rows),
      "sha256_8",hashlib.sha256(open(led,'rb').read()).hexdigest()[:8])
cut=datetime.datetime(2026,12,25,10,17).timestamp()
for sub in ["paper-formal","disclosure-wiring"]:
    new=[p for p in glob.glob(os.path.join(base,sub,"**"),recursive=True) if os.path.isfile(p) and os.path.getmtime(p)>cut]
    print(sub,"new_since_2026-12-25_10:17",len(new),new)
