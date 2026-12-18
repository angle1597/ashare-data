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
def rp60(c):
 v=last(c)[-60:]; hi=max(float(x["high"]) for x in v); lo=min(float(x["low"]) for x in v); cl=float(v[-1]["close"])
 return (cl-lo)/(hi-lo) if hi>lo else None
def show(name,pool):
 vals=[rp60(c) for c in pool]; vals=[x for x in vals if x is not None]
 print(f"{name} n={len(pool)} valid={len(vals)} rp60_median={statistics.median(vals):.4f} ge0.8={sum(x>=0.8 for x in vals)} ({sum(x>=0.8 for x in vals)/len(vals)*100:.2f}%) le0.5={sum(x<=0.5 for x in vals)} ({sum(x<=0.5 for x in vals)/len(vals)*100:.2f}%) min={min(vals):.4f} max={max(vals):.4f}")
print("day_n",len(day))
show("down_le-9.8pct",[c for c,d in day.items() if d<=-0.098])
show("rest",[c for c,d in day.items() if d>-0.098])
print("note descriptive_only real_seal_unverified isST_missing formal_pass=0")
