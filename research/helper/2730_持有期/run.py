#!/usr/bin/env python3
"""2730 holding-period sensitivity: H=3/5/10/20 for R1 and R3(W4). Paper only.
Frozen entries: R1 as 2721 (Fri S9 pool, t+1 limit-up, buy t+2 open; base exit en+5,
so H=5 is base cell, exit=en+H close, defer suspension/limit-down; weekly cohort
equal-weight compounding, overlap grows with H, weekly t unadjusted as 2721).
W4 as 2722 (prior-day first limit-up, no LU day before signal day (2722 code nolu=1), rp60<=0.5, next open in
[0.96,0.97] of prior close, single slot 10k lot, seeds0-29; base exit en+1,
H=3/5/10/20 are extension diagnostics, exit=en+H defer, occupancy blocks new
entries until day after exit, forced cap at window end as 2722).
Grid = 2 rules x 4 holdings x 3 costs = 24 cells (+W4 H=1 base reference).
Sensitivity diagnostic only: no best-cell selection. Five lines per cell at 0.5%
(R1 lines as 2721; W4 lines as 2722/1637); any grid cell 5/5 triggers code-last-
digit odd/even split-half, each half five lines, labelled multiple-trials;
formal pass only if both halves 5/5. No re-split, no threshold scan.
Data cache_full5_v2 + bs_aligned_v2, SHA asserted as 2721. Main board incl
delisted, PIT isST. T+1 executable (entry day never exit day, H>=1).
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
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C,Hh,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
di={x:i for i,x in enumerate(days)}
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
jdx=np.arange(N); HS=(3,5,10,20); COSTS=(0.0025,0.005,0.01)
def term(a): return float(np.prod([1+x for x in a])) if len(a) else None
def tstat(a):
 a=np.asarray(a,float)
 return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else None
def r4(x): return None if x is None else round(float(x),4)
def r6(x): return None if x is None else round(float(x),6)
lines_out=[]
def emit(s=''): lines_out.append(s); print(s,flush=True)
emit(f"PANEL {days[0]}..{days[-1]} T={T} N={N} main={int(main.sum())} SHA_OK cache_full5_v2+bs_aligned_v2")
emit("TRIALS grid=2rules x 4holdings(3/5/10/20) x 3costs = 24 cells + W4 H=1 base reference x3 costs; sensitivity only, no best-cell pick; cumulative trials exact count unverified")

# ================= R1 (2721 frozen entry) =================
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and x>='2021-01-01' and t>=40 and t+2+5<T]
def r1_weeks(H,parity=None):
 weeks=[]; fun=dict(fridays=len(fridays),pool=0,pool_tradable=0,sig=0,trades=0,incomplete_exit=0)
 hm=np.ones(N,bool) if parity is None else np.array([int(s[-1])%2==parity for s in syms])
 for t in fridays:
  en=t+2; ex0=en+H
  lu40=(R[t-40:t]>=np.where(isST[t-40:t],0.048,0.095)).sum(0)
  ret20=Cf[t]/Cf[t-20]-1
  base=np.isfinite(C[t])&(C[t]>=3)&(~isST[t])&(R[t]<0.095)
  s9=base&(lu40>=6)&np.isfinite(ret20)&(ret20>=0)
  t1lu=np.isfinite(C[t+1])&(R[t+1]>=np.where(isST[t+1],0.048,0.095))
  rel=O[en]/C[t+1]-1
  entry_ok=np.isfinite(O[en])&(rel>-0.095)&(rel<0.095)&(O[en]<=100)
  if ex0>=T:
   fun['pool']+=int(s9.sum()); fun['sig']+=int((s9&t1lu).sum())
   fun['incomplete_exit']+=int((s9&t1lu&entry_ok&hm).sum()); continue
  ex=np.full(N,ex0,dtype=np.int32)
  for _ in range(60):
   bad=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
   if not bad.any(): break
   ex=np.where(bad,np.minimum(ex+1,T-1),ex)
  okc=np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
  ok=entry_ok&okc&(ex>en)
  ret=C[ex,jdx]/O[en]-1
  m=s9&t1lu&ok&hm; bm=base&ok; pm=s9&ok
  fun['pool']+=int(s9.sum()); fun['pool_tradable']+=int(pm.sum())
  fun['sig']+=int((s9&t1lu).sum()); fun['trades']+=int(m.sum())
  if m.sum():
   weeks.append(dict(friday=days[t],rule=[float(x) for x in ret[m]],
    codes=[syms[i][-6:] for i in np.where(m)[0]],
    pool=ret[pm].astype(float),bench=float(np.mean(ret[bm]))))
 return weeks,fun
def r1_stats(weeks,cost=0.005,seed=2730):
 sel=[(w['friday'],float(np.mean(w['rule'])),w['bench'],len(w['rule'])) for w in weeks]
 wk=np.array([g-cost for _,g,_,_ in sel]); bn=np.array([x[2] for x in sel])
 tr,bt=term(wk),term(bn); seg={}; yearly={}
 for nm,cond in [('2021-23',lambda x:x<'2024-01-01'),('2024-26',lambda x:x>='2024-01-01')]:
  v=[w for (f,_,_,_),w in zip(sel,wk) if cond(f)]
  seg[nm]=dict(weeks=len(v),terminal=r6(term(v)) if v else None)
 for y in sorted(set(f[:4] for f,_,_,_ in sel)):
  v=[w for (f,_,_,_),w in zip(sel,wk) if f[:4]==y]
  yearly[y]=dict(weeks=len(v),terminal=r6(term(v)))
 rng=np.random.default_rng(seed); boot=None
 if len(wk):
  idx=rng.integers(0,len(wk),size=(4000,len(wk))); bts=np.prod(1+wk[idx],axis=1)
  boot=dict(p10=r6(np.percentile(bts,10)),median=r6(np.percentile(bts,50)),p90=r6(np.percentile(bts,90)))
 eq=np.cumprod(1+wk) if len(wk) else np.array([])
 dd=float((eq/np.maximum.accumulate(eq)-1).min()) if len(eq) else None
 exc=wk-bn
 L=dict(L1=bool(tr and bt and tr>bt),
  L2=bool(all(s['terminal'] and s['terminal']>1 for s in seg.values())),
  L3=bool(tstat(wk) is not None and tstat(wk)>=2),
  L4=bool(tr and bt and tr-bt>0.2),L5=bool(boot and boot['p10']>1))
 roll=np.array([term(wk[i:i+52]) for i in range(len(wk)-51)]) if len(wk)>=52 else np.array([])
 rolling=dict(n_windows=int(len(roll)),term_min=r6(roll.min()),term_p10=r6(np.percentile(roll,10)),
  term_median=r6(np.percentile(roll,50)),term_p90=r6(np.percentile(roll,90)),term_max=r6(roll.max()),
  share_gt1=r4(np.mean(roll>1)),last52=r6(roll[-1])) if len(roll) else None
 return dict(weeks=len(sel),trades=int(sum(x[3] for x in sel)),wk_mean=r4(np.mean(wk)),
  wk_t=r4(tstat(wk)),exc_mean=r4(np.mean(exc)),exc_t=r4(tstat(exc)),terminal=r6(tr),
  bench=r6(bt),diff=r6(tr-bt),max_dd=r4(dd),segments=seg,yearly=yearly,boot=boot,
  rolling52=rolling,lines=L,lines_pass=int(sum(L.values())))
def r1_random(weeks,base_term):
 rng=np.random.default_rng(2730); REPS=1000; rt=np.empty(REPS)
 for r in range(REPS):
  rt[r]=term([float(np.mean(rng.choice(w['pool'],size=len(w['rule']),replace=False)))-0.005 for w in weeks])
 return dict(reps=REPS,seed=2730,p10=r6(np.percentile(rt,10)),median=r6(np.percentile(rt,50)),
  p90=r6(np.percentile(rt,90)),rule_percentile=r4(np.mean(rt<base_term)*100),
  p_random_ge_rule=r4((np.sum(rt>=base_term)+1)/(REPS+1)))
R1={}
for H in HS:
 weeks,fun=r1_weeks(H)
 costs={str(c):r1_stats(weeks,c,seed=2730+H) for c in COSTS}
 st=costs['0.005']; rnd=r1_random(weeks,st['terminal'])
 R1[H]=dict(funnel=fun,first=weeks[0]['friday'],last=weeks[-1]['friday'],costs=costs,random_same_pool=rnd)
 emit(f"R1 H={H} funnel fridays={fun['fridays']} pool={fun['pool']} pool_tradable={fun['pool_tradable']} sig={fun['sig']} trades={fun['trades']} weeks={st['weeks']} {weeks[0]['friday']}..{weeks[-1]['friday']} incomplete_exit_excluded={fun['incomplete_exit']}")
 for c in COSTS:
  s=costs[str(c)]
  emit(f"R1 H={H} cost={c} term={s['terminal']} bench={s['bench']} diff={s['diff']} maxDD={s['max_dd']} wk_mean={s['wk_mean']} wk_t={s['wk_t']} exc_t={s['exc_t']} boot={s['boot']} seg={s['segments']} lines={s['lines_pass']}/5 {s['lines']}")
 emit(f"R1 H={H} yearly@0.5% {json.dumps(st['yearly'])} random_same_pool {json.dumps(rnd)} rolling52 {json.dumps(st['rolling52'])}")

# ================= W4 (2722 frozen entry) =================
valid=np.isfinite(C)&(np.abs(R)<=0.25); traded=np.isfinite(C)&(np.nan_to_num(V)>0)
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R)
Hx=pd.DataFrame(Hh).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
RP60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
a,bnd=di['2021-01-04'],di['2026-11-30']
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
ew_eq=np.cumprod(1+mret[a:bnd+1])
emit(f"W4 window entry {days[a]}..{days[bnd]} days={bnd-a+1} EW_terminal={ew_eq[-1]:.4f}")
def w4_events(H,parity=None):
 LU=valid&(R>=0.095); by={}
 hm=np.ones(N,bool) if parity is None else np.array([int(s[-1])%2==parity for s in syms])
 for en in range(max(a,2),bnd):
  ok=LU[en-1]&main&hm&valid[en-1]&~isST[en-1]&(Cf[en-1]>=3)&np.isfinite(RP60[en-1])&(RP60[en-1]<=0.5)&~LU[en-2]
  lst=[]
  for i in np.where(ok)[0]:
   if not np.isfinite(O[en,i]) or O[en,i]<=0: continue
   op=O[en,i]/Cf[en-1,i]
   if not (0.96<=op<=0.97): continue
   x=en+H
   while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
   if x>=T: continue
   lst.append((int(i),x))
  if lst: by[en]=lst
 return by
def w4_run(by,cost,seed,aa=None,bb=None):
 aa=a if aa is None else aa; bb=bnd if bb is None else bb
 rng=np.random.default_rng(seed); cap=1.0; eq=np.ones(bb-aa+1); cur=None; free=-1; facs=[]; entries=[]
 for t in range(aa,bb+1):
  if cur and t>=cur[2]:
   i,en,x,px,f=cur; r=Cf[x,i]/px-1; cap*=(1+f*(r-cost)); facs.append(1+f*(r-cost)); free=x; cur=None
  if cur is None and t>free and t in by and t<bb:
   lst=by[t]; i,x=lst[int(rng.choice(len(lst)))]; px=O[t,i]
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cur=(i,t,min(x,bb),px,f); entries.append(t)
  eq[t-aa]=cap*(1+cur[4]*(Cf[t,cur[0]]/cur[3]-1)) if cur else cap
 if cur:
  i,en,x,px,f=cur; r=Cf[bb,i]/px-1; facs.append(1+f*(r-cost)); eq[-1]=cap*(1+f*(r-cost))
 return eq,facs,entries
def w4_stats(by,cost=0.005,seeds=range(30)):
 terms=[];eqs=[];ntr=[];facs_all=[]
 for s in seeds:
  eq,facs,_=w4_run(by,cost,s); terms.append(eq[-1]); eqs.append(eq); ntr.append(len(facs)); facs_all.append(facs)
 terms=np.array(terms)
 dd=float(np.median([(eq/np.maximum.accumulate(eq)-1).min() for eq in eqs]))
 return dict(med=r4(np.median(terms)),p10=r4(np.percentile(terms,10)),p90=r4(np.percentile(terms,90)),
  dd=r4(dd),ntr_med=float(np.median(ntr)),ge2=int((terms>=2).sum()),terms=terms,eqs=eqs,facs=facs_all)
def w4_slices(by):
 seg={}
 for name,(s,e) in dict(seg21_23=('2021-01-04','2023-12-29'),seg24_26=('2024-01-02','2026-11-30')).items():
  aa,bb=di[s],di[e]; seg[name]=r4(np.median([w4_run(by,0.005,sd,aa,bb)[0][-1] for sd in range(30)]))
 yrs={}
 for y in range(2021,2027):
  ds=[i for i,x in enumerate(days) if x.startswith(str(y)) and a<=i<=bnd]
  yrs[str(y)]=r4(np.median([w4_run(by,0.005,sd,ds[0],ds[-1])[0][-1] for sd in range(30)]))
 return seg,yrs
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
 return len(idx),r4(np.median(ts)),r4(np.median(ts0))
def w4_random(entries,H,parity=None):
 rng=np.random.default_rng(1000); terms=[]
 hm=np.ones(N,bool) if parity is None else np.array([int(s[-1])%2==parity for s in syms])
 for s in range(30):
  cap=1.0
  for en in entries:
   pool=np.where(main&hm&valid[en-1]&~isST[en-1]&(Cf[en-1]>=3)&np.isfinite(O[en])&(O[en]>0))[0]
   if len(pool)==0: continue
   i=int(rng.choice(pool)); px=O[en,i]; x=en+H
   while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
   if x>=T: continue
   sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
   cap*=(1+f*(Cf[min(x,bnd),i]/px-1-0.005))
  terms.append(cap)
 return r4(np.median(terms))
def w4_boot(facs_list):
 rng=np.random.default_rng(20261211); out=[]
 for facs in facs_list:
  f=np.array(facs)
  if len(f)==0: continue
  idx=rng.integers(0,len(f),size=(500,len(f))); out.append(np.prod(f[idx],axis=1))
 allv=np.concatenate(out)
 return r4(np.percentile(allv,10)),r4(np.median(allv)),r4(np.mean(allv<1))
def w4_cell(H,parity=None):
 by=w4_events(H,parity); cand=sum(len(v) for v in by.values())
 st={c:w4_stats(by,c) for c in COSTS}; s=st[0.005]
 seg,yrs=w4_slices(by); nw,tv,t0=w4_weekly_t(s['eqs'])
 _,_,entries=w4_run(by,0.005,0); rc=w4_random(entries,H,parity)
 bp,bm,bf=w4_boot(s['facs'])
 L=dict(L1=bool(s['med']>1.44),L2=bool(seg['seg21_23']>1 and seg['seg24_26']>1),
  L3=bool(s['p10']>1),L4=bool(s['med']-rc>0.2),L5=bool(bp>1))
 pub={str(c):{k:v for k,v in st[c].items() if k not in ('terms','eqs','facs')} for c in COSTS}
 return dict(H=H,cand=cand,entry_days=len(by),costs=pub,segments=seg,yearly=yrs,
  weeks=nw,weekly_t_vsEW=tv,weekly_t_vs0=t0,EW=r4(ew_eq[-1]),rand_ctrl=rc,
  rand_incr=r4(s['med']-rc),boot_p10=bp,boot_med=bm,boot_frac_lt1=bf,
  lines=L,lines_pass=int(sum(L.values())))
W4={}
for H in (1,)+HS:
 cell=w4_cell(H); W4[H]=cell; s=cell['costs']['0.005']
 tag='BASE' if H==1 else 'GRID'
 emit(f"W4 {tag} H={H} funnel cand={cell['cand']} entry_days={cell['entry_days']} ntr_med={s['ntr_med']:.0f} weeks={cell['weeks']}")
 for c in COSTS:
  cs=cell['costs'][str(c)]
  emit(f"W4 H={H} cost={c} med={cs['med']} p10={cs['p10']} p90={cs['p90']} maxDD_med={cs['dd']} ge2={cs['ge2']}/30")
 emit(f"W4 H={H} seg={cell['segments']} yearly@0.5% {json.dumps(cell['yearly'])} weekly_t_vsEW={cell['weekly_t_vsEW']} weekly_t_vs0={cell['weekly_t_vs0']} EW={cell['EW']} rand={cell['rand_ctrl']} incr={cell['rand_incr']} boot_p10={cell['boot_p10']} boot_med={cell['boot_med']} frac_lt1={cell['boot_frac_lt1']} lines={cell['lines_pass']}/5 {cell['lines']}")

# ---- split-half gate: only grid cells (H in HS) with 5/5 ----
splits={}; formal={}
for H in HS:
 if R1[H]['costs']['0.005']['lines_pass']==5:
  halves={}
  for parity,nm in ((1,'odd'),(0,'even')):
   weeks,fun=r1_weeks(H,parity); halves[nm]=r1_stats(weeks,0.005,seed=2730+H+parity)
   emit(f"SPLIT R1 H={H} {nm} trades={halves[nm]['trades']} weeks={halves[nm]['weeks']} term={halves[nm]['terminal']} wk_t={halves[nm]['wk_t']} seg={halves[nm]['segments']} boot={halves[nm]['boot']} lines={halves[nm]['lines_pass']}/5 (multiple-trials grid cell)")
  splits[f'R1_H{H}']=halves
  formal[f'R1_H{H}']=1 if all(h['lines_pass']==5 for h in halves.values()) else 0
 if W4[H]['lines_pass']==5:
  halves={}
  for parity,nm in ((1,'odd'),(0,'even')):
   cell=w4_cell(H,parity); halves[nm]=cell; s=cell['costs']['0.005']
   emit(f"SPLIT W4 H={H} {nm} cand={cell['cand']} ntr_med={s['ntr_med']:.0f} med={s['med']} p10={s['p10']} seg={cell['segments']} rand={cell['rand_ctrl']} incr={cell['rand_incr']} boot_p10={cell['boot_p10']} lines={cell['lines_pass']}/5 (multiple-trials grid cell)")
  splits[f'W4_H{H}']=halves
  formal[f'W4_H{H}']=1 if all(h['lines_pass']==5 for h in halves.values()) else 0
any5=[f"R1_H{H}" for H in HS if R1[H]['costs']['0.005']['lines_pass']==5]+[f"W4_H{H}" for H in HS if W4[H]['lines_pass']==5]
emit(f"GRID_5OF5_CELLS {any5 if any5 else 'none'}")
emit(f"FORMAL_PASS {formal if formal else 'none (no grid cell 5/5, split not triggered)'}")
emit("ROLLING_OOS R1: 52-signal-week rolling per H above (in-sample origin, not true OOS); W4: yearly slices per H above (frozen params, pseudo-rolling, not true OOS)")
emit("DONE")
res=dict(meta=dict(task='2730 holding-period sensitivity R1/W4 H=3/5/10/20',
 trials='2 rules x 4 holdings x 3 costs = 24 cells + W4 H=1 base reference; cumulative exact unverified',
 data=f'cache_full5_v2 {T}x{N} {days[0]}..{days[-1]}; bs_aligned_v2; SHA asserted',
 grid_5of5=any5,formal_pass=formal),
 R1={str(k):v for k,v in R1.items()},W4={str(k):v for k,v in W4.items()},splits=splits)
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines_out)+'\n')
