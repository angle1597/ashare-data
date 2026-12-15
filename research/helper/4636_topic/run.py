#!/usr/bin/env python3
"""Re-check 4636: prints HOLD/funnel from local files if present, else HOLD."""
import csv, json, os, statistics, pathlib
print("item=4636 formal_pass=0")
home=pathlib.Path.home()
for f in ["gap_20261214.csv","gap_20261215.csv"]:
    p=home/"workspace/data-3y"/f
    if p.exists():
        rows=list(csv.DictReader(open(p))); print(f, len(rows), "isST_missing", sum(1 for r in rows if not (r.get("isST") or "").strip()))
    else: print(f,"HOLD missing")
p=home/"workspace/goals/goal-4/hidden_files/top20_20261215.json"
if p.exists():
    d=json.load(open(p)); g=[x["gain10"] for x in d["top30"][:20]]
    print("top20 funnel",d["funnel"],"top1",d["top30"][0]["code"],round(g[0],4),"gate",round(g[-1],4),"median",round(statistics.median(g),4))
else: print("top20 HOLD missing")
print("scoreboard_window=09:00-09:25 not_yet_at_00:27 rows=0")
print("announcement_new_classified_sample=0 trial_count=0 HOLD")
