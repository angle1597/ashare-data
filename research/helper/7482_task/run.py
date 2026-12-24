import csv, hashlib, pathlib, collections, datetime
home = pathlib.Path.home()
base = home / "workspace/goals/goal-4/hidden_files"
ledger = base / "paper-formal/formal_ledger.csv"
slots = base / "paper-formal/slot_manifest.csv"
data = ledger.read_bytes()
rows = list(csv.DictReader(data.decode().splitlines()))
srows = list(csv.DictReader(slots.read_text().splitlines()))
print("ledger_sha256", hashlib.sha256(data).hexdigest())
print("ledger_rows", len(rows))
print("status", dict(collections.Counter(r["status"] for r in rows)))
print("entry_price_blank", sum(1 for r in rows if not r["entry_price"]))
print("signal_dates", dict(sorted(collections.Counter(r["signal_date"] for r in rows).items())))
print("slot_selected", sum(1 for r in srows if r["slot_selected"] == "1"))
print("closed", sum(1 for r in rows if r["status"] != "open"))
# 7481 completed 20:38 CST = 12:38 UTC 2026-12-24; any newer files in watched dirs?
cutoff = datetime.datetime(2026,12,24,12,38,tzinfo=datetime.timezone.utc).timestamp()
newer=[]
for d in ["paper-formal","disclosure-wiring"]:
    for f in (base/d).rglob("*"):
        if f.is_file() and f.stat().st_mtime > cutoff:
            newer.append(str(f))
log = base / "paper-append-log.md"
print("append_log_mtime_utc", datetime.datetime.fromtimestamp(log.stat().st_mtime, datetime.timezone.utc).isoformat())
print("newer_than_7481", newer)
print("formal_pass=0")
