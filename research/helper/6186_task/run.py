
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
single={c:max(y) for c,y in apr.items() if len(y)==1}
multi={c:max(y) for c,y in apr.items() if len(y)>=2}
for label,pred in (("ge2025",lambda y:y>=2025),("le2022",lambda y:y<=2022),("2023_2024",lambda y:2023<=y<=2024)):
 s=sum(1 for y in single.values() if pred(y)); m=sum(1 for y in multi.values() if pred(y))
 print(label,"single",s,f"{s/len(single):.4%}","multi",m,f"{m/len(multi):.4%}","total",s+m,f"{(s+m)/len(apr):.4%}","single_share_in_band",f"{s/(s+m):.4%}" if s+m else None)
print("totals single",len(single),"multi",len(multi),"apr_codes",len(apr))
print("reconcile ge2025+2023_2024+le2022 single",203+197+358,"multi",166+98+52)
print("note: cumulative composition only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
