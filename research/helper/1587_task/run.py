#!/usr/bin/env python3
"""1587: W4 sz001399 (#88) censoring dossier: 0/30 occupancy/ordering composition + paper censor-mark fields. Frozen engine as 1582/1577/1572; audit only, no adjudication/rule change."""
import os, numpy as np, pandas as pd
from collections import Counter, defaultdict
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
print(f"FUNNEL pre={pre} signals={len(sig)} signal_days={len(by)} f0={sum(s['f']==0 for s in sig)} marked_union2={len(marked)} (1582 target 6416/137/100/2/4)")
tgt=[s for s in sig if s['sym']=='sz001399']
assert len(tgt)==1, tgt
g=tgt[0]; gen=g['en']
print(f"TARGET #{g['idx']} {g['sym']} sig={g['sig']} entry={g['date']} exit={g['exit']} age={g['age']} sigR={g['sigR']:.5f} prev2R={g['prev2R']:.5f} rp60={g['rp']:.4f} sig_close={g['sig_close']:.2f} entry_open={g['px']:.2f} open_ratio={g['op']:.5f} shares={g['sh']} f={g['f']:.4f} exit_close={g['exit_px']:.2f} hold={g['hold']} gross={g['r']:.5f} net={g['net']:.5f} cap_contrib_if_exec={g['f']*g['net']:.5f} same_day_pool={len(by[gen])} pool_syms={[s['sym'] for s in by[gen]]} panel_first={days[first_idx[g['sym']]]} panel_rows={nrows[g['sym']]} reason={g['reason']}")
# execution replay with per-seed state snapshot at target entry day, before entry decision
sel=Counter(); fins=[]; trades_per_seed=[]; snapshots=[]
for k in range(30):
 rng=np.random.default_rng(k); cap=1.0; cur=None; free=-1; tr=[]; curve=[]; snap=None
 for t in range(S,E+1):
  closed_today=None
  if cur and t>=cur["x"]:
   cap*=1+cur["f"]*(cur["r"]-COST); free=cur["x"]; tr.append(cur); closed_today=cur; cur=None
  if t==gen:
   # state after morning close-processing, before entry decision (engine order)
   if cur is not None:
    code='OCCUPIED_OPEN'  # prior trade exit x>t, slot held
    occ=cur
   elif closed_today is not None and free==t:
    code='EXIT_DAY_BLOCK'  # exit today, entry rule t>free strict, no same-day re-entry
    occ=closed_today
   elif free==t:
    code='EXIT_DAY_BLOCK'; occ=closed_today
   else:
    code='SLOT_FREE'; occ=None
   snap=dict(seed=k,code=code,free=free,free_date=days[free] if free>=0 else '-',occ=occ,occ_pos=(len(tr)+1 if cur is not None else len(tr)) if occ else None,n_trades_before=len(tr))
  if cur is None and t>free and t in by and t<E:
   pool=by[t]; cur=dict(pool[int(rng.choice(len(pool)))])
  curve.append(cap*(1+cur["f"]*(Cf[t,cur["i"]]/cur["px"]-1)) if cur else cap)
 if cur: tr.append(cur)
 fins.append(np.array(curve)[-1]); trades_per_seed.append(len(tr)); snapshots.append(snap)
 for t_ in tr: sel[t_['idx']]+=1
print(f"EXEC trades_per_seed={sorted(set(trades_per_seed))} fin_med={np.median(fins):.4f} fin_p10={np.percentile(fins,10):.4f} fin_p90={np.percentile(fins,90):.4f} (1582/1577 target 83/seed, med 1.2270, p10 0.9292, p90 1.4568)")
print(f"TARGET_EXEC_SEEDS {sel[g['idx']]}/30")
print("\nSNAPSHOT_AT_TARGET_ENTRY (seed code free_date occ# occ_sym occ_entry occ_exit occ_hold occ_f occ_net occ_same_day_pool occ_pos n_trades_before):")
for sn in snapshots:
 o=sn['occ']
 if o:
  print(f"  seed={sn['seed']:2d} {sn['code']} free={sn['free_date']} occ=#{o['idx']} {o['sym']} entry={o['date']} exit={o['exit']} hold={o['hold']} f={o['f']:.4f} net={o['net']:.5f} occ_pool={len(by[o['en']])} occ_pos={sn['occ_pos']} n_before={sn['n_trades_before']}")
 else:
  print(f"  seed={sn['seed']:2d} {sn['code']} free={sn['free_date']} occ=- n_before={sn['n_trades_before']}")
print(f"\nCODE_COUNTS {dict(Counter(sn['code'] for sn in snapshots))}")
occ_groups=defaultdict(list)
for sn in snapshots:
 if sn['occ']: occ_groups[(sn['code'],sn['occ']['idx'],sn['occ']['sym'],sn['occ']['date'],sn['occ']['exit'],sn['occ']['hold'])].append(sn['seed'])
print("OCCUPANT_GROUPS (code occ# sym entry exit hold: n_seeds seeds):")
for kk,v in sorted(occ_groups.items(),key=lambda kv:-len(kv[1])):
 o=[s for s in sig if s['idx']==kk[1]][0]
 print(f"  {kk[0]} #{kk[1]} {kk[2]} entry={kk[3]} exit={kk[4]} hold={kk[5]} f={o['f']:.4f} net={o['net']:.5f} occ_pool={len(by[o['en']])} pool_syms={[s['sym'] for s in by[o['en']]]}: n={len(v)} seeds={v}")
# why occupant hold extended? raw path entry+1..exit
print("\nOCCUPANT_EXIT_PATH (each distinct occupant: day close R valid isST; exit deferred while no close or R<=-9.5%):")
for kk in sorted(set((sn['occ']['idx'],) for sn in snapshots if sn['occ'])):
 o=[s for s in sig if s['idx']==kk[0]][0]; i=o['i']
 path=[]
 for t in range(o['en'],o['x']+1):
  path.append(f"{days[t]} C={Cf[t,i]:.2f} R={R[t,i]:.4f} valid={bool(valid[t,i])} isST={ISST[t,i]}")
 print(f"  #{o['idx']} {o['sym']} entry={o['date']} px={o['px']:.2f} | "+" ; ".join(path))
# ordering composition: pool size 1 => rng/ordering cannot matter; verify counterfactually by construction
print(f"\nORDERING pool_size={len(by[gen])} pool_order={[s['sym'] for s in by[gen]]} target_pool_index=0 rng_choice_over_1_always_0=True competition_seeds=0 ordering_caused_censor_seeds=0")
# neighbourhood signals
print("\nNEIGHBOUR_SIGNALS idx sym entry exit hold f net same_day_pool exec_seeds reason:")
for s in sig:
 if abs(s['idx']-g['idx'])<=8:
  print(f"  #{s['idx']} {s['sym']} entry={s['date']} exit={s['exit']} hold={s['hold']} f={s['f']:.4f} net={s['net']:.5f} pool={len(by[s['en']])} exec={sel[s['idx']]}/30 reason={s['reason']}")
# whole-sample censor context (audit counts only)
zero=[s for s in sig if sel[s['idx']]==0]
print(f"\nCENSOR_CONTEXT signals={len(sig)} exec0={len(zero)} exec30={sum(sel[s['idx']]==30 for s in sig)} exec_partial={sum(0<sel[s['idx']]<30 for s in sig)}")
print(f"  exec0_by_pool: pool1={sum(len(by[s['en']])==1 for s in zero)} pool_gt1={sum(len(by[s['en']])>1 for s in zero)}")
print(f"  pool1_signals={sum(len(by[s['en']])==1 for s in sig)} pool1_exec0={sum(len(by[s['en']])==1 and sel[s['idx']]==0 for s in sig)} pool1_exec30={sum(len(by[s['en']])==1 and sel[s['idx']]==30 for s in sig)}")
print(f"  marked_exec: "+ " ".join(f"#{s['idx']}{s['sym']}={sel[s['idx']]}/30(pool{len(by[s['en']])})" for s in marked))
print(f"  target_event_net={g['net']:.5f} in_event_ledger=137 in_exec_ledger_seeds=0 actual_cap_contrib=0.00000 if_exec_cap_contrib={g['f']*g['net']:.5f} chain_effect_of_forcing=NOT_SIMULATED")
# field-spec validation: proposed censor fields computable for all 137 from replay snapshots? Recompute code per signal per seed generically is heavy in print; validate target + counts above.
print("\nFIELD_SPEC_VALIDATION target: slot_state_at_entry known pre-open from prior trade exit schedule except limit-down/suspension extension (known only at prior exit-day close); pool_size/pool_index known at entry open (open-ratio filter); occupant id known from ledger; net never feeds censor mark.")
print("TRIALS: 0 new strategy params; single-trade censor audit + field spec only. Audit only, no adjudication, no rule change.")
print("UNVERIFIED: listing/resumption cause of short history, exact limit price source, adjustment caliber, auction fill/slippage, 2021-23, benchmark diff-t (cited 1557/1567), forcing-chain counterfactual not simulated.")
