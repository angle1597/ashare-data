#!/usr/bin/env python3
"""2658 turnover/holding-period cost drag: R1 S9 frozen rule, hold 1/2/4/8 weeks.
Manifest (frozen before run): data cache_full5_v2.npz + bs_aligned_v2.npz (SHA asserted,
same as 2649); universe main-board 3446 incl delisted, PIT isST, Friday C>=3 non-ST
not limit-up; S9 pool lu40>=6 & ret20>=0; t+1 limit-up; buy t+2 open (skip sealed/
missing, 100-share lot vs 10000); exit en+5*h close (h=1,2,4,8), defer missing/limit-down.
Costs round-trip 0/0.25/0.5/1% deducted once per cohort. Trials=4 holds x 4 costs=16
cells, no threshold scan, diagnostic only (no pass claim, formal_pass=0).
Non-overlapping cohorts: for hold h, phases p=0..h-1 take every h-th signal Friday;
terminal per phase compounded; report median/p10/p90 across phases + annualised median
(years = cohorts*h/52). Weekly-overlap compounding NOT used (would double-count capital).
Benchmark: main-board BASE equal weight same entry/exit gross, same phase method.
"""
import hashlib, json, os
import numpy as np
from datetime import datetime
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__))
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C=d['O'].astype(float),d['C'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
jdx=np.arange(N)
def defer_close(ex0):
 ex=np.full(N,ex0,dtype=np.int32)
 for _ in range(60):
  bad=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
  if not bad.any(): break
  ex=np.where(bad,np.minimum(ex+1,T-1),ex)
 return ex,(np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095))
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and x>='2021-01-01' and t>=40 and t+2+40<T]
HOLDS=[1,2,4,8]; COSTS=[0.0,0.0025,0.005,0.01]
# per friday: pool/signal counts + per-hold cohort gross mean & bench gross mean & trade count
rows=[]; funnel=dict(fridays=len(fridays),pool=0,sig=0)
for t in fridays:
 en=t+2
 lu40=(R[t-40:t]>=np.where(isST[t-40:t],0.048,0.095)).sum(0)
 ret20=Cf[t]/Cf[t-20]-1
 base=np.isfinite(C[t])&(C[t]>=3)&(~isST[t])&(R[t]<0.095)
 s9=base&(lu40>=6)&np.isfinite(ret20)&(ret20>=0)
 t1lu=np.isfinite(C[t+1])&(R[t+1]>=np.where(isST[t+1],0.048,0.095))
 rel=O[en]/C[t+1]-1
 entry_ok=np.isfinite(O[en])&(rel>-0.095)&(rel<0.095)&(O[en]<=100)  # 100-share lot vs 10000
 funnel['pool']+=int(s9.sum()); funnel['sig']+=int((s9&t1lu).sum())
 row=dict(friday=days[t],holds={})
 for h in HOLDS:
  ex,okc=defer_close(en+5*h)
  ok=entry_ok&okc&(ex>en)
  m=s9&t1lu&ok
  bm=base&ok&np.isfinite(C[en+5*h])
  row['holds'][h]=dict(
   n=int(m.sum()),
   cohort=float(np.mean(C[ex[m],jdx[m]]/O[en,m]-1)) if m.sum() else None,
   bench=float(np.mean(C[en+5*h,bm]/O[en,bm]-1)) if bm.sum() else None,
   bench_n=int(bm.sum()))
 rows.append(row)
def phase_terms(vals,h,cost):
 """vals: cohort gross means in friday order (None dropped with friday index kept)."""
 terms=[]
 for p in range(h):
  seq=[v-cost for i,v in enumerate(vals) if i%h==p and v is not None]
  if seq: terms.append((float(np.prod([1+x for x in seq])),len(seq)))
 return terms
res=dict(meta=dict(task='2658 holding-period cost drag R1 S9',formal_pass=0,
 data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]}; bs_aligned_v2 PIT isST',
 fridays=funnel['fridays'],friday_first=rows[0]['friday'],friday_last=rows[-1]['friday'],
 funnel=funnel,trials='4 holds x 4 costs =16 cells, frozen rule, no scan'),holds={})
lines=[]
def emit(s=''): lines.append(s); print(s)
emit(f"2658 R1 S9 hold-drag fridays={funnel['fridays']} {rows[0]['friday']}..{rows[-1]['friday']} pool={funnel['pool']} sig={funnel['sig']} data {days[0]}..{days[-1]}")
for h in HOLDS:
 vals=[r['holds'][h]['cohort'] for r in rows]
 bvals=[r['holds'][h]['bench'] for r in rows]
 trades=sum(r['holds'][h]['n'] for r in rows); sigw=sum(1 for v in vals if v is not None)
 cell=dict(trades=trades,signal_weeks=sigw,cohort_gross_mean=round(float(np.mean([v for v in vals if v is not None])),4),
           bench_cohort_gross_mean=round(float(np.mean([v for v in bvals if v is not None])),4),costs={})
 bt=phase_terms(bvals,h,0.0)
 cell['bench_term_median']=round(float(np.median([x for x,_ in bt])),4)
 for c in COSTS:
  ts=phase_terms(vals,h,c); tv=[x for x,_ in ts]; nc=[n for _,n in ts]
  med=float(np.median(tv)); yrs=len(rows)/52  # calendar span, idle weeks included
  ann=med**(1/yrs)-1 if med>0 and yrs>0 else None
  cell['costs'][str(c)]=dict(term_median=round(med,4),
   term_p10=round(float(np.percentile(tv,10)),4),term_p90=round(float(np.percentile(tv,90)),4),
   phases=len(tv),cohorts_median=float(np.median(nc)),
   annualised_median=round(ann,4) if ann is not None else None)
 res['holds'][str(h)]=cell
 emit(f"hold={h}w trades={trades} sigweeks={sigw} cohort_gross_mean={cell['cohort_gross_mean']} bench_mean={cell['bench_cohort_gross_mean']} bench_term_med={cell['bench_term_median']}")
 for c in COSTS:
  cc=cell['costs'][str(c)]
  emit(f" hold={h}w cost={c} term_med={cc['term_median']} p10={cc['term_p10']} p90={cc['term_p90']} phases={cc['phases']} cohorts_med={cc['cohorts_median']} ann_med={cc['annualised_median']}")
# cost drag: annualised gross minus annualised at 0.5%
for h in HOLDS:
 g=res['holds'][str(h)]['costs']['0.0']['annualised_median']
 n=res['holds'][str(h)]['costs']['0.005']['annualised_median']
 res['holds'][str(h)]['ann_drag_0.5pct_pp']=round((g-n)*100,2) if g is not None and n is not None else None
 emit(f"hold={h}w annualised cost drag @0.5% round-trip = {res['holds'][str(h)]['ann_drag_0.5pct_pp']}pp/yr")
emit("formal_pass=0 diagnostic only")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
