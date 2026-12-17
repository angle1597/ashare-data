import gzip,csv,statistics
from collections import defaultdict,deque
# Same operational definition as 6107, applied to last 20 PIT-complete trading days (<=2026-12-08).
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
bydate=defaultdict(dict); hist=defaultdict(lambda:deque(maxlen=6)); snaps={}
with gzip.open(p,"rt") as f:
 for r in csv.DictReader(f):
  if r["date"]>"2026-12-08": continue
  hist[r["code"]].append(r)
  if r["date"]>="2026-11-01":
   snaps.setdefault(r["date"],{})[r["code"]]=(r,list(hist[r["code"]])[:-1])
def lu(r):
 try: return float(r["close"])/float(r["prev_close"])-1>=0.098 and float(r["close"])>=float(r["high"])*0.999
 except: return False
days=sorted(snaps)[-20:]
first_counts=[];cap_counts=[]
for d in days:
 pool=[c for c,(r,h) in snaps[d].items() if r["isST"].strip() in ("0","0.0")]
 gap=sum(1 for r,h in snaps[d].values() if r["isST"].strip()=="")
 lus=[c for c in pool if lu(snaps[d][c][0])]
 first=[c for c in lus if len(snaps[d][c][1])>=5 and not any(lu(x) for x in snaps[d][c][1][-5:])]
 cap=[c for c in first if snaps[d][c][0]["amount"] and float(snaps[d][c][0]["amount"])>=1e9]
 first_counts.append(len(first));cap_counts.append(len(cap))
 print(d,"nonST",len(pool),"isST_gap",gap,"limitup_like",len(lus),"first_board",len(first),"capacity_ge10yi",len(cap))
print("days",len(days),"first_board median/min/max",statistics.median(first_counts),min(first_counts),max(first_counts))
print("capacity_ge10yi median/min/max",statistics.median(cap_counts),min(cap_counts),max(cap_counts))
print("note: denominator distribution only; no forward return, no threshold selected, no filter adopted")
print("formal_pass=0")
