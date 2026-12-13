#!/usr/bin/env python3
"""1572: W4 f=0 sz001232 attribution. Frozen engine as 1567; suggest-only prereg, no adjudication/tuning. trials=0 new."""
import os, numpy as np, pandas as pd
F=os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
df=pd.read_csv(F,usecols=["date","symbol","open","high","low","close","volume","amount","isST","prev_close","source"])
days=sorted(df.date.unique()); syms=sorted(df.symbol.unique()); T,N=len(days),len(syms)
di={d:i for i,d in enumerate(days)}; si={s:i for i,s in enumerate(syms)}
def mat(c):
 m=np.full((T,N),np.nan); m[df.date.map(di).values,df.symbol.map(si).values]=df[c].values; return m
O,H,L,C,V,AMT,ISST=mat("open"),mat("high"),mat("low"),mat("close"),mat("volume"),mat("amount"),mat("isST")
main=np.array([s[2:5] in ("600","601","603","605","000","001","002","003") for s in syms])
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&~(np.abs(R)>0.25); LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().values; L60=pd.DataFrame(L).rolling(60,min_periods=1).min().values
rp60=(Cf-L60)/np.maximum(H60-L60,1e-12); S,E,COST=61,T-1,0.005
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
  lst.append(dict(en=en,i=int(i),sym=syms[i],date=days[en],sig=days[en-1],op=float(op),px=float(px),f=float(f),shares=int(sh),x=int(min(x,E)),exit=days[min(x,E)],hold=int(min(x,E)-en),r=float(r),net=float(r-COST),sigR=float(R[en-1,i]),prev2R=float(R[en-2,i]),rp=float(rp60[en-1,i]),sigclose=float(Cf[en-1,i])))
 if lst: by[en]=lst
sig=[s for en in sorted(by) for s in by[en]]
print(f"FUNNEL pre={pre} signals={len(sig)} signal_days={len(by)} f0={sum(s['f']==0 for s in sig)} (1567 target 6416/137/100/2)")
# exec replay
seed_trades=[]; curves=np.zeros((30,E-S+1))
for k in range(30):
 rng=np.random.default_rng(k); cap=1.0; cur=None; free=-1; tr=[]
 for t in range(S,E+1):
  if cur and t>=cur["x"]: cap*=1+cur["f"]*(cur["r"]-COST); free=cur["x"]; tr.append(cur); cur=None
  if cur is None and t>free and t in by and t<E: cur=dict(by[t][int(rng.choice(len(by[t])))])
  curves[k,t-S]=cap*(1+cur["f"]*(Cf[t,cur["i"]]/cur["px"]-1)) if cur else cap
 if cur: tr.append(cur)
 seed_trades.append(tr)
print(f"VALIDATION fin_med={np.median(curves[:,-1]):.4f} trades/seed={len(seed_trades[0])} f0pos={sorted({tuple(j+1 for j,t in enumerate(tr) if t['f']==0) for tr in seed_trades})}")
for idx,s in enumerate(sig,1):
 if s['f']==0: print(f"F0 event#{idx} entry={s['date']} sym={s['sym']} px={s['px']:.2f} lot_cost={s['px']*100:.2f} capital=10000 shortfall={s['px']*100-10000:.2f} shares={s['shares']} f={s['f']} gross={s['r']:.5f} net={s['net']:.5f} sig={s['sig']} sigR={s['sigR']:.5f} prev2R={s['prev2R']:.5f} rp60={s['rp']:.4f} op_ratio={s['op']:.5f} exit={s['exit']} hold={s['hold']}")
# focus sz001232 path raw rows
for sym,d0,d1 in [("sz001232","2026-08-04","2026-08-14"),("sh603186","2026-11-02","2026-11-09")]:
 print(f"\nPATH {sym} (raw panel rows; prev_close field as in file)")
 sub=df[(df.symbol==sym)&(df.date>=d0)&(df.date<=d1)]
 for _,r in sub.iterrows():
  print(f"  {r.date} O={r.open:.2f} H={r.high:.2f} L={r.low:.2f} C={r.close:.2f} prev_close_field={r.prev_close} vol={r.volume:.0f} amt={r.amount:.0f} isST={r.isST} src={r.source}")
# competing signals + occupancy context
for s in sig:
 if s['f']==0:
  en=s['en']; print(f"\nCONTEXT {s['date']} {s['sym']}: same_day_signals={len(by[en])} {[x['sym'] for x in by[en]]}")
  # per seed: prev/next exec trade around it, whether occupied before
  prevs=[]; nxts=[]; picked=0
  for tr in seed_trades:
   pos=[j for j,t in enumerate(tr) if t['date']==s['date'] and t['sym']==s['sym']]
   if pos:
    picked+=1; j=pos[0]
    prevs.append((tr[j-1]['date'],tr[j-1]['sym'],tr[j-1]['exit']) if j>0 else None)
    nxts.append((tr[j+1]['date'],tr[j+1]['sym']) if j+1<len(tr) else None)
  from collections import Counter
  print(f"  picked_in_seeds={picked}/30 prev_trade_counter={Counter(prevs)} next_trade_counter={Counter(nxts)}")
  print(f"  signals_between_prev_exit_and_entry: check prev exit < entry in all picked seeds (engine free_after rule)")
# price distribution / f0 mechanism: f=0 iff px>100 (10000/(px*100)<1)
px=np.array([s['px'] for s in sig]); f=np.array([s['f'] for s in sig])
print(f"\nPX_DIST signals px>100: {(px>100).sum()}/{len(px)} px in (50,100]: {((px>50)&(px<=100)).sum()} px<=50: {(px<=50).sum()} max_px={px.max():.2f} f0_iff_px>100: {bool(np.all((f==0)==(px>100)))}")
print(f"  f among filled: min={f[f>0].min():.4f} med={np.median(f[f>0]):.4f} max={f.max():.4f}; filled px max={px[f>0].max():.2f}")
# signal-day return anomaly check
sigR=np.array([s['sigR'] for s in sig])
print(f"SIGR_DIST min={sigR.min():.5f} med={np.median(sigR):.5f} max={sigR.max():.5f} >0.105: {(sigR>0.105).sum()} >0.10: {(sigR>0.10).sum()}")
for s in sig:
 if s['sigR']>0.105: print(f"  sigR>10.5% entry={s['date']} sym={s['sym']} sig={s['sig']} sigR={s['sigR']:.5f} sigclose={s['sigclose']:.2f} px={s['px']:.2f} f={s['f']:.4f} net={s['net']:.5f}")
# leave-one-out influence (arithmetic, precomputed in 1567; recompute)
def roll50(v): return np.mean(v[-50:])
ev=np.array([s['net'] for s in sig]); evx=np.array([s['net'] for s in sig if s['f']>0])
print(f"\nINFLUENCE event roll50 incl={roll50(ev):.5f} excl_f0={roll50(evx):.5f} delta={roll50(evx)-roll50(ev):+.5f}")
for name,fn in [("incl",lambda tr:tr),("excl",lambda tr:[t for t in tr if t['f']>0])]:
 vals=[roll50(np.array([t['net'] for t in fn(tr)])) for tr in seed_trades]
 print(f"  exec {name} roll50 med={np.median(vals):.5f} share<0.005={np.mean(np.array(vals)<0.005):.3f}")
# hypothetical capital needed (arithmetic only, NOT a proposed parameter change)
for s in sig:
 if s['f']==0: print(f"  HYPOTHETICAL_ARITHMETIC {s['sym']} one_lot={s['px']*100:.2f} = {s['px']*100/10000:.3f}x 10k capital; at exactly that capital f would be 1.0 by construction (not a recommendation to resize)")
print("\nPREREG_SUGGESTION (suggest-only, no adjudication): see report.md; key: decide f=0 counting BEFORE forward batch, by fillability known at entry (px>100 at 10k), never by realized net; dual-ledger event+filled; freeze capital/lot rule; log f=0 with reason; any change applies prospectively only.")
print("TRIALS new_params=0; auction fill/slippage, exact limit-up price, adjustment caliber, corporate actions: unverified")

# --- history length / rp60 warmup attribution ---
for sym in ("sz001232","sh603186"):
 s=df[df.symbol==sym].sort_values("date")
 print(f"HISTORY {sym} panel_rows={len(s)} first={s.date.iloc[0]} last={s.date.iloc[-1]} first_prev_close={s.prev_close.iloc[0]}")
 # trading-day ordinal of signal/entry within symbol's own rows
 for d in sorted({x['sig'] for x in sig if x['sym']==sym}|{x['date'] for x in sig if x['sym']==sym}):
  print(f"  {sym} {d} ordinal_in_own_rows={int((s.date<=d).sum())}")
# how many signals have <60 own-history days at signal day (rp60 min_periods=1 caveat)
short=[]
for s in sig:
 n=int(((df.symbol==s['sym'])&(df.date<=s['sig'])).sum()) if False else None
# faster: first-appearance index per symbol
first_idx={}
for sym in syms:
 rows=np.where(np.isfinite(C[:,si[sym]]))[0]; first_idx[sym]=rows[0] if len(rows) else None
for s in sig:
 age=s['en']-1-first_idx[s['sym']]+1
 if age<60: short.append((s['date'],s['sym'],age,round(s['rp'],4),round(s['net'],5),s['f']))
print(f"SHORT_HISTORY signals_age<60d_at_signal={len(short)}/{len(sig)} {short}")
