import gzip,csv,statistics
from collections import defaultdict,Counter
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
for label,sel in (("single",{c:y for c,y in apr.items() if len(y)==1}),("multi",{c:y for c,y in apr.items() if len(y)>=2})):
 last=[max(y) for y in sel.values()]
 dist=sorted(Counter(last).items())
 print(label,"codes",len(sel),"last_year_dist",dist)
 print(label,"last_median",statistics.median(last),"last_ge2024_share",round(sum(1 for y in last if y>=2024)/len(last),4),"last_le2022_share",round(sum(1 for y in last if y<=2022)/len(last),4))
print("note: composition only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
