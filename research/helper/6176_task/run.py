
import gzip,csv,hashlib
from collections import defaultdict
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
single={c:y for c,y in apr.items() if len(y)==1}
multi={c:y for c,y in apr.items() if len(y)>=2}
from collections import Counter
sc=Counter(max(y) for y in single.values()); mc=Counter(max(y) for y in multi.values())
years=sorted(set(sc)|set(mc))
for yr in years:
    print("last_year",yr,"single",sc.get(yr,0),"multi",mc.get(yr,0),"total",sc.get(yr,0)+mc.get(yr,0))
print("sum_single",sum(sc.values()),"expect 758 match",sum(sc.values())==758)
print("sum_multi",sum(mc.values()),"expect 316 match",sum(mc.values())==316)
print("sum_total",sum(sc.values())+sum(mc.values()),"expect 1074 match",sum(sc.values())+sum(mc.values())==1074)
print("single_codes",len(single),"multi_codes",len(multi),"apr_codes",len(apr))
print("note: reconciliation only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
