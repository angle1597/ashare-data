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

# ten trading days: 2026-12-18 vs 10th prior trading date in data
idx=dates.index("2026-12-18"); base_date=dates[idx-10]
def close_on(c,d):
    for x in rows.get(c,[]):
        if x["date"]==d: return float(x["close"])
pool=[c for c,r in day.items() if r<=-0.098]
rest=[c for c in day if c not in set(pool)]
def g10(c):
    a,b=close_on(c,"2026-12-18"),close_on(c,base_date)
    return a/b-1 if a and b else None
for name,cs in [("dn",pool),("rest",rest)]:
    gs=[g for c in cs if (g:=g10(c)) is not None]; gs_s=sorted(gs)
    def q(f): return gs_s[min(len(gs_s)-1,int(f*len(gs_s)))]
    print(f"funnel pool={name} n={len(gs)} base_date={base_date} g10_median={statistics.median(gs)*100:+.2f}% p25={q(.25)*100:+.2f}% p75={q(.75)*100:+.2f}% share_ge30={sum(g>=.30 for g in gs)/len(gs)*100:.2f}% share_ge50={sum(g>=.50 for g in gs)/len(gs)*100:.2f}% share_le_20={sum(g<=-.20 for g in gs)/len(gs)*100:.2f}%")
print("note descriptive_only seal_unverified isST_missing formal_pass=0")
