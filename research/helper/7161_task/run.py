#!/usr/bin/env python3
"""7161: 2026-12-22 settlement readiness dry-run (read-only, no fill, no order).

Targets frozen before 12-22 close:
- 62 formal paper: 18 legs signal 2026-12-21, entry = 2026-12-22 close (T+1_close).
- W4 observation (7160): 000955 entry 3.29 on 12-21 open, exit = 2026-12-22 close, cost 0.5%.
Dry-run rule: if any target has no 2026-12-22 row in main file, verdict=HOLD_NO_FILL
for that leg (never substitute 12-21 close, never backfill). Tomorrow the same
script lists settleable legs; missing/blank-field legs stay HOLD individually.
Limit-close is only flagged (executability note), it does not change counts.

Usage: python run.py [main_csv_gz] [formal_ledger_csv]
Defaults are local workspace paths; in a repo clone pass explicit paths.
"""
import csv, gzip, os, sys, datetime
from collections import Counter

tz = datetime.timezone(datetime.timedelta(hours=8))
main_f = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
ledger_f = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")

C62 = "001231,001234,001300,001336,001368,002295,002816,002869,600148,600234,600847,603092,603376,603615,603655,603810,603937,605069".split(",")
W4 = ["000955"]; W4_ENTRY = 3.29
TARGETS = C62 + W4

print("snapshot_cst", datetime.datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S"))
print(f"targets_62_entry={len(C62)} targets_w4_exit={len(W4)} overlap={sorted(set(C62)&set(W4))}")

# Ledger check (if provided)
if os.path.exists(ledger_f):
    with open(ledger_f, newline="") as f:
        legs = list(csv.DictReader(f))
    c62 = [r for r in legs if r.get("line") == "62" and r.get("signal_date") == "2026-12-21"]
    codes = [r["code"].zfill(6) for r in c62]
    print(f"ledger_rows={len(legs)} ledger_62_1221={len(c62)} codes_match_frozen={sorted(codes)==sorted(C62)} "
          f"unique_code={len(set(codes))} unique_leg_id={len({r['leg_id'] for r in c62})} "
          f"status={dict(Counter(r['status'] for r in c62))} entry_kind={dict(Counter(r['entry_kind'] for r in c62))} "
          f"entry_price_filled={sum(bool(r['entry_price']) for r in c62)} entry_date_filled={sum(bool(r['entry_date']) for r in c62)}")
else:
    print("ledger=not_provided (target check only)")

# Main file: target rows on 12-21 / 12-22, duplicates, field completeness
rows, dup, maxdate, total = {}, Counter(), "", 0
with gzip.open(main_f, "rt") as f:
    for r in csv.DictReader(f):
        total += 1
        d = r.get("date") or ""
        if d > maxdate:
            maxdate = d
        c = (r.get("code") or "").zfill(6)
        if c in TARGETS and d in ("2026-12-21", "2026-12-22"):
            dup[(d, c)] += 1
            rows[(d, c)] = r
print(f"main_total_rows={total} main_maxdate={maxdate} target_dup_max={max(dup.values()) if dup else 0}")

def blank(v):
    return v is None or str(v).strip() in ("", "nan", "NaN", "None")

ready = hold = 0
for c in TARGETS:
    kind = "62_entry" if c in C62 else "w4_exit"
    a, b = rows.get(("2026-12-21", c)), rows.get(("2026-12-22", c))
    if not a:
        print(f"{c} {kind} row1221=MISSING verdict=HOLD_NO_FILL"); hold += 1; continue
    miss21 = [k for k in ("open", "close", "amount", "turnover", "isST") if blank(a.get(k))]
    if not b:
        print(f"{c} {kind} close1221={a['close']} isST1221={a.get('isST')} miss1221={miss21 or 'none'} "
              f"row1222=MISSING verdict=HOLD_NO_FILL"); hold += 1; continue
    miss22 = [k for k in ("open", "close", "amount", "turnover", "isST") if blank(b.get(k))]
    if miss22 or float(b["close"]) <= 0:
        print(f"{c} {kind} close1222={b.get('close')} miss1222={miss22} verdict=HOLD_NO_FILL"); hold += 1; continue
    chg = float(b["close"]) / float(a["close"]) - 1
    limit_flag = "limit_close_flag" if abs(chg) >= 0.098 else "no_limit_flag"
    extra = ""
    if kind == "w4_exit":
        extra = f" w4_net={float(b['close'])/W4_ENTRY-1-0.005:+.4%}"
    print(f"{c} {kind} close1221={a['close']} close1222={b['close']} chg={chg:+.4%} {limit_flag}{extra} verdict=SETTLEABLE")
    ready += 1

print(f"settleable={ready}/{len(TARGETS)} hold_no_fill={hold} "
      f"dryrun_verdict={'READY' if ready==len(TARGETS) else 'HOLD_NO_FILL'} formal_pass=0")
print("note: no price filled, no ledger written, no order; missing leg stays pending, 12-21 close never substituted")
