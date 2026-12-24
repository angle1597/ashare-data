#!/usr/bin/env python3
"""7438 gate check: verify no new input since 7437 (2026-12-24 12:47)."""
import csv, hashlib, pathlib, datetime, collections, json
base = pathlib.Path.home() / "workspace/goals/goal-4/hidden_files"
led = base / "paper-formal/formal_ledger.csv"
data = led.read_bytes()
rows = list(csv.DictReader(data.decode("utf-8-sig").splitlines()))
cut = datetime.datetime(2026, 12, 24, 12, 47).timestamp()
new = {}
for name in ["paper-formal", "disclosure-wiring", "paper-548"]:
    d = base / name
    new[name] = [str(p.relative_to(base)) for p in d.rglob("*") if p.is_file() and p.stat().st_mtime > cut]
print(json.dumps({
    "task": 7438, "checked_at": "2026-12-24 12:57 Asia/Shanghai",
    "ledger_sha256_prefix": hashlib.sha256(data).hexdigest()[:8],
    "rows": len(rows),
    "status": dict(collections.Counter(r["status"] for r in rows)),
    "signal_days": sorted(set(r["signal_date"] for r in rows)),
    "entry_price_blank": sum(1 for r in rows if not r["entry_price"]),
    "closed": sum(1 for r in rows if r["status"] == "closed"),
    "new_files_since_1247": new,
    "formal_pass": 0,
    "next_gate": "2026-12-24 17:40 settlement first-run acceptance",
}, ensure_ascii=False, indent=2))
