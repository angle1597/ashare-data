#!/usr/bin/env python3
"""948 W4 12月新信号构成: 942延段信号247->255的8笔逐笔落点/收益(至12-11可算部分)
与2026年内分布对照, 只描述. 冻结W4中心格 trials=1, 不调参.
口径同942/944: t-1涨停(R>=0.095)且t-2未涨停, 主板v2, 时点isST剔除(t-1), 昨收>=3,
rp60(t-1)<=0.5, 开盘/昨收 in [0.96,0.97] 开盘买, 次日收盘卖(缺失/跌停顺延), T+1可执行.
942计数口径: end=E 时入场日 t<E. 故247=入场<2026-11-30, 255=入场<2026-12-11,
新增8笔入场日在[2026-11-30, 2026-12-11). 入场=2026-12-11者未计入255, 单列未到期.
数据: ~/workspace/helper942/*_v3_ext.npz (942延后, 本地, 不联网; 12-09~11 isST占位False未核实).
组合层复刻942 w4() 两遍式 seeds0-29 单只1万100股取整, 仅作P2固定表对账."""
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
rp60=(Cf-L60)/(H60-L60)
S=days.index('2021-01-04'); didx={x:i for i,x in enumerate(days)}
def exit_next(en,i):
 x=en+1
 while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
 return x if x<T and np.isfinite(C[x,i]) else None
def lotf(p):
 sh=int(10000//(p*100))*100; return sh*p/10000 if sh>0 else 0.0

# 信号全集: 入场 t in (S, T)  (t=T-1=2026-12-11 单列未到期, 不计入255)
sig={}; funnel=collections.Counter(); cand_by_day={}
for t in range(S+1,T):
 cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)
               &np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
 cand_by_day[t]=cand
 if len(cand)==0: continue
 op=O[t,cand]/Cf[t-1,cand]
 keep=cand[(op>=0.96)&(op<=0.97)]
 if len(keep): sig[t]=[int(i) for i in keep]
def ev(t,i):
 x=exit_next(t,i)
 r=float(C[x,i]/O[t,i]-1) if x is not None else None
 return dict(en=days[t],t=t,sym=syms[i],prev_close=round(float(Cf[t-1,i]),4),
  open=round(float(O[t,i]),4),op=round(float(O[t,i]/Cf[t-1,i]),4),
  rp60=round(float(rp60[t-1,i]),4),prev_ret=round(float(R[t-1,i]),4),
  ex=days[x] if x is not None else None,ex_close=round(float(C[x,i]),4) if x is not None else None,
  hold_td=(x-t) if x is not None else None,
  gross=round(r,4) if r is not None else None,
  net05=round(r-0.005,4) if r is not None else None,f=round(lotf(O[t,i]),4))
all_ev=[ev(t,i) for t in sorted(sig) for i in sig[t]]
anchor=[e for e in all_ev if e['t']<didx['2026-11-30']]
mid=[e for e in all_ev if e['t']<didx['2026-12-08']]
ext=[e for e in all_ev if e['t']<didx['2026-12-11']]
new8=[e for e in all_ev if didx['2026-11-30']<=e['t']<didx['2026-12-11']]
extra1211=[e for e in all_ev if e['t']==didx['2026-12-11']]
print(f"COUNT anchor(<2026-11-30)={len(anchor)} mid(<2026-12-08)={len(mid)} ext(<2026-12-11)={len(ext)} new8={len(new8)} entry1211_not_in_255={len(extra1211)}")
assert (len(anchor),len(mid),len(ext),len(new8))==(247,251,255,8), '942计数未复现'
print('\nNEW8逐笔 (入场日 代码 昨收 开盘 开盘比 rp60 昨涨幅 出场日 出场收 持有交易日 毛收益 净收益0.5% 仓位分数):')
for e in new8: print(json.dumps(e,ensure_ascii=False))
print('ENTRY_2026-12-11 未计入255/未到期(收益未核实):')
for e in extra1211: print(json.dumps({**e,'gross':'未核实','net05':'未核实'},ensure_ascii=False))
# 漏斗: 新增窗口 vs 2026此前
def funnel_stat(t0,t1,label):
 cand=sum(len(cand_by_day[t]) for t in range(t0,t1)); band=sum(len(sig.get(t,[])) for t in range(t0,t1))
 days_n=t1-t0
 print(f"FUNNEL {label} 入场日[{days[t0]},{days[t1-1]}] 交易日={days_n} 候选={cand} 候选/日={cand/days_n:.2f} 落带={band} 落带率={band/max(cand,1):.4f}")
 return cand,band
print('FUNNEL逐日 new8窗口 (入场日 昨涨停数 候选 落带):')
for t in range(didx['2026-11-30'],didx['2026-12-11']):
 print(f"  {days[t]} LUprev={int(LU[t-1].sum())} cand={len(cand_by_day[t])} band={len(sig.get(t,[]))}")
funnel_stat(didx['2026-11-30'],didx['2026-12-11'],'new8窗口')
funnel_stat(didx['2026-01-05'] if '2026-01-05' in didx else min(t for t in range(T) if days[t]>='2026-01-01'),didx['2026-11-30'],'2026此前(至11-27入场)')
# 分布对照
def dist(ev,label):
 done=[e for e in ev if e['gross'] is not None]; r=np.array([e['gross'] for e in done])
 op=np.array([e['op'] for e in ev]); rp=np.array([e['rp60'] for e in ev]); pc=np.array([e['prev_close'] for e in ev])
 out=dict(label=label,n=len(ev),n_done=len(done),n_unmatured=len(ev)-len(done),
  op_mean=round(float(op.mean()),4),op_med=round(float(np.median(op)),4),
  op_min=round(float(op.min()),4),op_max=round(float(op.max()),4),
  op_lowhalf_share=round(float((op<0.965).mean()),3),
  rp60_med=round(float(np.median(rp)),4),rp60_mean=round(float(rp.mean()),4),
  prev_close_med=round(float(np.median(pc)),2),
  gross_mean=round(float(r.mean()),4) if len(r) else None,
  gross_med=round(float(np.median(r)),4) if len(r) else None,
  win=round(float((r>0).mean()),3) if len(r) else None,
  net05_mean=round(float(r.mean()-0.005),4) if len(r) else None,
  t_gross=round(float(r.mean()/(r.std(ddof=1)/np.sqrt(len(r)))),2) if len(r)>1 else None,
  logsum_net05=round(float(np.sum(np.log1p(np.array([e['f'] for e in done])*(r-0.005)))),4) if len(r) else None,
  hold_gt1=sum(1 for e in done if e['hold_td']>1))
 print('DIST',json.dumps(out,ensure_ascii=False)); return out
print('\nDIST对照:')
dist(new8,'new8(入场2026-11-30..12-10)')
dist([e for e in anchor if e['en'][:4]=='2026'],'2026此前(入场<2026-11-30)')
dist([e for e in ext if e['en'][:4]=='2026'],'2026含new8(入场<2026-12-11)')
dist([e for e in anchor if e['en'][:4]<='2025'],'2021-25')
dist(anchor,'全样本锚247')
print('\n2026逐月 (按入场月):')
for m in range(1,13):
 ev=[e for e in ext if e['en'][:7]==f'2026-{m:02d}']
 if not ev: print(f"2026-{m:02d} n=0"); continue
 r=np.array([e['gross'] for e in ev if e['gross'] is not None])
 print(f"2026-{m:02d} n={len(ev)} gross_mean={r.mean():.4f} gross_med={np.median(r):.4f} win={(r>0).mean():.3f} op_mean={np.mean([e['op'] for e in ev]):.4f} rp60_med={np.median([e['rp60'] for e in ev]):.4f}")
# 组合层复刻942 (P2表对账, end=2026-12-11 与锚2026-11-30)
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
# 两段: 2021-23终值中位(0.5%) 与 2024-26比值, 同942
p23=portfolio('2023-12-31') if '2023-12-31' in didx else portfolio(max(x for x in days if x<='2023-12-31'))
print('trials=1 frozen, descriptive only, no tuning')
print('DONE')
