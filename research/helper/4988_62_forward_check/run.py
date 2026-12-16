#!/usr/bin/env python3
"""4988 62冷门池未来10日前瞻验证: 只记录不调参.
冻结规则来源: ~/workspace/cold-pool-final-draft.md 冷门D + 62爆发日变体(候选>20不进槽).
信号日2026-12-01起; 面板isST至2026-12-08, 之后信号日fail-closed HOLD.
入场=信号次日收盘(lag1冻结口径), 持10交易日收盘卖; 未到期标未核实."""
import numpy as np, pandas as pd, json
WORK='/home/hatch/workspace/18w-work'; DATA=WORK+'/data'
d=np.load(f'{DATA}/cache_full5_v2.npz',allow_pickle=False)
O,H,L,C,V=(d[k].astype(float) for k in 'OHLCV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape; print('panel',T,N,days[0],days[-1])
b=np.load(f'{WORK}/bs_aligned_v2.npz',allow_pickle=False)
isST=b['isST'].astype(bool); assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
st5=traded&(np.abs(R)>=0.048)&(np.abs(R)<=0.052)&(((R>0)&(Cf>=Hf*0.999))|((R<0)&(Cf<=Lf*1.001)))
def rsum(x,w):
 cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
st_cnt=rsum(st5,250); bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(st_cnt<3)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)&~isST
# epsTTM point-in-time (pubDate<=signal), missing -> fail-closed exclude
fin=pd.read_csv(f'{DATA}/fin_bs.csv.gz',dtype={'code':str})
fin=fin.dropna(subset=['epsTTM','pubDate']).sort_values(['code','pubDate'])
code_idx={s[-6:]:i for i,s in enumerate(syms)}
def eps_ok(sig_day):
 sub=fin[fin.pubDate<=sig_day].groupby('code').tail(1)
 ok=np.zeros(N,bool); known=np.zeros(N,bool)
 for code,eps in zip(sub.code,sub.epsTTM):
  i=code_idx.get(str(code)[-6:])
  if i is not None: known[i]=True; ok[i]=eps>=0
 return ok,known
def pct_day(x,t):
 P=np.full(N,np.nan); idx=np.where(elig[t])[0]
 o=np.argsort(np.argsort(x[t,idx])); P[idx]=(o+0.5)/len(idx); return P
sig_days=[x for x in days if x>='2026-12-01']
print('signal_days_panel',sig_days)
print('HOLD signal days 2026-12-09..2026-12-15: isST missing fail-closed, formal candidates=0 booked, no backfill')
# interim prices from data-3y (price only, isST missing -> unverified mark)
px={}
try:
 df=pd.read_csv('/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz',
   usecols=['date','symbol','close','isST'],dtype={'symbol':str})
 print('data3y max_date',df.date.max(),'rows',len(df))
 for dt in sorted(df.date.unique())[-6:]:
  sub=df[df.date==dt]; print('data3y',dt,'rows',len(sub),'isST_nonnull',int(sub.isST.notna().sum()))
 last=df[df.date==df.date.max()]
 px={s:c for s,c in zip(last.symbol,last.close)}; px_date=str(df.date.max())
except Exception as e:
 print('data3y read fail',e); px_date='未核实'
records=[]
for sd in sig_days:
 t=days.index(sd); eo,ek=eps_ok(sd)
 r20p,amtp,offp=pct_day(r20,t),pct_day(amt20,t),pct_day(off60,t)
 cand=np.where(elig[t]&eo&(r20p>0.6)&(amtp<=0.2)&(offp<=0.2))[0]
 burst=len(cand)>20
 print(f'FUNNEL {sd} elig={int(elig[t].sum())} eps_known={int((elig[t]&ek).sum())} eps_ok={int((elig[t]&eo).sum())} cand={len(cand)} burst_gt20={burst}')
 en=t+1
 for i in cand:
  rec=dict(signal=sd,sym=syms[i],burst_skip=bool(burst))
  if burst: rec['status']='burst_day_no_entry'
  elif en>=T: rec['status']='entry_day_isST_missing_HOLD'
  elif not(traded[en,i] and not luS[en,i] and elig[en,i]): rec['status']='entry_blocked(sealed/not_elig)'
  else:
   rec['entry_day']=days[en]; rec['entry_close']=round(float(C[en,i]),4)
   ex=en+10; rec['exit_target_idx_offset']=10
   rec['exit_status']='未到期_未核实' if ex>=T else 'matured'
   if ex<T: rec['ret10_gross']=round(float(Cf[ex,i]/C[en,i]-1),4)
   p=px.get(syms[i])
   if p==p and p: rec['interim_mark_date']=px_date; rec['interim_ret_gross_unverified']=round(float(p/C[en,i]-1),4)
   rec['status']='recorded_open'
  records.append(rec); print('REC',json.dumps(rec,ensure_ascii=False))
n_open=sum(1 for r in records if r['status']=='recorded_open')
n_mat=sum(1 for r in records if r.get('exit_status')=='matured')
print(f'SUMMARY records={len(records)} open={n_open} matured={n_mat} hold_days=2026-12-09..15 formal_pass=0 trials=1(no tuning)')
print('NOTE interim marks use data-3y close only; isST missing those days -> 未核实; costs 0.25/0.5/1% to apply at maturity, not yet')
