#!/usr/bin/env python3
"""7157: read-only verification gap-fill completed + first formal paper legs. No pull/fill/order."""
import csv, gzip, os, collections, datetime, subprocess, hashlib
base=os.path.expanduser("~/workspace")
cst=datetime.timezone(datetime.timedelta(hours=8))
print("snapshot_cst", datetime.datetime.now(cst).strftime("%Y-%m-%d %H:%M:%S"))
done_f=f"{base}/data-3y/gapfill_work/tencent_20261221_done.txt"
csv_f=f"{base}/data-3y/gapfill_work/tencent_20261221.csv"
done=[l.strip() for l in open(done_f) if l.strip()] if os.path.exists(done_f) else []
print(f"tencent_done={len(done)} unique={len(set(done))}")
rows=list(csv.DictReader(open(csv_f))) if os.path.exists(csv_f) else []
print(f"tencent_rows={len(rows)} symbols={len({r['symbol'] for r in rows})} rows_2026-12-21={sum(r['date']=='2026-12-21' for r in rows)}")
for name in ("gap_fill_resume2.log","gap_fill_retry4.log","formal_append.log"):
    p=f"{base}/goals/goal-4/hidden_files/paper-append-20261221/{name}"
    lines=open(p).read().splitlines() if os.path.exists(p) else []
    print(name, [l for l in lines if l.startswith(("blank rows","tencent pull","FAIL","STOP","filled","FUNNEL","FORMAL"))][-12:])
ps=subprocess.run(["pgrep","-af",r"^python3 .*daily_gap_fill"],capture_output=True,text=True).stdout.strip()
print("gapfill_process", ps if ps else "none")
main_f=f"{base}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
print("main_mtime_cst", datetime.datetime.fromtimestamp(os.path.getmtime(main_f),cst).strftime("%Y-%m-%d %H:%M:%S"))
cnt=collections.Counter(); total=0; seen=set(); dup=0
with gzip.open(main_f,'rt') as f:
    for r in csv.DictReader(f):
        total+=1
        k=(r.get('date'),r.get('symbol') or r.get('code'))
        if k in seen: dup+=1
        seen.add(k)
        if r.get('date')=='2026-12-21':
            cnt['rows_1221']+=1
            for kk in ('isST','amount','turnover'):
                if kk in r and (r[kk]=='' or r[kk] is None): cnt[f'miss_{kk}']+=1
print(f"main_rows={total} rows_1221={cnt['rows_1221']} miss_isST={cnt['miss_isST']} miss_amount={cnt['miss_amount']} miss_turnover={cnt['miss_turnover']} dup_date_symbol={dup}")
led=f"{base}/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
legs=list(csv.DictReader(open(led))) if os.path.exists(led) else []
by=collections.Counter((r['line'],r['status']) for r in legs)
print("formal_legs_total",len(legs),"by_line_status",dict(by))
print("formal_codes_62_1221",[r['code'] for r in legs if r['line']=='62' and r['signal_date']=='2026-12-21'])
print("formal_entry_fields_blank",sum(1 for r in legs if not r['entry_date'] and not r['entry_price']))
print("formal_pass=0")
