#!/usr/bin/env python3
"""7245: 2026-12-22 post-close gate check before/at 17:40 settle (read-only).
7245 gate: gap/main 3188 rows 12-22, targets 19/19, amount/turnover/isST
missing 3188 each, ledger 18 pending_entry. Verify whether 17:40 gap-fill/
settle has started or landed; do not fill, order, or substitute missing rows.
Usage: run.py [main_gz] [ledger] [gap_csv] [daily22] [todo]
"""
import csv, gzip, os, re, sys, datetime
from collections import Counter
tz = datetime.timezone(datetime.timedelta(hours=8))
base = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-loop-20261222-1847")
main_f = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
ledger_f = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser("~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
gap_f = sys.argv[3] if len(sys.argv) > 3 else os.path.expanduser("~/workspace/data-3y/gap_20261222.csv")
daily_f = sys.argv[4] if len(sys.argv) > 4 else os.path.join(base, "DAILY_2026-12-22.md")
todo_f = sys.argv[5] if len(sys.argv) > 5 else os.path.join(base, "HELPER_TODO.md")
print("snapshot_cst", datetime.datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S"))
legs = list(csv.DictReader(open(ledger_f)))
print("ledger_rows", len(legs), "by_line_status", dict(Counter((r.get('line'), r.get('status')) for r in legs)))
print("entry_price_filled", sum(bool(r.get('entry_price')) for r in legs),
      "unique_code", len({r.get('code') for r in legs}),
      "unique_leg_id", len({r.get('leg_id') for r in legs}))
targets = [r['code'] for r in legs] + ["000955"]
gap = list(csv.DictReader(open(gap_f))) if os.path.exists(gap_f) else []
gap_codes = [(r.get('symbol') or '')[-6:] for r in gap]
gap_set = set(gap_codes)
miss_close = sum(1 for r in gap if str(r.get('close') or '').strip() in ('', 'nan', 'None') or float(r['close']) <= 0)
print(f"gap_rows={len(gap)} gap_unique={len(gap_set)} gap_dup={len(gap)-len(gap_set)} gap_dates={sorted({r.get('date') for r in gap})} miss_or_nonpos_close={miss_close} targets_in_gap={sum(c in gap_set for c in targets)}/19 missing_targets={[c for c in targets if c not in gap_set]}")
total = 0; maxdate = ""; rows1221 = 0; rows1222 = 0; miss = Counter(); miss22 = Counter(); seen = set(); seen22=set(); dup = 0; dup22=0
with gzip.open(main_f, "rt") as f:
    for r in csv.DictReader(f):
        total += 1; d = r.get("date") or ""
        maxdate = max(maxdate, d)
        if d == "2026-12-22":
            rows1222 += 1; c22=(r.get("code") or "").zfill(6); dup22 += c22 in seen22; seen22.add(c22)
            for k in ("amount","turnover","isST","close"):
                if str(r.get(k) or "").strip() in ("","nan","None"): miss22[k]+=1
        if d == "2026-12-21":
            rows1221 += 1; c = (r.get("code") or "").zfill(6)
            dup += c in seen; seen.add(c)
            for k in ("amount", "turnover", "isST"):
                if str(r.get(k) or "").strip() in ("", "nan", "None"): miss[k] += 1
print(f"main_total={total} main_maxdate={maxdate} rows1221={rows1221} rows1222={rows1222} dup1221={dup} dup1222={dup22} miss1221={dict(miss)} miss1222={dict(miss22)} targets_in_main1222={sum(c in seen22 for c in targets)}/19")
print(f"gap_vs_1221_universe gap_only={sorted(gap_set-seen)} universe_only={sorted(seen-gap_set)} gap_vs_main1222 gap_only={sorted(gap_set-seen22)} main_only={sorted(seen22-gap_set)}")
daily = open(daily_f).read()
secs = sorted(set(int(x) for x in re.findall(r"^## (7[12]\d\d) ", daily, re.M)))
print("daily22_sections_count", len(secs), "has7244", 7244 in secs, "last", secs[-1] if secs else None)
todo = open(todo_f, encoding='utf-8', errors='replace').read().splitlines()
unchecked = [int(m.group(1)) for l in todo if (m := re.match(r'^(\d+)\.\s', l)) and '✅' not in l]
print("todo_unchecked", unchecked, "count", len(unchecked))
print("todo_last_checked_7244", any(l.startswith("7244.") and "✅" in l for l in todo))
ok = (len(legs) == 33 and sum(bool(r.get('entry_price')) for r in legs) == 0
      and len(gap) == 3188 and len(gap_set) == 3188 and miss_close == 0
      and sum(c in gap_set for c in targets) == len(targets) and not miss22
      and rows1222 == 3188 and dup22 == 0 and maxdate == "2026-12-22" and len(unchecked) == 11)
print("verdict=" + ("GATE_7245_STATE_RECORDED" if ok else "GATE_MISMATCH") + " formal_pass=0")
print("note: vs7244 ledger18->33(+15 signal12-22 recorded18:46) miss1222 amount/turnover1509->0 done2358->3239; entry_price_filled still 0 incl 12-21 legs whose T+1=12-22 close exists - anomaly recorded, single-writer ledger not touched; no order")
# 7245 extra: 17:40 gap-fill progress (read-only)
import os as _os
for _p in ("~/workspace/data-3y/gapfill_work/tencent_20261222.csv","~/workspace/data-3y/gapfill_work/tencent_20261222_done.txt","~/workspace/goals/goal-4/hidden_files/gapfill-20261222.log","~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"):
    _f=_os.path.expanduser(_p)
    print("progress_file", _p, "exists", _os.path.exists(_f),
          "lines", sum(1 for _ in open(_f,errors='replace')) if _os.path.exists(_f) else None,
          "mtime_cst", datetime.datetime.fromtimestamp(_os.path.getmtime(_f),tz).strftime("%H:%M:%S") if _os.path.exists(_f) else None)
