import gzip,csv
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
bymonth=Counter(e[5:7] for e in events)
for m in sorted(bymonth): print("month",m,"events",bymonth[m],"share",round(bymonth[m]/len(events),4))
byyear=Counter(e[:4] for e in events)
for y in sorted(byyear): print("year",y,"events",byyear[y])
q1=sum(v for m,v in bymonth.items() if m in ("01","02","03"))
print("Q1_jan_mar_events",q1,"share",round(q1/len(events),4))
print("note: distribution only; no return computed; epsTTM neg-to-pos here is raw sign change, 548 low-cold gate not applied")
print("formal_pass=0")
