import statistics,re
from pathlib import Path
src=Path.home()/"workspace/6112_task/output.txt"
rows=[]
for line in src.read_text().splitlines():
 m=re.match(r"(\d{4}-\d{2}-\d{2}) nonST (\d+) isST_gap (\d+) limitup_like (\d+) first_board (\d+) capacity_ge10yi (\d+)",line)
 if m: rows.append((m.group(1),int(m.group(4)),int(m.group(5)),int(m.group(6))))
print("source_days",len(rows),rows[0][0],rows[-1][0])
kept=[r for r in rows if r[1]<=100]; dropped=[r for r in rows if r[1]>100]
for r in dropped: print("dropped_broad_rally",r[0],"limitup_like",r[1],"first_board",r[2],"capacity_ge10yi",r[3])
for label,rs in (("all20",rows),("excl_broad",kept)):
 fb=[r[2] for r in rs];cap=[r[3] for r in rs]
 print(label,"days",len(rs),"first_board median/min/max",statistics.median(fb),min(fb),max(fb),"capacity_ge10yi median/min/max",statistics.median(cap),min(cap),max(cap),"capacity_total",sum(cap),"first_total",sum(fb))
print("note: denominator only, threshold >100 pre-stated in 6117 task text; no forward return, no filter adopted")
print("formal_pass=0")
