import csv, hashlib, collections, pathlib, re
led=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
data=led.read_bytes(); print("ledger_sha256",hashlib.sha256(data).hexdigest())
rows=list(csv.DictReader(data.decode('utf-8-sig').splitlines()))
print("rows",len(rows),"cols",rows[0].keys() if rows else None)
for k in rows[0]:
    vals=collections.Counter(r[k] for r in rows)
    if len(vals)<=8: print(k,dict(vals))
# signal dates guess
for k in rows[0]:
    if 'date' in k.lower() or 'signal' in k.lower(): print(k,sorted(set(r[k] for r in rows)))
txt=open('HELPER_TODO.md',encoding='utf-8',errors='replace').read().splitlines()
unc=[l for l in txt if re.match(r'^\d+\.\s',l) and '✅' not in l]
print("unchecked",len(unc))
print("formal_pass=0")
