#!/usr/bin/env python3
"""815 数据落地复查四十四: 12-10/11完整日线落地判定, 未落地不空跑.
完整标准: daily_bs含该日, 或data-3y该日amount/isST/turnover非空各>=3000.
前提一致性(806-809报告 vs HELPER_TODO ✅行及811-814行前提)由PAT get-file人工转录核对, 见report.md, 本脚本不联网.
"""
import csv, gzip, os, re
from collections import Counter, defaultdict
DAILY_BS=os.environ.get("DAILY_BS", os.path.expanduser("~/workspace/18w-work/data/daily_bs.parquet"))
DATA3Y=os.environ.get("DATA3Y", os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))
print("815 recheck44 landing check")
print(f"DAILY_BS={DAILY_BS} exists={os.path.exists(DAILY_BS)} size={os.path.getsize(DAILY_BS) if os.path.exists(DAILY_BS) else 'NA'}")
# parquet footer: no pyarrow; scan tail 4MB for date strings (column statistics min/max)
dates=Counter()
if os.path.exists(DAILY_BS):
    with open(DAILY_BS,'rb') as f:
        f.seek(max(0,os.path.getsize(DAILY_BS)-4*1024*1024)); tail=f.read()
    for m in re.finditer(rb'20\d\d-\d\d-\d\d', tail):
        dates[m.group().decode()]+=1
    if dates:
        print(f"daily_bs footer dates min={min(dates)} max={max(dates)} distinct={len(dates)}")
        for d in sorted(dates)[-5:]: print(f"  footer {d} count={dates[d]}")
    else: print("daily_bs footer dates: none found (unverified)")
print(f"DATA3Y={DATA3Y} exists={os.path.exists(DATA3Y)} size={os.path.getsize(DATA3Y) if os.path.exists(DATA3Y) else 'NA'}")
want={"2026-12-08","2026-12-09","2026-12-10","2026-12-11"}
stats=defaultdict(Counter)
if os.path.exists(DATA3Y):
    with gzip.open(DATA3Y,'rt',newline='') as f:
        r=csv.DictReader(f)
        print("data3y fields=" + ",".join(r.fieldnames or []))
        for row in r:
            d=row.get("date","")
            if d in want:
                s=stats[d]; s["rows"]+=1
                for k in ["open","close","volume","amount","prev_close","isST","turnover"]:
                    if (row.get(k) or "").strip()!="": s[k+"_nn"]+=1
    for d in sorted(want):
        s=stats[d]
        print(f"data3y {d} rows={s['rows']} open_nn={s['open_nn']} close_nn={s['close_nn']} volume_nn={s['volume_nn']} amount_nn={s['amount_nn']} prev_close_nn={s['prev_close_nn']} isST_nn={s['isST_nn']} turnover_nn={s['turnover_nn']}")
for d in ["2026-12-10","2026-12-11"]:
    s=stats[d]
    complete = (d in dates) or (s["amount_nn"]>=3000 and s["isST_nn"]>=3000 and s["turnover_nn"]>=3000)
    print(f"VERDICT {d} complete={complete} in_daily_bs_footer={d in dates} amount_nn={s['amount_nn']} isST_nn={s['isST_nn']} turnover_nn={s['turnover_nn']}")
both=all((d in dates) or (stats[d]["amount_nn"]>=3000 and stats[d]["isST_nn"]>=3000 and stats[d]["turnover_nn"]>=3000) for d in ["2026-12-10","2026-12-11"])
print(f"VERDICT both_complete={both} action={'rerun' if both else 'no_rerun_check_premises_only'}")
