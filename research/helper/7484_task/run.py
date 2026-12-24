import csv, hashlib, pathlib, collections, datetime
base=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files"
ledger=base/"paper-formal/formal_ledger.csv"
data=ledger.read_bytes(); sha=hashlib.sha256(data).hexdigest()
rows=list(csv.DictReader(data.decode('utf-8-sig').splitlines()))
print("ledger",ledger)
print("sha256",sha)
print("rows",len(rows))
print("cols",list(rows[0].keys()) if rows else [])
for k in rows[0].keys():
    vals=collections.Counter((r.get(k) or '').strip() for r in rows)
    if len(vals)<=12:
        print(k,dict(vals))
# blank entry price heuristic
for k in rows[0]:
    if 'entry' in k.lower() or '入场价' in k:
        print("blank",k,sum(1 for r in rows if not (r.get(k) or '').strip()))
cutoff=datetime.datetime(2026,12,24,21,8,tzinfo=datetime.timezone(datetime.timedelta(hours=8))).timestamp()
new=[]
for d in [base/"paper-formal",base/"disclosure-wiring"]:
    for f in d.rglob("*"):
        if f.is_file() and f.stat().st_mtime>cutoff:
            new.append((f.stat().st_mtime,str(f)))
print("new_after_2026-12-24_21:08_CST",len(new))
for t,f in sorted(new): print(datetime.datetime.fromtimestamp(t,datetime.timezone(datetime.timedelta(hours=8))),f)
print("formal_pass=0 (no closed legs, no passing candidate claimed)")
