#!/usr/bin/env python3
"""7379 gate check: has any input changed since 7378 (2026-12-24 01:19)?

Checks only, no ledger writes, no EM pull, no backfill.
- formal ledger: rows, status, entry_price blank, 62 slot selection (seed0, 8/day)
- shadow ledger row count (kept separate, never promoted)
- disclosure increment mtimes (new file since 01:19 would mean evening step ran)
- 17:40 writer definition: settle/--apply/slot62 markers (V7 pasted?)
- cron definition filenames: any 20:30 / 09:10 job (632 timers scheduled?)
"""
import csv, hashlib, pathlib
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta

CST = timezone(timedelta(hours=8))
H = pathlib.Path.home() / "workspace/goals/goal-4/hidden_files"
SINCE = datetime(2026, 12, 24, 1, 19, tzinfo=CST)

def mtime_cst(p):
    return datetime.fromtimestamp(p.stat().st_mtime, CST)

formal = H / "paper-formal/formal_ledger.csv"
rows = list(csv.DictReader(open(formal)))
by = defaultdict(list)
for r in rows:
    by[r["signal_date"]].append(r["code"])
sel = []
for d, codes in sorted(by.items()):
    ranked = sorted(codes, key=lambda c: hashlib.sha256(f"62|seed0|{d}|{c}".encode()).hexdigest())
    sel += ranked[:8]
print(f"formal_ledger rows={len(rows)} status={dict(Counter(r['status'] for r in rows))} "
      f"entry_price_blank={sum(1 for r in rows if not r['entry_price'])}/{len(rows)} "
      f"lines={dict(Counter(r['line'] for r in rows))}")
print(f"62 selected_slots={len(sel)} distinct={len(set(sel))} signal_days={len(by)} closed=0/30")
print(f"formal_ledger mtime={mtime_cst(formal).isoformat()} sha256={hashlib.sha256(formal.read_bytes()).hexdigest()[:16]}")

shadow = list(csv.DictReader(open(H / "paper-shadow/shadow_ledger.csv")))
print(f"shadow rows={len(shadow)} (separate, never promoted)")

for rel in ["disclosure-wiring/ann_classified_increment.csv",
            "disclosure-wiring/em_yjbb_increment.csv",
            "paper-append-log.md"]:
    p = H / rel
    print(f"{rel} mtime={mtime_cst(p).isoformat()} newer_than_0119={mtime_cst(p) > SINCE}")

writer = pathlib.Path.home() / "workspace/goals/goal-4/crons/weekly/daily-gap-fill-paper-append__weekly@Mon,Tue,Wed,Thu,Fri-17:40:00.md"
text = writer.read_text()
print(f"writer markers settle={'settle' in text} --apply={'--apply' in text} slot62={'slot62' in text}")

cron_files = list((pathlib.Path.home() / "workspace/goals").glob("*/crons/**/*.md"))
timers = [p.name for p in cron_files if "20-30" in p.name or "09-10" in p.name or "20:30" in p.name or "09:10" in p.name]
print(f"cron definition files under goals={len(cron_files)} 632_timer_files={timers}")
print("formal_pass=0")
