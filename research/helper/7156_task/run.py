#!/usr/bin/env python3
"""7156: read-only snapshot of 17:40 gap-fill resume progress. No pull/fill/order."""
import csv, gzip, os, collections, datetime, subprocess
base=os.path.expanduser("~/workspace")
done_f=f"{base}/data-3y/gapfill_work/tencent_20261221_done.txt"
csv_f=f"{base}/data-3y/gapfill_work/tencent_20261221.csv"
log_f=f"{base}/goals/goal-4/hidden_files/paper-append-20261221/gap_fill_resume2.log"
main_f=f"{base}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
cst=datetime.timezone(datetime.timedelta(hours=8))
print("snapshot_cst", datetime.datetime.now(cst).strftime("%Y-%m-%d %H:%M:%S"))
done=[l.strip() for l in open(done_f) if l.strip()] if os.path.exists(done_f) else []
print(f"tencent_done={len(done)} unique={len(set(done))}")
rows=list(csv.DictReader(open(csv_f))) if os.path.exists(csv_f) else []
print(f"tencent_rows={len(rows)} symbols={len({r['symbol'] for r in rows})} dates={min((r['date'] for r in rows),default='-')}..{max((r['date'] for r in rows),default='-')}")
print("rows_2026-12-21", sum(r['date']=='2026-12-21' for r in rows))
log=open(log_f).read().splitlines() if os.path.exists(log_f) else []
print("log_key_lines", [l for l in log if l.startswith(("blank rows","tencent pull","FAIL","STOP","filled"))][-10:])
ps=subprocess.run(["pgrep","-af","daily_gap_fill.py"],capture_output=True,text=True).stdout.strip()
print("gapfill_process", ps if ps else "none")
print("main_mtime_cst", datetime.datetime.fromtimestamp(os.path.getmtime(main_f),cst).strftime("%Y-%m-%d %H:%M:%S"))
cnt=collections.Counter(); total=0
with gzip.open(main_f,'rt') as f:
    for r in csv.DictReader(f):
        total+=1
        if r.get('date')=='2026-12-21':
            cnt['rows_1221']+=1
            for k in ('isST','amount','turnover'):
                if k in r and (r[k]=='' or r[k] is None): cnt[f'miss_{k}']+=1
print(f"main_rows={total} rows_1221={cnt['rows_1221']} miss_isST={cnt['miss_isST']} miss_amount={cnt['miss_amount']} miss_turnover={cnt['miss_turnover']}")
print("formal_paper=62/548/632 each 0/30 (per 7155 gate, not re-judged)")
print("formal_pass=0")
