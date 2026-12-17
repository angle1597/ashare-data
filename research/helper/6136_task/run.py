import gzip,csv
from collections import defaultdict
p="/home/hatch/workspace/18w-work/data/fin_bs.csv.gz"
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
s26=sum(1 for y in single.values() if max(y)==2026)
m26=sum(1 for y in multi.values() if max(y)==2026)
print("single_codes",len(single),"last2026",s26,"share_of_single",round(s26/len(single),4))
print("multi_codes",len(multi),"last2026",m26,"share_of_multi",round(m26/len(multi),4))
print("last2026_total",s26+m26,"single_share_of_2026cohort",round(s26/(s26+m26),4),"multi_share",round(m26/(s26+m26),4))
print("note: composition only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
