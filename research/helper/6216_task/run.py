import gzip,csv,hashlib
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
queues={"eq2":{c:y for c,y in multi.items() if len(y)==2},"eq3":{c:y for c,y in multi.items() if len(y)==3},"ge4":{c:y for c,y in multi.items() if len(y)>=4}}
for name,q in queues.items():
 print(name,"codes",len(q),"events",sum(len(y) for y in q.values()),"latest_year_dist",dict(sorted(Counter(max(y) for y in q.values()).items())))
summed=Counter()
for q in queues.values(): summed.update(Counter(max(y) for y in q.values()))
direct=Counter(max(y) for y in multi.values())
print("summed_latest_year_dist",dict(sorted(summed.items())),"total",sum(summed.values()))
print("direct_multi_latest_year_dist",dict(sorted(direct.items())),"total",sum(direct.values()))
print("reconcile_latest_dist",summed==direct,"reconcile_codes",sum(len(q) for q in queues.values())==len(multi)==316)
for y in sorted(direct):
 print("year",y,"eq2",sum(1 for v in queues["eq2"].values() if max(v)==y),"eq3",sum(1 for v in queues["eq3"].values() if max(v)==y),"ge4",sum(1 for v in queues["ge4"].values() if max(v)==y),"sum",summed[y],"direct",direct[y])
print("note: reconciliation only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
