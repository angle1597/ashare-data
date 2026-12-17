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
   if float(a["epsTTM"])<0<float(b["epsTTM"]): events.append((code,b["pubDate"]))
  except: pass
apr=[e for e in events if e[1][5:7]=="04"]
cnt=Counter(c for c,_ in apr)
codes=len(cnt); total=len(apr)
dist=Counter(cnt.values())
for k in sorted(dist):
 print(f"apr_events_per_code {k} codes {dist[k]} code_share {dist[k]/codes:.4f} events {dist[k]*k} event_share {dist[k]*k/total:.4f}")
single=dist.get(1,0); multi=codes-single
print("apr_events_total",total,"apr_codes_total",codes)
print("single_code",single,"single_code_share",round(single/codes,4),"single_events",single,"single_event_share",round(single/total,4))
print("multi_code",multi,"multi_code_share",round(multi/codes,4),"multi_events",total-single,"multi_event_share",round((total-single)/total,4))
print("max_apr_events_one_code",max(cnt.values()))
# per-year repeat within same April? (same code twice same April)
ya=Counter((c,d[:4]) for c,d in apr)
print("same_code_same_april_gt1",sum(1 for v in ya.values() if v>1))
print("note: composition only, low-cold gate not applied, no return computed; repeat neg-to-pos may signal earnings volatility, unverified as filter")
print("formal_pass=0")
