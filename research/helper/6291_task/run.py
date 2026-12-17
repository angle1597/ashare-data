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
# 跨度3-5年队列
le2={c:y for c,y in allmulti.items() if max(y)-min(y)>=6}
le2_counts=Counter(len(y) for y in le2.values())
c2=le2_counts.get(2,0); c3=le2_counts.get(3,0); cge4=sum(v for k,v in le2_counts.items() if k>=4)
n=len(le2)
print("span_ge6_codes",n,"share_of_multi",round(n/len(allmulti),4) if allmulti else 0)
print("span_ge6_count_dist",dict(sorted(le2_counts.items())))
print("span_ge6_2",c2,"share_of_45",round(c2/n,4) if n else 0)
print("span_ge6_3",c3,"share_of_45",round(c3/n,4) if n else 0)
print("span_ge6_ge4",cge4,"share_of_45",round(cge4/n,4) if n else 0)
print("reconcile_6276_6281",n==45,len(allmulti)==316,round(n/len(allmulti),4)==0.1424)
# 与6281/6286两队列对账: <=2年109 + 3-5年162 + >=6年45 = 316; 件数总盘239/68/9
le2n=sum(1 for y in allmulti.values() if max(y)-min(y)<=2)
ge6n=sum(1 for y in allmulti.values() if max(y)-min(y)>=6)
mid=sum(1 for y in allmulti.values() if 3<=max(y)-min(y)<=5)
print("span_3_5_codes_6286",mid)
print("span_le2_codes_6281",le2n,"span_ge6_codes",ge6n,"sum_three_bands",le2n+mid+ge6n)
print("reconcile_bands",le2n==109,ge6n==45,le2n+mid+ge6n==316)
print("reconcile_total_counts",total_2==239,total_3==68,total_ge4==9,total_2+total_3+total_ge4==316)
print("reconcile_ge6_sum",c2+c3+cge4==n==45)
print("note: composition only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
