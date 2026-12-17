# signed(capacity-noncap_first)/(limitup_like+noncap_first) extreme days
import gzip,csv
from collections import defaultdict,deque
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
hist=defaultdict(lambda:deque(maxlen=6)); snaps={}
with gzip.open(p,"rt") as f:
 for r in csv.DictReader(f):
  if r["date"]>"2026-12-08": continue
  hist[r["code"]].append(r)
  if r["date"]>="2024-01-01": snaps.setdefault(r["date"],{})[r["code"]]=(r,list(hist[r["code"]])[:-1])
def lu(r):
 try: return float(r["close"])/float(r["prev_close"])-1>=0.098 and float(r["close"])>=float(r["high"])*0.999
 except: return False
days=sorted(snaps)[-500:]; rows=[]
for d in days:
 pool=[c for c,(r,h) in snaps[d].items() if r["isST"].strip() in ("0","0.0")]
 lus=[c for c in pool if lu(snaps[d][c][0])]
 first=[c for c in lus if len(snaps[d][c][1])>=5 and not any(lu(x) for x in snaps[d][c][1][-5:])]
 cap=[c for c in first if snaps[d][c][0]["amount"] and float(snaps[d][c][0]["amount"])>=1e9]
 rows.append((d,len(pool),len(lus),len(first),len(cap)))
sel=[r for r in rows if r[2]<=100]
print("window",days[0],days[-1],"days",len(days),"broad_gt100",len(rows)-len(sel),"excl_broad",len(sel))
for label,lo,hi in (("cap0",0,0),("cap1_3",1,3),("cap_ge4",4,10**9)):
 band=[r for r in sel if lo<=r[4]<=hi]
 for tag,r in (("capacity_max_day",max(band,key=lambda r:r[4])),("first_max_day",max(band,key=lambda r:r[3]))):
  noncap=r[3]-r[4]; diff=r[4]-noncap; denom=r[2]+noncap
  print(label,"days",len(band),tag,r[0],"limitup_like",r[2],"first",r[3],"capacity",r[4],"noncap_first",noncap,"diff",diff,"denom_limitup_plus_noncap",denom,"signed_share",round(diff/denom,4),"signed_share_pct",round(diff/denom*100,2))
print("note: denominator only; no forward return, no filter")
print("formal_pass=0")
