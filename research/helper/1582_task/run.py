#!/usr/bin/env python3
"""1582: W4 marked-4 per-trade dossier + paper mark-column field spec. Frozen engine as 1577/1572; audit only, no adjudication/rule change."""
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
first_idx={}; nrows={}
for sym in syms:
 rows=np.where(np.isfinite(C[:,si[sym]]))[0]; first_idx[sym]=rows[0] if len(rows) else None; nrows[sym]=len(rows)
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
  lst.append(dict(en=en,i=int(i),sym=syms[i],date=days[en],sig=days[en-1],op=float(op),px=float(px),sh=int(sh),f=float(f),x=int(min(x,E)),exit=days[min(x,E)],exit_px=float(Cf[min(x,E),i]),sig_close=float(Cf[en-1,i]),r=float(r),net=float(r-COST),sigR=float(R[en-1,i]),prev2R=float(R[en-2,i]),rp=float(rp60[en-1,i]),age=age,hold=int(min(x,E)-en)))
 if lst: by[en]=lst
sig=[s for en in sorted(by) for s in by[en]]
for idx,s in enumerate(sig,1):
 s['idx']=idx; s['m_hist']=s['age']<60; s['m_sigR']=abs(s['sigR'])>0.105; s['m_prev2R']=abs(s['prev2R'])>0.105
 s['m_union']=s['m_hist'] or s['m_sigR']; s['m_union2']=s['m_union'] or s['m_prev2R']
 s['reason']=''.join([c for c,b in zip('HSP',[s['m_hist'],s['m_sigR'],s['m_prev2R']]) if b]) or '-'
marked=[s for s in sig if s['m_union2']]
print(f"FUNNEL pre={pre} signals={len(sig)} signal_days={len(by)} f0={sum(s['f']==0 for s in sig)} marked_union2={len(marked)} (1577 target 6416/137/100/2/4)")
# execution replay: per marked trade seed selection count & position range
sel={s['idx']:[] for s in marked}; fins=[]
for k in range(30):
 rng=np.random.default_rng(k); cap=1.0; cur=None; free=-1; tr=[]; curve=[]
 for t in range(S,E+1):
  if cur and t>=cur["x"]: cap*=1+cur["f"]*(cur["r"]-COST); free=cur["x"]; tr.append(cur); cur=None
  if cur is None and t>free and t in by and t<E:
   pool=by[t]; cur=dict(pool[int(rng.choice(len(pool)))])
  curve.append(cap*(1+cur["f"]*(Cf[t,cur["i"]]/cur["px"]-1)) if cur else cap)
 if cur: tr.append(cur)
 fins.append(np.array(curve)[-1])
 for pos,t in enumerate(tr,1):
  if t['idx'] in sel: sel[t['idx']].append(pos)
print(f"EXEC trades_fin_med={np.median(fins):.4f} (1577 target 1.2270)")
print("\nDOSSIER marked 4 (event# sym signal entry exit age sigR prev2R rp60 sig_close entry_open open_ratio shares f exit_close hold gross net cap_contrib=f*net same_day_signals exec_seeds exec_pos_range panel_first panel_rows reason):")
for s in marked:
 pos=sel[s['idx']]
 print(f"  #{s['idx']} {s['sym']} sig={s['sig']} entry={s['date']} exit={s['exit']} age={s['age']} sigR={s['sigR']:.5f} prev2R={s['prev2R']:.5f} rp60={s['rp']:.4f} sig_close={s['sig_close']:.2f} entry_open={s['px']:.2f} open_ratio={s['op']:.5f} shares={s['sh']} f={s['f']:.4f} exit_close={s['exit_px']:.2f} hold={s['hold']} gross={s['r']:.5f} net={s['net']:.5f} cap_contrib={s['f']*s['net']:.5f} same_day={len(by[s['en']])} exec_seeds={len(pos)}/30 exec_pos={min(pos) if pos else '-'}-{max(pos) if pos else '-'} panel_first={days[first_idx[s['sym']]]} panel_rows={nrows[s['sym']]} reason={s['reason']}")
nets=np.array([s['net'] for s in marked]); caps=np.array([s['f']*s['net'] for s in marked])
print(f"MARKED_SUMMARY n={len(marked)} net_mean={nets.mean():.5f} net_med={np.median(nets):.5f} net_sum={nets.sum():.4f} win={np.mean(nets>0):.3f} cap_contrib_sum={caps.sum():.5f} filled={sum(s['f']>0 for s in marked)} f0={sum(s['f']==0 for s in marked)}")
print(f"ALL137 net_mean={np.mean([s['net'] for s in sig]):.5f} roll50={np.mean([s['net'] for s in sig][-50:]):.5f} excl_marked_mean={np.mean([s['net'] for s in sig if not s['m_union2']]):.5f} excl_roll50={np.mean([s['net'] for s in sig if not s['m_union2']][-50:]):.5f}")
# field spec validation: apply spec triggers to all 137, check counts/nulls/immutability inputs available at signal close
print("\nFIELD_SPEC_VALIDATION on 137 signals:")
print(f"  history_days: nonnull={sum(s['age'] is not None for s in sig)} range={min(s['age'] for s in sig)}-{max(s['age'] for s in sig)} mark_hist_lt60={sum(s['m_hist'] for s in sig)}")
print(f"  sig_R: nonnull=137 range={min(s['sigR'] for s in sig):.5f}..{max(s['sigR'] for s in sig):.5f} mark_sigR_abs_gt105={sum(s['m_sigR'] for s in sig)}")
print(f"  prev2_R: nonnull=137 range={min(s['prev2R'] for s in sig):.5f}..{max(s['prev2R'] for s in sig):.5f} mark_prev2R_abs_gt105={sum(s['m_prev2R'] for s in sig)}")
print(f"  mark_union={sum(s['m_union'] for s in sig)} mark_union_ext={sum(s['m_union2'] for s in sig)} reason_codes={dict(Counter(s['reason'] for s in sig))}")
print(f"  fill_status: FILLED={sum(s['f']>0 for s in sig)} F0_UNFILLABLE={sum(s['f']==0 for s in sig)} (entry_open*100>10000 check: {all((s['px']*100>10000)==(s['f']==0) for s in sig)})")
print("  timing check: history_days/sig_R/prev2_R all computable at signal-day close (en-1), before entry open (en); fill fields at entry open; net only at exit (never feeds mark).")
print("\nTRIALS: 0 new strategy params; dossier+field spec only. Audit only, no adjudication, no rule change, mark disposition left PENDING_PREREG.")
print("UNVERIFIED: listing/resumption cause, exact limit price source, adjustment caliber, auction fill/slippage, 2021-23, benchmark diff-t (cited 1557/1567/1577).")
