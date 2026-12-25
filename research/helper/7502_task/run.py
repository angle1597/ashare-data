#!/usr/bin/env python3
"""7502 gate check: verify no new input since 7501 (14:47) and ledger unchanged. Read-only."""
import csv, hashlib, pathlib, datetime
base = pathlib.Path.home() / "workspace/goals/goal-4/hidden_files"
led = base / "paper-formal/formal_ledger.csv"
data = led.read_bytes()
rows = list(csv.DictReader(data.decode("utf-8-sig").splitlines()))
slots = list(csv.DictReader(open(base / "paper-formal/slot_manifest.csv")))
print("ledger_rows", len(rows))
print("ledger_sha256_8", hashlib.sha256(data).hexdigest()[:8])
print("open", sum(r["status"] == "open" for r in rows))
print("entry_price_blank", sum(not r["entry_price"] for r in rows))
print("slot_selected", sum(r["slot_selected"] == "1" for r in slots))
print("signal_days", len(set(r["signal_date"] for r in rows)))
print("closed", sum(r["status"] != "open" for r in rows))
for d in ["paper-formal", "disclosure-wiring"]:
    fs = [p for p in (base / d).rglob("*") if p.is_file()]
    p = max(fs, key=lambda x: x.stat().st_mtime)
    print(d, "newest", p.name, datetime.datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds"))
print("formal_pass 0")
