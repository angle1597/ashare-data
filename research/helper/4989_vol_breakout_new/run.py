#!/usr/bin/env python3
"""4989 缩量后放量突破(新规则,事前写定,试验数=1规则x2持有期).
机制: 长期低成交额(无人关注/筹码沉淀)后首次量比>=2且收涨3-7%, 可能为资金进场
启动日; 若为真启动, 后续5-10日延续可达大涨; 若只是异动出货则回落. 本项验证之.
信号t收盘信息: amt20截面分位<=0.2 & 量比 V[t]/mean(V[t-20:t])>=2 & 前20日无量比>=2(首次)
& 当日收益3-7% & 主板 & 非ST(点时isST) & 收盘>=3 & 上市>=120日.
入场t+1开盘(涨停封死不买), 持5日(en+4收盘)主判/10日诊断, 跌停顺延<=60日.
篮子: 单票序贯不重叠1万整手,30种子; 五线同548口径; 全过才奇偶分半."""
import numpy as np, json
WORK='/home/hatch/workspace/18w-work'; DATA=WORK+'/data'; CAP=10000.0
d=np.load(f'{DATA}/cache_full5_v2.npz',allow_pickle=False)
O,H,L,C,V=(d[k].astype(float) for k in 'OHLCV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape; print('panel',T,N,days[0],days[-1])
b=np.load(f'{WORK}/bs_aligned_v2.npz',allow_pickle=False); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
yrs=np.array([int(x[:4]) for x in days]); jdx=np.arange(N)
def rsum(x,w):
 cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
Vv=np.nan_to_num(V); vmean20=np.full_like(C,np.nan); vmean20[20:]=rsum(Vv,20)[:-20]/20
volratio=np.where(vmean20>0,Vv/np.where(vmean20>0,vmean20,np.nan),np.nan)
hot=(volratio>=2); hot_prior20=np.zeros_like(hot); hot_prior20[20:]=rsum(hot,20)[:-20]>0
nhist=np.cumsum(traded,0)
elig=main&traded&~isST&(Cf>=3)&(nhist>=120)&(amt20>0)
# amt20 cross-sectional pct on elig
amtp=np.full_like(C,np.nan)
for t in range(T):
 idx=np.where(elig[t])[0]
 if len(idx)<300: continue
 o=np.argsort(np.argsort(amt20[t,idx])); amtp[t,idx]=(o+0.5)/len(idx)
s=days.index('2021-01-04'); e=days.index('2026-11-30')
cold=elig&(amtp<=0.2)
f1=cold&(volratio>=2); f2=f1&~hot_prior20; sig=f2&(R>=0.03)&(R<=0.07)
for nm,m in [('elig',elig),('cold_amt20pct<=0.2',cold),('volratio>=2',f1),('first_in_20d',f2),('ret3-7pct_signal',sig)]:
 print('FUNNEL',nm,int(m[s:e].sum()),'days',int((m[s:e].sum(1)>0).sum()))
sig_days=[t for t in range(s,e) if sig[t].any()]  # entry t+1<=e
_sell=np.isfinite(C)&(R>-0.095)
_next=np.full((T,N),T-1,dtype=np.int32); _nxt=np.full(N,T-1,dtype=np.int32)
for _t in range(T-1,-1,-1):
 _nxt=np.where(_sell[_t],_t,_nxt); _next[_t]=_nxt
def defer(ex):
 ex=np.minimum(_next[np.minimum(ex,T-1),jdx],np.minimum(ex+60,T-1))
 return ex,(ex<T)&np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
def build(hold,parity=None):
 by={}; sk=dict(no_open=0,st_en=0,sealed=0,lot0=0,exit_void=0)
 for t in sig_days:
  en=t+1; ex_tgt=en+hold-1
  if ex_tgt>=T: continue
  sel=np.where(sig[t])[0]
  if parity is not None: sel=np.array([i for i in sel if int(syms[i][-1])%2==parity],dtype=int)
  if len(sel)==0: continue
  ex_all,ok=defer(np.full(N,ex_tgt,dtype=np.int32)); lst=[]
  for i in sel:
   o=O[en,i]
   if not np.isfinite(o) or o<=0: sk['no_open']+=1; continue
   if isST[en,i]: sk['st_en']+=1; continue
   if o>=1.095*Cf[t,i]: sk['sealed']+=1; continue
   sh=int(CAP//(o*100))*100
   if sh<=0: sk['lot0']+=1; continue
   if not ok[i]: sk['exit_void']+=1; continue
   lst.append(dict(en=int(en),ex=int(ex_all[i]),i=int(i),sym=syms[i],f=float(sh*o/CAP),
     r=float(C[ex_all[i],i]/o-1),yr=int(yrs[en]),date=days[en]))
  if lst: by[en]=lst
 print(f'hold{hold} parity={parity} buyable={sum(len(v) for v in by.values())} days={len(by)} skips={sk}')
 return by,sk
def control(hold):
 by={}
 for t in sig_days:
  en=t+1; ex_tgt=en+hold-1
  if ex_tgt>=T: continue
  eligc=np.where(main&np.isfinite(O[en])&(O[en]>0)&~isST[en]&(Cf[t]>=3)&(O[en]<1.095*Cf[t]))[0]
  ex_all,ok=defer(np.full(N,ex_tgt,dtype=np.int32)); eligc=eligc[ok[eligc]]; lst=[]
  for i in eligc:
   o=O[en,i]; sh=int(CAP//(o*100))*100
   if sh<=0: continue
   lst.append(dict(en=int(en),ex=int(ex_all[i]),i=int(i),sym=syms[i],f=float(sh*o/CAP),
     r=float(C[ex_all[i],i]/o-1),yr=int(yrs[en]),date=days[en]))
  if lst: by[en]=lst
 return by
def basket(by,seed,cost):
 rng=np.random.default_rng(seed); taken=[]; free=-1; cap=1.0
 for t in sorted(by):
  if t<=free: continue
  tr=by[t][int(rng.integers(len(by[t])))]; taken.append(tr); free=tr['ex']
  cap*=1+tr['f']*(tr['r']-cost)
 return dict(terminal=cap,trades=taken)
def evaluate(by,ctrl_by,label):
 runs=[basket(by,sd,0.005) for sd in range(30)]; terms=np.array([r['terminal'] for r in runs])
 cruns=[basket(ctrl_by,1000+sd,0.005) for sd in range(30)]; cmed=float(np.median([r['terminal'] for r in cruns]))
 ev=[x for v in by.values() for x in v]; rs=np.array([x['r']-0.005 for x in ev])
 hit10=[Cf[min(x['en']+9,T-1),x['i']]/O[x['en'],x['i']]-1>=0.5 for x in ev]
 med=float(np.median(terms)); p10=float(np.percentile(terms,10))
 sg={}
 for name,m in (('21-23',lambda y:y<=2023),('24-26',lambda y:y>=2024)):
  vals=[float(np.prod([1+x['f']*(x['r']-0.005) for x in r['trades'] if m(x['yr'])])) if any(m(x['yr']) for x in r['trades']) else np.nan for r in runs]
  sg[name]=round(float(np.nanmedian(vals)),4)
 rng=np.random.default_rng(20261216); bt=[]
 for r in runs:
  if not r['trades']: continue
  fac=np.array([1+x['f']*(x['r']-0.005) for x in r['trades']])
  idx=rng.integers(0,len(fac),size=(500,len(fac))); bt.extend(np.prod(fac[idx],axis=1).tolist())
 bp10=float(np.percentile(bt,10)); inc=med-cmed
 # weekly equal-weight t of event net returns (ISO week of entry)
 import datetime as dt
 wk={}
 for x in ev:
  k=dt.date.fromisoformat(x['date']).isocalendar()[:2]; wk.setdefault(k,[]).append(x['r']-0.005)
 wm=np.array([np.mean(v) for v in wk.values()])
 wt=float(wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm)))) if len(wm)>2 else float('nan')
 cost_med={str(c):round(float(np.median([basket(by,sd,c)['terminal'] for sd in range(30)])),4) for c in (0.0025,0.005,0.01)}
 lines=dict(median_gt_144=bool(med>1.44),segments_gt_1=bool(sg['21-23']>1 and sg['24-26']>1),
  p10_gt_1=bool(p10>1),inc_gt_02=bool(inc>0.2),boot_p10_gt_1=bool(bp10>1))
 res=dict(label=label,event=dict(n=len(ev),mean_net=round(float(rs.mean()),4),med_net=round(float(np.median(rs)),4),
   hit=round(float((rs>0).mean()),3),hit10_50pct=round(float(np.mean(hit10)),4),
   weekly_t=round(wt,4),weeks=len(wm),weekly_mean=round(float(wm.mean()),4)),
  basket=dict(median=round(med,4),p10=round(p10,4),p90=round(float(np.percentile(terms,90)),4),
   segments=sg,random_median=round(cmed,4),random_increment=round(inc,4),
   boot_p10=round(bp10,4),cost_medians=cost_med,
   n_trades_median=int(np.median([len(r['trades']) for r in runs]))),
  lines=lines,pass_count=int(sum(lines.values())),passes=bool(all(lines.values())))
 print(label,json.dumps(res,ensure_ascii=False)); return res
out={}
by5,sk5=build(5); ctrl5=control(5); out['A_hold5']=dict(skips=sk5,**evaluate(by5,ctrl5,'A_hold5'))
by10,sk10=build(10); ctrl10=control(10); out['B_hold10_diag']=dict(skips=sk10,**evaluate(by10,ctrl10,'B_hold10_diag'))
if out['A_hold5']['passes']:
 print('A PASSES 5/5 -> split-half parity')
 out['split_half']={}
 for parity,name in ((1,'odd'),(0,'even')):
  by,sk=build(5,parity=parity); out['split_half'][name]=dict(skips=sk,**evaluate(by,ctrl5,f'split_{name}'))
else:
 out['split_half']='not_triggered'
print('formal_pass=',1 if out['A_hold5']['passes'] and isinstance(out.get('split_half'),dict) and all(v['passes'] for v in out['split_half'].values()) else 0)
