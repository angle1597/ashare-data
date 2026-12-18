#!/usr/bin/env python3
import gzip,csv,pathlib
from pathlib import Path
OUT=Path(__file__).resolve().parent/"output.txt"; lines=[]
def p(s=""): print(s); lines.append(str(s))
codes="603668,000635,002696,000566,600396,002617,000955,002682,002320,002693,002119,605188,603163,603069,002163,000572".split(",")
path=Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
latest=""; close={}
with gzip.open(path,"rt",newline="") as f:
    for r in csv.DictReader(f):
        d=r["date"][:10]; latest=max(latest,d)
        if d=="2026-12-18" and r["code"] in codes: close[r["code"]]=r["close"]
p(f"HELPER 6967 W4 12-21判定数据源预检 latest_date={latest} close1218_present={len(close)}/16")
for c in codes: p(f"{c} close1218={close.get(c,'MISSING')}")
p("open_1221来源链:本地日线增量(16:30爬取)落盘后取12-21 open;判定日若16只任一缺open或增量未落盘,按6962整批HOLD不先报不删分母;不采集不下单,formal_pass=0")
OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")
