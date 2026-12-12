#!/usr/bin/env python3
"""977 W4的2026-08左尾7笔逐笔构成 vs 同月非左尾8笔: 入场日/出场日/昨收/开盘比/rp60/gross/净05, 只描述不立过滤. 复用972引擎口径(942延后面板, 冻结W4, 左尾gross<=-0.05). trials=1."""
import hashlib, json, collections, datetime, os
import numpy as np, pandas as pd
from scipy import stats
H942=os.path.expanduser("~/workspace/helper942")
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
print('SHA cache_ext',sha(f'{H942}/cache_full5_v3_ext.npz'))
print('SHA bs_ext',sha(f'{H942}/bs_aligned_v3_ext.npz'))
d=np.load(f'{H942}/cache_full5_v3_ext.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{H942}/bs_aligned_v3_ext.npz'); ISST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
print(f'panel {T}x{N} {days[0]}..{days[-1]}')
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
valid=np.isfinite(C)&~bad; LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy()
L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid='ignore',divide='ignore'):
 rp60=(Cf-L60)/(H60-L60)
S=days.index('2021-01-04'); didx={x:i for i,x in enumerate(days)}
def exit_next(en,i):
 x=en+1
 while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
 return x if x<T and np.isfinite(C[x,i]) else None
def lotf(p):
 sh=int(10000//(p*100))*100; return sh*p/10000 if sh>0 else 0.0

sig={}
for t in range(S+1,T):
 cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)
               &np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
 if len(cand)==0: continue
 op=O[t,cand]/Cf[t-1,cand]
 keep=cand[(op>=0.96)&(op<=0.97)]
 if len(keep): sig[t]=[int(i) for i in keep]
def ev(t,i):
 x=exit_next(t,i)
 r=float(C[x,i]/O[t,i]-1) if x is not None else None
 return dict(en=days[t],yr=int(days[t][:4]),t=t,sym=syms[i],
  prev_close=round(float(Cf[t-1,i]),4),open=round(float(O[t,i]),4),
  op=round(float(O[t,i]/Cf[t-1,i]),4),rp60=round(float(rp60[t-1,i]),4),
  prev_ret=round(float(R[t-1,i]),4),
  ex=days[x] if x is not None else None,
  ex_close=round(float(C[x,i]),4) if x is not None else None,
  hold_td=(x-t) if x is not None else None,
  entry_intra=round(float(C[t,i]/O[t,i]-1),4) if np.isfinite(C[t,i]) else None,
  post_entry=round(float(C[x,i]/C[t,i]-1),4) if x is not None and np.isfinite(C[t,i]) else None,
  gross=round(r,4) if r is not None else None,
  net05=round(r-0.005,4) if r is not None else None,f=round(lotf(O[t,i]),4))
all_ev=[ev(t,i) for t in sorted(sig) for i in sig[t]]
anchor=[e for e in all_ev if e['t']<didx['2026-11-30']]
ext=[e for e in all_ev if e['t']<didx['2026-12-11']]
assert all(e['gross'] is not None for e in ext), '全期255笔应全部到期'
print(f"COUNT anchor(<2026-11-30)={len(anchor)} ext(<2026-12-11)={len(ext)} entry1211={len(all_ev)-len(ext)}")
assert (len(anchor),len(ext))==(247,255), '942/948计数未复现'

def is_left(e): return e['gross']<=-0.05
def is_tail(e): return e['gross']<=-0.10
aug=sorted([e for e in ext if e['en'][:7]=='2026-08'],key=lambda x:(x['en'],x['sym']))
left=[e for e in aug if is_left(e)]; non=[e for e in aug if not is_left(e)]
assert (len(aug),len(left),len(non))==(15,7,8),(len(aug),len(left),len(non))
assert all(e['gross']<=-0.05 for e in left) and all(e['gross']>-0.05 for e in non)
print(f"ASSERT977 aug2026_n={len(aug)} left_gross_le_-0.05={len(left)} nonleft={len(non)} left_share={len(left)/len(aug):.4f} tail_le_-0.10={sum(1 for e in aug if is_tail(e))}")
import datetime as _dt
weeks=set(); edays=set()
for e in ext:
 d=_dt.date.fromisoformat(e['en']); weeks.add(d.isocalendar()[:2]); edays.add(e['en'])
print(f"INDEP 事件{len(ext)} 入场日数={len(edays)} 独立ISO周数={len(weeks)} aug入场日={len(set(e['en'] for e in aug))} left入场日={len(set(e['en'] for e in left))} non入场日={len(set(e['en'] for e in non))}")
print(f"ENTRY_RANGE ext入场 {ext[0]['en']}..{ext[-1]['en']} aug入场 {aug[0]['en']}..{aug[-1]['en']} aug出场 {min(e['ex'] for e in aug)}..{max(e['ex'] for e in aug)}")
for y in range(2021,2027):
 evs=[e for e in ext if e['yr']==y]
 print(f"YEAR977 {y} n={len(evs)} left={sum(1 for e in evs if is_left(e))} tail={sum(1 for e in evs if is_tail(e))}")
for lab,evs in [('2021-23',[e for e in ext if e['yr']<=2023]),('2024-26',[e for e in ext if e['yr']>=2024]),('2021-25',[e for e in ext if e['yr']<=2025]),('2026',[e for e in ext if e['yr']==2026]),('ALL255',ext)]:
 print(f"SEG977 {lab} n={len(evs)} left={sum(1 for e in evs if is_left(e))} left_share={sum(1 for e in evs if is_left(e))/len(evs):.4f} tail={sum(1 for e in evs if is_tail(e))} gross_med={float(np.median([e['gross'] for e in evs])):.4f} gross_mean={float(np.mean([e['gross'] for e in evs])):.4f}")
def logsum(evs): return float(np.sum(np.log1p(np.array([e['f'] for e in evs])*(np.array([e['gross'] for e in evs])-0.005)))) if evs else 0.0
def dist(label,evs):
 def q(k):
  a=np.array([e[k] for e in evs if e[k] is not None],dtype=float)
  return dict(min=round(float(a.min()),4),p25=round(float(np.percentile(a,25)),4),med=round(float(np.median(a)),4),mean=round(float(a.mean()),4),p75=round(float(np.percentile(a,75)),4),max=round(float(a.max()),4),sum=round(float(a.sum()),4))
 out=dict(label=label,n=len(evs),prev_close=q('prev_close'),op=q('op'),rp60=q('rp60'),gross=q('gross'),net05=q('net05'),
  entry_intra=q('entry_intra'),post_entry=q('post_entry'),f=q('f'),
  pc_lt5=sum(1 for e in evs if e['prev_close']<5),pc_5_10=sum(1 for e in evs if 5<=e['prev_close']<10),
  pc_10_20=sum(1 for e in evs if 10<=e['prev_close']<20),pc_ge20=sum(1 for e in evs if e['prev_close']>=20),
  pc_ge50=sum(1 for e in evs if e['prev_close']>=50),
  op_lt0965=sum(1 for e in evs if e['op']<0.965),op_ge0965=sum(1 for e in evs if e['op']>=0.965),
  rp_le025=sum(1 for e in evs if e['rp60']<=0.25),rp_025_04=sum(1 for e in evs if 0.25<e['rp60']<=0.4),rp_gt04=sum(1 for e in evs if e['rp60']>0.4),
  gross_le_010=sum(1 for e in evs if e['gross']<=-0.10),gross_m010_m008=sum(1 for e in evs if -0.10<e['gross']<=-0.08),
  gross_m008_m005=sum(1 for e in evs if -0.08<e['gross']<=-0.05),gross_m005_0=sum(1 for e in evs if -0.05<e['gross']<=0),
  gross_0_005=sum(1 for e in evs if 0<e['gross']<=0.05),gross_gt005=sum(1 for e in evs if e['gross']>0.05),
  win=sum(1 for e in evs if e['gross']>0),neg=sum(1 for e in evs if e['gross']<0),zero=sum(1 for e in evs if e['gross']==0),
  hold_counts=dict(collections.Counter(e['hold_td'] for e in evs)),
  entry_dates=dict(sorted(collections.Counter(e['en'] for e in evs).items())),
  exit_dates=dict(sorted(collections.Counter(e['ex'] for e in evs).items())),
  logsum_net05=round(logsum(evs),4))
 print('DIST977',json.dumps(out,ensure_ascii=False)); return out
print('\n分组分布 左尾7 vs 非左尾8 vs 全15:')
dist('2026-08左尾7',left); dist('2026-08非左尾8',non); dist('2026-08全部15',aug)
# 中位/均值差(左-非)只描述
for k in ('prev_close','op','rp60','gross','net05','entry_intra','post_entry','f'):
 la=np.array([e[k] for e in left],float); na=np.array([e[k] for e in non],float)
 print(f"DIFF977 {k} med_left={float(np.median(la)):.4f} med_non={float(np.median(na)):.4f} med_diff={float(np.median(la)-np.median(na)):.4f} mean_left={float(la.mean()):.4f} mean_non={float(na.mean()):.4f} mean_diff={float(la.mean()-na.mean()):.4f}")
print('\n逐笔15笔(按入场日,代码): 代码 入场日 出场日 昨收 开盘 开盘比 rp60 gross 净05 持有 f 组')
for e in aug:
 print('TRADE977',json.dumps({**{k:e[k] for k in ('sym','en','ex','prev_close','open','op','rp60','prev_ret','entry_intra','post_entry','hold_td','gross','net05','f')},'group':'左尾' if is_left(e) else '非左尾','tail':is_tail(e)},ensure_ascii=False))
print('\n左尾7笔(按gross升序):')
for e in sorted(left,key=lambda x:x['gross']):
 print('LEFT7',e['sym'],e['en'],e['ex'],f"prev_close={e['prev_close']} op={e['op']} rp60={e['rp60']} gross={e['gross']} net05={e['net05']} hold={e['hold_td']} f={e['f']}")
print('非左尾8笔(按gross升序):')
for e in sorted(non,key=lambda x:x['gross']):
 print('NON8',e['sym'],e['en'],e['ex'],f"prev_close={e['prev_close']} op={e['op']} rp60={e['rp60']} gross={e['gross']} net05={e['net05']} hold={e['hold_td']} f={e['f']}")
# 左尾各笔在15笔中的分位(<=该值占比)只描述
for e in sorted(left,key=lambda x:x['gross']):
 ranks={k:round(float(np.mean([x[k]<=e[k] for x in aug])),4) for k in ('prev_close','op','rp60','gross')}
 print('RANK15_LEFT',e['en'],e['sym'],json.dumps(ranks,ensure_ascii=False))
print('trials=1 (977只描述逐笔构成, 禁止立过滤/调参/选阈值)')


# 组合层复刻948 (P2表对账)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
def portfolio(end):
 e=didx[end]; sg={t:v for t,v in sig.items() if t<e}
 fin=np.zeros((30,3)); ntr=[]; curves=[]
 for sd in range(30):
  rng=np.random.default_rng(sd); tl=[]; free=S
  for en in sorted(sg):
   if en<free or en>=e: continue
   idx=[i for i in sg[en] if np.isfinite(O[en,i])]
   if not idx: continue
   i=int(rng.choice(idx)); x=exit_next(en,i)
   if x is None or x<=en: continue
   tl.append((en,x,i)); free=x+1
  taken=[]; free2=S
  for en,x,i in tl:
   if en<free2: continue
   f=lotf(O[en,i])
   if f<=0: continue
   taken.append((en,x,i,f)); free2=x+1
  for ci,c in enumerate((0.0025,0.005,0.01)):
   eq=1.0
   for en,x,i,f in taken: eq*=1+f*(C[x,i]/O[en,i]-1-c)
   fin[sd,ci]=eq
  ntr.append(len(taken)); curve=np.ones(e-S+1); eq=1.0; ti=0
  for t in range(S,e+1):
   while ti<len(taken) and taken[ti][1]==t:
    en,x,i,f=taken[ti]; eq*=1+f*(C[x,i]/O[en,i]-1-0.005); ti+=1
   curve[t-S]=eq
  curves.append(curve)
 mdd=np.array([(cv/np.maximum.accumulate(cv)-1).min() for cv in curves])
 medcurve=curves[int(np.argsort(fin[:,1])[15])]
 bl=np.cumprod(1+mret[S+1:e+1]); bench=float(bl[-1]); bmdd=float((bl/np.maximum.accumulate(bl)-1).min())
 def wk(v,dd):
  lr=np.diff(np.log(np.maximum(v,1e-12))); out={}
  for i,dstr in enumerate(dd[1:]):
   k=datetime.date.fromisoformat(dstr).isocalendar()[:2]; out[k]=out.get(k,0)+lr[i]
  return out
 a=wk(medcurve,days[S:e+1]); bb=wk(np.concatenate([[1.0],bl]),days[S:e+1])
 keys=sorted(set(a)&set(bb)); av=np.array([a[k] for k in keys]); df=np.array([a[k]-bb[k] for k in keys])
 yr={}
 for y in range(2021,2027):
  idx=[i for i,x in enumerate(days[S:e+1]) if x[:4]==str(y)]
  if idx: yr[y]=round(float(medcurve[idx[-1]]/(medcurve[max(idx[0]-1,0)] if y>2021 else 1.0)),4)
 out=dict(end=end,signals=sum(len(v) for v in sg.values()),ntr_med=int(np.median(ntr)),
  costs={str(c):dict(med=round(float(np.median(fin[:,i])),4),p10=round(float(np.percentile(fin[:,i],10)),4),
   p90=round(float(np.percentile(fin[:,i],90)),4),mdd_med=round(float(np.median(mdd)),4)) for i,c in enumerate((0.0025,0.005,0.01))},
  yearly05_medseed=yr,bench=round(bench,4),bench_mdd=round(bmdd,4),
  weekly_n=len(keys),weekly_t=round(float(stats.ttest_1samp(av,0).statistic),3),
  weekly_t_vs_bench=round(float(stats.ttest_1samp(df,0).statistic),3))
 print('PORT',json.dumps(out,ensure_ascii=False)); return out
print('\nPORT组合对账:')
portfolio('2026-11-30'); portfolio('2026-12-11')
portfolio(max(x for x in days if x<='2023-12-31'))
print('trials=1 frozen, descriptive only, no tuning')
print('DONE')
