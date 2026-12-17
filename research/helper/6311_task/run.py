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
bands=[("span_le2",lambda sp:sp<=2),("span_3_5",lambda sp:3<=sp<=5),("span_ge6",lambda sp:sp>=6)]
matrix={}
for label,fn in bands:
 sub={c:y for c,y in allmulti.items() if fn(max(y)-min(y))}
 cnt=Counter(len(y) for y in sub.values())
 c2=cnt.get(2,0); c3=cnt.get(3,0); cge4=sum(v for k,v in cnt.items() if k>=4)
 matrix[label]=(len(sub),c2,c3,cge4)
 print(label,"codes",len(sub),"2",c2,"3",c3,"ge4",cge4,"row_sum",c2+c3+cge4)
col2=sum(v[1] for v in matrix.values()); col3=sum(v[2] for v in matrix.values()); colge4=sum(v[3] for v in matrix.values())
print("col_totals 2",col2,"3",col3,"ge4",colge4,"grand",col2+col3+colge4)
print("reconcile_cols_vs_total",col2==total_2==239,col3==total_3==68,colge4==total_ge4==9)
print("reconcile_rows",matrix["span_le2"][0]==109,matrix["span_3_5"][0]==162,matrix["span_ge6"][0]==45,sum(v[0] for v in matrix.values())==316)
for label in ("span_le2","span_3_5","span_ge6"):
    print(label,"ge4_count",matrix[label][3],"share_of_total_ge4_9",round(matrix[label][3]/total_ge4,4) if total_ge4 else None,"three_share_6306",round(matrix[label][2]/total_3,4) if total_3 else None)
print("ge4_share_sum",round(sum(matrix[l][3] for l in matrix)/total_ge4,4) if total_ge4 else None,"reconcile_ge4_total",sum(matrix[l][3] for l in matrix)==total_ge4==9)
print("note: composition only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
