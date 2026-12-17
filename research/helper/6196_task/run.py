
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
  except: pass
multi={c:len(y) for c,y in apr.items() if len(y)>=2}
tot_codes=len(multi); tot_events=sum(multi.values())
for label,sel in (("events2",[c for c,n in multi.items() if n==2]),("events3",[c for c,n in multi.items() if n==3]),("events_ge4",[c for c,n in multi.items() if n>=4])):
 ev=sum(multi[c] for c in sel)
 print(label,"codes",len(sel),f"{len(sel)/tot_codes:.4%}","events",ev,f"{ev/tot_events:.4%}")
print("multi_codes",tot_codes,"multi_events",tot_events,"max_events_per_code",max(multi.values()),"dist",dict(sorted(Counter(multi.values()).items())))
print("reconcile codes/events vs 6191 multi 316/718",tot_codes==316,tot_events==718)
print("note: composition only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
