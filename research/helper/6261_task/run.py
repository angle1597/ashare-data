
import gzip,csv,hashlib,statistics
from collections import defaultdict,Counter
p="/home/hatch/workspace/18w-work/data/fin_bs.csv.gz"
print("input",p,"sha256",hashlib.sha256(open(p,'rb').read()).hexdigest())
by=defaultdict(list)
with gzip.open(p,"rt") as f:
 for row in csv.DictReader(f): by[row["code"]].append(row)
apr=defaultdict(list)
for code,rs in by.items():
 rs=sorted(rs,key=lambda x:x["pubDate"])
 for a,b in zip(rs,rs[1:]):
  try:
   if float(a["epsTTM"])<0<float(b["epsTTM"]) and b["pubDate"][5:7]=="04": apr[code].append(int(b["pubDate"][:4]))
  except Exception: pass
three={c:sorted(y) for c,y in apr.items() if len(y)==3}
spans=[max(y)-min(y) for y in three.values()]
dist=Counter(spans)
print("count3_codes",len(three),"span_median",statistics.median(spans),"span_mean",round(statistics.mean(spans),4))
for s in sorted(dist): print("span",s,"codes",dist[s],"share",round(dist[s]/len(three),4))
le2=sum(v for s,v in dist.items() if s<=4); ge5=sum(v for s,v in dist.items() if s>=6); mid=len(three)-le2-ge5
print("span_le4",le2,"share",round(le2/len(three),4),"span_5",mid,"share",round(mid/len(three),4),"span_ge6",ge5,"share",round(ge5/len(three),4))
print("reconcile",sum(dist.values())==len(three)==68,le2+mid+ge5==68)
print("note: composition only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
