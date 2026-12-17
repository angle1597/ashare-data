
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

allmulti={c:sorted(y) for c,y in apr.items() if len(y)>=2}
spans=[max(y)-min(y) for y in allmulti.values()]
from collections import Counter
dist=Counter(spans)
le2=sum(1 for s in spans if s<=2); ge6=sum(1 for s in spans if s>=6); mid=len(spans)-le2-ge6
print("multi_codes",len(allmulti),"span_dist",dict(sorted(dist.items())))
print("span_le2",le2,"share",round(le2/len(spans),4))
print("span_3_5",mid,"share",round(mid/len(spans),4))
print("span_ge6",ge6,"share",round(ge6/len(spans),4))
print("reconcile_6271",dict(sorted(dist.items()))=={1:24,2:85,3:60,4:53,5:49,6:37,7:8},le2+mid+ge6==len(spans)==316)
print("note: composition only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
