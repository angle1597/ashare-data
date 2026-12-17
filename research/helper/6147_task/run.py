import re,hashlib
src="/home/hatch/workspace/6132_task/output.txt"
t=open(src).read()
print("input",src,"sha256",hashlib.sha256(open(src,'rb').read()).hexdigest())
rows=[]
for line in t.splitlines():
 m=re.match(r"(\d{4}-\d{2}-\d{2}) nonST \d+ isST_gap 0 limitup_like (\d+) first_board (\d+) capacity_ge10yi (\d+)",line)
 if m: rows.append((m.group(1),int(m.group(2)),int(m.group(3)),int(m.group(4))))
sel=[r for r in rows if r[1]<=100]
print("source_days",len(rows),"excl_broad_gt100_days",len(sel),sel[0][0],sel[-1][0])
for label,cond in (("cap0",lambda c:c==0),("cap1_3",lambda c:1<=c<=3),("cap_ge4",lambda c:c>=4)):
 days=[r for r in sel if cond(r[3])]
 fb=sum(r[2] for r in days); cap=sum(r[3] for r in days); n=len(days)
 print(label,"days",n,"first_board_total",fb,"avg_first_board_per_day",round(fb/n,4) if n else None,"capacity_total",cap,"avg_capacity_per_day",round(cap/n,4) if n else None)
print("overall_avg_first_board_per_day",round(sum(r[2] for r in sel)/len(sel),4),"overall_avg_capacity_per_day",round(sum(r[3] for r in sel)/len(sel),4))
print("note: denominator only; no forward return, no filter adopted")
print("formal_pass=0")
