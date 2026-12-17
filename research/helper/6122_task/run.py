import statistics,re
from pathlib import Path
src=Path.home()/"workspace/6112_task/output.txt"
rows=[]
for line in src.read_text().splitlines():
 m=re.match(r"(\d{4}-\d{2}-\d{2}) nonST (\d+) isST_gap (\d+) limitup_like (\d+) first_board (\d+) capacity_ge10yi (\d+)",line)
 if m: rows.append((m.group(1),int(m.group(4)),int(m.group(5)),int(m.group(6))))
kept=[r for r in rows if r[1]<=100]
print("source_days",len(rows),"excl_broad_days",len(kept),kept[0][0],kept[-1][0])
for r in kept: print(r[0],"limitup_like",r[1],"first_board",r[2],"capacity_ge10yi",r[3])
cap=[r[3] for r in kept]; total=sum(cap)
for label,sel in (("cap_0",[c for c in cap if c==0]),("cap_1_3",[c for c in cap if 1<=c<=3]),("cap_ge4",[c for c in cap if c>=4])):
 print(label,"days",len(sel),"day_share",round(len(sel)/len(kept),4),"capacity_sum",sum(sel),"capacity_share",round(sum(sel)/total,4) if total else None)
srt=sorted(cap,reverse=True)
for k in (1,3,5):
 print(f"top{k}_days_capacity",sum(srt[:k]),"share",round(sum(srt[:k])/total,4))
print("capacity_total",total,"median",statistics.median(cap),"min",min(cap),"max",max(cap))
print("note: denominator concentration only, threshold >100 pre-stated in 6117; no forward return, no filter adopted")
print("formal_pass=0")
