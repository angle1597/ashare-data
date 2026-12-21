#!/usr/bin/env python3
"""7165: 2026-12-22 pre-open gate check (read-only).
7164 gate: wait 12-22 settlement / new formal legs / sample thresholds.
Date rolled to 12-22 00:47 CST, market not open, no new input after 7164
(22:38) in checked paths (caller find). Recount ledger, main file,
DAILY_2026-12-21, TODO unchecked. No fill, no order, no backfill.
Usage: run.py [main_gz] [ledger] [daily21] [todo]
"""
import csv, gzip, os, re, sys, datetime
from collections import Counter
tz=datetime.timezone(datetime.timedelta(hours=8))
H=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper")
main_f=sys.argv[1] if len(sys.argv)>1 else os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
ledger_f=sys.argv[2] if len(sys.argv)>2 else os.path.expanduser("~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
daily_f=sys.argv[3] if len(sys.argv)>3 else f"{H}/DAILY_2026-12-21.md"
todo_f=sys.argv[4] if len(sys.argv)>4 else f"{H}/HELPER_TODO_7164.md"
print("snapshot_cst",datetime.datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S"))
legs=list(csv.DictReader(open(ledger_f)))
print("ledger_rows",len(legs),"by_line_status",dict(Counter((r.get('line'),r.get('status')) for r in legs)))
print("entry_price_filled",sum(bool(r.get('entry_price')) for r in legs),
      "unique_code",len({r.get('code') for r in legs}),
      "unique_leg_id",len({r.get('leg_id') for r in legs}))
total=0;maxdate="";rows1221=0;rows1222=0;miss=Counter();seen=set();dup=0
with gzip.open(main_f,"rt") as f:
    for r in csv.DictReader(f):
        total+=1;d=r.get("date") or ""
        maxdate=max(maxdate,d)
        if d=="2026-12-22": rows1222+=1
        if d=="2026-12-21":
            rows1221+=1;c=(r.get("code") or "").zfill(6)
            dup+= c in seen; seen.add(c)
            for k in ("amount","turnover","isST"):
                if str(r.get(k) or "").strip() in ("","nan","None"): miss[k]+=1
print(f"main_total={total} main_maxdate={maxdate} rows1221={rows1221} rows1222={rows1222} dup1221={dup} miss1221={dict(miss)}")
daily=open(daily_f).read()
secs=sorted(set(int(x) for x in re.findall(r"^## (71\d\d) ",daily,re.M)))
print("daily21_sections",secs,"count",len(secs),"has7164",7164 in secs)
todo=open(todo_f,encoding='utf-8',errors='replace').read().splitlines()
unchecked=[int(m.group(1)) for l in todo if (m:=re.match(r'^(\d+)\.\s',l)) and '✅' not in l]
print("todo_unchecked",unchecked,"count",len(unchecked))
print("todo_last_checked_7164",any(l.startswith("7164.") and "✅" in l for l in todo))
ok=(len(legs)==18 and rows1222==0 and maxdate=="2026-12-21" and len(unchecked)==11)
print("verdict=" + ("PREOPEN_GATE_OK" if ok else "GATE_MISMATCH") + " formal_pass=0")
print("note: 12-22 rows absent pre-open; 19 settlement targets stay HOLD_NO_FILL until 12-22 close data; no order")
