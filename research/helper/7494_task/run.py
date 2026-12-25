#!/usr/bin/env python3
"""7494 gate check: no new paper-formal/disclosure input after 2026-12-25 12:01 CST."""
import csv, hashlib, pathlib, re
from datetime import datetime
from zoneinfo import ZoneInfo

CST = ZoneInfo("Asia/Shanghai")
CUTOFF = datetime(2026, 12, 25, 12, 1, tzinfo=CST)
BASE = pathlib.Path.home() / "workspace/goals/goal-4/hidden_files"

new_files = []
for d in ("paper-formal", "disclosure-wiring"):
    for p in (BASE / d).rglob("*"):
        if p.is_file() and datetime.fromtimestamp(p.stat().st_mtime, CST) > CUTOFF:
            new_files.append(str(p))
print(f"cutoff={CUTOFF.isoformat()}")
print(f"new_files_after_cutoff={len(new_files)}")
for f in sorted(new_files):
    print(f"  {f}")

ledger = BASE / "paper-formal/formal_ledger.csv"
data = ledger.read_bytes()
rows = list(csv.DictReader(data.decode(errors="replace").splitlines()))
slots = list(csv.DictReader((BASE / "paper-formal/slot_manifest.csv").open()))
print(f"ledger_rows={len(rows)}")
print(f"ledger_open={sum(r['status']=='open' for r in rows)}")
print(f"ledger_closed={sum(r['status']!='open' for r in rows)}")
print(f"entry_price_blank={sum(not r['entry_price'].strip() for r in rows)}")
print(f"selected_slots={sum(r['slot_selected']=='1' for r in slots)}")
print(f"signal_days={len({r['signal_date'] for r in rows})}")
print(f"ledger_sha256_prefix={hashlib.sha256(data).hexdigest()[:8]}")

todo = (BASE / "helper-1217-1225/HELPER_TODO.md").read_text(errors="replace").splitlines()
unchecked = [l for l in todo if re.match(r"^\d+\.", l) and "✅" not in l]
print(f"unchecked_numbered={len(unchecked)}")
print("formal_pass=0")
