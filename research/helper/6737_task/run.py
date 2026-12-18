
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

ratios=[]
for code,v in rows.items():
 r=at(code,'2026-12-18'); hist=[x['volume'] for x in v if x['date']<'2026-12-18' and x['volume']][-20:]
 if r and r['volume'] and len(hist)==20:
  ratios.append((r['volume']/statistics.median(hist),code))
ratios.sort(); vals=[x for x,_ in ratios]
def q(p): return vals[int(p*(len(vals)-1))]
print(f"量比(volume/前20日中位) n={len(vals)} p10={q(.1):.3f} 中位={statistics.median(vals):.3f} p90={q(.9):.3f} >=2倍:{sum(x>=2 for x in vals)} <=0.5倍:{sum(x<=0.5 for x in vals)}")
print("量比最高5",[(c,round(x,2)) for x,c in ratios[-5:]])
print("formal_pass=0 amount全空仅volume口径未核实换手")
