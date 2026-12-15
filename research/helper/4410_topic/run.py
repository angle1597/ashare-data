#!/usr/bin/env python3
"""4410 W4 cost stress. Replicate 44_w4_executability baseline (total deduction
0.5% per trade as coded: eq*=1+f*(r-cost)), then stress.
Title says one-side 0.75%/1% -> total 1.5%/2.0%; body says baseline deduct 0.5%.
To cover ambiguity also report total 0.75%/1.0%. No new search. Paper only.
Universe cache_full5_v2 main-board incl delisted, PIT isST, T+1, exit defer on
missing close / limit-down (R<=-9.5%), entry band excludes sealed limit-up by
construction (open/prevclose in [0.96,0.97])."""
import hashlib, json, math
from collections import defaultdict
from datetime import date
import numpy as np
WORK='/home/hatch/workspace/18w-work'; DATA=WORK+'/data'; CAP=10000.0
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{WORK}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA gate passed')
d=np.load(f'{DATA}/cache_full5_v2.npz',allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape; assert (T,N)==(1500,3446)
b=np.load(f'{WORK}/bs_aligned_v2.npz',allow_pickle=False); ISST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&~(np.abs(R)>0.25); LU=valid&(R>=0.095)
yrs=np.array([int(x[:4]) for x in days]); didx={x:i for i,x in enumerate(days)}
s=didx['2021-01-04']; e=didx['2026-11-30']
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
 H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60)/(H60-L60)
def exit_defer(en,i,x):
 while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
 return x if x<T and np.isfinite(C[x,i]) else None
def exit_next(en,i): return exit_defer(en,i,en+1)
def lot_frac(p):
 if not np.isfinite(p) or p<=0: return 0.0
 sh=int(CAP//(p*100))*100; return sh*p/CAP if sh>0 else 0.0
# signals verbatim 44
sig={}; n_cand=0
for t in range(s+1,e):
 cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
 if len(cand)==0: continue
 n_cand+=len(cand); op=O[t,cand]/Cf[t-1,cand]
 keep=cand[(op>=0.96)&(op<=0.97)]
 if len(keep): sig[t]=[int(i) for i in keep]
n_sig=sum(len(v) for v in sig.values())
print(f'funnel cand={n_cand} band_signals={n_sig} signal_days={len(sig)}')
assert n_sig==247 and len(sig)==186
def run_single(cost,seeds=range(30)):
 runs=[]
 for sd in seeds:
  rng=np.random.default_rng(sd); tl=[]; free=s
  for en in sorted(sig):
   if en<free or en>=e: continue
   idx=[i for i in sig[en] if np.isfinite(O[en,i])]
   if not idx: continue
   i=int(rng.choice(idx)); x=exit_next(en,i)
   if x is None or x<=en: continue
   tl.append((en,x,i)); free=x+1
  taken=[]; free2=s
  for en,x,i in tl:
   if en<free2: continue
   f=lot_frac(O[en,i])
   if f<=0: continue
   taken.append(dict(en=en,ex=x,i=i,sym=syms[i],r=float(C[x,i]/O[en,i]-1),f=float(f),yr=int(yrs[en]),hold=int(x-en)))
   free2=x+1
  eq=1.0
  for tr in taken: eq*=1+tr['f']*(tr['r']-cost)
  runs.append(dict(terminal=float(eq),trades=taken))
 return runs
def tstat(a):
 a=np.array(a,float); a=a[np.isfinite(a)]
 if len(a)<2 or np.std(a,ddof=1)==0: return None
 return float(np.mean(a)/(np.std(a,ddof=1)/math.sqrt(len(a))))
def week_key(en):
 y,m,dd=map(int,days[en].split('-')); iso=date(y,m,dd).isocalendar(); return (iso[0],iso[1])
def weekly_t(trades,cost,mode):
 # basket: sum log factor per entry-week; event: mean net per week handled outside
 g=defaultdict(float)
 for tr in trades:
  fac=1+tr['f']*(tr['r']-cost)
  g[week_key(tr['en'])]+=math.log(fac) if fac>0 else math.log(1e-9)
 vals=list(g.values()); return len(vals),tstat(vals),float(np.mean(vals)) if vals else None
# event level seed-free
events=[]
for en,idxs in sig.items():
 for i in idxs:
  x=exit_next(en,i)
  if x is not None and x>en and np.isfinite(C[x,i]) and np.isfinite(O[en,i]):
   events.append(dict(en=en,ex=x,i=i,r=float(C[x,i]/O[en,i]-1),yr=int(yrs[en]),hold=int(x-en)))
print(f'events={len(events)} defer_gt1={sum(1 for ev in events if ev["hold"]>1)} max_hold={max(ev["hold"] for ev in events)}')
results={}
for label,cost in [('baseline_total_0.50pct',0.005),('total_0.75pct',0.0075),('total_1.00pct',0.01),
                   ('oneside_0.75pct_total_1.50pct',0.015),('oneside_1.00pct_total_2.00pct',0.02)]:
 runs=run_single(cost); terms=np.array([r['terminal'] for r in runs])
 med_i=int(np.argsort(terms)[15]); mrun=runs[med_i]; tr=mrun['trades']
 seg={}
 for nm,cond in [('21-23',lambda y:y<=2023),('24-26',lambda y:y>=2024)]:
  vals=[]
  for r in runs:
   fac=[1+t['f']*(t['r']-cost) for t in r['trades'] if cond(t['yr'])]
   vals.append(float(np.prod(fac)) if fac else np.nan)
  seg[nm]=round(float(np.nanmedian(vals)),4)
 nw,wt,wmean=weekly_t(tr,cost,'basket')
 # event weekly clustered: weekly mean of (r-cost)
 g=defaultdict(list)
 for ev in events: g[week_key(ev['en'])].append(ev['r']-cost)
 ev_w=[float(np.mean(v)) for v in g.values()]
 # segment event means
 seg_ev={}
 for nm,cond in [('21-23',lambda y:y<=2023),('24-26',lambda y:y>=2024)]:
  a=[ev['r']-cost for ev in events if cond(ev['yr'])]
  seg_ev[nm]=dict(n=len(a),mean_net=round(float(np.mean(a)),4),t=round(tstat(a),3) if tstat(a) else None)
 res=dict(cost_total=cost,terminal_median=round(float(np.median(terms)),4),
  terminal_p10=round(float(np.percentile(terms,10)),4),terminal_p90=round(float(np.percentile(terms,90)),4),
  n_trades_median=int(np.median([len(r['trades']) for r in runs])),median_seed_trades=len(tr),
  segments=seg,basket_weekly=dict(n_weeks=nw,mean_log=round(wmean,5),t=round(wt,3) if wt else None),
  event=dict(n=len(events),mean_net=round(float(np.mean([ev['r']-cost for ev in events])),4),
             median_net=round(float(np.median([ev['r']-cost for ev in events])),4),
             win_net=round(float(np.mean([ev['r']-cost>0 for ev in events])),3),
             t=round(tstat([ev['r']-cost for ev in events]),3),
             weekly_clustered=dict(n_weeks=len(ev_w),mean=round(float(np.mean(ev_w)),4),t=round(tstat(ev_w),3)),
             segments=seg_ev))
 results[label]=res; print(label,json.dumps(res,ensure_ascii=False))
base=results['baseline_total_0.50pct']
assert abs(base['terminal_median']-3.7996)<=0.002 and abs(base['terminal_p10']-2.8857)<=0.002
assert abs(base['segments']['21-23']-2.6825)<=0.002 and abs(base['segments']['24-26']-1.3892)<=0.002
print('REPRODUCTION GATE PASSED baseline 3.7996 / 2.6825 / 1.3892')
print('formal_pass=0 (stress only; W4 already observation, no pass claim)')
print(json.dumps(results,indent=2,ensure_ascii=False))
