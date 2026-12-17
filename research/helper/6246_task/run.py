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
multi={c:sorted(y) for c,y in apr.items() if len(y)>=2}
spans=[max(y)-min(y) for y in multi.values()]
print("multi_codes",len(multi),"span_dist_years",dict(sorted(Counter(spans).items())))
print("span_median",statistics.median(spans),"mean",round(statistics.mean(spans),4),"min",min(spans),"max",max(spans))
for lo,hi,label in [(0,0,"span0"),(1,2,"span1_2"),(3,5,"span3_5"),(6,99,"span_ge6")]:
 n=sum(1 for s in spans if lo<=s<=hi); print(label,n,"share",round(n/len(spans),4))
print("reconcile",sum(Counter(spans).values())==len(multi)==316)
print("note: composition only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
