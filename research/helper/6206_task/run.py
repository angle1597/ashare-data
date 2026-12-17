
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
ge4={c:sorted(y) for c,y in apr.items() if len(y)==3}
print("eq3_codes",len(ge4),"eq3_events",sum(len(y) for y in ge4.values()))
allyears=[y for ys in ge4.values() for y in ys]
print("event_year_dist",dict(sorted(Counter(allyears).items())))
print("latest_year_dist",dict(sorted(Counter(max(y) for y in ge4.values()).items())))
print("first_year_dist",dict(sorted(Counter(min(y) for y in ge4.values()).items())))
for c in sorted(ge4): print("code",c,"years",ge4[c],"latest",max(ge4[c]))
print("reconcile vs 6196 eq3 68 codes/204 events",len(ge4)==68,sum(len(y) for y in ge4.values())==204)
print("compare_6201_ge4_latest {2023: 1, 2024: 1, 2025: 3, 2026: 4} codes 9")
print("note: composition only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
