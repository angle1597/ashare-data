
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
first=[min(y) for y in multi.values()]
print("multi_codes",len(multi),"first_year_dist",dict(sorted(Counter(first).items())))
le=sum(1 for y in first if y<=2020); ge=sum(1 for y in first if y>=2023); mid=sum(1 for y in first if 2021<=y<=2022)
print("first_le2020",le,"share",round(le/len(multi),4),"by_year",dict(sorted(Counter(y for y in first if y<=2020).items())))
print("first_ge2023",ge,"share",round(ge/len(multi),4),"by_year",dict(sorted(Counter(y for y in first if y>=2023).items())))
print("first_mid2021_2022",mid,"share",round(mid/len(multi),4))
print("reconcile",le+ge+mid==len(multi)==316)
print("note: composition only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
