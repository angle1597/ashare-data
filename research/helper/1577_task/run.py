#!/usr/bin/env python3
"""1577: W4 short-history / |R|>10.5% mark audit. Frozen engine as 1567/1572; audit only, no adjudication/rule change. Sensitivity variants counted."""
import os, numpy as np, pandas as pd
from collections import Counter
F=os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
df=pd.read_csv(F,usecols=["date","symbol","open","high","low","close","volume","amount","isST","prev_close","source"])
days=sorted(df.date.unique()); syms=sorted(df.symbol.unique()); T,N=len(days),len(syms)
di={d:i for i,d in enumerate(days)}; si={s:i for i,s in enumerate(syms)}
def mat(c):
 m=np.full((T,N),np.nan); m[df.date.map(di).values,df.symbol.map(si).values]=df[c].values; return m
O,H,L,C,ISST=mat("open"),mat("high"),mat("low"),mat("close"),mat("isST")
main=np.array([s[2:5] in ("600","601","603","605","000","001","002","003") for s in syms])
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&~(np.abs(R)>0.25); LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().values; L60=pd.DataFrame(L).rolling(60,min_periods=1).min().values
rp60=(Cf-L60)/np.maximum(H60-L60,1e-12); S,E,COST=61,T-1,0.005
first_idx={}
for sym in syms:
 rows=np.where(np.isfinite(C[:,si[sym]]))[0]; first_idx[sym]=rows[0] if len(rows) else None
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} rows={len(df)}")
pre=0; by={}
for en in range(max(S,2),E):
 cnd=np.where(LU[en-1]&~LU[en-2]&main&valid[en-1]&(ISST[en-1]==0)&(Cf[en-1]>=3)&np.isfinite(rp60[en-1])&(rp60[en-1]<=0.5))[0]
 pre+=len(cnd); lst=[]
 for i in cnd:
  op=O[en,i]/Cf[en-1,i] if np.isfinite(O[en,i]) and O[en,i]>0 else np.nan
  if not np.isfinite(op) or not (0.96<=op<=0.97): continue
  x=en+1
  while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
  if x>=T: continue
  px=O[en,i]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.0; r=Cf[min(x,E),i]/px-1
  age=int(en-1-first_idx[syms[i]]+1)
  lst.append(dict(en=en,i=int(i),sym=syms[i],date=days[en],sig=days[en-1],op=float(op),px=float(px),f=float(f),x=int(min(x,E)),exit=days[min(x,E)],r=float(r),net=float(r-COST),sigR=float(R[en-1,i]),prev2R=float(R[en-2,i]),rp=float(rp60[en-1,i]),age=age))
 if lst: by[en]=lst
sig=[s for en in sorted(by) for s in by[en]]
for s in sig:
 s['m_hist']=s['age']<60
 s['m_sigR']=abs(s['sigR'])>0.105
 s['m_prev2R']=abs(s['prev2R'])>0.105
 s['m_union']=s['m_hist'] or s['m_sigR']          # 1572 suggested mark
 s['m_union2']=s['m_hist'] or s['m_sigR'] or s['m_prev2R']  # extended audit variant
print(f"FUNNEL pre={pre} signals={len(sig)} signal_days={len(by)} f0={sum(s['f']==0 for s in sig)} (1572 target 6416/137/100/2)")
print(f"MARKS hist<60={sum(s['m_hist'] for s in sig)} |sigR|>10.5%={sum(s['m_sigR'] for s in sig)} |prev2R|>10.5%={sum(s['m_prev2R'] for s in sig)} union(hist|sigR)={sum(s['m_union'] for s in sig)} union2(+prev2R)={sum(s['m_union2'] for s in sig)} overlap_hist_sigR={sum(s['m_hist'] and s['m_sigR'] for s in sig)}")
print("MARKED union2 list (event# entry sym age sigR prev2R rp60 f net):")
for idx,s in enumerate(sig,1):
 if s['m_union2']: print(f"  #{idx} {s['date']} {s['sym']} age={s['age']} sigR={s['sigR']:.5f} prev2R={s['prev2R']:.5f} rp60={s['rp']:.4f} f={s['f']:.4f} net={s['net']:.5f} hist={s['m_hist']} sigRmark={s['m_sigR']} prev2mark={s['m_prev2R']}")
# age/R distributions near thresholds (audit, no tuning)
ages=np.array([s['age'] for s in sig]); print(f"AGE_DIST <20={int((ages<20).sum())} 20-59={int(((ages>=20)&(ages<60)).sum())} 60-119={int(((ages>=60)&(ages<120)).sum())} >=120={int((ages>=120).sum())} min={ages.min()} med={np.median(ages):.0f}")
print(f"AGE nearest above 60: {sorted([s['age'] for s in sig if s['age']>=60])[:5]} ; below: {sorted([s['age'] for s in sig if s['age']<60],reverse=True)}")
sr=np.array([abs(s['sigR']) for s in sig]); pr=np.array([abs(s['prev2R']) for s in sig])
print(f"|sigR| max={sr.max():.5f} 2nd={sorted(sr,reverse=True)[1]:.5f} >0.105={int((sr>0.105).sum())} in(0.10,0.105]={int(((sr>0.10)&(sr<=0.105)).sum())}")
print(f"|prev2R| max={pr.max():.5f} >0.105={int((pr>0.105).sum())} in(0.10,0.105]={int(((pr>0.10)&(pr<=0.105)).sum())} prev2R<-0.105={sum(s['prev2R']<-0.105 for s in sig)}")

def stats(v):
 v=np.array(v); return f"n={len(v)} mean={v.mean():.5f} med={np.median(v):.5f} win={np.mean(v>0):.3f} roll50={v[-50:].mean():.5f} sum={v.sum():.4f}"
print("\nEVENT layer (net, cost0.5%):")
print(f"  incl_all        {stats([s['net'] for s in sig])}")
for key in ['m_hist','m_sigR','m_prev2R','m_union','m_union2']:
 print(f"  excl_{key:9s} {stats([s['net'] for s in sig if not s[key]])}  marked_only {stats([s['net'] for s in sig if s[key]])}")
# yearly event means incl vs excl union
for y in sorted({s['date'][:4] for s in sig}):
 a=[s['net'] for s in sig if s['date'][:4]==y]; b=[s['net'] for s in sig if s['date'][:4]==y and not s['m_union']]
 print(f"  YEAR {y} incl n={len(a)} mean={np.mean(a):.5f} | excl_union n={len(b)} mean={np.mean(b):.5f}")

def replay(skip_key=None):
 """skip_key: signals with mark removed from candidate pool BEFORE selection (occupancy changes). Audit sensitivity only."""
 seed_trades=[]; fins=[]; dds=[]
 for k in range(30):
  rng=np.random.default_rng(k); cap=1.0; cur=None; free=-1; tr=[]; curve=[]
  for t in range(S,E+1):
   if cur and t>=cur["x"]: cap*=1+cur["f"]*(cur["r"]-COST); free=cur["x"]; tr.append(cur); cur=None
   if cur is None and t>free and t in by and t<E:
    pool=[s for s in by[t] if not (skip_key and s[skip_key])]
    if pool: cur=dict(pool[int(rng.choice(len(pool)))])
   curve.append(cap*(1+cur["f"]*(Cf[t,cur["i"]]/cur["px"]-1)) if cur else cap)
  if cur: tr.append(cur)
  curve=np.array(curve); fins.append(curve[-1]); dds.append(np.min(curve/np.maximum.accumulate(curve)-1)); seed_trades.append(tr)
 return seed_trades,np.array(fins),np.array(dds)

base_tr,base_fin,base_dd=replay(None)
print(f"\nEXEC baseline trades/seed={len(base_tr[0])} fin_med={np.median(base_fin):.4f} p10={np.percentile(base_fin,10):.4f} p90={np.percentile(base_fin,90):.4f} dd_med={np.median(base_dd):.4f} (1572 fin_med target 1.2270)")
print(f"  baseline roll50 med={np.median([np.mean([t['net'] for t in tr][-50:]) for tr in base_tr]):.5f} marked_union_in_exec per seed={Counter(sum(t['m_union'] for t in tr) for tr in base_tr)} marked_union2={Counter(sum(t['m_union2'] for t in tr) for tr in base_tr)}")
# mode A: post-hoc drop marked from executed list (denominator only, no re-selection)
print("EXEC modeA post-hoc drop marked from executed list (roll50 of remaining):")
for key in ['m_hist','m_sigR','m_union','m_union2']:
 vals=[np.mean([t['net'] for t in tr if not t[key]][-50:]) for tr in base_tr]
 ns=[len([t for t in tr if not t[key]]) for tr in base_tr]
 print(f"  drop_{key:9s} n/seed={Counter(ns)} roll50_med={np.median(vals):.5f} share<0.005={np.mean(np.array(vals)<0.005):.3f}")
# mode B: skip marked in pool, re-run selection (occupancy refill)
print("EXEC modeB skip marked in candidate pool + re-select (audit sensitivity, NOT a rule):")
for key in ['m_hist','m_sigR','m_union','m_union2']:
 tr,fin,dd=replay(key)
 vals=[np.mean([t['net'] for t in x][-50:]) for x in tr]
 print(f"  skip_{key:9s} trades/seed={Counter(len(x) for x in tr)} fin_med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} dd_med={np.median(dd):.4f} roll50_med={np.median(vals):.5f} share_roll50<0.005={np.mean(np.array(vals)<0.005):.3f}")
print("\nTRIALS: 0 new strategy params; sensitivity variants counted: 5 mark definitions x (event excl + exec modeA/B subsets as printed). Audit only, no adjudication, no rule change.")
print("UNVERIFIED: listing/resumption cause of short history, exact limit price source, adjustment caliber, auction fill/slippage, 2021-23, benchmark diff-t (cited 1557/1567).")
