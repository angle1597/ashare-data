#!/usr/bin/env python3
"""2728 permutation test: shuffle SIGNAL DATES for R1 and R3(W4), 1000 reps, p-values.
Paper only, no orders. Frozen definitions, no parameter change:
 R1 (2721/2649/2654/2663): Friday S9 pool (main-board 3446 incl delisted, PIT non-ST,
  C>=3, Fri not limit-up, lu40>=6, ret20>=0); t+1 limit-up; buy t+2 open (skip
  sealed/missing, 100sh lot<=10000); exit en+5 close defer missing/limit-down.
  Weekly cohort mean gross - cost, compounded over 235 signal weeks.
 W4 (2722/P1): prior-day first limit-up>=9.5%, no LU prior 2d (nolu=1 in 2722 code:
  en-2 not LU), rp60<=0.5, price>=3, non-ST; next open in [0.96,0.97]*prev close buy,
  single slot 10000 lot fraction f, seeds 0-29 pick among same-day candidates;
  sell next close defer limit-down/missing. Rule stat = median terminal over seeds.
PERMUTATION DESIGN (what is shuffled / what is kept):
 Shuffled: the pairing between each realised trade's STOCK and its ENTRY DATE.
  Entry dates are permuted without replacement among that rule's realised trades
  (R1: 783 trades / 235 entry dates; W4: per-seed realised trades, permuted within
  each seed, statistic = median over 30 seeds, mirroring the rule statistic).
 Kept exactly: stock identities, multiset of entry dates (hence trades per date /
  cohort sizes and the market-regime mix of signal dates), holding length
  (R1 en->en+5, W4 en->en+1, same deferral rules), lot fraction f (W4), cost 0.5%
  charged on every permuted trade, trade count. Seed fixed 2728, 1000 reps.
 If a permuted entry is not executable (missing/sealed open, lot>10000 for R1),
  gross=0 (cash) but cost still charged (preserves cost drag; invalid rate reported).
  Permuted W4 trades may overlap in calendar time: the permuted statistic is the
  product of trade factors (same algebra as the single-slot terminal), a null
  distribution for timing/pairing, NOT a tradable single-slot strategy (labelled).
 Null: stock-date pairing (timing) carries no information beyond the signal-date set.
 p = (1+#{perm>=rule})/1001 one-sided; percentile = % perm < rule.
DIFFERENCE vs 2663/2721 (not repackaging): 2663 kept dates+cohort sizes and randomised
 STOCK choice from BASE-eligible pool; 2721 kept dates and randomised stock choice
 within the S9 pool. Here stock identities are kept and DATES are shuffled, so the
 null preserves each stock's own return distribution and breaks only timing/pairing.
P2 stats recomputed here: 3 costs, weekly t, segments, yearly, EW control diff t,
 rolling (descriptive, not true OOS), five lines + code-last-digit odd/even split-half
 (R1 lines as 2721; W4 lines as 2722/1637). Formal pass only if full 5/5 AND both
 halves 5/5 per rule; else downgrade observation, formal_pass=0. No re-split/scan.
Data cache_full5_v2 + bs_aligned_v2, SHA asserted as 2721.
Trials: 2 frozen rules + 3 costs + 1000 perm x2 + bootstrap + split-half; no scan.
"""
import hashlib, json, os
import numpy as np, pandas as pd
from datetime import datetime
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__))
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
di={x:i for i,x in enumerate(days)}
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
jdx=np.arange(N)
def term(cohorts): return float(np.prod([1+c for c in cohorts])) if len(cohorts) else None
def tstat(a):
 a=np.asarray(a,float)
 return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else None
def r4(x): return None if x is None else round(float(x),4)

# ---------------- R1 ----------------
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and x>='2021-01-01' and t>=40 and t+2+5<T]
weeks=[]; trades=[]  # (stock, entry_en, friday, gross, code)
funnel=dict(fridays=len(fridays),pool=0,pool_tradable=0,sig=0,trades=0)
for t in fridays:
 en=t+2; ex0=en+5
 lu40=(R[t-40:t]>=np.where(isST[t-40:t],0.048,0.095)).sum(0)
 ret20=Cf[t]/Cf[t-20]-1
 base=np.isfinite(C[t])&(C[t]>=3)&(~isST[t])&(R[t]<0.095)
 s9=base&(lu40>=6)&np.isfinite(ret20)&(ret20>=0)
 t1lu=np.isfinite(C[t+1])&(R[t+1]>=np.where(isST[t+1],0.048,0.095))
 rel=O[en]/C[t+1]-1
 entry_ok=np.isfinite(O[en])&(rel>-0.095)&(rel<0.095)&(O[en]<=100)
 ex=np.full(N,ex0,dtype=np.int32)
 for _ in range(60):
  bd=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
  if not bd.any(): break
  ex=np.where(bd,np.minimum(ex+1,T-1),ex)
 okc=np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
 ok=entry_ok&okc&(ex>en)
 ret=C[ex,jdx]/O[en]-1
 m=s9&t1lu&ok; bm=base&ok; pm=s9&ok
 funnel['pool']+=int(s9.sum()); funnel['pool_tradable']+=int(pm.sum())
 funnel['sig']+=int((s9&t1lu).sum()); funnel['trades']+=int(m.sum())
 if m.sum():
  idx=np.where(m)[0]
  weeks.append(dict(friday=days[t],en=en,rule=[float(x) for x in ret[m]],
   codes=[syms[i][-6:] for i in idx],bench=float(np.mean(ret[bm]))))
  for i in idx: trades.append((int(i),en,days[t],float(ret[i]),syms[i][-6:]))
def r1_stats(sel,cost=0.005,seed=2728):
 wk=np.array([g-cost for _,g,_,_ in sel]); bn=np.array([x[2] for x in sel])
 tr=term(wk); bt=term(bn); seg={}
 for nm,cond in [('2021-23',lambda x:x<'2024-01-01'),('2024-26',lambda x:x>='2024-01-01')]:
  v=[w for (f,_,_,_),w in zip(sel,wk) if cond(f)]
  seg[nm]=dict(weeks=len(v),terminal=r4(term(v)) if v else None)
 yearly={}
 for y in sorted(set(f[:4] for f,_,_,_ in sel)):
  v=[w for (f,_,_,_),w in zip(sel,wk) if f[:4]==y]
  yearly[y]=dict(weeks=len(v),terminal=r4(term(v)))
 rng=np.random.default_rng(seed); boot=None
 if len(wk):
  idx=rng.integers(0,len(wk),size=(4000,len(wk))); bts=np.prod(1+wk[idx],axis=1)
  boot=dict(p10=r4(np.percentile(bts,10)),median=r4(np.percentile(bts,50)),p90=r4(np.percentile(bts,90)))
 eq=np.cumprod(1+wk) if len(wk) else np.array([])
 dd=float((eq/np.maximum.accumulate(eq)-1).min()) if len(eq) else None
 exc=wk-bn
 lines=dict(L1=bool(tr and bt and tr>bt),
  L2=bool(all(s['terminal'] and s['terminal']>1 for s in seg.values())),
  L3=bool(tstat(wk) is not None and tstat(wk)>=2),
  L4=bool(tr and bt and tr-bt>0.2),L5=bool(boot and boot['p10']>1))
 return dict(weeks=len(sel),trades=int(sum(x[3] for x in sel)),
  weekly_net_mean=r4(np.mean(wk)),weekly_t=r4(tstat(wk)),
  excess_mean=r4(np.mean(exc)),excess_t=r4(tstat(exc)),
  terminal=r4(tr),bench_terminal=r4(bt),term_minus_bench=r4(tr-bt),
  max_dd=r4(dd),segments=seg,yearly=yearly,boot=boot,lines=lines,
  lines_pass=int(sum(lines.values())))
full=[(w['friday'],float(np.mean(w['rule'])),w['bench'],len(w['rule'])) for w in weeks]
r1_costs={str(c):r1_stats(full,c,seed=2728+i) for i,c in enumerate((0.0025,0.005,0.01))}
r1=r1_costs['0.005']
def r1_split(parity,seed):
 sel=[]
 for w in weeks:
  rs=[r for r,c in zip(w['rule'],w['codes']) if int(c[-1])%2==parity]
  if rs: sel.append((w['friday'],float(np.mean(rs)),w['bench'],len(rs)))
 return r1_stats(sel,0.005,seed=seed)
r1_odd=r1_split(1,2729); r1_even=r1_split(0,2730)
wk=np.array([g-0.005 for _,g,_,_ in full])
roll=np.array([term(wk[i:i+52]) for i in range(len(wk)-51)])
fwd=[(f,g,bn,n) for f,g,bn,n in full if f>='2025-07-01']
r1_roll=dict(window_signal_weeks=52,n_windows=int(len(roll)),term_min=r4(roll.min()),
 term_p10=r4(np.percentile(roll,10)),term_median=r4(np.percentile(roll,50)),
 term_p90=r4(np.percentile(roll,90)),term_max=r4(roll.max()),
 share_gt1=r4(np.mean(roll>1)),last52_term=r4(roll[-1]),
 forward_2025_07=dict(weeks=len(fwd),terminal=r4(term([g-0.005 for _,g,_,_ in fwd])),
  bench_terminal=r4(term([bn for _,_,bn,_ in fwd]))))
# R1 permutation: return matrix trade x unique entry date
uniq_en=sorted(set(w['en'] for w in weeks)); en_id={e:i for i,e in enumerate(uniq_en)}
cohort_n=np.array([len(w['rule']) for w in weeks])  # aligned with uniq_en order (weeks chronological)
assert [en_id[w['en']] for w in weeks]==list(range(len(weeks)))
# exit index per (date, stock) precomputed per unique date
Ret=np.zeros((len(trades),len(uniq_en))); Valid=np.zeros_like(Ret,bool)
tstock=np.array([x[0] for x in trades]); tdate=np.array([en_id[x[1]] for x in trades])
for k,en in enumerate(uniq_en):
 rel=O[en]/C[en-1]-1
 entry_ok=np.isfinite(O[en])&(rel>-0.095)&(rel<0.095)&(O[en]<=100)&(O[en]>0)
 ex=np.full(N,en+5,dtype=np.int32)
 for _ in range(60):
  bd=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
  if not bd.any(): break
  ex=np.where(bd,np.minimum(ex+1,T-1),ex)
 okc=np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
 ok=entry_ok&okc&(ex>en)
 gross=np.where(ok,C[ex,jdx]/np.where(O[en]==0,np.nan,O[en])-1,0.0)
 Ret[:,k]=gross[tstock]; Valid[:,k]=ok[tstock]
assert Valid[np.arange(len(trades)),tdate].all()  # original entries executable
rng=np.random.default_rng(2728); REPS=1000
perm_terms=np.empty(REPS); perm_invalid=np.empty(REPS)
for r in range(REPS):
 pd_=rng.permutation(tdate)
 g=Ret[np.arange(len(trades)),pd_]
 cohort=np.bincount(pd_,weights=g,minlength=len(uniq_en))/cohort_n-0.005
 perm_terms[r]=np.prod(1+cohort)
 perm_invalid[r]=1-Valid[np.arange(len(trades)),pd_].mean()
def perm_summary(rule,arr,invalid):
 return dict(reps=len(arr),seed=2728,rule_terminal=r4(rule),
  perm_p5=r4(np.percentile(arr,5)),perm_p10=r4(np.percentile(arr,10)),
  perm_median=r4(np.percentile(arr,50)),perm_p90=r4(np.percentile(arr,90)),
  perm_p95=r4(np.percentile(arr,95)),perm_min=r4(arr.min()),perm_max=r4(arr.max()),
  rule_percentile=r4(np.mean(arr<rule)*100),
  p_perm_ge_rule=r4((np.sum(arr>=rule)+1)/(len(arr)+1)),
  invalid_entry_rate_mean=r4(np.mean(invalid)))
r1_perm=perm_summary(r1['terminal'],perm_terms,perm_invalid)

# ---------------- W4 ----------------
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
rp60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
a,bnd=di['2021-01-04'],di['2026-11-30']
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
ew_eq=np.cumprod(1+mret[a:bnd+1]); ew_term=float(ew_eq[-1])
def w4_events(half=None):
 LU=valid&(R>=0.095); by={}
 hm=np.ones(N,bool) if half is None else np.array([int(s[-1])%2==half for s in syms])
 for en in range(max(a,2),bnd):
  ok=LU[en-1]&main&hm&valid[en-1]&~isST[en-1]&(Cf[en-1]>=3)&np.isfinite(rp60[en-1])&(rp60[en-1]<=0.5)&~LU[en-2]
  lst=[]
  for i in np.where(ok)[0]:
   if not np.isfinite(O[en,i]) or O[en,i]<=0: continue
   op=O[en,i]/Cf[en-1,i]
   if not (0.96<=op<=0.97): continue
   x=en+1
   while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
   if x>=T: continue
   lst.append((int(i),x))
  if lst: by[en]=lst
 return by
def w4_run(by,cost,seed,aa=None,bb=None):
 aa=a if aa is None else aa; bb=bnd if bb is None else bb
 rng=np.random.default_rng(seed); cap=1.0; eq=np.ones(bb-aa+1); cur=None; free=-1; facs=[]; tr=[]
 for t in range(aa,bb+1):
  if cur and t>=cur[2]:
   i,en,x,px,f=cur; r=Cf[x,i]/px-1; cap*=(1+f*(r-cost)); facs.append(1+f*(r-cost)); free=x; cur=None
  if cur is None and t>free and t in by and t<bb:
   lst=by[t]; i,x=lst[int(rng.choice(len(lst)))]; px=O[t,i]
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cur=(i,t,min(x,bb),px,f); tr.append((i,t,f))
  eq[t-aa]=cap*(1+cur[4]*(Cf[t,cur[0]]/cur[3]-1)) if cur else cap
 if cur:
  i,en,x,px,f=cur; r=Cf[bb,i]/px-1; facs.append(1+f*(r-cost)); eq[-1]=cap*(1+f*(r-cost))
 return eq,facs,tr
def w4_stats(by,cost=0.005,seeds=range(30)):
 terms=[];eqs=[];ntr=[];allfac=[]
 for s in seeds:
  eq,facs,_=w4_run(by,cost,s); terms.append(eq[-1]); eqs.append(eq); ntr.append(len(facs)); allfac.append(facs)
 terms=np.array(terms)
 dd=np.median([(eq/np.maximum.accumulate(eq)-1).min() for eq in eqs])
 return dict(med=float(np.median(terms)),p10=float(np.percentile(terms,10)),
  p90=float(np.percentile(terms,90)),dd=float(dd),ntr=float(np.median(ntr)),
  terms=terms,eqs=eqs,facs=allfac)
def w4_slices(by):
 out={}
 for name,(s,e) in dict(seg21_23=('2021-01-04','2023-12-29'),seg24_26=('2024-01-02','2026-11-30')).items():
  aa,bb=di[s],di[e]; out[name]=float(np.median([w4_run(by,0.005,sd,aa,bb)[0][-1] for sd in range(30)]))
 yrs={}
 for y in range(2021,2027):
  ds=[i for i,x in enumerate(days) if x.startswith(str(y)) and a<=i<=bnd]
  yrs[y]=float(np.median([w4_run(by,0.005,sd,ds[0],ds[-1])[0][-1] for sd in range(30)]))
 fwd=[i for i,x in enumerate(days) if x>='2025-07-01' and a<=i<=bnd]
 out['forward_2025_07']=float(np.median([w4_run(by,0.005,sd,fwd[0],fwd[-1])[0][-1] for sd in range(30)]))
 return out,yrs
def w4_weekly_t(eqs):
 wk={}
 for i in range(a,bnd+1):
  dt=pd.Timestamp(days[i]); wk.setdefault((dt.isocalendar()[0],dt.isocalendar()[1]),[]).append(i)
 idx=np.array([v[-1] for v in wk.values()])
 ew_w=np.diff(np.log(np.concatenate([[1.],ew_eq[idx-a]])))
 ts=[];ts0=[]
 for eq in eqs:
  w=np.diff(np.log(np.concatenate([[1.],eq[idx-a]])))
  for arr,acc in ((w-ew_w,ts),(w,ts0)):
   acc.append(arr.mean()/(arr.std(ddof=1)/np.sqrt(len(arr))) if arr.std()>0 else 0)
 return len(idx),float(np.median(ts)),float(np.median(ts0))
def w4_random_ctrl(entries,half=None):
 rng=np.random.default_rng(1000); terms=[]
 hm=np.ones(N,bool) if half is None else np.array([int(s[-1])%2==half for s in syms])
 for s in range(30):
  cap=1.0
  for en in entries:
   pool=np.where(main&hm&valid[en-1]&~isST[en-1]&(Cf[en-1]>=3)&np.isfinite(O[en])&(O[en]>0))[0]
   if len(pool)==0: continue
   i=int(rng.choice(pool)); px=O[en,i]; x=en+1
   while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
   if x>=T: continue
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cap*=(1+f*(Cf[min(x,bnd),i]/px-1-0.005))
  terms.append(cap)
 return float(np.median(terms))
def w4_boot(facs_list):
 rng=np.random.default_rng(20261211); out=[]
 for facs in facs_list:
  f=np.array(facs)
  if len(f)==0: continue
  idx=rng.integers(0,len(f),size=(500,len(f))); out.append(np.prod(f[idx],axis=1))
 allv=np.concatenate(out); return float(np.percentile(allv,10)),float(np.median(allv))
by=w4_events(); cand=sum(len(v) for v in by.values())
w4_costs={str(c):w4_stats(by,c) for c in (0.0025,0.005,0.01)}
w4=w4_costs['0.005']; seg,yrs=w4_slices(by); nw,wt_ew,wt0=w4_weekly_t(w4['eqs'])
_,_,tr0=w4_run(by,0.005,0); entries0=[t[1] for t in tr0]
rc=w4_random_ctrl(entries0); bp,bm=w4_boot(w4['facs'])
w4_lines=[w4['med']>1.44, seg['seg21_23']>1 and seg['seg24_26']>1, w4['p10']>1,
          w4['med']-rc>0.2, bp>1]
med_eq=np.median(np.array(w4['eqs']),axis=0)
roll260=med_eq[260:]/med_eq[:-260]
w4_roll=dict(window_days=260,n_windows=int(len(roll260)),term_min=r4(roll260.min()),
 term_p10=r4(np.percentile(roll260,10)),term_median=r4(np.percentile(roll260,50)),
 term_p90=r4(np.percentile(roll260,90)),term_max=r4(roll260.max()),
 share_gt1=r4(np.mean(roll260>1)),last260_term=r4(roll260[-1]),
 forward_2025_07=r4(seg['forward_2025_07']))
w4_halves={}
for half,label in ((1,'odd'),(0,'even')):
 byh=w4_events(half=half); st=w4_stats(byh,0.005); segh,yrsh=w4_slices(byh)
 _,_,trh=w4_run(byh,0.005,0); rch=w4_random_ctrl([t[1] for t in trh],half=half)
 bph,_=w4_boot(st['facs'])
 st25=w4_stats(byh,0.0025); st10=w4_stats(byh,0.01)
 Lh=[st['med']>1.44, segh['seg21_23']>1 and segh['seg24_26']>1, st['p10']>1,
     st['med']-rch>0.2, bph>1]
 w4_halves[label]=dict(cand=int(sum(len(v) for v in byh.values())),ntr_med=r4(st['ntr']),
  med025=r4(st25['med']),med05=r4(st['med']),med10=r4(st10['med']),p10=r4(st['p10']),
  p90=r4(st['p90']),dd=r4(st['dd']),seg21_23=r4(segh['seg21_23']),seg24_26=r4(segh['seg24_26']),
  rand_ctrl=r4(rch),incr=r4(st['med']-rch),boot_p10=r4(bph),lines=[bool(x) for x in Lh],
  lines_pass=int(sum(Lh)))
# W4 permutation: per-seed realised trades, shuffle entry dates within seed
seed_trades=[]
for s in range(30):
 _,facs,tr=w4_run(by,0.005,s); seed_trades.append(tr)
uniq_w=sorted(set(t[1] for tr in seed_trades for t in tr)); wid={e:i for i,e in enumerate(uniq_w)}
# gross matrix stock x unique entry date (en -> en+1 defer, cap bnd); invalid -> 0
G=np.zeros((N,len(uniq_w))); GV=np.zeros((N,len(uniq_w)),bool)
for k,en in enumerate(uniq_w):
 ex=np.full(N,en+1,dtype=np.int32)
 for _ in range(60):
  bd=(~np.isfinite(C[ex,jdx]))|((valid[ex,jdx])&(R[ex,jdx]<=-0.095))
  if not bd.any(): break
  ex=np.where(bd,np.minimum(ex+1,T-1),ex)
 exc=np.minimum(ex,bnd)
 ok=np.isfinite(O[en])&(O[en]>0)
 G[:,k]=np.where(ok,Cf[exc,jdx]/np.where(O[en]==0,np.nan,O[en])-1,0.0); GV[:,k]=ok
rng=np.random.default_rng(2728)
w4_perm_terms=np.empty(REPS); w4_perm_invalid=np.empty(REPS)
prep=[(np.array([t[0] for t in tr]),np.array([wid[t[1]] for t in tr]),
       np.array([t[2] for t in tr])) for tr in seed_trades]
for r in range(REPS):
 meds=[]; inv=[]
 for stocks,dts,fs in prep:
  pd_=rng.permutation(dts)
  g=G[stocks,pd_]; meds.append(np.prod(1+fs*(g-0.005)))
  inv.append(1-GV[stocks,pd_].mean())
 w4_perm_terms[r]=np.median(meds); w4_perm_invalid[r]=np.mean(inv)
w4_perm=perm_summary(w4['med'],w4_perm_terms,w4_perm_invalid)

r1_formal=1 if (r1['lines_pass']==5 and r1_odd['lines_pass']==5 and r1_even['lines_pass']==5) else 0
w4_formal=1 if (sum(w4_lines)==5 and w4_halves['odd']['lines_pass']==5
                and w4_halves['even']['lines_pass']==5) else 0
formal=max(r1_formal,w4_formal)
res=dict(meta=dict(task='2728 permutation test R1/W4 signal-date shuffle 1000x',
 formal_pass=formal,
 data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]} sha d302e4b9..1f1f605; bs_aligned_v2 sha 9da1f181..863acf',
 trials='2 frozen rules + 3 costs + 1000 date permutations each (seed2728) + bootstrap + odd/even split; no threshold scan, no re-split'),
 r1=dict(funnel=funnel,signal_weeks=len(weeks),first=weeks[0]['friday'],last=weeks[-1]['friday'],
  costs=r1_costs,split=dict(odd=r1_odd,even=r1_even),rolling=r1_roll,perm=r1_perm,formal=r1_formal),
 w4=dict(cand=int(cand),entry_days=len(by),window=f'{days[a]}..{days[bnd]}',weeks=nw,
  costs={k:dict(med=r4(v['med']),p10=r4(v['p10']),p90=r4(v['p90']),dd=r4(v['dd']),ntr_med=r4(v['ntr']))
         for k,v in w4_costs.items()},
  seg21_23=r4(seg['seg21_23']),seg24_26=r4(seg['seg24_26']),
  yearly={str(y):r4(v) for y,v in yrs.items()},
  weekly_t_vs_ew=r4(wt_ew),weekly_t_vs0=r4(wt0),ew_terminal=r4(ew_term),
  rand_ctrl_med=r4(rc),rand_incr=r4(w4['med']-rc),boot_p10=r4(bp),boot_med=r4(bm),
  lines=[bool(x) for x in w4_lines],lines_pass=int(sum(w4_lines)),
  halves=w4_halves,rolling=w4_roll,perm=w4_perm,formal=w4_formal),
 formal_pass=formal)
lines=[]
def emit(s=''): lines.append(s); print(s)
emit(f"2728 perm R1 funnel fridays={funnel['fridays']} pool={funnel['pool']} pool_tradable={funnel['pool_tradable']} sig={funnel['sig']} trades={funnel['trades']} signal_weeks={len(weeks)} {weeks[0]['friday']}..{weeks[-1]['friday']} data_end={days[-1]}")
for c,st in r1_costs.items():
 emit(f"R1 cost={c} weeks={st['weeks']} trades={st['trades']} wk_mean={st['weekly_net_mean']} wk_t={st['weekly_t']} exc_mean={st['excess_mean']} exc_t={st['excess_t']} term={st['terminal']} bench={st['bench_terminal']} diff={st['term_minus_bench']} maxDD={st['max_dd']} seg={st['segments']} boot={st['boot']} lines={st['lines_pass']}/5 {st['lines']}")
emit(f"R1 yearly@0.5% {json.dumps(r1['yearly'])}")
emit(f"R1 PERM1000 date-shuffle {json.dumps(r1_perm)}")
for nm,st in (('odd',r1_odd),('even',r1_even)):
 emit(f"R1 split {nm} weeks={st['weeks']} trades={st['trades']} wk_t={st['weekly_t']} exc_t={st['excess_t']} term={st['terminal']} bench={st['bench_terminal']} seg={st['segments']} boot={st['boot']} lines={st['lines_pass']}/5 {st['lines']}")
emit(f"R1 rolling {json.dumps(r1_roll)}")
emit(f"W4 cand={cand} entry_days={len(by)} window={days[a]}..{days[bnd]} weeks={nw} ntr_med={w4['ntr']:.0f} EW={ew_term:.4f}")
for c,v in w4_costs.items():
 emit(f"W4 cost={c} med={v['med']:.4f} p10={v['p10']:.4f} p90={v['p90']:.4f} dd_med={v['dd']:.4f} ntr_med={v['ntr']:.0f}")
emit(f"W4 seg21_23={seg['seg21_23']:.4f} seg24_26={seg['seg24_26']:.4f} years="+" ".join(f"{y}:{yrs[y]:.4f}" for y in yrs)+
     f" weekly_t_vsEW_med={wt_ew:.4f} weekly_t_vs0_med={wt0:.4f} rand_ctrl_med={rc:.4f} rand_incr={w4['med']-rc:.4f} boot_p10={bp:.4f} boot_med={bm:.4f} lines={sum(w4_lines)}/5 {w4_lines}")
emit(f"W4 PERM1000 date-shuffle {json.dumps(w4_perm)}")
for nm,h in w4_halves.items():
 emit(f"W4 split {nm} {json.dumps(h)}")
emit(f"W4 rolling {json.dumps(w4_roll)}")
emit(f"formal_pass={formal} r1_formal={r1_formal} w4_formal={w4_formal}")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
