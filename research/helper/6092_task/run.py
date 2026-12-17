import gzip, csv
from collections import defaultdict, deque
path="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
BASE="2026-12-03"  # latest top20 period baseline (6087: fifth period 2026-12-17, baseline 12-03)
# stream, keep last 61 closes per code up to BASE, plus BASE row fields
hist=defaultdict(lambda: deque(maxlen=61))
base_row={}
dates=set()
with gzip.open(path,'rt',encoding='utf-8') as f:
    r=csv.DictReader(f)
    for row in r:
        d=row['date']
        if d>BASE: continue
        try: c=float(row['close'])
        except: continue
        hist[row['code']].append((d,c))
        if d==BASE:
            base_row[row['code']]=row; dates.add(d)
print("baseline",BASE,"codes_with_row",len(base_row))
funnel=[]
pool=list(base_row.keys()); funnel.append(("主板宇宙当日有行",len(pool)))
# history >=61 (60d window + 20d lookback covered; require 61 closes incl baseline)
pool=[c for c in pool if len(hist[c])>=61]; funnel.append(("历史>=61日收盘",len(pool)))
# non-ST point-in-time at baseline (isST field; empty=fail-closed exclude, count separately)
empty_isst=sum(1 for c in pool if base_row[c]['isST'].strip()=="")
pool=[c for c in pool if base_row[c]['isST'].strip() in ("0","0.0","False","false")]; funnel.append((f"非ST(PIT isST=0;空值{empty_isst}剔除)",len(pool)))
pool_price=[c for c in pool if float(base_row[c]['close'])>=3]; funnel.append(("收盘>=3(附加纪律,非共性条件)",len(pool_price)))
def pos60(c):
    closes=[x[1] for x in hist[c]][-60:]
    lo,hi=min(closes),max(closes)
    return (closes[-1]-lo)/(hi-lo) if hi>lo else None
def ret20(c):
    closes=[x[1] for x in hist[c]]
    return closes[-1]/closes[-21]-1
low=[c for c in pool if pos60(c) is not None and pos60(c)<=0.4]; funnel.append(("60日位置<=0.4",len(low)))
cold=[c for c in pool if ret20(c)<=0]; funnel.append(("启动前20日涨幅<=0%",len(cold)))
both=[c for c in pool if pos60(c) is not None and pos60(c)<=0.4 and ret20(c)<=0]; funnel.append(("低位+未涨(共性池分母)",len(both)))
both_price=[c for c in both if float(base_row[c]['close'])>=3]; funnel.append(("低位+未涨且收盘>=3",len(both_price)))
for name,n in funnel: print(f"funnel {name} = {n}")
print(f"both_share_of_nonST_pool {len(both)}/{len(pool)} = {len(both)/len(pool):.4f}" if pool else "no pool")
print("definition: pos60=(close-min60)/(max60-min60) over last 60 closes incl baseline; ret20=close/close_20_trading_days_ago-1")
print("note: denominator only; no forward return computed, no precision claim; winners overlap not re-identified here 未核实")
print("formal_pass=0")
