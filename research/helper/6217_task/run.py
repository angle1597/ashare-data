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
print("window",days[0],days[-1],"days",len(days),"broad_gt100_days",len(rows)-len(sel))
print("all_days capacity_median",statistics.median(r[5] for r in rows),"first_median",statistics.median(r[4] for r in rows),"capacity_total",sum(r[5] for r in rows),"first_total",sum(r[4] for r in rows))
print("excl_broad capacity_median",statistics.median(r[5] for r in sel),"capacity_range",min(r[5] for r in sel),max(r[5] for r in sel))
print("excl_broad_gt100 days",len(sel),sel[0][0],sel[-1][0],"capacity_total",sum(r[5] for r in sel),"first_total",sum(r[4] for r in sel))
for label,lo,hi in (("cap0",0,0),("cap1_3",1,3),("cap_ge4",4,10**9)):
 band=[r for r in sel if lo<=r[5]<=hi]
 ct=sum(r[5] for r in band); ft=sum(r[4] for r in band); print(label,"days",len(band),"median_first_per_day",statistics.median(r[4] for r in band) if band else None,"median_capacity_per_day",statistics.median(r[5] for r in band) if band else None,"avg_first_per_day",round(ft/len(band),4) if band else None,"avg_capacity_per_day",round(ct/len(band),4) if band else None,"day_share",round(len(band)/len(sel),4),"capacity_total",ct,"capacity_share",round(ct/sum(r[5] for r in sel),4) if sum(r[5] for r in sel) else None,"first_total",ft,"capacity_over_first",round(ct/ft,4) if ft else None)
print("overall capacity_over_first",round(sum(r[5] for r in sel)/sum(r[4] for r in sel),4))
def pct(vals,q):
 vals=sorted(vals); pos=(len(vals)-1)*q; lo=int(pos); hi=min(lo+1,len(vals)-1); return round(vals[lo]+(vals[hi]-vals[lo])*(pos-lo),4)
for label,lo,hi in (("cap0",0,0),("cap1_3",1,3),("cap_ge4",4,10**9)):
 band=[r for r in sel if lo<=r[5]<=hi]
 print(label,"first_p25",pct([r[4] for r in band],0.25),"first_median",statistics.median(r[4] for r in band),"first_p75",pct([r[4] for r in band],0.75),"first_iqr",round(pct([r[4] for r in band],0.75)-pct([r[4] for r in band],0.25),4),"method linear_interpolation")
print("compare_6212_median_ge4 first 37 capacity 8 vs 1_3 first 23 capacity 2 vs cap0 first 23 capacity 0")
print("note: denominator bands only; no forward return, no threshold selected, no filter adopted")
print("formal_pass=0")
