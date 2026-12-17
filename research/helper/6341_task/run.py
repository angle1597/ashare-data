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
cells=[]
for i,label in enumerate(["span_le2","span_3_5","span_ge6"]):
 shares=[round(matrix[i][j]/total*100,2) for j in range(3)]
 cells+=shares
 print(label,"cell_share_of_total316_pct_2_3_ge4",shares,"row_cell_sum",round(sum(shares),2))
print("multi_codes",total,"nine_cell_share_sum",round(sum(cells),2),"col_totals",[sum(matrix[i][j] for i in range(3)) for j in range(3)])
print("note: composition/reconciliation only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
