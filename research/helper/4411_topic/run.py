#!/usr/bin/env python3
"""4411 W4 capacity: participation 1%/2% of traded amount, capital 50k/200k/500k.
Core copied from 4410 (which replicates 28/44): W4 t-1 limit-up, t-2 not, rp60<=0.5,
main-board/PIT non-ST/price>=3, entry open/prevclose in [0.96,0.97] buy open,
sell next close, defer on missing/limit-down (T+1), incl delisted, total cost 0.5%.
Amount = real 'amt' from bs_aligned_v2 (verified amt ~= C*V*100, V in lots).
Capacity bottleneck = min(entry-day amt, exit-day amt): both legs must fill.
Full-day amount participation is an ex-post UPPER bound (buy is at open auction,
whose share of full-day amount is unverified / much smaller). Paper only.
Outputs: event-level fillable ratio + capacity-capped single-stock sim (30 seeds,
equity in yuan, 100-share lots, notional=min(equity lot, participation*amt_min lot)).
"""
import hashlib, json, math
from collections import defaultdict
from datetime import date
import numpy as np
WORK='/home/hatch/workspace/18w-work'; DATA=WORK+'/data'; CAP=10000.0; COST=0.005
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
b=np.load(f'{WORK}/bs_aligned_v2.npz',allow_pickle=False); ISST=b['isST'].astype(bool); AMT=b['amt'].astype(float)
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
def lot_frac(p,cap=CAP):
 if not np.isfinite(p) or p<=0: return 0.0
 sh=int(cap//(p*100))*100; return sh*p/cap if sh>0 else 0.0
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
def select(sd):
 """two-pass selection verbatim 4410, seed sd -> trade list (no sizing)"""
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
  if lot_frac(O[en,i])<=0: continue
  taken.append(dict(en=en,ex=x,i=i,sym=syms[i],p=float(O[en,i]),
                    r=float(C[x,i]/O[en,i]-1),yr=int(yrs[en]),hold=int(x-en),
                    amt_en=float(AMT[en,i]),amt_ex=float(AMT[x,i])))
  free2=x+1
 return taken
def tstat(a):
 a=np.array(a,float); a=a[np.isfinite(a)]
 if len(a)<2 or np.std(a,ddof=1)==0: return None
 return float(np.mean(a)/(np.std(a,ddof=1)/math.sqrt(len(a))))
def week_key(en):
 y,m,dd=map(int,days[en].split('-')); iso=date(y,m,dd).isocalendar(); return (iso[0],iso[1])
# --- reproduction gate: 1万 baseline exactly as 4410 ---
terms=[]; seg21=[]; seg24=[]
for sd in range(30):
 tr=select(sd); eq=1.0; f21=1.0; f24=1.0
 for t in tr:
  fac=1+lot_frac(t['p'])*(t['r']-COST); eq*=fac
  if t['yr']<=2023: f21*=fac
  else: f24*=fac
 terms.append(eq); seg21.append(f21); seg24.append(f24)
base=dict(terminal_median=round(float(np.median(terms)),4),p10=round(float(np.percentile(terms,10)),4),
          seg_21_23=round(float(np.median(seg21)),4),seg_24_26=round(float(np.median(seg24)),4))
print('baseline_1wan',json.dumps(base))
assert abs(base['terminal_median']-3.7996)<=0.002 and abs(base['p10']-2.8857)<=0.002
assert abs(base['seg_21_23']-2.6825)<=0.002 and abs(base['seg_24_26']-1.3892)<=0.002
print('REPRODUCTION GATE PASSED 3.7996/2.8857/2.6825/1.3892')
# --- events with amounts ---
events=[]
for en,idxs in sig.items():
 for i in idxs:
  x=exit_next(en,i)
  if x is not None and x>en and np.isfinite(C[x,i]) and np.isfinite(O[en,i]):
   events.append(dict(en=en,ex=x,i=i,r=float(C[x,i]/O[en,i]-1),yr=int(yrs[en]),hold=int(x-en),
                      amt_en=float(AMT[en,i]),amt_ex=float(AMT[x,i])))
assert len(events)==247
for ev in events: ev['amt_min']=min(ev['amt_en'],ev['amt_ex'])
print(f"events={len(events)} defer_gt1={sum(1 for ev in events if ev['hold']>1)} "
      f"amt_missing={sum(1 for ev in events if not (np.isfinite(ev['amt_min']) and ev['amt_min']>0))}")
def pct(a): 
 a=np.array(a,float); a=a[np.isfinite(a)]
 return dict(p10=round(float(np.percentile(a,10))/1e4,1),p25=round(float(np.percentile(a,25))/1e4,1),
             median=round(float(np.median(a))/1e4,1),p75=round(float(np.percentile(a,75))/1e4,1))
amt_stats={k:pct([ev[k] for ev in events]) for k in ('amt_en','amt_ex','amt_min')}
amt_stats['amt_min_seg']={nm:pct([ev['amt_min'] for ev in events if cond(ev['yr'])])
                          for nm,cond in [('21-23',lambda y:y<=2023),('24-26',lambda y:y>=2024)]}
print('amt_wan_yuan',json.dumps(amt_stats,ensure_ascii=False))
# event net / weekly t / segments (cost 0.5%, seed-free) for 对照
g=defaultdict(list)
for ev in events: g[week_key(ev['en'])].append(ev['r']-COST)
ev_w=[float(np.mean(v)) for v in g.values()]
ev_stats=dict(n=len(events),mean_net=round(float(np.mean([ev['r']-COST for ev in events])),4),
  t=round(tstat([ev['r']-COST for ev in events]),3),
  weekly_clustered=dict(n_weeks=len(ev_w),t=round(tstat(ev_w),3)),
  segments={nm:dict(n=len([1 for ev in events if cond(ev['yr'])]),
                    mean_net=round(float(np.mean([ev['r']-COST for ev in events if cond(ev['yr'])])),4),
                    t=round(tstat([ev['r']-COST for ev in events if cond(ev['yr'])]),3))
            for nm,cond in [('21-23',lambda y:y<=2023),('24-26',lambda y:y>=2024)]})
print('event_net',json.dumps(ev_stats))
# --- capacity: event-level fillable + capped sim ---
def capped_sim(cap,part):
 """part=None -> unconstrained (lot only). Equity yuan; notional lot-rounded."""
 runs=[]
 for sd in range(30):
  tr=select(sd); eq=float(cap); facs=[]; ncap=0; nzero=0; deploy=[]
  for t in tr:
   lot_cost=t['p']*100
   max_notional=eq if part is None else min(eq,part*min(t['amt_en'],t['amt_ex']))
   lots=int(max_notional//lot_cost); notional=lots*lot_cost
   if part is not None and part*min(t['amt_en'],t['amt_ex'])<eq: ncap+=1
   if lots<=0:
    nzero+=1; facs.append((t,1.0)); deploy.append(0.0); continue
   deploy.append(notional/eq)
   pnl=notional*(t['r']-COST); fac=1+pnl/eq; eq+=pnl; facs.append((t,fac))
  seg={}
  for nm,cond in [('21-23',lambda y:y<=2023),('24-26',lambda y:y>=2024)]:
   seg[nm]=float(np.prod([f for t,f in facs if cond(t['yr'])])) if facs else np.nan
  runs.append(dict(terminal=eq/cap,seg=seg,n=len(tr),n_capped=ncap,n_zero=nzero,
                   deploy_mean=float(np.mean(deploy)) if deploy else np.nan,facs=facs))
 terms=np.array([r['terminal'] for r in runs]); med_i=int(np.argsort(terms)[15]); mr=runs[med_i]
 gw=defaultdict(float)
 for t,f in mr['facs']: gw[week_key(t['en'])]+=math.log(f) if f>0 else math.log(1e-9)
 return dict(terminal_median=round(float(np.median(terms)),4),
   terminal_p10=round(float(np.percentile(terms,10)),4),
   segments={k:round(float(np.median([r['seg'][k] for r in runs])),4) for k in ('21-23','24-26')},
   basket_weekly_t_median_seed=round(tstat(list(gw.values())),3),n_weeks=len(gw),
   trades_median=int(np.median([r['n'] for r in runs])),
   capped_trades_median=int(np.median([r['n_capped'] for r in runs])),
   zero_fill_median=int(np.median([r['n_zero'] for r in runs])),
   deploy_ratio_mean_median_seed=round(float(np.median([r['deploy_mean'] for r in runs])),4))
results={}
for cap in (50000,200000,500000):
 for part in (0.01,0.02,None):
  label=f'cap{cap//10000}wan_part{"inf" if part is None else str(int(part*100))+"pct"}'
  if part is not None:
   ratios=np.array([min(1.0,part*ev['amt_min']/cap) for ev in events])
   ratios_en=np.array([min(1.0,part*ev['amt_en']/cap) for ev in events])
   evcap=dict(full_fill_share=round(float(np.mean(ratios>=0.999)),3),
     deploy_ratio_mean=round(float(np.mean(ratios)),3),
     deploy_ratio_median=round(float(np.median(ratios)),3),
     deploy_ratio_p10=round(float(np.percentile(ratios,10)),3),
     entry_only_full_fill_share=round(float(np.mean(ratios_en>=0.999)),3),
     segments={nm:dict(
        full_fill_share=round(float(np.mean([min(1.0,part*ev['amt_min']/cap)>=0.999 for ev in events if cond(ev['yr'])])),3),
        deploy_ratio_mean=round(float(np.mean([min(1.0,part*ev['amt_min']/cap) for ev in events if cond(ev['yr'])])),3))
       for nm,cond in [('21-23',lambda y:y<=2023),('24-26',lambda y:y>=2024)]})
  else:
   evcap=None
  sim=capped_sim(cap,part)
  results[label]=dict(capital=cap,participation=part,event_capacity=evcap,sim=sim)
  print(label,json.dumps(results[label],ensure_ascii=False))
print('formal_pass=0 (capacity estimate only; W4 already observation, no pass claim)')
print(json.dumps(dict(baseline=base,amt_wan_yuan=amt_stats,event_net=ev_stats,results=results),indent=2,ensure_ascii=False))
