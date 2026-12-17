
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
latest=[max(y) for y in multi.values()]
print("multi_codes",len(multi),"latest_year_dist",dict(sorted(Counter(latest).items())))
mid=[y for y in latest if 2023<=y<=2024]
print("mid2023_2024 codes",len(mid),"share_of_316",round(len(mid)/len(multi),4),"by_year",dict(sorted(Counter(mid).items())))
ge=sum(1 for y in latest if y>=2025); le=sum(1 for y in latest if y<=2022)
print("compare_6221 ge2025",ge,"le2022",le)
print("reconcile",ge+le+len(mid)==len(multi)==316)
print("note: composition only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
