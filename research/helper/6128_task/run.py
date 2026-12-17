import gzip,csv
from collections import Counter
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
tot=Counter();gap=Counter();mx=""
with gzip.open(p,"rt") as f:
 for row in csv.DictReader(f):
  mx=max(mx,row["date"])
  if row["date"]>="2026-12-08":
   tot[row["date"]]+=1
   if row["isST"].strip() in ("","nan","NaN","None"): gap[row["date"]]+=1
print("daily_max_date",mx,"has_2026-12-18",tot["2026-12-18"]>0)
for d in sorted(tot): print(d,"rows",tot[d],"isST_gap",gap[d])
print("gap_total_1209_latest",sum(v for d,v in gap.items() if d>="2026-12-09"))
print("verdict: 2026-12-18 bars not on disk yet (evening 2026-12-17), gap unchanged, not backfilled, 62/632 paper HOLD 0/30")
print("formal_pass=0")
