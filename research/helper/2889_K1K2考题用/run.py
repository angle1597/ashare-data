#!/usr/bin/env python3
"""2889 K1/K2 exam rerun with latest local panel, diff vs old values.
Definitions (HELPER_TODO lines 21-22; 2804 run.py verbatim口径):
 K1: Friday close t (t>=250, t+20<T), denom finite C[t],C[t+10], C[t]>=3,
  ~isST[t] PIT, R[t]<0.095; hit Cf[t+10]/Cf[t]-1>=50%. Claimed ~0.22%
  (old: dynamic_adjust 0.221%, debate-verdict 0.217%/1661笔; v2重算
   1519/687993=0.2208%).
 K2: 2021-01-04..2026-11-30 daily equal-weight rebalance, valid=C finite
  & |R|<=0.25; ALL=no ST/price filter; FILT=~isST[t] & Cf[t]>=3.
  Monthly one-way turnover cost. Claimed ~1.41-1.44x
  (old v2: FILT毛1.5202/0.5%成本1.4140, ALL毛1.3631).
Latest local panel: cache_full5_v2/bs_aligned_v2, panel ..2026-12-08,
 sample ..2026-11-30 (same as 2885). Rerun original window (replication)
 + extension to panel end 2026-12-08 (K1 needs t+10<T cap to include late
 Fridays; intermediate cap-only variant isolates cap vs extension effect).
Trials=1 rerun, no scan, no threshold/split change, formal_pass=0.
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
print('SHA OK cache_full5_v2=d302e4b9.. bs_aligned_v2=9da1f181.. (same hashes as 2804)')
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C=d['O'].astype(float),d['C'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
lines=[]
def emit(s=''): lines.append(s); print(s)
def tstat(a):
 a=np.asarray(a,float); return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else None
emit(f'PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}')

# ---- K1 ----
def k1(tmin,horizon_cap,end):
 fr=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
     and t>=tmin and t+horizon_cap<T and x>='2021-01-01' and x<=end]
 wk=[]; den=hit=0; yearly={}; seg={'2021-23':[0,0],'2024-26':[0,0]}
 costs={c:0 for c in (0.0025,0.005,0.01)}; t1den=t1hit=0
 funnel=dict(friday_stock_days=0,finite=0,price_ge3=0,nonST=0,not_limitup=0)
 for t in fr:
  funnel['friday_stock_days']+=N
  m0=np.isfinite(C[t])&np.isfinite(C[t+10]); funnel['finite']+=int(m0.sum())
  m1=m0&(C[t]>=3); funnel['price_ge3']+=int(m1.sum())
  m2=m1&(~isST[t]); funnel['nonST']+=int(m2.sum())
  m=m2&(R[t]<0.095); funnel['not_limitup']+=int(m.sum())
  ret=Cf[t+10]/Cf[t]-1; h=m&(ret>=0.5)
  den+=int(m.sum()); hit+=int(h.sum()); wk.append(float(h.sum()/m.sum()) if m.sum() else 0)
  y=days[t][:4]; a=yearly.setdefault(y,[0,0]); a[0]+=int(h.sum()); a[1]+=int(m.sum())
  s='2021-23' if y<='2023' else '2024-26'; seg[s][0]+=int(h.sum()); seg[s][1]+=int(m.sum())
  for c in costs: costs[c]+=int((m&(ret>=0.5+c)).sum())
  mo=m&np.isfinite(O[t+1])&(O[t+1]>0); t1den+=int(mo.sum()); t1hit+=int((mo&(Cf[t+10]/O[t+1]-1>=0.5)).sum())
 return dict(weeks=len(fr),first=days[fr[0]],last=days[fr[-1]],exit_last=days[fr[-1]+10],
  denom=den,hit=hit,pooled_pct=round(100*hit/den,4),weekly_mean_pct=round(100*float(np.mean(wk)),4),
  weekly_median_pct=round(100*float(np.median(wk)),4),weekly_t=round(tstat(wk),2),
  yearly={y:dict(hit=v[0],denom=v[1],pct=round(100*v[0]/v[1],4)) for y,v in sorted(yearly.items())},
  segments={s:dict(hit=v[0],denom=v[1],pct=round(100*v[0]/v[1],4)) for s,v in seg.items()},
  cost_hits={str(c):dict(hit=v,pct=round(100*v/den,4)) for c,v in costs.items()},
  t1_open=dict(denom=t1den,hit=t1hit,pct=round(100*t1hit/t1den,4)),funnel=funnel)
K1=k1(250,20,'2026-11-30')          # original window/口径
K1cap=k1(250,10,'2026-11-30')       # cap-only change (t+10<T), same end
K1ext=k1(250,10,'2026-12-08')       # extended to panel end
for nm,k in (('K1_orig',K1),('K1_cap10_end1130',K1cap),('K1_ext_end1208',K1ext)):
 emit(f"{nm} weeks={k['weeks']} entry={k['first']}..{k['last']} exit_last={k['exit_last']} hit={k['hit']}/{k['denom']} pooled={k['pooled_pct']}% wk_mean={k['weekly_mean_pct']}% wk_med={k['weekly_median_pct']}% wk_t={k['weekly_t']} funnel={k['funnel']}")
 emit(f"{nm} segments={k['segments']} yearly={k['yearly']} cost_hits={k['cost_hits']} t1_open={k['t1_open']}")
emit(f"K1 diff ext-orig pp={round(K1ext['pooled_pct']-K1['pooled_pct'],4)} cap_effect_pp={round(K1cap['pooled_pct']-K1['pooled_pct'],4)} extension_effect_pp={round(K1ext['pooled_pct']-K1cap['pooled_pct'],4)} vs_claim0.22_pp={round(K1['pooled_pct']-0.22,4)}")

# ---- K2 ----
Rc=np.where(np.abs(R)>0.25,0.0,R)
valid=np.isfinite(C)&(np.abs(R)<=0.25)
def k2(mask_fn,name,end):
 idx=[t for t,x in enumerate(days) if '2021-01-04'<=x<=end]
 rets=[]; ns=[]; turn_month={}; prev_w=None; prev_t=None
 for t in idx:
  m=valid[t]&mask_fn(t); ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
  if prev_w is not None:
   tgt=np.where(m,1.0/m.sum(),0.0); to=0.5*float(np.abs(prev_w-tgt).sum())
   turn_month[days[prev_t][:7]]=turn_month.get(days[prev_t][:7],0)+to
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); prev_w=w; prev_t=t
 rets=np.array(rets); nav=np.cumprod(1+rets)
 dd=float((np.concatenate([[1],nav])/np.maximum.accumulate(np.concatenate([[1],nav]))-1).min())
 yearly={}; seg={'2021-23':1.0,'2024-26':1.0}
 for t,r in zip(idx,rets):
  y=days[t][:4]; yearly[y]=yearly.get(y,1.0)*(1+r); seg['2021-23' if y<='2023' else '2024-26']*=(1+r)
 fri=[i for i,t in enumerate(idx) if datetime.strptime(days[t],'%Y-%m-%d').weekday()==4]
 wk=nav[fri[1:]]/nav[fri[:-1]]-1
 costs={}
 for c in (0.0025,0.005,0.01):
  f=1.0
  for mo,to in turn_month.items(): f*=(1-c*to)
  costs[str(c)]=round(float(nav[-1]*f),4)
 out=dict(name=name,end=end,days=len(idx),stock_days=int(sum(ns)),daily_n_mean=round(float(np.mean(ns)),1),
  daily_n_min=int(min(ns)),daily_n_max=int(max(ns)),gross_terminal=round(float(nav[-1]),4),
  max_dd=round(dd,4),segments={k:round(v,4) for k,v in seg.items()},
  yearly={k:round(v,4) for k,v in sorted(yearly.items())},
  friday_weeks=len(wk),weekly_mean_pct=round(100*float(np.mean(wk)),4),weekly_t=round(tstat(wk),2),
  total_turnover=round(float(sum(turn_month.values())),4),months=len(turn_month),
  monthly_turnover_mean=round(float(np.mean(list(turn_month.values()))),4),cost_terminals=costs)
 emit(f"K2 {name} end={end} days={out['days']} stock_days={out['stock_days']} daily_n={out['daily_n_mean']}({out['daily_n_min']}..{out['daily_n_max']}) gross={out['gross_terminal']} maxDD={out['max_dd']} seg={out['segments']} yearly={out['yearly']} fri_weeks={out['friday_weeks']} wk_mean={out['weekly_mean_pct']}% wk_t={out['weekly_t']} turnover_total={out['total_turnover']} cost_terminals={costs}")
 return out,rets
ALL,ra=k2(lambda t: np.ones(N,bool),'ALL','2026-11-30')
FILT,rf=k2(lambda t: (~isST[t])&(Cf[t]>=3),'FILT','2026-11-30')
ALLx,_=k2(lambda t: np.ones(N,bool),'ALL_ext','2026-12-08')
FILTx,_=k2(lambda t: (~isST[t])&(Cf[t]>=3),'FILT_ext','2026-12-08')
diff=rf-ra
emit(f"K2 FILT-ALL daily_diff_mean_pct={round(100*float(diff.mean()),4)} paired_t={round(tstat(diff),2)} terminal_ratio={round(FILT['gross_terminal']/ALL['gross_terminal'],4)}")
emit(f"K2 ext/orig ALL={round(ALLx['gross_terminal']/ALL['gross_terminal'],4)} FILT={round(FILTx['gross_terminal']/FILT['gross_terminal'],4)} FILT_cost0.5_ext={FILTx['cost_terminals']['0.005']} vs_band1.41-1.44 orig_FILT_cost0.5={FILT['cost_terminals']['0.005']}")
assert (K1['hit'],K1['denom'],K1['pooled_pct'])==(1519,687993,0.2208), K1
assert ALL['gross_terminal']==1.3631 and FILT['gross_terminal']==1.5202, (ALL,FILT)
emit('REPLICATION OK K1=1519/687993=0.2208% K2_ALL=1.3631 K2_FILT=1.5202 (old values, original window)')
emit('formal_pass=0 (benchmark archive only, no strategy)')
res=dict(meta=dict(task='2889 K1/K2 exam rerun latest local panel',formal_pass=0,
 data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]} sha256 d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605; bs_aligned_v2 sha256 9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf',
 trials='1 rerun; K1 orig+cap10+ext, K2 ALL/FILT orig+ext, 3 costs each; no scan'),
 K1_orig=K1,K1_cap10=K1cap,K1_ext=K1ext,K2_ALL=ALL,K2_FILT=FILT,K2_ALL_ext=ALLx,K2_FILT_ext=FILTx,
 k2_diff=dict(daily_diff_mean_pct=round(100*float(diff.mean()),4),paired_t=round(tstat(diff),2)))
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
