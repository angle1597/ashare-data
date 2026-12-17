import gzip,csv
from collections import Counter
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
tot=Counter();gap=Counter();nonst=Counter()
with gzip.open(p,"rt") as f:
 r=csv.DictReader(f)
 for row in r:
  if row["date"]>="2026-12-08":
   tot[row["date"]]+=1
   if row["isST"] in ("","nan","NaN","None"): gap[row["date"]]+=1
   elif row["isST"] in ("0","0.0","False","false"): nonst[row["date"]]+=1
for d in sorted(tot): print(d,"rows",tot[d],"isST_gap",gap[d],"nonST_known",nonst[d])
print("gap_total_1209_1217",sum(v for d,v in gap.items() if d>="2026-12-09"))
print("reconcile_after_backfill: per-day rows=nonST+ST, gap=0, nonST near 3050 calibre (2026-12-08 known), spot-check ST effective dates vs announcements")
print("verdict: not backfilled, HOLD, do not open legs")
print("formal_pass=0")
