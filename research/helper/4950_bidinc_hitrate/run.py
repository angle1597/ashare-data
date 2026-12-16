#!/usr/bin/env python3
"""4950 复核632: 中标后31-365日增持计划×低位冷票. 冻结定义照抄632脚本,0新参.
加诊断:10日+50%命中(原口径)/三档成本/两段/逐年/周t/等权对照. 不调参."""
import hashlib, json, glob, datetime as dt
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view
WORK='/home/hatch/workspace/18w-work'; DATA=WORK+'/data'
ANN='/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified'
CAP=10000.0
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605','cache SHA STOP'
assert sha(f'{WORK}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf','bs SHA STOP'
print('SHA GATE PASSED')
d=np.load(f'{DATA}/cache_full5_v2.npz',allow_pickle=False)
O,C,V=d['O'].astype(float),d['C'].astype(float),d['V'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape; assert (T,N)==(1500,3446)
b=np.load(f'{WORK}/bs_aligned_v2.npz',allow_pickle=False); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
print(f'universe T={T} N={N} days {days[0]}..{days[-1]} (v2主板含退市,点时isST)')
day_idx={x:i for i,x in enumerate(days)}; code_idx={}
for i,s in enumerate(syms): code_idx.setdefault(s[-6:],i)
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
yrs=np.array([int(x[:4]) for x in days]); jdx=np.arange(N)
s=days.index('2021-01-04'); e=days.index('2026-11-30')
rows=[]
for f in sorted(glob.glob(f'{ANN}/ann_classified_20??.csv')):
 rows.append(pd.read_csv(f,usecols=['code','signal_date','category','stage','title'],dtype={'code':str}))
allr=pd.concat(rows,ignore_index=True)
allr['code']=allr.code.astype(str).str.zfill(6); allr['signal_date']=allr.signal_date.astype(str).str[:10]
prior=allr[(allr.category=='contract')&(allr.title.str.contains('中标',na=False))&(~allr.title.str.contains('终止|取消|候选人|预中标|拟中标',na=False))]
pmap={}
for c,sd in zip(prior.code,prior.signal_date): pmap.setdefault(c,[]).append(dt.date.fromisoformat(sd))
trig=allr[(allr.category=='increase')&(allr.stage=='plan')&(~allr.title.str.contains('终止|取消',na=False))].sort_values(['code','signal_date']).drop_duplicates(['code','signal_date'])
n_raw=len(trig); seq=[]
for _,row in trig.iterrows():
 dd=dt.date.fromisoformat(row.signal_date)
 if any(31<=(dd-d0).days<=365 for d0 in pmap.get(row.code,[])): seq.append((row.code,row.signal_date))
n_seq=len(seq); keep=[]; last={}
for c,sd in seq:
 dd=dt.date.fromisoformat(sd)
 if c not in last or (dd-last[c]).days>180: keep.append((c,sd)); last[c]=dd
n_ctrl_raw=len(keep)
pos60=np.full((T,N),np.nan)
for j0 in range(0,N,512):
 w=sliding_window_view(Cf[:,j0:j0+512],60,axis=0)
 mn=np.nanmin(w,axis=2); mx=np.nanmax(w,axis=2)
 pos60[59:,j0:j0+512]=np.where(mx>mn,(Cf[59:,j0:j0+512]-mn)/np.where(mx>mn,mx-mn,np.nan),np.nan)
inc=np.zeros((T,N),bool); n_lowcold_drop=0; n_before=0; n_mapped=0
for code,sd in keep:
 if sd not in day_idx or code not in code_idx: continue
 t=day_idx[sd]; i=code_idx[code]; n_mapped+=1
 if t<61 or not (np.isfinite(pos60[t-1,i]) and pos60[t-1,i]<=0.40 and Cf[t-1,i]/Cf[t-21,i]-1<=0):
  n_lowcold_drop+=1; continue
 n_before+=1; inc[t,i]=True
sig=inc.copy(); sig[:s]=False; sig[e+1:]=False
funnel=dict(inc_plan_raw=n_raw,sequence=n_seq,dedup=n_ctrl_raw,mapped=n_mapped,lowcold_drop=n_lowcold_drop,signal_before_window=n_before,signal=int(sig.sum()),signal_days=int((sig.sum(1)>0).sum()))
print('FUNNEL',funnel)
sig_days=[t for t in range(s,e+1) if sig[t].any()]
_sell=np.isfinite(C)&(R>-0.095)
_next=np.full((T,N),T-1,dtype=np.int32); _nxt=np.full(N,T-1,dtype=np.int32)
for _t in range(T-1,-1,-1):
 _nxt=np.where(_sell[_t],_t,_nxt); _next[_t]=_nxt
def defer(ex):
 ex=np.minimum(_next[np.minimum(ex,T-1),jdx],np.minimum(ex+60,T-1))
 return ex,(ex<T)&np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
def build(hold,parity=None):
 by={}; sk=dict(no_open=0,st_en=0,sealed=0,lot0=0,exit_void=0,lowprice=0)
 for t in sig_days:
  en=t; ex_tgt=en+hold-1
  if ex_tgt>=T: continue
  sel=np.where(sig[t])[0]
  if parity is not None: sel=np.array([i for i in sel if int(syms[i][-1])%2==parity],dtype=int)
  if len(sel)==0: continue
  ex_all,ok=defer(np.full(N,ex_tgt,dtype=np.int32)); lst=[]
  for i in sel:
   o=O[en,i]
   if not np.isfinite(o) or o<=0: sk['no_open']+=1; continue
   if isST[en,i]: sk['st_en']+=1; continue
   if Cf[t-1,i]<3: sk['lowprice']+=1; continue
   if o>=1.095*Cf[t-1,i]: sk['sealed']+=1; continue
   sh=int(CAP//(o*100))*100
   if sh<=0: sk['lot0']+=1; continue
   if not ok[i]: sk['exit_void']+=1; continue
   lst.append(dict(en=int(en),ex=int(ex_all[i]),i=int(i),sym=syms[i],f=float(sh*o/CAP),r=float(C[ex_all[i],i]/o-1),yr=int(yrs[t]),date=days[t]))
  if lst: by[t]=lst
 print(f'hold{hold} parity={parity} buyable={sum(len(v) for v in by.values())} days={len(by)} skips={sk}')
 return by,sk
def control(hold):
 by={}
 for t in sig_days:
  en=t; ex_tgt=en+hold-1
  if ex_tgt>=T: continue
  elig=np.where(np.isfinite(O[en])&(O[en]>0)&~isST[en]&(Cf[t-1]>=3)&(O[en]<1.095*Cf[t-1]))[0]
  ex_all,ok=defer(np.full(N,ex_tgt,dtype=np.int32)); elig=elig[ok[elig]]; lst=[]
  for i in elig:
   o=O[en,i]; sh=int(CAP//(o*100))*100
   if sh<=0: continue
   lst.append(dict(en=int(en),ex=int(ex_all[i]),i=int(i),sym=syms[i],f=float(sh*o/CAP),r=float(C[ex_all[i],i]/o-1),yr=int(yrs[t]),date=days[t]))
  if lst: by[t]=lst
 return by
def basket(by,seed,cost):
 rng=np.random.default_rng(seed); taken=[]; free=-1; cap=1.0
 for t in sorted(by):
  if t<=free: continue
  lst=by[t]; tr=lst[int(rng.integers(len(lst)))]; taken.append(tr); free=tr['ex']; cap*=1+tr['f']*(tr['r']-cost)
 return dict(terminal=cap,trades=taken)
def seg(runs,cost):
 out={}
 for name,m in (('21-23',lambda y:y<=2023),('24-26',lambda y:y>=2024)):
  vals=[float(np.prod([1+x['f']*(x['r']-cost) for x in r['trades'] if m(x['yr'])])) if any(m(x['yr']) for x in r['trades']) else np.nan for r in runs]
  out[name]=round(float(np.nanmedian(vals)),4)
 return out
def boot(runs,cost):
 rng=np.random.default_rng(20261214); terms=[]
 for r in runs:
  if not r['trades']: continue
  fac=np.array([1+x['f']*(x['r']-cost) for x in r['trades']])
  idx=rng.integers(0,len(fac),size=(500,len(fac))); terms.extend(np.prod(fac[idx],axis=1).tolist())
 terms=np.array(terms)
 return dict(p10=round(float(np.percentile(terms,10)),4),median=round(float(np.median(terms)),4),frac_lt_1=round(float(np.mean(terms<1)),4))
def evaluate(by,ctrl_by,label):
 COST=0.005
 runs=[basket(by,sd,COST) for sd in range(30)]; terms=np.array([r['terminal'] for r in runs])
 cruns=[basket(ctrl_by,1000+sd,COST) for sd in range(30)]; cmed=float(np.median([r['terminal'] for r in cruns]))
 ev=[x for v in by.values() for x in v]; rs=np.array([x['r']-COST for x in ev])
 hit10=[]; ret10=[]; max10=[]
 for x in ev:
  k=min(x['en']+9,T-1); r10=Cf[k,x['i']]/O[x['en'],x['i']]-1; ret10.append(r10); hit10.append(r10>=0.5)
  max10.append(np.nanmax(Cf[x['en']:k+1,x['i']])/O[x['en'],x['i']]-1)
 ret10=np.array(ret10); max10=np.array(max10)
 med=float(np.median(terms)); p10=float(np.percentile(terms,10)); sg=seg(runs,COST); bs=boot(runs,COST); incv=med-cmed
 lines=dict(median_gt_144=bool(med>1.44),segments_gt_1=bool(sg['21-23']>1 and sg['24-26']>1),p10_gt_1=bool(p10>1),inc_gt_02=bool(incv>0.2),boot_gt_1=bool(bs['p10']>1))
 # 三档成本(同种子篮子重算终值)
 costs={}
 for cst in (0.0025,0.005,0.01):
  rr=[basket(by,sd,cst) for sd in range(30)]; tt=np.array([r['terminal'] for r in rr])
  costs[str(cst)]=dict(basket_median=round(float(np.median(tt)),4),basket_p10=round(float(np.percentile(tt,10)),4),
    event_mean_net=round(float(np.mean([x['r']-cst for x in ev])),4),event_med_net=round(float(np.median([x['r']-cst for x in ev])),4),segments=seg(rr,cst))
 # 逐年(事件层,0.5%成本)+篮子分年中位
 yearly={}
 for y in sorted(set(x['yr'] for x in ev)):
  sub=[x for x in ev if x['yr']==y]; srs=np.array([x['r']-COST for x in sub])
  h=[Cf[min(x['en']+9,T-1),x['i']]/O[x['en'],x['i']]-1>=0.5 for x in sub]
  bvals=[float(np.prod([1+x['f']*(x['r']-COST) for x in r['trades'] if x['yr']==y])) if any(x['yr']==y for x in r['trades']) else np.nan for r in runs]
  yearly[str(y)]=dict(n=len(sub),mean_net=round(float(srs.mean()),4),med_net=round(float(np.median(srs)),4),hit=round(float((srs>0).mean()),3),hit10_50=round(float(np.mean(h)),4),basket_median=round(float(np.nanmedian(bvals)),4))
 # 周t: 按入场ISO周聚合事件净收益均值
 wk={}
 for x in ev:
  iso=dt.date.fromisoformat(x['date']).isocalendar(); wk.setdefault((iso[0],iso[1]),[]).append(x['r']-COST)
 wmeans=np.array([np.mean(v) for v in wk.values()])
 wt=float(wmeans.mean()/(wmeans.std(ddof=1)/np.sqrt(len(wmeans)))) if len(wmeans)>1 and wmeans.std(ddof=1)>0 else float('nan')
 # 对照: 同信号日合格主板等权(事件层) + 随机篮子
 cev=[x for v in ctrl_by.values() for x in v]; crs=np.array([x['r']-COST for x in cev])
 day_means=np.array([np.mean([x['r']-COST for x in v]) for v in ctrl_by.values()])
 res=dict(label=label,event=dict(n=len(ev),mean_net=round(float(rs.mean()),4),med_net=round(float(np.median(rs)),4),hit=round(float((rs>0).mean()),3),
   hit10_50pct=round(float(np.mean(hit10)),4),hit10_count=int(np.sum(hit10)),ret10_mean=round(float(ret10.mean()),4),ret10_median=round(float(np.median(ret10)),4),
   ret10_max=round(float(ret10.max()),4),maxclose10_hit50=round(float(np.mean(max10>=0.5)),4),maxclose10_max=round(float(max10.max()),4)),
  basket=dict(median=round(med,4),p10=round(p10,4),segments=sg,random_median=round(cmed,4),random_increment=round(incv,4),bootstrap=bs,
   n_trades_median=int(np.median([len(r['trades']) for r in runs])),hold0_total=int(sum(1 for r in runs for x in r['trades'] if x['ex']-x['en']==0))),
  costs=costs,yearly=yearly,weekly=dict(n_weeks=len(wmeans),week_mean_net=round(float(wmeans.mean()),4),t=round(wt,3)),
  control_equalweight=dict(n_events=len(cev),n_days=len(ctrl_by),event_mean_net=round(float(crs.mean()),4),event_med_net=round(float(np.median(crs)),4),
   day_equalweight_mean_net=round(float(day_means.mean()),4),random_basket_median=round(cmed,4)),
  lines=lines,pass_count=int(sum(lines.values())),passes=bool(all(lines.values())))
 print(label,json.dumps(res,ensure_ascii=False))
 return res
out=dict(funnel=funnel,grids={})
by5,sk5=build(5); ctrl5=control(5)
out['grids']['A_hold5']=dict(skips=sk5,**evaluate(by5,ctrl5,'A_hold5'))
by10,sk10=build(10); ctrl10=control(10)
out['grids']['B_hold10_diag']=dict(skips=sk10,**evaluate(by10,ctrl10,'B_hold10_diag'))
if out['grids']['A_hold5']['passes']:
 print('A PASSES 5/5 -> split-half parity')
 out['split_half']={}
 for parity,name in ((1,'odd'),(0,'even')):
  by,sk=build(5,parity=parity); out['split_half'][name]=dict(skips=sk,**evaluate(by,ctrl5,f'split_{name}'))
 out['formal_pass']=int(all(out['split_half'][k]['passes'] for k in ('odd','even')))
else:
 out['split_half']='not_triggered'; out['formal_pass']=0
print('FORMAL_PASS',out['formal_pass'],'(五线+奇偶分半两半各五线才=1)')
print('TRIALS this_item_new_params=0 cumulative=632')
json.dump(out,open('result.json','w'),indent=2,ensure_ascii=False)
print('DONE 4950')
