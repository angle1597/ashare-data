import csv, hashlib, pathlib, collections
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
log = (base / "paper-append-log.md").read_text()
marker = "## 2026-12-24 20:30 632 evening provisional"
idx = log.rfind(marker)
print("preview_section_found", idx >= 0)
if idx >= 0:
    print(log[idx:].strip())
print("formal_pass=0")
