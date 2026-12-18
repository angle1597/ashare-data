
import gzip,csv,collections,statistics,pathlib
P=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
rows=collections.defaultdict(list)
with gzip.open(P,'rt') as f:
 for r in csv.DictReader(f):
  if r['date']>='2026-09-01':
   for k in ('open','high','low','close','volume','prev_close'): r[k]=float(r[k]) if r[k] else None
   rows[r['code']].append(r)
for v in rows.values(): v.sort(key=lambda x:x['date'])
def at(code,date):
 for r in rows[code]:
  if r['date']==date: return r

for date in ('2026-12-17','2026-12-18'):
 g=[]
 for code in rows:
  r=at(code,date)
  if r and r['prev_close']: g.append((r['close']/r['prev_close']-1, r['close']==r['low']))
 n=len(g)
 print(date,f"n={n} <=-9.8%:{sum(x<=-0.098 for x,_ in g)} -9.8~-5%:{sum(-0.098<x<=-0.05 for x,_ in g)} <=-5%:{sum(x<=-0.05 for x,_ in g)} close==low且<=-9.8%:{sum(x<=-0.098 and y for x,y in g)} 中位={statistics.median([x for x,_ in g])*100:.3f}%")
print("formal_pass=0 跌停封板真实状态未核实(close==low仅近似)")
