#!/usr/bin/env python3
"""1592: W4 occupancy-censoring full sample: 137 signals x 30 seeds cell attribution.
Frozen engine as 1587/1582; audit only, no adjudication/rule change.
Per signal-seed cell, exactly one code:
 SELECTED / POOL_LOSE (slot eligible, rng chose pool-mate) /
 EXIT_DAY_BLOCK (occupant exit == entry day, entry requires t>free) /
 OCCUPIED_OPEN (occupant exit > entry day)."""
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
  lst.append(dict(en=en,i=int(i),sym=syms[i],date=days[en],sig=days[en-1],op=float(op),px=float(px),sh=int(sh),f=float(f),x=int(min(x,E)),exit=days[min(x,E)],r=float(r),net=float(r-COST),sigR=float(R[en-1,i]),prev2R=float(R[en-2,i]),rp=float(rp60[en-1,i]),age=int(en-1-first_idx[syms[i]]+1),hold=int(min(x,E)-en)))
 if lst: by[en]=lst
sig=[s for en in sorted(by) for s in by[en]]
for idx,s in enumerate(sig,1):
 s['idx']=idx; s['pool']=len(by[s['en']])
 s['reason']=''.join([c for c,b in zip('HSP',[s['age']<60,abs(s['sigR'])>0.105,abs(s['prev2R'])>0.105]) if b]) or '-'
marked=[s for s in sig if s['reason']!='-']
print(f"FUNNEL pre={pre} signals={len(sig)} signal_days={len(by)} f0={sum(s['f']==0 for s in sig)} marked={len(marked)} (1587/1582 target 6416/137/100/2/4)")
print(f"POOL_DIST {dict(sorted(Counter(s['pool'] for s in sig).items()))} pool1={sum(s['pool']==1 for s in sig)}")

# Replay: record per entry-day per seed state BEFORE entry decision + chosen idx.
# day_state[(seed,en)] = (code_for_day, occupant_idx or None, chosen_idx or None)
# code_for_day in ELIGIBLE / EXIT_DAY_BLOCK / OCCUPIED_OPEN
day_state={}; sel=Counter(); fins=[]; tps=[]
for k in range(30):
 rng=np.random.default_rng(k); cap=1.0; cur=None; free=-1; tr=[]; curve=[]
 for t in range(S,E+1):
  closed=None
  if cur and t>=cur["x"]:
   cap*=1+cur["f"]*(cur["r"]-COST); free=cur["x"]; tr.append(cur); closed=cur; cur=None
  if t in by:
   if cur is not None: day_state[(k,t)]=('OCCUPIED_OPEN',cur['idx'],None)
   elif free==t: day_state[(k,t)]=('EXIT_DAY_BLOCK',closed['idx'] if closed else None,None)
   else: day_state[(k,t)]=('ELIGIBLE',None,None)  # chosen filled below
  if cur is None and t>free and t in by and t<E:
   pool=by[t]; cur=dict(pool[int(rng.choice(len(pool)))])
   c,o,_=day_state[(k,t)]; assert c=='ELIGIBLE'; day_state[(k,t)]=(c,o,cur['idx'])
  curve.append(cap*(1+cur["f"]*(Cf[t,cur["i"]]/cur["px"]-1)) if cur else cap)
 if cur: tr.append(cur)
 fins.append(np.array(curve)[-1]); tps.append(len(tr))
 for t_ in tr: sel[t_['idx']]+=1
print(f"EXEC trades_per_seed={sorted(set(tps))} fin_med={np.median(fins):.4f} fin_p10={np.percentile(fins,10):.4f} fin_p90={np.percentile(fins,90):.4f} (target 83, 1.2270/0.9292/1.4568)")

# Per-signal cell attribution
CODES=['SELECTED','POOL_LOSE','EXIT_DAY_BLOCK','OCCUPIED_OPEN']
cells={}   # idx -> Counter
occ_cells=[]  # (sig_idx, seed, code, occ_idx)
for s in sig:
 c=Counter()
 for k in range(30):
  code,occ,chosen=day_state[(k,s['en'])]
  if code=='ELIGIBLE':
   cc='SELECTED' if chosen==s['idx'] else 'POOL_LOSE'
  else:
   cc=code; occ_cells.append((s['idx'],k,code,occ))
  c[cc]+=1
 assert sum(c.values())==30
 assert c['SELECTED']==sel[s['idx']], (s['idx'],c,sel[s['idx']])
 cells[s['idx']]=c
exec0=[s for s in sig if sel[s['idx']]==0]
exec30=[s for s in sig if sel[s['idx']]==30]
partial=[s for s in sig if 0<sel[s['idx']]<30]
print(f"EXEC_DIST exec0={len(exec0)} exec30={len(exec30)} partial={len(partial)} (1587 target 25/61/51)")
print(f"MARKED_EXEC "+" ".join(f"#{s['idx']}{s['sym']}={sel[s['idx']]}/30(pool{s['pool']},{s['reason']})" for s in marked))
def agg(group,label):
 tot=Counter()
 for s in group: tot.update(cells[s['idx']])
 n=len(group)*30
 print(f"CELLS {label} signals={len(group)} cells={n} "+" ".join(f"{c}={tot[c]}({tot[c]/n:.1%})" for c in CODES if n))
 return tot
agg(sig,'ALL137'); agg(exec0,'EXEC0'); agg(partial,'PARTIAL'); agg(exec30,'EXEC30')
agg([s for s in exec0 if s['pool']==1],'EXEC0_POOL1'); agg([s for s in exec0 if s['pool']>1],'EXEC0_POOLGT1')
# dominant-cause class per exec0 signal
def klass(s):
 c=cells[s['idx']]
 if c['POOL_LOSE']==30: return 'PURE_POOL_LOSE'
 if c['POOL_LOSE']==0: return 'PURE_OCCUPANCY'
 return 'MIXED'
print(f"EXEC0_CLASS {dict(Counter(klass(s) for s in exec0))}")
print(f"EXEC0_BY_POOL {dict(sorted(Counter(s['pool'] for s in exec0).items()))} ALL_BY_POOL {dict(sorted(Counter(s['pool'] for s in sig).items()))}")
print(f"EXEC0_BY_YEAR {dict(sorted(Counter(s['date'][:4] for s in exec0).items()))} ALL_BY_YEAR {dict(sorted(Counter(s['date'][:4] for s in sig).items()))}")
print(f"EXEC0_F0 {sum(s['f']==0 for s in exec0)} EXEC0_MARKED {[s['idx'] for s in exec0 if s['reason']!='-']}")

# Occupant source composition (exec0 cells and all blocked cells)
byidx={s['idx']:s for s in sig}
def occ_report(group,label):
 gidx={s['idx'] for s in group}
 oc=[x for x in occ_cells if x[0] in gidx]
 print(f"\nOCC_SOURCE {label} blocked_cells={len(oc)} distinct_blocked_signals={len(set(x[0] for x in oc))} distinct_occupants={len(set(x[3] for x in oc))}")
 print(f"  by_code {dict(Counter(x[2] for x in oc))}")
 # entry lag = sig_en - occ_en ; exit offset = occ_x - sig_en
 print(f"  entry_lag_days {dict(sorted(Counter(byidx[x[0]]['en']-byidx[x[3]]['en'] for x in oc).items()))}")
 print(f"  exit_offset_days {dict(sorted(Counter(byidx[x[0]]['en']-byidx[x[3]]['x'] for x in oc).items()))} (0=exit same day, <0=exit after)")
 print(f"  occ_hold {dict(sorted(Counter(byidx[x[3]]['hold'] for x in oc).items()))}")
 print(f"  occ_pool {dict(sorted(Counter(byidx[x[3]]['pool'] for x in oc).items()))}")
 print(f"  occ_f0_cells {sum(byidx[x[3]]['f']==0 for x in oc)} occ_marked_cells {sum(byidx[x[3]]['reason']!='-' for x in oc)}")
 top=Counter(x[3] for x in oc).most_common(12)
 print("  top_occupants: "+" ".join(f"#{i}{byidx[i]['sym']}(entry{byidx[i]['date']},hold{byidx[i]['hold']})={n}cells/{len(set(x[0] for x in oc if x[3]==i))}sig" for i,n in top))
 # how many blocked signals share entry day (cluster)
 print(f"  blocked_entry_days={len(set(byidx[x[0]]['en'] for x in oc))}")
occ_report(exec0,'EXEC0'); occ_report(sig,'ALL137')

print("\nEXEC0_TABLE idx sym entry pool f net hold reason | SEL POOL_LOSE EXIT_DAY OCC_OPEN | occupants(idx:sym x seeds) | class")
for s in exec0:
 c=cells[s['idx']]
 oc=Counter(x[3] for x in occ_cells if x[0]==s['idx'])
 occstr=" ".join(f"#{i}{byidx[i]['sym']}x{n}(en{byidx[i]['date']},x{byidx[i]['exit']},h{byidx[i]['hold']})" for i,n in oc.most_common()) or "-"
 print(f"  #{s['idx']} {s['sym']} {s['date']} pool={s['pool']} f={s['f']:.4f} net={s['net']:.5f} hold={s['hold']} {s['reason']} | {c['SELECTED']} {c['POOL_LOSE']} {c['EXIT_DAY_BLOCK']} {c['OCCUPIED_OPEN']} | {occstr} | {klass(s)}")

print("\nPARTIAL_BLOCKED (partial signals with any occupancy-blocked cells):")
for s in partial:
 c=cells[s['idx']]
 if c['EXIT_DAY_BLOCK']+c['OCCUPIED_OPEN']>0:
  oc=Counter(x[3] for x in occ_cells if x[0]==s['idx'])
  print(f"  #{s['idx']} {s['sym']} {s['date']} pool={s['pool']} sel={c['SELECTED']} pool_lose={c['POOL_LOSE']} exit_day={c['EXIT_DAY_BLOCK']} occ_open={c['OCCUPIED_OPEN']} occupants={dict(oc)}")
# Descriptive ex-post ledger contrast (net known only after exit; NOT a censor cause)
for label,group in [('EXEC0',exec0),('PARTIAL',partial),('EXEC30',exec30),('ALL',sig)]:
 nets=np.array([s['net'] for s in group]); fs=np.array([s['f'] for s in group])
 print(f"LEDGER {label} n={len(group)} event_net_mean={nets.mean():.5f} median={np.median(nets):.5f} f_mean={fs.mean():.4f} f_net_sum={np.sum(fs*nets):.5f} (ex-post descriptive only)")
# signal-days fully blocked in all seeds etc.
day_exec0=Counter(s['en'] for s in exec0)
print(f"EXEC0_ENTRY_DAYS {len(day_exec0)} signals_per_day_dist {dict(sorted(Counter(day_exec0.values()).items()))}")
# verification vs 1587 target #88
c88=cells[88]; oc88=Counter(x[3] for x in occ_cells if x[0]==88)
print(f"VERIFY_88 {dict(c88)} occupants={dict(oc88)} (1587: EXIT_DAY 30, #87x18 #86x12)")
print("TRIALS: 0 new strategy params; full-sample censor attribution only. Audit only, no adjudication, no rule change (incl. same-day re-entry), disposition PENDING_PREREG.")
print("UNVERIFIED: exact limit price source, adjustment caliber, auction fill/slippage, 2021-23, benchmark diff-t (cited 1557/1567), forcing-chain counterfactuals not simulated; occupant net/f ex-post not causal.")
