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
bands=[("span_le2",lambda s:s<=2),("span_3_5",lambda s:3<=s<=5),("span_ge6",lambda s:s>=6)]
matrix=[]
for label,fn in bands:
 sub={c:y for c,y in multi.items() if fn(max(y)-min(y))}
 cnt=Counter(len(y) for y in sub.values())
 c=[cnt.get(2,0),cnt.get(3,0),sum(v for k,v in cnt.items() if k>=4)]
 matrix.append(c); print(label,"codes",len(sub),"counts_2_3_ge4",c)
total=len(multi)
labels=[("span_le2","2"),("span_le2","3"),("span_le2","ge4"),("span_3_5","2"),("span_3_5","3"),("span_3_5","ge4"),("span_ge6","2"),("span_ge6","3"),("span_ge6","ge4")]
flat=[(labels[i*3+j],matrix[i][j]) for i in range(3) for j in range(3)]
ranked=sorted(flat,key=lambda x:-x[1])
cum=0
for rank,((span,cnt_label),n) in enumerate(ranked,1):
 cum+=n
 print("rank",rank,span,"count_band",cnt_label,"codes",n,"share_of_total316_pct",round(n/total*100,2),"cum_codes",cum,"cum_share_pct",round(cum/total*100,2))
first=ranked[0][1]; eighth=ranked[7][1]; ninth=ranked[8][1]
print("first_cell_codes",first,"ninth_cell_codes",ninth,"diff_first_minus_ninth",first-ninth,"diff_share_pct",round((first-ninth)/total*100,2),"first_to_ninth_ratio","undefined_division_by_zero" if ninth==0 else round(first/ninth,4),"ninth_to_first_ratio",round(ninth/first,4),"first_to_eighth_ratio_6441",round(first/eighth,4),"eighth_cell_codes",eighth,"multi_codes",total)
print("note: composition/reconciliation only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
