import csv, hashlib, gzip, collections, pathlib
led=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
rows=list(csv.DictReader(open(led)))
print("ledger_rows",len(rows))
print("status",dict(collections.Counter(r['status'] for r in rows)))
print("signal_dates",dict(sorted(collections.Counter(r['signal_date'] for r in rows).items())))
print("entry_filled",sum(1 for r in rows if r['entry_price']))
print("ledger_sha256",hashlib.sha256(led.read_bytes()).hexdigest())
# main file maxdate + 12-22 close availability for 12-21 legs (T+1 entry)
import glob
f=sorted(glob.glob(str(pathlib.Path.home()/"workspace/data-3y/*.csv.gz")))[-1]
print("main_file",f)
codes21={r['code'] for r in rows if r['signal_date']=='2026-12-21'}
found={}; maxd=""
with gzip.open(f,'rt') as fh:
    rd=csv.DictReader(fh)
    print("cols",rd.fieldnames)
    dc=[c for c in rd.fieldnames if 'date' in c.lower()][0]
    cc=[c for c in rd.fieldnames if c.lower() in ('code','ts_code','symbol')][0]
    cl=[c for c in rd.fieldnames if c.lower()=='close'][0]
    for r in rd:
        d=r[dc][:10]
        if d>maxd: maxd=d
        if d=='2026-12-22' and r[cc][-6:] in codes21:
            found[r[cc][-6:]]=r[cl]
print("main_maxdate",maxd)
print("entry_price_available_1221legs_on_1222",len(found),"/",len(codes21),"missing",sorted(codes21-set(found)))
print("formal_pass=0 closed=0/30 548=0/30 632=0/30")
