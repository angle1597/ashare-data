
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
single={c:y for c,y in apr.items() if len(y)==1}
multi={c:y for c,y in apr.items() if len(y)>=2}
for yr in ('<=2019',2020):
 s=sum(1 for y in single.values() if (max(y)<=2019 if yr=='<=2019' else max(y)==yr))
 m=sum(1 for y in multi.values() if (max(y)<=2019 if yr=='<=2019' else max(y)==yr))
 print(f"last{yr} single",s,"share_of_single",round(s/len(single),4),"multi",m,"share_of_multi",round(m/len(multi),4),"total",s+m,"single_share_of_cohort",round(s/(s+m),4) if s+m else None,"multi_share",round(m/(s+m),4) if s+m else None)
print("single_codes",len(single),"multi_codes",len(multi))
print("note: composition only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
