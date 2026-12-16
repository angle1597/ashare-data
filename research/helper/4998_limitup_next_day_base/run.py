#!/usr/bin/env python3
"""4998 limit-up next-day premium base stats (baseline only, NOT a buy signal).
First-board sealed limit-up: close at limit price (prev close x1.10 tick-rounded;
ST 5% before 2026-07-06 / 10% after, ST excluded point-in-time from main sample),
prev day not sealed. Split buyable (intraday low < limit: opened below or opened
board intraday) vs unbuyable one-word (low>=limit all day). Next-day open/close
return vs limit-up close. Main board (cache is all main-board), incl delisted,
prev close>=3, data to 2026-12-08 (isST missing after -> fail-closed, no events).
Raw prices: ex-div prev-close adjustment not in cache, limit calc may err on
ex-div days (unverified, EPS=0.005 tolerance)."""
import datetime as dt, hashlib
import numpy as np
W='/home/hatch/workspace/18w-work'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
d=np.load(f'{W}/data/cache_full5_v2.npz'); b=np.load(f'{W}/bs_aligned_v2.npz')
O,H,L,C=[d[k].astype(float) for k in 'OHLC']; isST=b['isST'].astype(bool)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape; EPS=0.005
print('cache sha',sha(f'{W}/data/cache_full5_v2.npz')[:16],'bs sha',sha(f'{W}/bs_aligned_v2.npz')[:16])
print(f'days {days[0]}..{days[-1]} T={T} N={N} (all main-board prefixes)')
# limit rate: non-ST 10%; ST 5% before 2026-07-06, 10% from 2026-07-06 (noted; ST excluded from main sample anyway)
rate=np.where(isST,0.05,0.10)
for t,day in enumerate(days):
 if day>='2026-07-06': rate[t]=0.10
def limit_price(prev,rt): return np.floor(prev*(1+rt)*100+0.5)/100.0  # tick round half-up
LP=np.full((T,N),np.nan); LP[1:]=limit_price(C[:-1],rate[1:])
sealed=np.isfinite(C)&np.isfinite(LP)&(C>=LP-EPS)  # close at limit
def stats(name,ev_t,r):
 r=np.asarray(r,float); ok=np.isfinite(r); ev_t=np.asarray(ev_t)[ok]; r=r[ok]
 if len(r)==0: print(name,'n=0'); return
 wk={}
 for t,x in zip(ev_t,r):
  y,w,_=dt.date.fromisoformat(days[t]).isocalendar(); wk.setdefault((y,w),[]).append(x)
 m=np.array([np.mean(v) for v in wk.values()])
 tw=m.mean()/(m.std(ddof=1)/np.sqrt(len(m))) if len(m)>1 else np.nan
 print(f'{name}: n={len(r)} mean={r.mean()*100:+.3f}% median={np.median(r)*100:+.3f}% win={(r>0).mean()*100:.1f}% '
       f'p10={np.percentile(r,10)*100:+.2f}% p90={np.percentile(r,90)*100:+.2f}% weeks={len(m)} weekly_t={tw:.2f} '
       f'net_mean@0.25/0.5/1%={(r.mean()-0.0025)*100:+.3f}/{(r.mean()-0.005)*100:+.3f}/{(r.mean()-0.01)*100:+.3f}%')
 return r
def yearly(name,ev_t,r):
 ev_t=np.asarray(ev_t); r=np.asarray(r,float)
 for y in range(2020,2027):
  m=np.array([days[t][:4]==str(y) for t in ev_t])&np.isfinite(r)
  if m.sum(): print(f'  {name} {y}: n={m.sum()} mean={r[m].mean()*100:+.3f}% median={np.median(r[m])*100:+.3f}% win={(r[m]>0).mean()*100:.1f}%')
 for lab,ys in [('2020-2023',('2020','2021','2022','2023')),('2024-2026',('2024','2025','2026'))]:
  m=np.array([days[t][:4] in ys for t in ev_t])&np.isfinite(r)
  if m.sum(): print(f'  {name} seg{lab}: n={m.sum()} mean={r[m].mean()*100:+.3f}% median={np.median(r[m])*100:+.3f}%')
def mkt_fwd(horizon,kind):
 # per-day EW forward return of eligible main-board non-ST (C[t]>=3, finite), kind open/close at t+horizon vs C[t]
 out=np.full(T,np.nan); src=O if kind=='open' else C
 for t in range(T-horizon):
  m=(~isST[t])&(C[t]>=3)&np.isfinite(C[t])&np.isfinite(src[t+horizon])
  if m.sum()>50: out[t]=np.mean(src[t+horizon][m]/C[t][m]-1)
 return out
elig=np.zeros((T,N),bool)
elig[2:T-1]=(~isST[2:T-1])&(C[1:T-2]>=3)&np.isfinite(C[2:T-1])&np.isfinite(C[1:T-2])
prev_sealed=np.zeros((T,N),bool); prev_sealed[1:]=sealed[:-1]
first=elig&sealed&~prev_sealed
yizi=first&(L>=LP-EPS); buyable=first&~yizi
print(f'FUNNEL stock-days={T*N} eligible(t in 2..T-2,nonST,prevC>=3)={elig.sum()} sealed_first={first.sum()} '
      f'buyable={buyable.sum()} yizi_unbuyable={yizi.sum()}')
print(f'  ST sealed first-board excluded={int((sealed&~prev_sealed&isST).sum())} (ST limit 5% pre-2026-07-06, 10% after)')
for name,mask in [('ALL first-board',first),('BUYABLE',buyable),('YIZI unbuyable',yizi)]:
 ts,ns=np.where(mask)
 ro=O[ts+1,ns]/C[ts,ns]-1; rc=C[ts+1,ns]/C[ts,ns]-1
 print(f'[{name}] next-day finite open={np.isfinite(ro).sum()}/{len(ts)} close={np.isfinite(rc).sum()}/{len(ts)} (suspension excluded)')
 stats(name+' next_open',ts,ro); stats(name+' next_close',ts,rc)
 yearly(name+' next_close',ts,rc); yearly(name+' next_open',ts,ro)
mo,mc=mkt_fwd(1,'open'),mkt_fwd(1,'close')
ts,_=np.where(first); uts=np.unique(ts)
print(f'CONTROL same event-days market EW next_open mean={np.nanmean(mo[uts])*100:+.3f}% next_close mean={np.nanmean(mc[uts])*100:+.3f}% over {len(uts)} days')
print(f'CONTROL all days market EW next_open mean={np.nanmean(mo)*100:+.3f}% next_close mean={np.nanmean(mc)*100:+.3f}%')
print('formal_pass=0 (baseline stats, no strategy claim, no five-line/split-half)')
