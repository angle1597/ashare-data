import csv, hashlib, pathlib, re
from collections import Counter
base=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files"
ledger=base/"paper-formal/formal_ledger.csv"
rows=list(csv.DictReader(open(ledger)))
print("ledger_rows",len(rows))
print("status",dict(Counter(r["status"] for r in rows)))
print("lines",dict(Counter(r["line"] for r in rows)))
print("signal_days",sorted(set(r["signal_date"] for r in rows)))
print("entry_price_blank",sum(1 for r in rows if not r["entry_price"]))
print("closed",sum(1 for r in rows if r["status"]=="closed"))
print("sha256",hashlib.sha256(ledger.read_bytes()).hexdigest())
for d in ["paper-formal","disclosure-wiring"]:
    files=sorted((base/d).iterdir(),key=lambda p:p.stat().st_mtime,reverse=True)
    print(d,"newest",files[0].name,files[0].stat().st_mtime)
todo=(base/"helper-20261224-1637/HELPER_TODO.md").read_text().splitlines()
unc=[l for l in todo if re.match(r"^\d+\.",l) and "✅" not in l]
print("unchecked_numbered",len(unc),[l.split(".")[0] for l in unc])
print("formal_pass=0")
