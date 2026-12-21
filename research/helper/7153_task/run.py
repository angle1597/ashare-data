#!/usr/bin/env python3
"""7153: read-only snapshot of 17:40 gap-fill STOP+partial fill+resume. No pull/fill/order."""
import csv, gzip, os, collections, datetime
tz=datetime.timezone(datetime.timedelta(hours=8))
done_f=os.path.expanduser("~/workspace/data-3y/gapfill_work/tencent_20261221_done.txt")
csv_f=os.path.expanduser("~/workspace/data-3y/gapfill_work/tencent_20261221.csv")
log_f=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/paper-append-20261221/gap_fill.log")
resume_f=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/paper-append-20261221/gap_fill_resume.log")
main_f=os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
print("snapshot_cst", datetime.datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S"))
done=[l.strip() for l in open(done_f) if l.strip()] if os.path.exists(done_f) else []
print(f"tencent_done={len(done)} unique={len(set(done))}")
rows=list(csv.DictReader(open(csv_f))) if os.path.exists(csv_f) else []
print(f"tencent_rows={len(rows)} symbols={len({r['symbol'] for r in rows})}")
print("rows_2026-12-21", sum(r['date']=='2026-12-21' for r in rows))
log=open(log_f).read().splitlines() if os.path.exists(log_f) else []
print("log_first", log[0] if log else "missing")
print("log_stop_lines", [l for l in log if l.startswith(("STOP","FAIL"))][-5:])
print("log_filled", [l for l in log if l.startswith("filled ")][-1:])
if os.path.exists(resume_f):
    print("resume_mtime_cst", datetime.datetime.fromtimestamp(os.path.getmtime(resume_f),tz).strftime("%Y-%m-%d %H:%M:%S"), "resume_bytes", os.path.getsize(resume_f))
print("main_mtime_cst", datetime.datetime.fromtimestamp(os.path.getmtime(main_f),tz).strftime("%Y-%m-%d %H:%M:%S"))
cnt=collections.Counter(); total=0
with gzip.open(main_f,'rt') as f:
    for r in csv.DictReader(f):
        total+=1
        if r.get('date')=='2026-12-21':
            cnt['rows_1221']+=1
            for k in ('isST','amount','turnover'):
                if k in r and (r[k]=='' or r[k] is None): cnt[f'miss_{k}']+=1
print(f"main_rows={total} rows_1221={cnt['rows_1221']} miss_isST={cnt['miss_isST']} miss_amount={cnt['miss_amount']} miss_turnover={cnt['miss_turnover']}")
print("formal_paper=62/548/632 each 0/30 (per 7152 gate, not re-judged)")
print("formal_pass=0")
