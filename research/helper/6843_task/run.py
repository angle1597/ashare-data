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
day={}
for c,v in rows.items():
 x=[y for y in v if y["date"]=="2026-12-18"]
 if x and x[0]["prev_close"]: day[c]=float(x[0]["close"])/float(x[0]["prev_close"])-1
def ma60dev(c):
 v=last(c); ma=sum(float(x["close"]) for x in v[-60:])/60; return float(v[-1]["close"])/ma-1
def show(name,pool):
 ds=[ma60dev(c) for c in pool]
 print(f"{name} n={len(ds)} above_MA60={sum(d>0 for d in ds)} share={sum(d>0 for d in ds)/len(ds)*100:.2f}% dev_median={statistics.median(ds)*100:+.2f}%")
print("day_n",len(day))
ds=[]
for c in W4:
 v=last(c); r=float(v[-1]["close"])/float(v[-11]["close"])-1; ds.append(r)
 print(c,f"10d={r*100:+.2f}% base_date={v[-11]['date']}")
print(f"funnel pool=w4 n={len(ds)} 10d_median={statistics.median(ds)*100:+.2f}% min={min(ds)*100:+.2f}% max={max(ds)*100:+.2f}% ge30pct={sum(d>=0.3 for d in ds)}")
print("note descriptive_only paper_observation_no_order name_unverified isST_missing formal_pass=0")
