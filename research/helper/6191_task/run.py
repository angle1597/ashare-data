
import gzip,csv,hashlib
from collections import defaultdict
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
  except: pass
single=[c for c,y in apr.items() if len(y)==1]; multi=[c for c,y in apr.items() if len(y)>=2]
se=sum(len(apr[c]) for c in single); me=sum(len(apr[c]) for c in multi); tot=se+me
print("apr_events_total",tot,"apr_codes",len(apr))
print("single_codes",len(single),"single_events",se,f"{se/tot:.4%}")
print("multi_codes",len(multi),"multi_events",me,f"{me/tot:.4%}","avg_events_per_multi_code",round(me/len(multi),4))
print("reconcile single+multi events",se+me,"codes",len(single)+len(multi))
print("note: event composition only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
