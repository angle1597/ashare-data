import re,statistics
t=open("/home/hatch/workspace/6132_task/output.txt").read()
rows=[]
for line in t.splitlines():
 m=re.match(r"(\d{4}-\d{2}-\d{2}) nonST \d+ isST_gap 0 limitup_like (\d+) first_board (\d+) capacity_ge10yi (\d+)",line)
 if m: rows.append((m.group(1),int(m.group(2)),int(m.group(3)),int(m.group(4))))
sel=[r for r in rows if r[1]<=100]
print("source_days",len(rows),"excl_broad_gt100_days",len(sel),sel[0][0],sel[-1][0])
total=sum(r[3] for r in sel)
for label,cond in (("cap0",lambda c:c==0),("cap1_3",lambda c:1<=c<=3),("cap_ge4",lambda c:c>=4)):
 days=[r for r in sel if cond(r[3])]
 print(label,"days",len(days),"day_share",round(len(days)/len(sel),4),"capacity_total",sum(r[3] for r in days),"capacity_share",round(sum(r[3] for r in days)/total,4) if total else None,"first_board_total",sum(r[2] for r in days))
print("capacity_total_56d",total,"median_per_day",statistics.median([r[3] for r in sel]))
print("note: denominator only; no forward return, no filter adopted")
print("formal_pass=0")
