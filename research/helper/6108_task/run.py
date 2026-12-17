import gzip,csv
from collections import Counter
from pathlib import Path
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
tot=Counter();gap=Counter();nonst=Counter()
with gzip.open(p,"rt") as f:
 for row in csv.DictReader(f):
  if row["date"]>="2026-12-08":
   tot[row["date"]]+=1
   if row["isST"].strip() in ("","nan","NaN","None"): gap[row["date"]]+=1
   elif row["isST"].strip() in ("0","0.0","False","false"): nonst[row["date"]]+=1
for d in sorted(tot): print(d,"rows",tot[d],"isST_gap",gap[d],"nonST_known",nonst[d])
print("gap_total_1209_1217",sum(v for d,v in gap.items() if d>="2026-12-09"))
root=Path.home()/"workspace"
bf=[str(x.relative_to(root)) for x in root.rglob("*isST*backfill*") if x.is_file()]
print("local_isST_backfill_files",bf)
print("backfill_sources: cninfo ST announcement date != effective date (unverified); Tencent amount probe does not give isST; no verified PIT backfill source on disk")
print("verdict: gap not shrunk, not backfilled, 62/632 paper HOLD 0/30")
print("formal_pass=0")
