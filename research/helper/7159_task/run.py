#!/usr/bin/env python3
"""7159: nightly closing reconciliation. Read-only; no pull/fill/order.
Usage: python run.py [HELPER_TODO.md] [DAILY_2026-12-21.md]
Defaults point at the local snapshots used for this run."""
import csv, gzip, os, re, sys, collections, datetime
tz=datetime.timezone(datetime.timedelta(hours=8))
todo=sys.argv[1] if len(sys.argv)>1 else os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper/7156_task/HELPER_TODO.md")
daily=sys.argv[2] if len(sys.argv)>2 else "/tmp/DAILY_2026-12-21_repo.md"
ledger=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
main_f=os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
print("snapshot_cst", datetime.datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S"))
t=open(todo,encoding="utf-8").read().splitlines()
unchecked=[]; checked_today=[]
for l in t:
    m=re.match(r"^\s*(\d+)[\.\、]\s",l)
    if m:
        if "✅" not in l: unchecked.append(int(m.group(1)))
        if "✅ 2026-12-21" in l: checked_today.append(int(m.group(1)))
print(f"todo_unchecked={unchecked} count={len(unchecked)}")
print(f"todo_checked_2026-12-21={checked_today} count={len(checked_today)}")
d=open(daily,encoding="utf-8").read()
secs=re.findall(r"^## (\d+) ",d,re.M)
print(f"daily_sections={secs} count={len(secs)} bytes={len(d.encode())}")
rows=list(csv.DictReader(open(ledger)))
print(f"formal_rows={len(rows)} by_line={dict(collections.Counter(r['line'] for r in rows))} by_status={dict(collections.Counter(r['status'] for r in rows))}")
print(f"formal_unique_code={len({r['code'] for r in rows})} unique_leg={len({r['leg_id'] for r in rows})} entry_filled={sum(bool(r['entry_price']) for r in rows)}")
cnt=collections.Counter(); total=0; seen=set(); dup=0
with gzip.open(main_f,"rt") as f:
    for r in csv.DictReader(f):
        total+=1
        if r.get("date")=="2026-12-21":
            cnt["rows_1221"]+=1
            key=(r.get("date"),r.get("code") or r.get("symbol"))
            if key in seen: dup+=1
            seen.add(key)
            for k in ("isST","amount","turnover"):
                if r.get(k) in ("",None): cnt[f"miss_{k}"]+=1
print(f"main_rows={total} rows_1221={cnt['rows_1221']} dup_1221={dup} miss_isST={cnt['miss_isST']} miss_amount={cnt['miss_amount']} miss_turnover={cnt['miss_turnover']}")
print("formal_pass=0")
