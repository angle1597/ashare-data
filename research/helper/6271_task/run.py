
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
queues={}
for label,pred in (("count2",lambda n:n==2),("count3",lambda n:n==3),("count_ge4",lambda n:n>=4)):
 queues[label]={c:sorted(y) for c,y in apr.items() if pred(len(y))}
allmulti={c:sorted(y) for c,y in apr.items() if len(y)>=2}
def spandist(q): return Counter(max(y)-min(y) for y in q.values())
total=spandist(allmulti); summed=Counter()
for label,q in queues.items():
 d=spandist(q); summed.update(d)
 print(label,"codes",len(q),"span_dist",dict(sorted(d.items())))
print("multi316_codes",len(allmulti),"span_dist",dict(sorted(total.items())),"span_median",statistics.median([max(y)-min(y) for y in allmulti.values()]))
print("summed_dist",dict(sorted(summed.items())))
print("reconcile",summed==total,sum(len(q) for q in queues.values())==len(allmulti)==316)
print("note: composition only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
