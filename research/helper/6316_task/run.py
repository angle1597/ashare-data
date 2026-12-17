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
sub={c:y for c,y in multi.items() if max(y)-min(y)<=2}
cnt=Counter(len(y) for y in sub.values())
c2=cnt.get(2,0); c3=cnt.get(3,0); cge4=sum(v for k,v in cnt.items() if k>=4); n=len(sub)
print("multi_codes",len(multi),"span_le2_codes",n)
print("row_counts 2",c2,"3",c3,"ge4",cge4,"row_sum",c2+c3+cge4)
print("row_shares_pct 2",round(c2/n*100,2),"3",round(c3/n*100,2),"ge4",round(cge4/n*100,2),"sum",round((c2+c3+cge4)/n*100,2))
print("reconcile_6311_ge4_col_shares span_le2/3_5/ge6 0.00/55.56/44.44 of ge4_total 9; this row ge4",cge4)
print("reconcile_totals",n==109,c2+c3+cge4==109,len(multi)==316)
print("note: composition only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
