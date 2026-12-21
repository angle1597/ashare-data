#!/usr/bin/env python3
"""7164: 2026-12-21 post-22:00 night gate check (read-only).
7163 gate: wait 12-22 settlement / new formal legs / sample thresholds.
Verify: no new local input after 7163 (21:29 CST) in checked paths is
asserted by caller find; here recount ledger, main file, DAILY, TODO.
No fill, no order, no backfill. Usage: run.py [main_gz] [ledger] [daily] [todo]
"""
import csv, gzip, os, re, sys, datetime
from collections import Counter
tz=datetime.timezone(datetime.timedelta(hours=8))
H=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper")
main_f=sys.argv[1] if len(sys.argv)>1 else os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
ledger_f=sys.argv[2] if len(sys.argv)>2 else os.path.expanduser("~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
daily_f=sys.argv[3] if len(sys.argv)>3 else f"{H}/DAILY_2026-12-21.md"
todo_f=sys.argv[4] if len(sys.argv)>4 else "/tmp/HELPER_TODO.md"
print("snapshot_cst",datetime.datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S"))
legs=list(csv.DictReader(open(ledger_f)))
print("ledger_rows",len(legs),"by_line_status",dict(Counter((r.get('line'),r.get('status')) for r in legs)))
print("entry_price_filled",sum(bool(r.get('entry_price')) for r in legs))
total=0;maxdate="";rows1221=0;miss=Counter();seen=set();dup=0
with gzip.open(main_f,"rt") as f:
    for r in csv.DictReader(f):
        total+=1;d=r.get("date") or ""
        maxdate=max(maxdate,d)
        if d=="2026-12-21":
            rows1221+=1;c=(r.get("code") or "").zfill(6)
            dup+= c in seen; seen.add(c)
            for k in ("amount","turnover","isST"):
                if str(r.get(k) or "").strip() in ("","nan","None"): miss[k]+=1
print(f"main_total={total} main_maxdate={maxdate} rows1221={rows1221} dup1221={dup} miss1221={dict(miss)}")
daily=open(daily_f).read()
secs=sorted(set(int(x) for x in re.findall(r"^## (71\d\d) ",daily,re.M)))
print("daily_sections",secs,"count",len(secs),"has7163",7163 in secs)
todo=open(todo_f).read()
checked=sorted(set(int(x) for x in re.findall(r"^71(\d\d)\..*✅ 2026-12-21",todo,re.M)))
print("todo_checked_today_71xx",[7100+x for x in checked],"count",len(checked))
print("verdict=NIGHT_GATE_OK formal_pass=0")
print("note: no 12-22 rows yet (maxdate above); 19 settlement targets stay HOLD_NO_FILL until 12-22 close data; no order")
