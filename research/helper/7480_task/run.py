import csv, hashlib, pathlib, collections
home = pathlib.Path.home()
ledger = home/"workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
slots = home/"workspace/goals/goal-4/hidden_files/paper-formal/slot_manifest.csv"
data = ledger.read_bytes()
rows = list(csv.DictReader(data.decode().splitlines()))
srows = list(csv.DictReader(slots.read_text().splitlines()))
print("ledger_sha256", hashlib.sha256(data).hexdigest())
print("ledger_rows", len(rows))
print("status", dict(collections.Counter(r["status"] for r in rows)))
print("entry_price_blank", sum(1 for r in rows if not r["entry_price"]))
print("signal_dates", dict(sorted(collections.Counter(r["signal_date"] for r in rows).items())))
print("slot_selected", sum(1 for r in srows if r["slot_selected"]=="1"))
print("closed", sum(1 for r in rows if r["status"]!="open"))
for d in ["paper-formal","disclosure-wiring"]:
    p = home/f"workspace/goals/goal-4/hidden_files/{d}"
    newest = max((f.stat().st_mtime, f.name) for f in p.rglob("*") if f.is_file())
    import datetime
    print(d, "newest", datetime.datetime.fromtimestamp(newest[0]).isoformat(), newest[1])
print("formal_pass=0")
