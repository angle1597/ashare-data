#!/usr/bin/env python3
"""2804 K1/K2 exam recalibration archive (rerun of 2664 definitions, current data version), unified v2 data, independent rerun.
Original definitions found locally:
 K1: goals/goal-4/hidden_files/helper-run-20261211-1427/K1K2/k1_report.md
  Friday close t (t>=250, t+20<T), denom finite C[t],C[t+10], C[t]>=3, ~isST[t] PIT,
  R[t]<0.095; hit Cf[t+10]/Cf[t]-1>=50%. Close-entry is diagnostic (not executable);
  T+1 open sensitivity also computed. Claimed ~0.22%.
 K2: same dir k2_report.md; 2021-01-04..2026-11-30 daily equal-weight rebalance,
  valid=C finite & |R|<=0.25, Rc=R with |R|>0.25 set 0/excluded;
  ALL=no ST/price filter; FILT=~isST[t] & Cf[t]>=3. Monthly one-way turnover cost.
  Claimed ~1.41-1.44x.
Trials=1 archive rerun (predeclared K1 main+D1 panel+T+1+3 costs; K2 ALL/FILT+3 costs),
no parameter scan, no strategy, formal_pass=0 by construction (benchmarks only).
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
# third input pinned for data-version identity (template 2786/2796); K1/K2 do not read fin_bs fields
assert sha(f'{DATA}/fin_bs.csv.gz')=='a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e'
print('SHA 3 files OK cache_full5_v2=d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605 bs_aligned_v2=9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf fin_bs=a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e')
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C=d['O'].astype(float),d['C'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0  # original K1/K2: nonfinite R (no prev Cf) set 0
lines=[]
def emit(s=''): lines.append(s); print(s)
def tstat(a):
 a=np.asarray(a,float); return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else None

# ---- K1 ----
def k1(tmin,horizon_cap):
 fr=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
     and t>=tmin and t+horizon_cap<T and x>='2021-01-01' and x<='2026-11-30']
 wk=[]; den=hit=0; yearly={}; seg={'2021-23':[0,0],'2024-26':[0,0]}
 costs={c:0 for c in (0.0025,0.005,0.01)}; t1den=t1hit=0; ded=[0,0]
 for k,t in enumerate(fr):
  m=np.isfinite(C[t])&np.isfinite(C[t+10])&(C[t]>=3)&(~isST[t])&(R[t]<0.095)
  ret=Cf[t+10]/Cf[t]-1; h=m&(ret>=0.5)
  den+=int(m.sum()); hit+=int(h.sum()); wk.append(float(h.sum()/m.sum()) if m.sum() else 0)
  y=days[t][:4]; a=yearly.setdefault(y,[0,0]); a[0]+=int(h.sum()); a[1]+=int(m.sum())
  s='2021-23' if y<='2023' else '2024-26'; seg[s][0]+=int(h.sum()); seg[s][1]+=int(m.sum())
  for c in costs: costs[c]+=int((m&(ret>=0.5+c)).sum())
  mo=m&np.isfinite(O[t+1])&(O[t+1]>0); t1den+=int(mo.sum()); t1hit+=int((mo&(Cf[t+10]/O[t+1]-1>=0.5)).sum())
  if k%2==0: ded[0]+=int(h.sum()); ded[1]+=int(m.sum())
 return dict(weeks=len(fr),first=days[fr[0]],last=days[fr[-1]],exit_last=days[fr[-1]+10],
  denom=den,hit=hit,pooled_pct=round(100*hit/den,4),weekly_mean_pct=round(100*float(np.mean(wk)),4),
  weekly_median_pct=round(100*float(np.median(wk)),4),weekly_t=round(tstat(wk),2),
  yearly={y:dict(hit=v[0],denom=v[1],pct=round(100*v[0]/v[1],4)) for y,v in sorted(yearly.items())},
  segments={s:dict(hit=v[0],denom=v[1],pct=round(100*v[0]/v[1],4)) for s,v in seg.items()},
  cost_hits={str(c):dict(hit=v,pct=round(100*v/den,4)) for c,v in costs.items()},
  t1_open=dict(denom=t1den,hit=t1hit,pct=round(100*t1hit/t1den,4)),
  dedup=dict(hit=ded[0],denom=ded[1],pct=round(100*ded[0]/ded[1],4)))
K1=k1(250,20); K1D1=k1(60,10)
emit(f"K1 main t>=250,t+20<T weeks={K1['weeks']} entry={K1['first']}..{K1['last']} exit_last={K1['exit_last']} hit={K1['hit']}/{K1['denom']} pooled={K1['pooled_pct']}% weekly_mean={K1['weekly_mean_pct']}% weekly_med={K1['weekly_median_pct']}% weekly_t={K1['weekly_t']}")
emit(f"K1 segments={K1['segments']} yearly={K1['yearly']}")
emit(f"K1 cost_hits={K1['cost_hits']} t1_open={K1['t1_open']} dedup={K1['dedup']}")
emit(f"K1 D1panel t>=60,t+10<T weeks={K1D1['weeks']} entry={K1D1['first']}..{K1D1['last']} hit={K1D1['hit']}/{K1D1['denom']} pooled={K1D1['pooled_pct']}%")
emit(f"K1 deviation_vs_claim_0.22pct pooled_minus_claim_pp={round(K1['pooled_pct']-0.22,4)}")

# ---- K2 ----
idx=[t for t,x in enumerate(days) if '2021-01-04'<=x<='2026-11-30']
Rc=np.where(np.abs(R)>0.25,0.0,R)
valid=np.isfinite(C)&(np.abs(R)<=0.25)
def k2(mask_fn,name):
 rets=[]; ns=[]; turn_month={}
 prev_w=None; prev_t=None
 for t in idx:
  m=valid[t]&mask_fn(t); ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
  # one-way turnover from prev day drifted weights to today's target, charged to month of t
  if prev_w is not None:
   tgt=np.where(m,1.0/m.sum(),0.0); to=0.5*float(np.abs(prev_w-tgt).sum())
   turn_month[days[prev_t][:7]]=turn_month.get(days[prev_t][:7],0)+to  # original: grouped by month of day t (pre-rebalance)
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); prev_w=w; prev_t=t
 rets=np.array(rets); nav=np.cumprod(1+rets)
 dd=float((nav/np.maximum.accumulate(np.concatenate([[1],nav]))[1:]-1).min()) if False else float((np.concatenate([[1],nav])/np.maximum.accumulate(np.concatenate([[1],nav]))-1).min())
 yearly={}; seg={'2021-23':1.0,'2024-26':1.0}
 for t,r in zip(idx,rets):
  y=days[t][:4]; yearly[y]=yearly.get(y,1.0)*(1+r); seg['2021-23' if y<='2023' else '2024-26']*= (1+r)
 # Friday-sampled weekly returns from nav (nav at each Friday in window)
 fri=[i for i,t in enumerate(idx) if datetime.strptime(days[t],'%Y-%m-%d').weekday()==4]
 wk=nav[fri[1:]]/nav[fri[:-1]]-1
 costs={}
 for c in (0.0025,0.005,0.01):
  # apply monthly turnover charge at each month-end nav point (approx: factor product)
  f=1.0
  for mo,to in turn_month.items(): f*= (1-c*to)
  costs[str(c)]=round(float(nav[-1]*f),4)
 out=dict(name=name,days=len(idx),stock_days=int(sum(ns)),daily_n_mean=round(float(np.mean(ns)),1),
  daily_n_min=int(min(ns)),daily_n_max=int(max(ns)),gross_terminal=round(float(nav[-1]),4),
  max_dd=round(dd,4),segments={k:round(v,4) for k,v in seg.items()},
  yearly={k:round(v,4) for k,v in sorted(yearly.items())},
  friday_weeks=len(wk),weekly_mean_pct=round(100*float(np.mean(wk)),4),weekly_t=round(tstat(wk),2),
  total_turnover=round(float(sum(turn_month.values())),4),months=len(turn_month),
  monthly_turnover_mean=round(float(np.mean(list(turn_month.values()))),4),cost_terminals=costs)
 emit(f"K2 {name} days={out['days']} stock_days={out['stock_days']} daily_n={out['daily_n_mean']}({out['daily_n_min']}..{out['daily_n_max']}) gross={out['gross_terminal']} maxDD={out['max_dd']} seg={out['segments']} yearly={out['yearly']} fri_weeks={out['friday_weeks']} wk_mean={out['weekly_mean_pct']}% wk_t={out['weekly_t']} turnover_total={out['total_turnover']} monthly_mean={out['monthly_turnover_mean']} cost_terminals={costs}")
 return out,rets
ALL,ra=k2(lambda t: np.ones(N,bool),'ALL')
FILT,rf=k2(lambda t: (~isST[t])&(Cf[t]>=3),'FILT')
diff=rf-ra
emit(f"K2 FILT-ALL daily_diff_mean_pct={round(100*float(diff.mean()),4)} paired_t={round(tstat(diff),2)} terminal_ratio={round(FILT['gross_terminal']/ALL['gross_terminal'],4)}")
emit(f"K2 deviation ALL_gross_vs_1.41={round(ALL['gross_terminal']-1.41,4)} vs_1.44={round(ALL['gross_terminal']-1.44,4)} FILT_gross_vs_1.44={round(FILT['gross_terminal']-1.44,4)} FILT_cost0.5_vs_1.41={round(FILT['cost_terminals']['0.005']-1.41,4)}")
# replication asserts vs old conclusions (TODO history / 2664)
assert (K1['hit'],K1['denom'],K1['pooled_pct'])==(1519,687993,0.2208), K1
assert ALL['gross_terminal']==1.3631 and FILT['gross_terminal']==1.5202, (ALL,FILT)
emit('REPLICATION OK K1=1519/687993=0.2208% K2_ALL=1.3631 K2_FILT=1.5202')
emit("formal_pass=0 (benchmark archive only, no strategy)")
res=dict(meta=dict(task='2804 K1/K2 exam recalibration archive',formal_pass=0,
 data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]} sha256 d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605; bs_aligned_v2 sha256 9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf; fin_bs.csv.gz sha256 a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e (pinned, unused by K1/K2)',
 trials='1 archive rerun; K1 main+D1+T+1+3costs, K2 ALL/FILT+3costs; no scan'),
 K1=K1,K1_D1=K1D1,K2_ALL=ALL,K2_FILT=FILT,
 k2_diff=dict(daily_diff_mean_pct=round(100*float(diff.mean()),4),paired_t=round(tstat(diff),2)))
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
