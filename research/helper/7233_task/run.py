#!/usr/bin/env python3
"""7233: 2026-12-22 post-close gate check (read-only).
7232 gate: wait 16:30 crawl / 17:40 settle. 16:37 round: gap crawl started
(gap_20261222.csv appending, partial), main file not yet appended, ledger frozen.
Recount ledger, main file, gap coverage of 19 targets, DAILY, TODO unchecked.
No fill from partial gap, no order, no backfill.
Usage: run.py [main_gz] [ledger] [gap_csv] [daily22] [todo]
"""
import csv, gzip, os, re, sys, datetime
from collections import Counter
tz=datetime.timezone(datetime.timedelta(hours=8))
base=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-loop-20261222-1637")
main_f=sys.argv[1] if len(sys.argv)>1 else os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
ledger_f=sys.argv[2] if len(sys.argv)>2 else os.path.expanduser("~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
gap_f=sys.argv[3] if len(sys.argv)>3 else os.path.expanduser("~/workspace/data-3y/gap_20261222.csv")
daily_f=sys.argv[4] if len(sys.argv)>4 else os.path.join(base,"DAILY_2026-12-22.md")
todo_f=sys.argv[5] if len(sys.argv)>5 else os.path.join(base,"HELPER_TODO.md")
print("snapshot_cst",datetime.datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S"))
legs=list(csv.DictReader(open(ledger_f)))
print("ledger_rows",len(legs),"by_line_status",dict(Counter((r.get('line'),r.get('status')) for r in legs)))
print("entry_price_filled",sum(bool(r.get('entry_price')) for r in legs),
      "unique_code",len({r.get('code') for r in legs}),
      "unique_leg_id",len({r.get('leg_id') for r in legs}))
targets=[r['code'] for r in legs]+["000955"]
gap=list(csv.DictReader(open(gap_f))) if os.path.exists(gap_f) else []
gap_codes={ (r.get('symbol') or '')[-6:] for r in gap}
print(f"gap_rows={len(gap)} gap_dates={sorted({r.get('date') for r in gap})} targets_in_gap={sum(c in gap_codes for c in targets)}/19 missing_targets={[c for c in targets if c not in gap_codes]}")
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
secs=sorted(set(int(x) for x in re.findall(r"^## (7[12]\d\d) ",daily,re.M)))
print("daily22_sections_count",len(secs),"has7232",7232 in secs,"last",secs[-1] if secs else None)
todo=open(todo_f,encoding='utf-8',errors='replace').read().splitlines()
unchecked=[int(m.group(1)) for l in todo if (m:=re.match(r'^(\d+)\.\s',l)) and '✅' not in l]
print("todo_unchecked",unchecked,"count",len(unchecked))
print("todo_last_checked_7232",any(l.startswith("7232.") and "✅" in l for l in todo))
ok=(len(legs)==18 and rows1222==0 and maxdate=="2026-12-21" and len(unchecked)==11)
print("verdict=" + ("POSTCLOSE_GATE_OK_CRAWL_PARTIAL" if ok else "GATE_MISMATCH") + " formal_pass=0")
print("note: gap crawl partial/in-progress, not in main file; 19 targets stay HOLD_NO_FILL until crawl complete + 17:40 settle; no fill from partial gap; no order")
