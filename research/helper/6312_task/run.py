# 6312: top20 capacity-first-board 500d band extreme-day abs(capacity-noncap_first)/nonfirst_limitup_like
# Mechanism: capacity first-board echelon buy continuation may capture 10d big rise; denominator only, no filter.
# Reuse 6277: 500d window, excl broad limitup_like>100, cap0/cap1_3/cap_ge4 bands, capacity_max/first_max extreme days.
# Difference: report abs(capacity-noncap_first)/(limitup_like-first) (6307 absdiff/(first+capacity)).
import gzip,csv
from collections import defaultdict,deque
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
hist=defaultdict(lambda:deque(maxlen=6)); snaps={}
with gzip.open(p,"rt") as f:
 for r in csv.DictReader(f):
  if r["date"]>"2026-12-08": continue
  hist[r["code"]].append(r)
  if r["date"]>="2024-01-01":
   snaps.setdefault(r["date"],{})[r["code"]]=(r,list(hist[r["code"]])[:-1])
def lu(r):
 try: return float(r["close"])/float(r["prev_close"])-1>=0.098 and float(r["close"])>=float(r["high"])*0.999
 except: return False
days=sorted(snaps)[-500:]
rows=[]
for d in days:
 pool=[c for c,(r,h) in snaps[d].items() if r["isST"].strip() in ("0","0.0")]
 gap=sum(1 for r,h in snaps[d].values() if r["isST"].strip()=="")
 lus=[c for c in pool if lu(snaps[d][c][0])]
 first=[c for c in lus if len(snaps[d][c][1])>=5 and not any(lu(x) for x in snaps[d][c][1][-5:])]
 cap=[c for c in first if snaps[d][c][0]["amount"] and float(snaps[d][c][0]["amount"])>=1e9]
 rows.append((d,len(pool),gap,len(lus),len(first),len(cap)))
sel=[r for r in rows if r[3]<=100]
print("window",days[0],days[-1],"days",len(days),"broad_gt100_days",len(rows)-len(sel),"excl_broad_days",len(sel),"broad_line limitup_like>100")
for label,lo,hi in (("cap0",0,0),("cap1_3",1,3),("cap_ge4",4,10**9)):
 band=[r for r in sel if lo<=r[5]<=hi]
 for tag,r in (("capacity_max_day",max(band,key=lambda r:r[5])),("first_max_day",max(band,key=lambda r:r[4]))):
  noncap=r[4]-r[5]
  print(label,"days",len(band),tag,r[0],"limitup_like",r[3],"first",r[4],"capacity",r[5],"noncap_first",noncap,"cap_minus_noncap",r[5]-noncap,"abs_cap_minus_noncap",abs(r[5]-noncap),"first_plus_capacity",r[4]+r[5],"nonfirst_limitup_like",r[3]-r[4],"absdiff_share_nonfirst",round(abs(r[5]-noncap)/(r[3]-r[4]),4) if r[3]-r[4] else None,"absdiff_share_first_plus_capacity_6307",round(abs(r[5]-noncap)/(r[4]+r[5]),4) if r[4]+r[5] else None)
print("note: denominator bands only; absdiff_share_nonfirst=abs(capacity-noncap_first)/(limitup_like-first) on extreme days; no forward return, no filter adopted")
print("formal_pass=0")
