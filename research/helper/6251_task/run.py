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
print("multi_codes",len(multi),"span_median_all",statistics.median(spans),"span_mean_all",round(statistics.mean(spans),4))
total=0
for label,pred in [("count2",lambda n:n==2),("count3",lambda n:n==3),("count_ge4",lambda n:n>=4)]:
 ss=[max(y)-min(y) for y in multi.values() if pred(len(y))]; total+=len(ss)
 print(label,"codes",len(ss),"share",round(len(ss)/len(multi),4),"span_median",statistics.median(ss),"span_mean",round(statistics.mean(ss),4),"span_min",min(ss),"span_max",max(ss))
print("reconcile",total==len(multi)==316)
print("note: composition only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
