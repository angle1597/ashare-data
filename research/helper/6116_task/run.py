import gzip,csv,statistics
from collections import defaultdict,Counter
p="/home/hatch/workspace/18w-work/data/fin_bs.csv.gz"
by=defaultdict(list)
with gzip.open(p,"rt") as f:
 for row in csv.DictReader(f): by[row["code"]].append(row)
events=[]
for code,rs in by.items():
 rs=sorted(rs,key=lambda x:x["pubDate"])
 for a,b in zip(rs,rs[1:]):
  try:
   if float(a["epsTTM"])<0<float(b["epsTTM"]): events.append(b["pubDate"])
  except: pass
print("neg_to_pos_events_total",len(events),"pubDate_range",min(events),max(events))
years=sorted(set(e[:4] for e in events))
apr=[];mar=[]
for y in years:
 a=sum(1 for e in events if e[:4]==y and e[5:7]=="04")
 m=sum(1 for e in events if e[:4]==y and e[5:7]=="03")
 t=sum(1 for e in events if e[:4]==y)
 apr.append(a);mar.append(m)
 print("year",y,"apr",a,"mar",m,"year_total",t,"apr_share",round(a/t,4) if t else None)
full=[(y,a,m) for y,a,m in zip(years,apr,mar) if "2019"<=y<="2025"]
print("full_years_2019_2025 apr_median/min/max",statistics.median([a for _,a,_ in full]),min(a for _,a,_ in full),max(a for _,a,_ in full))
print("full_years_2019_2025 mar_median/min/max",statistics.median([m for _,_,m in full]),min(m for _,_,m in full),max(m for _,_,m in full))
print("note: 2026 apr/mar are observed past windows; 2027-04 expectation is order-of-magnitude only, low-cold gate not applied, no return computed")
print("formal_pass=0")
