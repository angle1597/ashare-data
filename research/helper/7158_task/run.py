#!/usr/bin/env python3
"""7158: read-only pre-entry audit of 62 formal paper legs signalled 2026-12-21.
No pull/fill/order; entry is T+1 close per frozen spec, not judged here."""
import csv, gzip, os, re, collections, datetime
base = os.path.expanduser("~/workspace")
cst = datetime.timezone(datetime.timedelta(hours=8))
print("snapshot_cst", datetime.datetime.now(cst).strftime("%Y-%m-%d %H:%M:%S"))
led = f"{base}/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
legs = list(csv.DictReader(open(led)))
by = collections.Counter((r['line'], r['status']) for r in legs)
print("formal_legs_total", len(legs), "by_line_status", dict(by))
g = [r for r in legs if r['line'] == '62' and r['signal_date'] == '2026-12-21']
codes = [r['code'] for r in g]
print(f"62_1221_legs={len(g)} unique_codes={len(set(codes))} unique_leg_ids={len({r['leg_id'] for r in g})}")
print("all_pending_entry", all(r['status'] == 'pending_entry' for r in g))
print("entry_exit_ret_all_blank", all(not r['entry_date'] and not r['entry_price']
      and not r['exit_date'] and not r['exit_price'] and not r['net_ret'] for r in g))
print("entry_kind_set", sorted({r['entry_kind'] for r in g}))
print("missing_proxy_blank", sum(1 for r in g if not r['missing_fields'] and not r['proxy_fields']), "/", len(g))
notes = {}
for r in g:
    notes[r['code']] = dict(re.findall(r'(pct_amt20|pct_r20|pct_off60|close)=([0-9.]+)', r['note']))
print("note_fields_complete", sum(1 for c in codes if len(notes[c]) == 4), "/", len(codes))
print("pct_amt20_max", max(float(notes[c]['pct_amt20']) for c in codes))
print("pct_off60_max", max(float(notes[c]['pct_off60']) for c in codes))
print("note_close_min", min(float(notes[c]['close']) for c in codes))
# signal-day rows from main daily file: field completeness + close/isST cross-check
main_f = f"{base}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
want = set(codes); found = {}
with gzip.open(main_f, 'rt') as f:
    rd = csv.DictReader(f)
    print("main_columns", rd.fieldnames)
    for r in rd:
        if r.get('date') == '2026-12-21':
            code = (r.get('symbol') or r.get('code') or '')[-6:]
            if code in want:
                found[code] = r
print(f"main_1221_rows_for_codes={len(found)}/{len(codes)}")
def blank(r, k): return k not in r or r[k] in ('', None)
for k in ('isST', 'amount', 'turnover'):
    print(f"miss_{k}", sum(1 for c in codes if c not in found or blank(found[c], k)))
print("isST_values", dict(collections.Counter(str(found[c].get('isST')) for c in codes if c in found)))
mismatch = [c for c in codes if c in found and abs(float(found[c]['close']) - float(notes[c]['close'])) > 1e-9]
print("close_note_vs_main_mismatch", mismatch)
print("main_close_min", min(float(found[c]['close']) for c in codes if c in found))
print("formal_pass=0")
