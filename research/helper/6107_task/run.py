import gzip,csv,statistics
from collections import defaultdict,deque
# Denominator only. PIT-complete day 2026-12-08 (isST complete; gap starts 12-09).
# Operational definition (6102 prereg was generic; stated here, no filter adopted):
# limit-up-like = close/prev_close-1>=9.8% and close>=high*0.999 (main board 10% seal proxy)
# first board = limit-up-like today and none in prior 5 trading days (same code)
# capacity = amount (yuan) thresholds printed at 5/10/20 yi for scale, none selected.
BASE="2026-12-08"
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
hist=defaultdict(lambda:deque(maxlen=6)); rows={}
with gzip.open(p,"rt") as f:
 for r in csv.DictReader(f):
  if r["date"]>BASE: continue
  hist[r["code"]].append(r)
  if r["date"]==BASE: rows[r["code"]]=r
def lu(r):
 try: return float(r["close"])/float(r["prev_close"])-1>=0.098 and float(r["close"])>=float(r["high"])*0.999
 except: return False
print("baseline",BASE,"rows",len(rows))
pool=[c for c,r in rows.items() if r["isST"].strip() in ("0","0.0")]
print("funnel nonST_PIT =",len(pool),"isST_gap =",sum(1 for r in rows.values() if r["isST"].strip()==""))
lus=[c for c in pool if lu(rows[c])]; print("funnel limitup_like =",len(lus))
first=[c for c in lus if len(hist[c])>=6 and not any(lu(x) for x in list(hist[c])[:-1][-5:])]
print("funnel first_board_no_lu_prior5d =",len(first))
for th in (5e8,1e9,2e9):
 n=sum(1 for c in first if rows[c]["amount"] and float(rows[c]["amount"])>=th)
 print(f"funnel capacity_amount>={th/1e8:.0f}yi =",n)
amts=sorted(float(rows[c]["amount"]) for c in first if rows[c]["amount"])
print("first_board_amount_missing",len(first)-len(amts),"median_yi",round(statistics.median(amts)/1e8,4) if amts else None,"max_yi",round(amts[-1]/1e8,4) if amts else None)
print("top_capacity_first_boards",[(c,round(float(rows[c]["amount"])/1e8,2)) for c in sorted(first,key=lambda c:-float(rows[c]["amount"] or 0))[:10]])
print("note: denominator only; no forward return, no threshold selected, no filter adopted; seal is close/high proxy, intraday seal time unverified")
print("formal_pass=0")
