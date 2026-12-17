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
top7=sum(n for _,n in ranked[:7]); last2=ranked[-2:]; last3=ranked[-3:]
print("top7_cum_codes_6356",top7,"top7_cum_share_pct_6356",round(top7/total*100,2))
print("last2_cells",[(s,c,n,round(n/total*100,2)) for (s,c),n in last2],"last2_codes",sum(n for _,n in last2),"last2_share_of_total316_pct",round(sum(n for _,n in last2)/total*100,2))
print("top7_plus_last2_codes",top7+sum(n for _,n in last2),"multi_codes",total)
print("last3_cells",[(s,c,n,round(n/total*100,2)) for (s,c),n in last3],"last3_codes",sum(n for _,n in last3),"last3_share_of_total316_pct",round(sum(n for _,n in last3)/total*100,2),"last2_codes_6361",sum(n for _,n in last2),"last2_share_pct_6361",round(sum(n for _,n in last2)/total*100,2))
print("note: composition/reconciliation only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
