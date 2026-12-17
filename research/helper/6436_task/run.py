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
labels=[("span_le2","2"),("span_le2","3"),("span_le2","ge4"),("span_3_5","2"),("span_3_5","3"),("span_3_5","ge4"),("span_ge6","2"),("span_ge6","3"),("span_ge6","ge4")]
flat=[(labels[i*3+j],matrix[i][j]) for i in range(3) for j in range(3)]
ranked=sorted(flat,key=lambda x:-x[1])
cum=0
for rank,((span,cnt_label),n) in enumerate(ranked,1):
 cum+=n
 print("rank",rank,span,"count_band",cnt_label,"codes",n,"share_of_total316_pct",round(n/total*100,2),"cum_codes",cum,"cum_share_pct",round(cum/total*100,2))
print("top3_cum_codes_6346",sum(n for _,n in ranked[:3]),"top3_cum_share_pct_6346",round(sum(n for _,n in ranked[:3])/total*100,2))
print("top5_cum_codes_6351",sum(n for _,n in ranked[:5]),"top5_cum_share_pct_6351",round(sum(n for _,n in ranked[:5])/total*100,2))
print("top7_cum_codes",sum(n for _,n in ranked[:7]),"top7_cum_share_pct",round(sum(n for _,n in ranked[:7])/total*100,2),"rank6_7_added_codes",sum(n for _,n in ranked[5:7]))
print("last5_codes",sum(n for _,n in ranked[-5:]),"last5_share_pct",round(sum(n for _,n in ranked[-5:])/total*100,2),"last5_cells",[(s,c,n) for (s,c),n in ranked[-5:]])
print("last4_codes_6371",sum(n for _,n in ranked[-4:]),"last4_share_pct",round(sum(n for _,n in ranked[-4:])/total*100,2),"last4_cells",[(s,c,n) for (s,c),n in ranked[-4:]])
print("last3_codes_6366",sum(n for _,n in ranked[-3:]),"last3_share_pct_6366",round(sum(n for _,n in ranked[-3:])/total*100,2))
print("last6_codes",sum(n for _,n in ranked[-6:]),"last6_share_pct",round(sum(n for _,n in ranked[-6:])/total*100,2),"last6_cells",[(s,c,n) for (s,c),n in ranked[-6:]])
print("last5_codes_6376",sum(n for _,n in ranked[-5:]),"last5_share_pct_6376",round(sum(n for _,n in ranked[-5:])/total*100,2))
print("last7_codes",sum(n for _,n in ranked[-7:]),"last7_share_pct",round(sum(n for _,n in ranked[-7:])/total*100,2),"last7_cells",[(s,c,n) for (s,c),n in ranked[-7:]])
print("last6_codes_6381",sum(n for _,n in ranked[-6:]),"last6_share_pct_6381",round(sum(n for _,n in ranked[-6:])/total*100,2))
first=ranked[0][1]; rest=sum(n for _,n in ranked[1:])
print("first_cell_codes",first,"first_share_pct",round(first/total*100,2),"last8_codes",rest,"last8_share_pct",round(rest/total*100,2),"first_to_last8_ratio",round(first/rest,4),"last8_to_first_ratio",round(rest/first,4),"diff_last8_minus_first_6401",rest-first,"diff_share_pct_6401",round((rest-first)/total*100,2),"sum_check",first+rest)
sixth=ranked[5][1]; seventh=ranked[6][1]
print("first_cell_codes",first,"seventh_cell_codes",seventh,"first_to_seventh_ratio",round(first/seventh,4),"seventh_to_first_ratio",round(seventh/first,4),"diff_first_minus_seventh",first-seventh,"diff_share_pct",round((first-seventh)/total*100,2),"first_to_sixth_ratio_6431",round(first/sixth,4),"sixth_cell_codes",sixth)
print("note: composition/reconciliation only, low-cold gate not applied, no return computed, no filter adopted")
print("formal_pass=0")
