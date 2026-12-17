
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
three={c:sorted(y) for c,y in apr.items() if len(y)>=4}
spans=[max(y)-min(y) for y in three.values()]
dist=Counter(spans)
print("count_ge4_codes",len(three),"span_median",statistics.median(spans),"span_mean",round(statistics.mean(spans),4))
for s in sorted(dist): print("span",s,"codes",dist[s],"share",round(dist[s]/len(three),4))
le4=sum(v for s,v in dist.items() if s<=4); s5=dist.get(5,0); ge6=sum(v for s,v in dist.items() if s>=6)
print("span_le4",le4,"share",round(le4/len(three),4),"span_5",s5,"share",round(s5/len(three),4),"span_ge6",ge6,"share",round(ge6/len(three),4))
print("events_per_code",sorted((len(y),max(y)-min(y)) for y in three.values()))
print("reconcile",sum(dist.values())==len(three)==9,le4+s5+ge6==9)
print("note: composition only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
