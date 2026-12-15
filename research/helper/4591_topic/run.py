#!/usr/bin/env python3
"""4591: 62纸面isST缺口复核(续4586)。只读本地data-3y日线,统计2026-12-09..15 isST缺失;缺失fail-closed,不入账。"""
import gzip, csv, collections
path="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
rows=collections.Counter(); miss=collections.Counter(); maxd=""
with gzip.open(path,"rt",newline="") as f:
    for r in csv.DictReader(f):
        d=r["date"]; maxd=max(maxd,d)
        if "2026-12-09"<=d<="2026-12-15":
            rows[d]+=1
            if r.get("isST","") in ("",None): miss[d]+=1
print(f"max_date={maxd}")
for d in sorted(rows): print(f"{d} rows={rows[d]} isST_missing={miss[d]} isST_present={rows[d]-miss[d]}")
print(f"gap_days={len(rows)} gap_rows={sum(rows.values())} isST_missing_total={sum(miss.values())}")
closed = sum(miss.values())==0 and len(rows)>=5
print(f"isST_gap_closed={int(closed)} gates_passed=1/5 booked=0 paper=0/30 formal_pass=0")
print("verdict=HOLD" if not closed else "verdict=RERUN_FIVE_GATES")
