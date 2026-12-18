import gzip,csv,statistics
from collections import defaultdict
W4="603668 000635 002696 000566 600396 002617 000955 002682 002320 002693 002119 605188 603163 603069 002163 000572".split()
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
rows=defaultdict(list); dates=set()
with gzip.open(p,"rt") as f:
    for r in csv.DictReader(f):
        if r["date"]>="2026-11-01": rows[r["code"]].append(r); dates.add(r["date"])
for v in rows.values(): v.sort(key=lambda x:x["date"])
dates=sorted(dates)
day={c:float(x["close"])/float(x["prev_close"])-1 for c,v in rows.items() for x in v if x["date"]=="2026-12-18" and x["prev_close"]}

MA=10
def dev(c):
    v=[x for x in rows.get(c,[]) if x["date"]<="2026-12-18"]
    m=sum(float(x["close"]) for x in v[-MA:])/MA
    return float(v[-1]["close"]),m,float(v[-1]["close"])/m-1
ds=[dev(c) for c in W4]
print(f"funnel pool=w4 n={len(ds)} above_MA10={sum(d[2]>0 for d in ds)} share={sum(d[2]>0 for d in ds)/len(ds)*100:.2f}% dev_median={statistics.median([d[2] for d in ds])*100:+.2f}% dev_min={min(d[2] for d in ds)*100:+.2f}% dev_max={max(d[2] for d in ds)*100:+.2f}%")
for c in W4:
    cl,m,d=dev(c); print(f"{c} close={cl:.2f} ma10={m:.4f} dev={d*100:+.2f}%")
print("note descriptive_only paper_observation_no_order name_unverified isST_missing formal_pass=0")
