#!/usr/bin/env python3
"""4992 earnings notice drift. Frozen definition (written before run):
Data inventory first: ann classified ledger has category earn_up (业绩预增/扭亏) only;
业绩快报 titles ~absent, 预减/预亏 absent -> subset口径, NOT full 预告/快报. fin_bs pubDate is periodic-report disclosure, not 预告.
Signal: earn_up disclosure, signal_date = first tradable day in ledger (post-disclose).
Within signal_date..+2 trading days, first 放量上涨 day d: close ret>=+3% and V_d>=1.5*median(V[d-20:d]).
Buy next trading day open, hold5 primary / hold10 diag, exit close en+hold-1 deferred past limit-down (<=60d).
Dedup same code disclosures >60 calendar days apart. Entry: prev close>=3, non-ST(point isST), open<1.095*prevclose, 1万整手.
Basket: single-stock sequential non-overlap, 30 seeds, control=random buyable same entry days, cost 0.5% primary.
Five lines (548口径): median>1.44, segments 21-23/24-26>1, p10>1, random increment>0.2, bootstrap p10>1.
Pass 5/5 -> code-last-digit parity split-half each 5 lines; else formal_pass=0. Window entry 2021-01-04..2026-11-30."""
import hashlib, json, glob, bisect, datetime as dt
import numpy as np, pandas as pd
DATA='/home/hatch/workspace/18w-work/data'; WORK='/home/hatch/workspace/18w-work'
ANN='/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified'
CAP=10000.0; COST=0.005
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
print('SHA cache',sha(f'{DATA}/cache_full5_v2.npz')); print('SHA bs',sha(f'{WORK}/bs_aligned_v2.npz'))
# --- data inventory (evidence) ---
fs=sorted(glob.glob(f'{ANN}/ann_classified_20*.csv')); frames=[]
for f in fs:
 d=pd.read_csv(f,dtype=str); frames.append(d)
 print('ANNFILE',f.split('/')[-1],len(d),d.announce_date.min(),d.announce_date.max(),
       'earn_up',int((d.category=='earn_up').sum()),
       'title_业绩快报',int(d.title.str.contains('业绩快报',na=False).sum()),
       'title_业绩预告',int(d.title.str.contains('业绩预告',na=False).sum()))
ann=pd.concat(frames); print('ANN categories',ann.category.value_counts().to_dict())
e=ann[ann.category=='earn_up'].copy()
print('EARN_UP n',len(e),'type_name',e.type_name.value_counts().head(5).to_dict(),'bucket',e.bucket.value_counts().to_dict())
fin=pd.read_csv(f'{DATA}/fin_bs.csv.gz',dtype={'code':str})
print('FIN_BS',fin.shape,'pubDate',fin.pubDate.min(),fin.pubDate.max(),'cols',list(fin.columns),'(periodic report, not 预告/快报)')
print('GAP: 业绩快报/预减/预亏披露台账缺失; 本项只测 earn_up(预增/扭亏)子集, 不代表全部预告/快报')
# --- panel ---
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C,V=d['O'].astype(float),d['C'].astype(float),d['V'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{WORK}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
print('PANEL',T,N,days[0],days[-1])
day_idx={x:i for i,x in enumerate(days)}; code_idx={}
for i,s in enumerate(syms): code_idx.setdefault(s[-6:],i)
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
yrs=np.array([int(x[:4]) for x in days]); jdx=np.arange(N)
s=days.index('2021-01-04'); en_max=days.index('2026-11-30')
# dedup disclosures 60d
e=e.sort_values(['code','signal_date']); keep=[]; last={}
for c,sd in zip(e.code,e.signal_date):
 dd=dt.date.fromisoformat(sd)
 if c not in last or (dd-last[c]).days>60: keep.append((c,sd)); last[c]=dd
print('FUNNEL earn_up',len(e),'dedup60',len(keep))
# trigger scan
sig=np.zeros((T,N),bool); n_nomap=n_notrig=0
for c,sd in keep:
 if c not in code_idx or sd not in day_idx: n_nomap+=1; continue
 i=code_idx[c]; t0=day_idx[sd]; trig=None
 for dd_ in range(t0,min(t0+3,T)):
  if dd_<20: continue
  med=np.nanmedian(V[dd_-20:dd_,i])
  if np.isfinite(V[dd_,i]) and np.isfinite(med) and med>0 and R[dd_,i]>=0.03 and V[dd_,i]>=1.5*med:
   trig=dd_; break
 if trig is None: n_notrig+=1; continue
 if trig+1<T: sig[trig+1,i]=True
sig[:s]=False; sig[en_max+1:]=False
print('FUNNEL nomap',n_nomap,'no_trigger_3d',n_notrig,'signal_entries',int(sig.sum()),'signal_days',int((sig.sum(1)>0).sum()))
sig_days=[t for t in range(s,en_max+1) if sig[t].any()]
_sell=np.isfinite(C)&(R>-0.095); _next=np.full((T,N),T-1,dtype=np.int32); _nxt=np.full(N,T-1,dtype=np.int32)
for _t in range(T-1,-1,-1):
 _nxt=np.where(_sell[_t],_t,_nxt); _next[_t]=_nxt
def defer(ex):
 ex=np.minimum(_next[np.minimum(ex,T-1),jdx],np.minimum(ex+60,T-1))
 return ex,(ex<T)&np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
def build(hold,parity=None):
 by={}; sk=dict(no_open=0,st_en=0,sealed=0,lot0=0,exit_void=0,lowprice=0)
 for t in sig_days:
  ex_tgt=t+hold-1
  if ex_tgt>=T: continue
  sel=np.where(sig[t])[0]
  if parity is not None: sel=np.array([i for i in sel if int(syms[i][-1])%2==parity],dtype=int)
  if len(sel)==0: continue
  ex_all,ok=defer(np.full(N,ex_tgt,dtype=np.int32)); lst=[]
  for i in sel:
   o=O[t,i]
   if not np.isfinite(o) or o<=0: sk['no_open']+=1; continue
   if isST[t,i]: sk['st_en']+=1; continue
   if Cf[t-1,i]<3: sk['lowprice']+=1; continue
   if o>=1.095*Cf[t-1,i]: sk['sealed']+=1; continue
   sh=int(CAP//(o*100))*100
   if sh<=0: sk['lot0']+=1; continue
   if not ok[i]: sk['exit_void']+=1; continue
   lst.append(dict(en=int(t),ex=int(ex_all[i]),i=int(i),sym=syms[i],f=float(sh*o/CAP),
    r=float(C[ex_all[i],i]/o-1),yr=int(yrs[t]),date=days[t]))
  if lst: by[t]=lst
 print(f'build hold{hold} parity={parity} buyable={sum(len(v) for v in by.values())} days={len(by)} skips={sk}',flush=True)
 return by,sk
def control(hold):
 by={}
 for t in sig_days:
  ex_tgt=t+hold-1
  if ex_tgt>=T: continue
  elig=np.where(np.isfinite(O[t])&(O[t]>0)&~isST[t]&(Cf[t-1]>=3)&(O[t]<1.095*Cf[t-1]))[0]
  ex_all,ok=defer(np.full(N,ex_tgt,dtype=np.int32)); elig=elig[ok[elig]]; lst=[]
  for i in elig:
   o=O[t,i]; sh=int(CAP//(o*100))*100
   if sh<=0: continue
   lst.append(dict(en=int(t),ex=int(ex_all[i]),i=int(i),sym=syms[i],f=float(sh*o/CAP),
    r=float(C[ex_all[i],i]/o-1),yr=int(yrs[t]),date=days[t]))
  if lst: by[t]=lst
 return by
def basket(by,seed,cost=COST):
 rng=np.random.default_rng(seed); taken=[]; free=-1; cap=1.0; peak=1.0; mdd=0.0
 for t in sorted(by):
  if t<=free: continue
  lst=by[t]; tr=lst[int(rng.integers(len(lst)))]; taken.append(tr); free=tr['ex']
  cap*=1+tr['f']*(tr['r']-cost); peak=max(peak,cap); mdd=min(mdd,cap/peak-1)
 return dict(terminal=cap,trades=taken,mdd=mdd)
def seg(runs):
 out={}
 for name,m in (('21-23',lambda y:y<=2023),('24-26',lambda y:y>=2024)):
  vals=[float(np.prod([1+x['f']*(x['r']-COST) for x in r['trades'] if m(x['yr'])])) if any(m(x['yr']) for x in r['trades']) else np.nan for r in runs]
  out[name]=round(float(np.nanmedian(vals)),4)
 return out
def boot(runs):
 rng=np.random.default_rng(20261216); terms=[]
 for r in runs:
  if not r['trades']: continue
  fac=np.array([1+x['f']*(x['r']-COST) for x in r['trades']])
  idx=rng.integers(0,len(fac),size=(500,len(fac))); terms.extend(np.prod(fac[idx],axis=1).tolist())
 terms=np.array(terms)
 return dict(p10=round(float(np.percentile(terms,10)),4),median=round(float(np.median(terms)),4),frac_lt_1=round(float(np.mean(terms<1)),4))
def weekly_t(ev):
 # event net@0.5 grouped by ISO week of entry, t over weekly means
 wk={}
 for x in ev:
  y,w,_=dt.date.fromisoformat(x['date']).isocalendar(); wk.setdefault((y,w),[]).append(x['r']-COST)
 means=np.array([np.mean(v) for v in wk.values()])
 if len(means)<3 or means.std(ddof=1)==0: return dict(weeks=len(means),t=None)
 return dict(weeks=len(means),weekly_mean=round(float(means.mean()),4),
  t=round(float(means.mean()/(means.std(ddof=1)/np.sqrt(len(means)))),3))
def evaluate(by,ctrl_by,label):
 runs=[basket(by,sd) for sd in range(30)]; terms=np.array([r['terminal'] for r in runs])
 cruns=[basket(ctrl_by,1000+sd) for sd in range(30)]; cmed=float(np.median([r['terminal'] for r in cruns]))
 ev=[x for v in by.values() for x in v]; rs=np.array([x['r']-COST for x in ev])
 hit10=[Cf[min(x['en']+9,T-1),x['i']]/O[x['en'],x['i']]-1>=0.5 for x in ev]
 med=float(np.median(terms)); p10=float(np.percentile(terms,10)); sg=seg(runs); bs=boot(runs); inc=med-cmed
 lines=dict(median_gt_144=bool(med>1.44),segments_gt_1=bool(sg['21-23']>1 and sg['24-26']>1),
  p10_gt_1=bool(p10>1),inc_gt_02=bool(inc>0.2),boot_gt_1=bool(bs['p10']>1))
 yearly={}
 for y in sorted(set(x['yr'] for x in ev)):
  v=np.array([x['r']-COST for x in ev if x['yr']==y]); yearly[y]=dict(n=len(v),mean_net=round(float(v.mean()),4))
 res=dict(label=label,event=dict(n=len(ev),mean_net=round(float(rs.mean()),4),med_net=round(float(np.median(rs)),4),
   hit=round(float((rs>0).mean()),3),hit10_50pct=round(float(np.mean(hit10)),4),weekly=weekly_t(ev),yearly=yearly),
  basket=dict(median=round(med,4),p10=round(p10,4),p90=round(float(np.percentile(terms,90)),4),segments=sg,
   random_median=round(cmed,4),random_increment=round(inc,4),bootstrap=bs,
   n_trades_median=int(np.median([len(r['trades']) for r in runs])),
   mdd_median=round(float(np.median([r['mdd'] for r in runs])),4),
   cost_median={str(c):round(float(np.median([basket(by,sd,cost=c)['terminal'] for sd in range(30)])),4) for c in (0.0025,0.005,0.01)}),
  lines=lines,pass_count=int(sum(lines.values())),passes=bool(all(lines.values())))
 print(label,json.dumps(res,ensure_ascii=False),flush=True)
 return res
out={}
by5,sk5=build(5); ctrl5=control(5); out['A_hold5']=dict(skips=sk5,**evaluate(by5,ctrl5,'A_hold5'))
by10,sk10=build(10); ctrl10=control(10); out['B_hold10_diag']=dict(skips=sk10,**evaluate(by10,ctrl10,'B_hold10_diag'))
formal=0
if out['A_hold5']['passes']:
 print('A PASSES 5/5 -> split-half parity')
 out['split_half']={}
 for parity,name in ((1,'odd'),(0,'even')):
  by,sk=build(5,parity=parity); out['split_half'][name]=dict(skips=sk,**evaluate(by,ctrl5,f'split_{name}'))
 formal=int(all(out['split_half'][k]['passes'] for k in ('odd','even')))
else:
 out['split_half']='not_triggered'
print('FORMAL_PASS',formal); print('DONE 4992')
