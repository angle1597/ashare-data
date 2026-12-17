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
multi={c:sorted(y) for c,y in apr.items() if len(y)>=2}
gaps=[]; last_age=[]
for c,ys in multi.items():
 gaps += [b-a for a,b in zip(ys,ys[1:])]
 last_age.append(2026-ys[-1])
print("apr_codes",len(apr),"multi_codes",len(multi),"adjacent_pairs",len(gaps))
print("gap_years_dist",sorted(Counter(gaps).items()))
print("gap_median",statistics.median(gaps),"gap_mean",round(statistics.mean(gaps),4),"gap_1yr_share",round(sum(1 for g in gaps if g==1)/len(gaps),4))
print("last_age_dist_2026_minus_last",sorted(Counter(last_age).items()))
print("last_age_median",statistics.median(last_age),"last_within_3yr_share",round(sum(1 for a in last_age if a<=3)/len(last_age),4))
print("note: composition only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
