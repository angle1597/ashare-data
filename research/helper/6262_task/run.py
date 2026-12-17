# 6202: capacity-over-first by band, 6197 bands of 6192 excl-broad 471d; # 6192: 500-day window, same 6107 definition, denominator only.
# 6187: same 6182 bands, focus avg_first/avg_capacity per day.
import gzip,csv,statistics
from collections import defaultdict,deque
# 6182: same 6107 definition / 6177 bands, report capacity-over-first by band.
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
for label,lo,hi in (( "cap0",0,0),("cap1_3",1,3),("cap_ge4",4,10**9)):
 band=[r for r in sel if lo<=r[5]<=hi]
 cmax=max(band,key=lambda r:r[5]); fmax=max(band,key=lambda r:r[4])
 print(label,"days",len(band),"capacity_max_day",cmax[0],"capacity",cmax[5],"first",cmax[4],"limitup_like",cmax[3],"nonfirst_limitup",cmax[3]-cmax[4],"nonfirst_share_limitup",round((cmax[3]-cmax[4])/cmax[3],4) if cmax[3] else None)
 print(label,"first_max_day",fmax[0],"first",fmax[4],"capacity",fmax[5],"limitup_like",fmax[3],"nonfirst_limitup",fmax[3]-fmax[4],"nonfirst_share_limitup",round((fmax[3]-fmax[4])/fmax[3],4) if fmax[3] else None)
print("note: denominator bands only; nonfirst_share_limitup=(limitup_like-first)/limitup_like on extreme days; no forward return, no filter adopted")
print("formal_pass=0")
