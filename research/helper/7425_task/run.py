import csv, hashlib, os, datetime, collections, pathlib
ledger = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
rows=list(csv.DictReader(open(ledger,encoding="utf-8")))
print("ledger_rows",len(rows))
print("status",dict(collections.Counter(r["status"] for r in rows)))
print("line",dict(collections.Counter(r["line"] for r in rows)))
print("entry_price_blank",sum(1 for r in rows if not r["entry_price"].strip()))
print("signal_dates",sorted(set(r["signal_date"] for r in rows)))
print("closed",sum(1 for r in rows if r["status"].startswith("closed")))
print("sha256",hashlib.sha256(ledger.read_bytes()).hexdigest())
# gate: no new files after 7424 (2026-12-24 09:37 CST = 01:37 UTC)
cut=datetime.datetime(2026,12,24,1,37,tzinfo=datetime.timezone.utc).timestamp()
for d in ["paper-formal","disclosure-wiring"]:
    base=pathlib.Path.home()/f"workspace/goals/goal-4/hidden_files/{d}"
    new=[str(p) for p in base.rglob("*") if p.is_file() and p.stat().st_mtime>cut]
    print(d,"new_after_0937CST",len(new),new)
print("formal_pass=0 (closed 0/30, no return judged, no candidate)")
print("next_gate=2026-12-24 17:40 settlement first-run acceptance")
