import gzip,csv
from collections import defaultdict
p="/home/hatch/workspace/18w-work/data/fin_bs.csv.gz"
rows=[]
with gzip.open(p,"rt") as f:
 r=csv.DictReader(f); print("fields",r.fieldnames)
 for row in r: rows.append(row)
mx=max(x["pubDate"] for x in rows)
new=[x for x in rows if x["pubDate"]>"2026-11-02"]
print("fin_bs_rows",len(rows),"pubDate_max",mx,"codes",len(set(x["code"] for x in rows)))
print("prereq1_new_pubDate_gt_2026-11-02",len(new),"-> NOT MET" if not new else "-> check window")
# neg-to-pos among new disclosures only (none expected)
by=defaultdict(list)
for x in rows: by[x["code"]].append(x)
cand=0
for x in new:
 prev=[y for y in by[x["code"]] if y["pubDate"]<x["pubDate"]]
 if prev:
  last=max(prev,key=lambda y:y["pubDate"])
  try:
   if float(last["epsTTM"])<0<float(x["epsTTM"]): cand+=1
  except: pass
print("prereq2_neg_to_pos_among_new",cand)
print("prereq3_lowcold_PIT: isST gap blocks (see 6108)")
print("verdict HOLD 0/30, do not backfill")
print("formal_pass=0")
