import csv, hashlib, collections, pathlib, re, os, datetime
base=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files"
led=base/"paper-formal/formal_ledger.csv"
data=led.read_bytes(); print("ledger_sha256",hashlib.sha256(data).hexdigest())
print("ledger_mtime_cst",datetime.datetime.fromtimestamp(led.stat().st_mtime,datetime.timezone(datetime.timedelta(hours=8))).isoformat())
rows=list(csv.DictReader(data.decode('utf-8-sig').splitlines()))
print("rows",len(rows))
for k in rows[0]:
    vals=collections.Counter(r[k] for r in rows)
    if len(vals)<=8: print(k,dict(vals))
print("signal_dates",sorted(set(r['signal_date'] for r in rows)))
cut=datetime.datetime(2026,12,24,16,7,tzinfo=datetime.timezone(datetime.timedelta(hours=8))).timestamp()
for d in ["paper-formal","disclosure-wiring"]:
    p=base/d; new=[]
    if p.exists():
        for root,dirs,files in os.walk(p):
            for f in files:
                fp=pathlib.Path(root)/f
                if fp.stat().st_mtime>cut: new.append(str(fp.relative_to(base)))
    print(d,"new_since_1607",new)
txt=open('HELPER_TODO.md',encoding='utf-8',errors='replace').read().splitlines()
unc=[l for l in txt if re.match(r'^\d+\.\s',l) and '✅' not in l]
print("unchecked",len(unc),[l.split('.')[0] for l in unc])
print("last_numbered",[l[:6] for l in txt if re.match(r'^7455\.',l)])
print("formal_pass=0")
