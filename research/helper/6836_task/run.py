import gzip,csv,statistics
from collections import defaultdict
W4="603668 000635 002696 000566 600396 002617 000955 002682 002320 002693 002119 605188 603163 603069 002163 000572".split()
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
rows=defaultdict(list)
with gzip.open(p,"rt") as f:
 for r in csv.DictReader(f):
  if r["date"]>="2026-09-01": rows[r["code"]].append(r)
for v in rows.values(): v.sort(key=lambda x:x["date"])
def last(c): return [x for x in rows[c] if x["date"]<="2026-12-18"]

ds=[]
for c in W4:
 v=last(c); closes=[float(x["close"]) for x in v[-60:]]; ma=sum(closes)/60; cl=float(v[-1]["close"]); ds.append(cl/ma-1)
 print(c,f"close={cl:.2f} ma60={ma:.4f} dev={ds[-1]*100:+.2f}% n60={len(closes)}")
print(f"funnel pool=w4 n={len(ds)} above_MA60={sum(d>0 for d in ds)} share={sum(d>0 for d in ds)/len(ds)*100:.2f}% dev_median={statistics.median(ds)*100:+.2f}% dev_min={min(ds)*100:+.2f}% dev_max={max(ds)*100:+.2f}%")
print("note descriptive_only paper_observation_no_order name_unverified isST_missing formal_pass=0")
