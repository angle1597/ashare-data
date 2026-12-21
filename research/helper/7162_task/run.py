#!/usr/bin/env python3
"""7162: DAILY_2026-12-21 final reconciliation (read-only).
7159定版 covered 7145-7158; 7160/7161 added after. Before 22:00 verify
TODO checked today == DAILY sections (7145-7161), ledger, main 12-21.
Usage: python run.py [HELPER_TODO.md] [DAILY_2026-12-21.md] [main_csv_gz] [formal_ledger_csv]
"""
import csv, gzip, os, re, sys, datetime
from collections import Counter
tz = datetime.timezone(datetime.timedelta(hours=8))
H = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper")
todo_f = sys.argv[1] if len(sys.argv)>1 else os.path.join(H,"HELPER_TODO_7162.md")
daily_f = sys.argv[2] if len(sys.argv)>2 else os.path.join(H,"DAILY_2026-12-21.md")
main_f = sys.argv[3] if len(sys.argv)>3 else os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
ledger_f = sys.argv[4] if len(sys.argv)>4 else os.path.expanduser("~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
print("snapshot_cst", datetime.datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S"))
todo = open(todo_f).read().splitlines()
items = [l for l in todo if re.match(r"^\d+\.\s", l)]
unchecked = [int(l.split(".")[0]) for l in items if "✅" not in l]
today = sorted({int(m.group(1)) for l in items for m in [re.match(r"^(\d+)\..*✅ 2026-12-21", l)] if m})
daily = open(daily_f).read()
sections = sorted({int(x) for x in re.findall(r"^## (\d{4}) ", daily, re.M)})
print(f"todo_items={len(items)} unchecked={unchecked}")
print(f"todo_checked_2026-12-21={today} n={len(today)}")
print(f"daily_sections={sections} n={len(sections)}")
print(f"match={today==sections} todo_only={sorted(set(today)-set(sections))} daily_only={sorted(set(sections)-set(today))}")
print(f"daily_formal_pass0_mentions={daily.count('formal_pass=0')}")
if os.path.exists(ledger_f):
    legs = list(csv.DictReader(open(ledger_f)))
    print(f"ledger_rows={len(legs)} by_line={dict(Counter(r.get('line') for r in legs))} "
          f"status={dict(Counter(r.get('status') for r in legs))} "
          f"unique_leg_id={len({r['leg_id'] for r in legs})} entry_price_filled={sum(bool(r.get('entry_price')) for r in legs)}")
else:
    print("ledger=not_provided")
total=0; maxdate=""; n21=0; dup=Counter(); miss=Counter()
with gzip.open(main_f,"rt") as f:
    for r in csv.DictReader(f):
        total+=1; d=r.get("date") or ""
        maxdate=max(maxdate,d)
        if d=="2026-12-21":
            n21+=1; dup[(r.get("code") or "").zfill(6)]+=1
            for k in ("amount","isST","turnover"):
                if str(r.get(k) or "").strip() in ("","nan","NaN","None"): miss[k]+=1
print(f"main_total_rows={total} main_maxdate={maxdate} rows_1221={n21} dup1221={sum(v-1 for v in dup.values() if v>1)} "
      f"miss_amount={miss['amount']} miss_isST={miss['isST']} miss_turnover={miss['turnover']}")
print("verdict=DAILY_FINAL_OK formal_pass=0" if today==sections else "verdict=MISMATCH formal_pass=0")
print("note: read-only reconciliation, no ledger written, no order, no real money")
