import re
from pathlib import Path
src=Path.home()/"workspace/6112_task/output.txt"
rows=[]
for line in src.read_text().splitlines():
 m=re.match(r"(\d{4}-\d{2}-\d{2}) nonST (\d+) isST_gap (\d+) limitup_like (\d+) first_board (\d+) capacity_ge10yi (\d+)",line)
 if m: rows.append((m.group(1),int(m.group(4)),int(m.group(5)),int(m.group(6))))
kept=[r for r in rows if r[1]<=100]
print("source_days",len(rows),"excl_broad_days",len(kept),kept[0][0],kept[-1][0])
for label,sel in (("cap_ge4",[r for r in kept if r[3]>=4]),("cap_1_3",[r for r in kept if 1<=r[3]<=3]),("cap_0",[r for r in kept if r[3]==0])):
 fb=sum(r[2] for r in sel); cap=sum(r[3] for r in sel)
 print(label,"days",len(sel),"first_board_total",fb,"capacity_total",cap,"cap_share_of_first",round(cap/fb,4) if fb else None,"first_per_day",round(fb/len(sel),2) if sel else None)
fb=sum(r[2] for r in kept); cap=sum(r[3] for r in kept)
print("all_kept","days",len(kept),"first_board_total",fb,"capacity_total",cap,"cap_share_of_first",round(cap/fb,4))
print("note: denominator only, threshold >100 pre-stated in 6117; no forward return, no filter adopted")
print("formal_pass=0")
