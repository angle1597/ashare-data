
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

out=[]
for code,v in rows.items():
 r=at(code,'2026-12-18'); p=at(code,'2026-12-17'); q=at(code,'2026-12-16')
 if not r or not p or not r['prev_close']: continue
 gain=r['close']/r['prev_close']-1; gain_p=p['close']/p['prev_close']-1 if p['prev_close'] else 0
 hist=[x for x in v if x['date']<='2026-12-18'][-60:]
 if len(hist)<60: continue
 H=max(x['high'] for x in hist); L=min(x['low'] for x in hist); rp=(r['close']-L)/(H-L) if H>L else None
 if gain>=0.095 and gain_p<0.095 and rp is not None and rp<=0.5 and r['close']>=3:
  out.append((code,round(gain*100,2),round(rp,4),r['close'],round(r['close']*0.96,3),round(r['close']*0.97,3)))
out.sort(key=lambda x:x[2])
print(f"W4原式候选 n={len(out)} rp60中位={statistics.median([x[2] for x in out]):.4f} rp60范围={out[0][2]}..{out[-1][2]}")
for x in out: print(x)
print("formal_pass=0 纸面观察不下单 isST非PIT未核实")
