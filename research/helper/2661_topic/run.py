#!/usr/bin/env python3
"""2661 Max drawdown & consecutive losing weeks: R1 (S9) vs benchmark, 100k experience.
Frozen R1 definition identical to 2649: Friday pool lu40>=6 & ret20>=0 (BASE main-board,
C[t]>=3, non-ST PIT, R[t]<0.095); t+1 limit-up; buy t+2 open (skip sealed/missing,
100-share lot vs 10000); exit en+5 close, defer on missing/limit-down. T+1 executable.
Weekly series: ALL Fridays 2021-01-01..last with exit in data; R1 weekly net =
mean trade gross - cost in signal weeks, 0 (cash) in no-signal weeks; compounded.
Benchmark: same Fridays, main-board BASE equal weight, same t+2 open->en+5 close, GROSS
(no cost, stricter vs strategy; compounds every week). Adjacent cohorts overlap ~1 day
(exit en+5 = next cohort entry day); weekly t / runs unadjusted for overlap, noted.
Metrics: max DD (peak/trough/recovery), longest underwater & recovery weeks (completed
vs censored at end), consecutive losing-week run distribution, 100k CNY equity amounts
(min/terminal/peak, weeks below 50k/20k/10k, first halving). Paper simulation only,
not real holdings. Diagnostic only, formal_pass=0, no threshold scan, trials=1 rule
x 3 costs.
"""
import hashlib, json, os
from collections import Counter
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
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and x>='2021-01-01' and t>=40 and t+2+5<T]
jdx=np.arange(N)
def defer_close(ex):
 ex=ex.copy()
 for _ in range(60):
  bad=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
  if not bad.any(): break
  ex=np.where(bad,np.minimum(ex+1,T-1),ex)
 return ex,(np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095))
weeks=[]
for t in fridays:
 en=t+2; ex0=en+5
 lu40=(R[t-40:t]>=np.where(isST[t-40:t],0.048,0.095)).sum(0)
 ret20=Cf[t]/Cf[t-20]-1
 base=np.isfinite(C[t])&(C[t]>=3)&(~isST[t])&(R[t]<0.095)
 s9=base&(lu40>=6)&np.isfinite(ret20)&(ret20>=0)
 t1lu=np.isfinite(C[t+1])&(R[t+1]>=np.where(isST[t+1],0.048,0.095))
 rel=O[en]/C[t+1]-1
 entry_ok=np.isfinite(O[en])&(rel>-0.095)&(rel<0.095)
 ex,okc=defer_close(np.full(N,ex0,dtype=np.int32))
 ok=entry_ok&okc&(ex>en)
 rs=[]
 for i in np.where(s9&t1lu&ok)[0]:
  ep=O[en,i]; sh=int(10000//(ep*100))*100
  if sh<=0: continue
  rs.append(float(C[ex[i],i]/ep-1))
 bench_mask=base&ok&np.isfinite(C[ex0])
 bench=float(np.mean(C[ex0,bench_mask]/O[en,bench_mask]-1))
 weeks.append(dict(friday=days[t],bench=bench,pool=int(s9.sum()),
                   sig=int((s9&t1lu).sum()),rs=rs))
fdates=[w['friday'] for w in weeks]
def tstat(a):
 a=np.asarray(a,float)
 return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else None
def runs_of(mask):
 out=[]; cur=0
 for m in mask:
  if m: cur+=1
  elif cur: out.append(cur); cur=0
 if cur: out.append(cur)
 return out
def analyze(wk,label):
 wk=np.asarray(wk,float); eq=np.concatenate([[1.0],np.cumprod(1+wk)])
 # eq[i] is after week i-1; date label for eq[i]: 'start' if i==0 else fdates[i-1]
 def edate(i): return 'start('+fdates[0]+'前)' if i==0 else fdates[i-1]
 peak=np.maximum.accumulate(eq); dd=eq/peak-1
 ti=int(np.argmin(dd)); pk=int(np.argmax(eq[:ti+1]))
 rec=None
 for i in range(ti+1,len(eq)):
  if eq[i]>=eq[pk]: rec=i; break
 # underwater episodes: from a peak index until eq regains that peak (or end=censored)
 episodes=[]; i=0
 while i<len(eq)-1:
  if eq[i+1]<eq[i] or (i==0 and eq[1]<eq[0]):
   # peak at i if eq[i] is running max and next below
   if eq[i]>=peak[i]-1e-12:
    j=None
    for k in range(i+1,len(eq)):
     if eq[k]>=eq[i]: j=k; break
    end=j if j is not None else len(eq)-1
    trough=i+int(np.argmin(eq[i:end+1]))
    episodes.append(dict(peak_date=edate(i),peak_eq=round(float(eq[i]),4),
      trough_date=edate(trough),trough_eq=round(float(eq[trough]),4),
      dd=round(float(eq[trough]/eq[i]-1),4),
      recovery_date=edate(j) if j is not None else None,
      underwater_weeks=int((j if j is not None else len(eq)-1)-i),
      censored=j is None))
    if j is None: break
    i=j; continue
  i+=1
 completed=[e for e in episodes if not e['censored']]
 longest_rec=max(completed,key=lambda e:e['underwater_weeks']) if completed else None
 longest_uw=max(episodes,key=lambda e:e['underwater_weeks']) if episodes else None
 lose_runs=runs_of(wk<0); win_runs=runs_of(wk>0)
 dist=dict(sorted(Counter(lose_runs).items()))
 amt=100000*eq
 def below(thr):
  m=eq[1:]<thr
  first=fdates[int(np.argmax(m))] if m.any() else None
  return dict(weeks=int(m.sum()),first=first,longest_stretch=int(max(runs_of(m),default=0)))
 seg={}
 for nm,cond in [('2021-23',lambda x:x<'2024-01-01'),('2024-26',lambda x:x>='2024-01-01')]:
  v=[w for f,w in zip(fdates,wk) if cond(f)]
  seg[nm]=dict(weeks=len(v),terminal=round(float(np.prod([1+x for x in v])),4))
 yearly={}
 for y in sorted(set(f[:4] for f in fdates)):
  v=[w for f,w in zip(fdates,wk) if f[:4]==y]
  yearly[y]=dict(weeks=len(v),terminal=round(float(np.prod([1+x for x in v])),4))
 return dict(label=label,weeks=len(wk),losing_weeks=int((wk<0).sum()),
  winning_weeks=int((wk>0).sum()),flat_weeks=int((wk==0).sum()),
  weekly_mean=round(float(wk.mean()),4),weekly_t=round(tstat(wk),4),
  worst_week=round(float(wk.min()),4),worst_week_date=fdates[int(np.argmin(wk))],
  best_week=round(float(wk.max()),4),best_week_date=fdates[int(np.argmax(wk))],
  terminal=round(float(eq[-1]),4),
  max_dd=round(float(dd.min()),4),dd_peak_date=edate(pk),dd_peak_eq=round(float(eq[pk]),4),
  dd_trough_date=edate(ti),dd_trough_eq=round(float(eq[ti]),4),
  dd_recovery_date=edate(rec) if rec is not None else None,
  dd_underwater_weeks=int((rec if rec is not None else len(eq)-1)-pk),
  dd_censored=rec is None,
  longest_completed_recovery=longest_rec,longest_underwater=longest_uw,
  underwater_episodes=len(episodes),
  top5_dd_episodes=sorted(episodes,key=lambda e:e['dd'])[:5],
  lose_run_dist={str(k):v for k,v in dist.items()},
  lose_runs_total=len(lose_runs),max_lose_run=int(max(lose_runs,default=0)),
  weeks_in_lose_runs_ge3=int(sum(r for r in lose_runs if r>=3)),
  weeks_in_lose_runs_ge5=int(sum(r for r in lose_runs if r>=5)),
  max_win_run=int(max(win_runs,default=0)),
  amt100k=dict(start=100000,terminal=round(float(amt[-1]),2),
    peak=round(float(amt.max()),2),peak_date=edate(int(np.argmax(eq))),
    trough_after_peak=round(float(amt[ti]),2),peak_to_trough_loss=round(float(amt[pk]-amt[ti]),2),
    minimum=round(float(amt[1:].min()),2),minimum_date=edate(1+int(np.argmin(eq[1:]))),
    below_50k=below(0.5),below_20k=below(0.2),below_10k=below(0.1),
    below_start_weeks=int((eq[1:]<1).sum())),
  segments=seg,yearly=yearly)
res=dict(meta=dict(task='2661 drawdown & consecutive losing weeks R1 vs bench, 100k experience',
 formal_pass=0,diagnostic_only=True,
 source='R1 S9 frozen as 2649 (43_pool_split_tradable_prereg.md)',
 data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]} sha d302e4b9..1f1f605; bs_aligned_v2 sha 9da1f181..863acf',
 fridays=len(weeks),first=fdates[0],last=fdates[-1],
 funnel=dict(pool=sum(w['pool'] for w in weeks),sig=sum(w['sig'] for w in weeks),
             trades=sum(len(w['rs']) for w in weeks),
             signal_weeks=sum(1 for w in weeks if w['rs']),
             cash_weeks=sum(1 for w in weeks if not w['rs'])),
 trials='1 frozen rule x 3 costs + benchmark; no scan'))
bench_wk=[w['bench'] for w in weeks]
res['bench_gross']=analyze(bench_wk,'bench_gross')
for c in (0.0025,0.005,0.01):
 wk=[(float(np.mean(w['rs']))-c) if w['rs'] else 0.0 for w in weeks]
 res[f'R1_cost{c}']=analyze(wk,f'R1_cost{c}')
wk5=[(float(np.mean(w['rs']))-0.005) if w['rs'] else 0.0 for w in weeks]
exc=[a-b for a,b in zip(wk5,bench_wk)]
res['excess_0.005']=dict(mean=round(float(np.mean(exc)),4),t=round(tstat(exc),4),
  terminal_diff=round(res['R1_cost0.005']['terminal']-res['bench_gross']['terminal'],4))
# bootstrap weekly p10 terminal (R1 0.5%, all weeks incl cash)
rng=np.random.default_rng(2661); a=np.asarray(wk5)
idx=rng.integers(0,len(a),size=(10000,len(a)))
bt=np.prod(1+a[idx],axis=1)
res['R1_cost0.005']['boot_p10']=round(float(np.percentile(bt,10)),4)
res['R1_cost0.005']['boot_p90']=round(float(np.percentile(bt,90)),4)
lines=[]
def emit(s=''): lines.append(s); print(s)
emit(f"2661 R1 drawdown/losing-weeks fridays={len(weeks)} {fdates[0]}..{fdates[-1]} data_end={days[-1]}")
emit(f"funnel {json.dumps(res['meta']['funnel'])}")
for k in ('R1_cost0.0025','R1_cost0.005','R1_cost0.01','bench_gross'):
 s=res[k]
 emit(f"{k} weeks={s['weeks']} lose={s['losing_weeks']} win={s['winning_weeks']} flat={s['flat_weeks']} wk_mean={s['weekly_mean']} wk_t={s['weekly_t']} worst={s['worst_week']}@{s['worst_week_date']} best={s['best_week']}@{s['best_week_date']} term={s['terminal']}")
 emit(f"  maxDD={s['max_dd']} peak={s['dd_peak_eq']}@{s['dd_peak_date']} trough={s['dd_trough_eq']}@{s['dd_trough_date']} recovery={s['dd_recovery_date']} underwater_weeks={s['dd_underwater_weeks']} censored={s['dd_censored']}")
 emit(f"  longest_completed_recovery={json.dumps(s['longest_completed_recovery'],ensure_ascii=False)}")
 emit(f"  longest_underwater={json.dumps(s['longest_underwater'],ensure_ascii=False)} episodes={s['underwater_episodes']}")
 emit(f"  top5_dd={json.dumps(s['top5_dd_episodes'],ensure_ascii=False)}")
 emit(f"  lose_run_dist={s['lose_run_dist']} runs={s['lose_runs_total']} max_lose_run={s['max_lose_run']} weeks_in_runs_ge3={s['weeks_in_lose_runs_ge3']} ge5={s['weeks_in_lose_runs_ge5']} max_win_run={s['max_win_run']}")
 emit(f"  amt100k={json.dumps(s['amt100k'],ensure_ascii=False)}")
 emit(f"  seg={s['segments']} yearly={s['yearly']}")
emit(f"excess_0.005 {res['excess_0.005']} boot_p10={res['R1_cost0.005']['boot_p10']} boot_p90={res['R1_cost0.005']['boot_p90']}")
emit("formal_pass=0 diagnostic_only=1")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
