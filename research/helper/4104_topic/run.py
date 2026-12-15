#!/usr/bin/env python3
"""4104 K1/K2考题复算复核: current data rerun + deviation attribution.
Definitions: K1 Friday close t->t+10 close >=+50% hit rate (denom finite,
C>=3, PIT non-ST, R<0.095; t>=250,t+20<T orig); K2 mainboard daily EW
rebalance 2021-01-04..2026-11-30, ALL valid / FILT same-day non-ST&Cf>=3 /
PIT lag1 (4007). Anchors: 2889 zero-drift, 4007 PIT=1.3397.
Current data: v2 panel ..2026-12-08 + data-3y sina rows 2026-12-09..12-14
(isST blank -> carried from 2026-12-08, labelled assumption). formal_pass=0.
"""
import csv, gzip, hashlib
import numpy as np
from datetime import datetime
W='/home/hatch/workspace/18w-work'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
print('SHA cache_full5_v2',sha(f'{W}/data/cache_full5_v2.npz')[:16],'bs_aligned_v2',sha(f'{W}/bs_aligned_v2.npz')[:16])
d=np.load(f'{W}/data/cache_full5_v2.npz'); O0,C0,V0=d['O'].astype(float),d['C'].astype(float),d['V'].astype(float)
days0=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T0,N=C0.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST0=b['isST'].astype(bool)
assert list(b['days'])==days0 and list(b['syms'])==syms
print(f'PANEL orig T={T0} N={N} {days0[0]}..{days0[-1]}')
# --- extension from data-3y csv.gz (sina rows) ---
col={s:i for i,s in enumerate(syms)}
ext_days=['2026-12-09','2026-12-10','2026-12-11','2026-12-14']
rows={x:{} for x in ext_days+['2026-12-08']}
with gzip.open('/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz','rt') as f:
 for r in csv.DictReader(f):
  if r['date'] in rows and r['symbol'] in col:
   rows[r['date']][r['symbol']]=(float(r['open']) if r['open'] else np.nan,
                                float(r['close']) if r['close'] else np.nan, r['isST'], r['source'], float(r['volume'])/100 if r['volume'] else np.nan)
# overlap consistency 2026-12-08 csv vs panel (复权口径 check)
t08=days0.index('2026-12-08'); diffs=[]
for s,(o,c,_,_,_) in rows['2026-12-08'].items():
 j=col[s]
 if np.isfinite(c) and np.isfinite(C0[t08,j]): diffs.append(abs(c-C0[t08,j]))
diffs=np.array(diffs)
print(f'OVERLAP 2026-12-08 csv_vs_panel n={len(diffs)} max_abs_close_diff={diffs.max():.6f} mean={diffs.mean():.6f} exact={(diffs<1e-9).mean():.4f}')
for x in ext_days:
 src=set(v[3] for v in rows[x].values()); ist=set(v[2] for v in rows[x].values())
 print(f'EXT {x} rows={len(rows[x])} source={src} isST_values={ist}')
E=len(ext_days); T=T0+E; days=days0+ext_days
C=np.full((T,N),np.nan); O=np.full((T,N),np.nan); V=np.full((T,N),np.nan); C[:T0]=C0; O[:T0]=O0; V[:T0]=V0
isST=np.zeros((T,N),bool); isST[:T0]=isST0
for k,x in enumerate(ext_days):
 isST[T0+k]=isST0[-1]  # carried, sina isST blank (assumption, labelled)
 for s,(o,c,_,_,v) in rows[x].items(): O[T0+k,col[s]]=o; C[T0+k,col[s]]=c; V[T0+k,col[s]]=v
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
Rc=np.where(np.abs(R)>0.25,0.0,R); valid=np.isfinite(C)&(np.abs(R)<=0.25)
def tstat(a):
 a=np.asarray(a,float); return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a))))
# --- K1 ---
def k1(cap,end,Tcap):
 fr=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
     and t>=250 and t+cap<Tcap and '2021-01-01'<=x<=end]
 den=hit=0; wk=[]; yearly={}; seg={'2021-23':[0,0],'2024-26':[0,0]}
 costs={c:0 for c in (0.0025,0.005,0.01)}; t1d=t1h=0
 for t in fr:
  m=np.isfinite(C[t])&np.isfinite(C[t+10])&(C[t]>=3)&(~isST[t])&(R[t]<0.095)
  ret=Cf[t+10]/Cf[t]-1; h=m&(ret>=0.5)
  den+=int(m.sum()); hit+=int(h.sum()); wk.append(h.sum()/m.sum())
  y=days[t][:4]; a=yearly.setdefault(y,[0,0]); a[0]+=int(h.sum()); a[1]+=int(m.sum())
  s='2021-23' if y<='2023' else '2024-26'; seg[s][0]+=int(h.sum()); seg[s][1]+=int(m.sum())
  for c in costs: costs[c]+=int((m&(ret>=0.5+c)).sum())
  mo=m&np.isfinite(O[t+1])&(O[t+1]>0); t1d+=int(mo.sum()); t1h+=int((mo&(Cf[t+10]/O[t+1]-1>=0.5)).sum())
 return dict(weeks=len(fr),first=days[fr[0]],last=days[fr[-1]],exit_last=days[fr[-1]+10],den=den,hit=hit,
  pct=100*hit/den,wk_mean=100*np.mean(wk),wk_t=tstat(wk),yearly=yearly,seg=seg,costs=costs,t1=(t1h,t1d,100*t1h/t1d))
for nm,cap,end,Tcap in [('K1_orig_cap20_Tpanel_end1130',20,'2026-11-30',T0),('K1_cap10_Tpanel_end1130',10,'2026-11-30',T0),
                   ('K1_ext_cap10_Text_end1214',10,'2026-12-14',T)]:
 k=k1(cap,end,Tcap)
 print(f"{nm} weeks={k['weeks']} entry={k['first']}..{k['last']} exit_last={k['exit_last']} hit={k['hit']}/{k['den']} pooled={k['pct']:.4f}% wk_mean={k['wk_mean']:.4f}% wk_t={k['wk_t']:.2f}")
 print(f"  seg="+str({s:"%d/%d=%.4f%%"%(v[0],v[1],100*v[0]/v[1]) for s,v in k['seg'].items()})+
       " yearly="+str({y:f'{100*v[0]/v[1]:.4f}%' for y,v in sorted(k['yearly'].items())})+
       " cost_hits="+str({c:f'{v}={100*v/k["den"]:.4f}%' for c,v in k['costs'].items()})+
       f" t1_open={k['t1'][0]}/{k['t1'][1]}={k['t1'][2]:.4f}%")
 if nm.startswith('K1_orig'): K1o=k
 if 'cap10_Tpanel' in nm: K1c=k
 if 'ext' in nm: K1e=k
print(f"K1_DIFF cap_effect_pp={K1c['pct']-K1o['pct']:+.4f} data_ext_effect_pp={K1e['pct']-K1c['pct']:+.4f} total_pp={K1e['pct']-K1o['pct']:+.4f} ext_new_week_hit={K1e['hit']-K1c['hit']} ext_new_week_den={K1e['den']-K1c['den']}")
# --- K2 ---
def k2(mask_fn,end):
 idx=[t for t,x in enumerate(days) if '2021-01-04'<=x<=end]
 rets=[]; ns=[]; tm={}; pw=None; pt=None
 for t in idx:
  m=valid[t]&mask_fn(t); ns.append(int(m.sum())); r=float(np.mean(Rc[t,m])); rets.append(r)
  if pw is not None:
   tgt=np.where(m,1.0/m.sum(),0.0); tm[days[pt][:7]]=tm.get(days[pt][:7],0)+0.5*float(np.abs(pw-tgt).sum())
  w=np.zeros(N); w[m]=(1.0/m.sum())*(1+Rc[t,m])/(1+r); pw=w; pt=t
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
  for mo,to in tm.items(): f*=(1-c*to)
  costs[c]=float(nav[-1]*f)
 return dict(days=len(idx),sd=int(sum(ns)),dn=float(np.mean(ns)),gross=float(nav[-1]),dd=dd,seg=seg,
  yearly=yearly,wk_n=len(wk),wk_t=tstat(wk),turn=float(sum(tm.values())),costs=costs,rets=rets,idx=idx)
masks={'ALL':lambda t:np.ones(N,bool),'FILT_sameday':lambda t:(~isST[t])&(Cf[t]>=3),
       'PIT_lag1':lambda t:np.isfinite(C[t-1])&(V[t-1]>0)&(~isST[t-1])&(Cf[t-1]>=3)}
res={}
for nm,mf in masks.items():
 for end,tag in [('2026-11-30','orig'),('2026-12-14','ext1214')]:
  k=k2(mf,end); res[(nm,tag)]=k
  print(f"K2 {nm} {tag} end={end} days={k['days']} stock_days={k['sd']} daily_n={k['dn']:.1f} gross={k['gross']:.4f} maxDD={k['dd']:.4f} seg21-23={k['seg']['2021-23']:.4f} seg24-26={k['seg']['2024-26']:.4f} wk_n={k['wk_n']} wk_t={k['wk_t']:.2f} turnover={k['turn']:.4f} costs="+str({c:round(v,4) for c,v in k['costs'].items()}))
  print("  yearly="+str({y:round(v,4) for y,v in sorted(k['yearly'].items())}))
for nm in masks:
 o,e=res[(nm,'orig')],res[(nm,'ext1214')]
 print(f"K2_DIFF {nm} ext/orig_gross={e['gross']/o['gross']:.4f} ext_minus_orig={e['gross']-o['gross']:+.4f} cost0.5 {o['costs'][0.005]:.4f}->{e['costs'][0.005]:.4f}")
# extension daily returns (attribution)
for nm in masks:
 k=res[(nm,'ext1214')]
 print(f"EXT_DAILY {nm} "+str({days[t]:round(float(r),6) for t,r in zip(k['idx'][-10:],k['rets'][-10:])}))
d=res[('FILT_sameday','orig')]['rets']-res[('ALL','orig')]['rets']
print(f"K2 FILT-ALL orig daily_diff_mean_pct={100*d.mean():.4f} paired_t={tstat(d):.2f} ratio={res[('FILT_sameday','orig')]['gross']/res[('ALL','orig')]['gross']:.4f}")
print(f"ANCHOR_CHECK K1 {K1o['hit']}/{K1o['den']}={K1o['pct']:.4f}% (2889:1519/687993=0.2208%) ALL={res[('ALL','orig')]['gross']:.4f}(1.3631) FILT={res[('FILT_sameday','orig')]['gross']:.4f}(1.5202) FILTcost0.5={res[('FILT_sameday','orig')]['costs'][0.005]:.4f}(2889:1.4123/旧1.4140) PIT={res[('PIT_lag1','orig')]['gross']:.4f}(4007:1.3397)")
print('formal_pass=0')
# vs 2889 extension-to-2026-12-08 anchors (labelled, from 2889 report)
print(f"VS2889_EXT1208 ALL 1.3626->1.3865 factor={1.3865/1.3626:.4f} FILT 1.5219->1.5516 factor={1.5516/1.5219:.4f} FILTcost0.5 1.4133->1.4406")
print(f"PIT_DIFF vs4007 1.3400-1.3397={1.3400-1.3397:+.4f} (mask valid/traded combo detail, unverified)")
