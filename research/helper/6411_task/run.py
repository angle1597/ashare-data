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
for rank,((span,cl),n) in enumerate(ranked,1): print("rank",rank,span,cl,n,round(n/total*100,2))
first,second=ranked[0][1],ranked[1][1]
print("multi_codes",total,"first",first,"second",second,"first_to_second_ratio",round(first/second,4),"second_to_first_ratio",round(second/first,4),"diff_first_minus_second",first-second,"diff_share_pct",round((first-second)/total*100,2))
print("first_to_last8_ratio_6406",round(first/(total-first),4),"last8",total-first)
print("note: composition only, no return, no filter")
print("formal_pass=0")
