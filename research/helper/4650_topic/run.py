#!/usr/bin/env python3
"""Gate recheck; numbers from local plain-text/stat files only; missing data -> HOLD."""
import csv,glob,json,os
from datetime import datetime,timezone,timedelta
SH=timezone(timedelta(hours=8)); now=datetime.now(SH)
print(f"now_shanghai={now:%Y-%m-%d %H:%M}")
print("topic=4650")
for p in sorted(glob.glob(os.path.expanduser("~/workspace/data-3y/gap_2026121[45].csv"))):
    with open(p,newline="") as f:
        r=csv.reader(f); h=next(r); rows=list(r)
    print(os.path.basename(p), "rows=",len(rows), "dates=",sorted(set(x[0] for x in rows)), "has_isST=", "isST" in h)
ann=os.path.expanduser("~/workspace/ashare-data/research/data/cache_events5.pkl")
print("ann_cache_exists=",os.path.exists(ann),"size=",os.path.getsize(ann) if os.path.exists(ann) else 0)
tp=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/top20_20261215.json")
if os.path.exists(tp):
    d=json.load(open(tp)); top=d["top30"][:20]; g=sorted(x["gain10"] for x in top)
    print("top1=",top[0]["code"],"gain10=",round(top[0]["gain10"],4),"threshold=",round(g[0],4),"median=",round((g[9]+g[10])/2,4))
print("score_window_0900_0925_open=",540<=now.hour*60+now.minute<=565,"rows_collected=0")
print("formal_pass=0 HOLD_no_new_sample paper_62_548=0/30")
