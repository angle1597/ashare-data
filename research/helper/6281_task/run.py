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

allmulti={c:sorted(y) for c,y in apr.items() if len(y)>=2}
# 件数总盘对账
total_counts=Counter(len(y) for y in allmulti.values())
total_2=total_counts.get(2,0); total_3=total_counts.get(3,0); total_ge4=sum(v for k,v in total_counts.items() if k>=4)
print("multi_codes",len(allmulti),"count_dist",dict(sorted(total_counts.items())))
print("total_2",total_2,"total_3",total_3,"total_ge4",total_ge4,"sum",total_2+total_3+total_ge4)
# 跨度<=2年队列
le2={c:y for c,y in allmulti.items() if max(y)-min(y)<=2}
le2_counts=Counter(len(y) for y in le2.values())
c2=le2_counts.get(2,0); c3=le2_counts.get(3,0); cge4=sum(v for k,v in le2_counts.items() if k>=4)
n=len(le2)
print("span_le2_codes",n,"share_of_multi",round(n/len(allmulti),4) if allmulti else 0)
print("span_le2_count_dist",dict(sorted(le2_counts.items())))
print("span_le2_2",c2,"share_of_109",round(c2/n,4) if n else 0)
print("span_le2_3",c3,"share_of_109",round(c3/n,4) if n else 0)
print("span_le2_ge4",cge4,"share_of_109",round(cge4/n,4) if n else 0)
print("reconcile_6276",n==109,len(allmulti)==316,round(n/len(allmulti),4)==0.3449)
print("reconcile_total_counts",total_2==239,total_3==68,total_ge4==9,total_2+total_3+total_ge4==316)
print("reconcile_le2_sum",c2+c3+cge4==n==109)
print("note: composition only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
