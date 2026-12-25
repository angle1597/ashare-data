#!/usr/bin/env python3
"""7504 gate acceptance: recompute paper ledger counts. Usage: run.py formal_ledger.csv slot_manifest.csv"""
import csv, collections, hashlib, pathlib, sys
led_p, slot_p = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
led = list(csv.DictReader(open(led_p, encoding='utf-8')))
slot = list(csv.DictReader(open(slot_p, encoding='utf-8')))
sel = [r for r in slot if r['slot_selected'] == '1']
print(f"ledger_rows={len(led)} status={dict(collections.Counter(r['status'] for r in led))} lines={dict(collections.Counter(r['line'] for r in led))}")
print(f"signal_dates={sorted(set(r['signal_date'] for r in led))}")
print(f"entry_price_blank={sum(not r['entry_price'] for r in led)}")
print(f"slot_rows={len(slot)} selected={len(sel)} selected_distinct_codes={len(set(r['code'] for r in sel))} selected_status={dict(collections.Counter(r['status'] for r in sel))}")
print(f"selected_signal_dates={sorted(set(r['signal_date'] for r in sel))}")
print("new_2026-12-25_selected=" + ",".join(sorted(r['code'] for r in sel if r['signal_date']=='2026-12-25')))
print(f"closed_selected={sum(r['status']=='closed' for r in sel)}")
print(f"ledger_sha256={hashlib.sha256(led_p.read_bytes()).hexdigest()}")
