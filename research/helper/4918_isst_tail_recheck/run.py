#!/usr/bin/env python3
"""4918: data-3y tail isST/amount/turnover gap recheck. No filling, no return test."""
import gzip, csv
from collections import Counter
SRC="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
rows=Counter(); miss={k:Counter() for k in ("isST","amount","turnover")}
with gzip.open(SRC,"rt",newline="") as f:
    for r in csv.DictReader(f):
        rows[r["date"]]+=1
        for k in miss:
            if r.get(k) in ("",None): miss[k][r["date"]]+=1
dates=sorted(rows)
print(f"total_rows={sum(rows.values())} n_dates={len(dates)} min={dates[0]} max={dates[-1]}")
for d in dates[-8:]:
    print(f"date={d} rows={rows[d]} miss_isST={miss['isST'][d]} miss_amount={miss['amount'][d]} miss_turnover={miss['turnover'][d]}")
gap=[d for d in dates if miss["isST"][d]>0]
print(f"gap_dates={gap} gap_rows={sum(miss['isST'][d] for d in gap)}")
print("paper_62_548_632=HOLD_0of30_until_backfilled formal_pass=0")
