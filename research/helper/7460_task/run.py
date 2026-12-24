import csv, hashlib, pathlib, re, collections
home=pathlib.Path.home()
ledger=home/"workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
todo=home/"workspace/goals/goal-4/hidden_files/helper-20261224-1657/HELPER_TODO.md"
rows=list(csv.DictReader(ledger.open()))
print("ledger_rows",len(rows))
print("status",dict(collections.Counter(r["status"] for r in rows)))
print("line",dict(collections.Counter(r["line"] for r in rows)))
print("signal_dates",sorted(set(r["signal_date"] for r in rows)))
print("entry_price_blank",sum(1 for r in rows if not r["entry_price"].strip()))
print("closed",sum(1 for r in rows if r["status"].startswith("closed")))
print("ledger_sha256",hashlib.sha256(ledger.read_bytes()).hexdigest())
lines=todo.read_text().splitlines()
unchecked=[int(m.group(1)) for l in lines if (m:=re.match(r'^(\d+)\.\s',l)) and '✅' not in l]
print("unchecked_numbered",len(unchecked),unchecked)
print("max_numbered",max(int(m.group(1)) for l in lines if (m:=re.match(r'^(\d+)\.\s',l))))
for d in ["paper-formal","disclosure-wiring"]:
    p=home/f"workspace/goals/goal-4/hidden_files/{d}"
    newest=max((f.stat().st_mtime,f.name) for f in p.iterdir() if f.is_file())
    import datetime; print(d,"newest",newest[1],datetime.datetime.fromtimestamp(newest[0],datetime.timezone.utc).isoformat())
print("formal_pass=0")
