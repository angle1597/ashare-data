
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
ge4={c:sorted(y) for c,y in apr.items() if len(y)==2}
print("eq2_codes",len(ge4),"eq2_events",sum(len(y) for y in ge4.values()))
allyears=[y for ys in ge4.values() for y in ys]
print("event_year_dist",dict(sorted(Counter(allyears).items())))
print("latest_year_dist",dict(sorted(Counter(max(y) for y in ge4.values()).items())))
print("first_year_dist",dict(sorted(Counter(min(y) for y in ge4.values()).items())))
for c in sorted(ge4): print("code",c,"years",ge4[c],"latest",max(ge4[c]))
print("reconcile vs 6196 eq2 239 codes/478 events",len(ge4)==239,sum(len(y) for y in ge4.values())==478)
print("compare_6206_eq3_latest {2022: 4, 2023: 8, 2024: 12, 2025: 18, 2026: 26} codes 68")
print("note: composition only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
