import gzip,csv,statistics
from collections import defaultdict
POOL="w4"; MA=20; W4="603668 000635 002696 000566 600396 002617 000955 002682 002320 002693 002119 605188 603163 603069 002163 000572".split()
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
rows=defaultdict(list)
with gzip.open(p,"rt") as f:
    for r in csv.DictReader(f):
        if r["date"]>="2026-11-01": rows[r["code"]].append(r)
for v in rows.values(): v.sort(key=lambda x:x["date"])
day=[(c,float(x["close"])/float(x["prev_close"])-1) for c,v in rows.items() for x in v if x["date"]=="2026-12-18" and x["prev_close"]]
pools={"up":[c for c,r in day if r>=0.098],"dn":[c for c,r in day if r<=-0.098],"rest":[c for c,r in day if -0.098<r<0.098],"w4":W4}
def dev(c):
    v=[x for x in rows.get(c,[]) if x["date"]<="2026-12-18"]
    if len(v)<MA or v[-1]["date"]!="2026-12-18": return None
    m=sum(float(x["close"]) for x in v[-MA:])/MA
    return float(v[-1]["close"]),m,float(v[-1]["close"])/m-1
for name in ([POOL] if POOL=="w4" else [POOL,"rest"]):
    ds=[dev(c) for c in pools[name]]; ds=[d for d in ds if d]
    above=sum(1 for d in ds if d[2]>0)
    print(f"funnel pool={name} n={len(ds)} above_MA{MA}={above} share={above/len(ds)*100:.2f}% dev_median={statistics.median([d[2] for d in ds])*100:+.2f}%")
    if name=="w4":
        for c in pools[name]:
            cl,m,d=dev(c); print(f"{c} close={cl:.2f} ma{MA}={m:.4f} dev={d*100:+.2f}%")
print("note descriptive_only seal_unverified isST_missing formal_pass=0")
