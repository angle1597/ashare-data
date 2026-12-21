#!/usr/bin/env python3
"""7154: read-only snapshot of gap-fill resume progress. No pull/fill/order."""
import csv, gzip, os, collections, datetime
tz=datetime.timezone(datetime.timedelta(hours=8))
base=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/paper-append-20261221")
done_f=os.path.expanduser("~/workspace/data-3y/gapfill_work/tencent_20261221_done.txt")
csv_f=os.path.expanduser("~/workspace/data-3y/gapfill_work/tencent_20261221.csv")
main_f=os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
print("snapshot_cst", datetime.datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S"))
done=[l.strip() for l in open(done_f) if l.strip()] if os.path.exists(done_f) else []
print(f"tencent_done={len(done)} unique={len(set(done))}")
rows=list(csv.DictReader(open(csv_f))) if os.path.exists(csv_f) else []
print(f"tencent_rows={len(rows)} symbols={len({r['symbol'] for r in rows})}")
print("rows_2026-12-21", sum(r['date']=='2026-12-21' for r in rows))
for name in ("gap_fill_resume.log","gap_fill_resume2.log"):
    p=os.path.join(base,name)
    if os.path.exists(p):
        lines=[l for l in open(p,errors='ignore').read().splitlines() if not l.startswith(('AMBIGUOUS','cninfo flips'))]
        print(name, "mtime_cst", datetime.datetime.fromtimestamp(os.path.getmtime(p),tz).strftime("%Y-%m-%d %H:%M:%S"), "bytes", os.path.getsize(p))
        print(name, "key_lines", [l for l in lines if l.startswith(('blank','tencent pull','FAIL','STOP','filled'))][-5:])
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
print("formal_paper=62/548/632 each 0/30 (per 7153 gate, not re-judged)")
print("formal_pass=0")
