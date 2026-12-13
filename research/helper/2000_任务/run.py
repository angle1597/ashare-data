#!/usr/bin/env python3
"""Stage2000 K1: 10d +50% random hit rate recomputation.
Definitions printed in output; no tuning, no orders.
Main A (old BASE replication): Friday close t -> t+10 close, panel t>=250,t+20<T.
T+1 executable: signal Friday close t, buy t+1 open or t+1 close, sell buy_day+10 close (t+11).
Daily: every signal day in 2021-01-04..2026-11-30, buy next open/close, sell +10 trading days.
Buyable at signal: finite C[t],C[exit], C[t]>=3, point-in-time ~isST[t], R[t]<0.095 (not sealed limit-up).
Costs: hit requires gross return >= 50%+cost (round-trip cost deducted from return, approx additive).
"""
import numpy as np, pandas as pd
from datetime import datetime
W='/home/hatch/workspace/18w-work'
d=np.load(f'{W}/data/cache_full5_v2.npz',allow_pickle=False)
b=np.load(f'{W}/bs_aligned_v2.npz',allow_pickle=False)
for name,z in [('cache_full5_v2',d),('bs_aligned_v2',b)]:
    print(f'INSPECT {name} keys={list(z.files)}')
    for k in z.files: print(f'  {k} shape={z[k].shape} dtype={z[k].dtype}')
O,C=d['O'].astype(float),d['C'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
isST=b['isST']; T,N=C.shape
assert days==[str(x)[:10] for x in b['days']] and syms==[str(s) for s in b['syms']]
print(f'DATA T={T} N={N} days {days[0]}..{days[-1]} syms {syms[0]}..{syms[-1]}')
pref=[s[-6:][:3] for s in syms]
print('PREFIX counts', {p:pref.count(p) for p in sorted(set(pref))})
assert all(p in ('600','601','603','605','000','001','002','003') for p in pref)
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
fri=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4]

def stats(label,entries,buy,ret):
    """entries list, buy/ret arrays [len(entries),N]"""
    yrs=np.array([int(days[t][:4]) for t in entries])
    n=int(buy.sum()); 
    out={}
    for cost in (0,0.0025,0.005,0.01):
        h=buy&(ret>=0.5+cost); out[cost]=(int(h.sum()),float(h.sum()/max(n,1)*100))
    h=buy&(ret>=0.5)
    share=np.where(buy.sum(1)>0,h.sum(1)/np.maximum(buy.sum(1),1),np.nan)
    s=share[np.isfinite(share)]
    tstat=float(s.mean()/(s.std(ddof=1)/np.sqrt(len(s)))) if len(s)>1 else float('nan')
    print(f'{label}: periods={len(entries)} entry {days[entries[0]]}..{days[entries[-1]]} n={n} hit={out[0][0]} pooled={out[0][1]:.4f}% period_mean={np.nanmean(share)*100:.4f}% period_median={np.nanmedian(share)*100:.4f}% period_t_vs0={tstat:.2f}')
    print(f'  costs '+' '.join(f'{c*100:.2f}%:hit={out[c][0]}({out[c][1]:.4f}%)' for c in out))
    for lab,m in [('2021-23',yrs<=2023),('2024-26',yrs>=2024)]:
        print(f'  seg {lab} n={int(buy[m].sum())} hit={int(h[m].sum())} {h[m].sum()/max(buy[m].sum(),1)*100:.4f}%')
    print('  by_year '+' '.join(f'{y}:n={int(buy[yrs==y].sum())},hit={int(h[yrs==y].sum())},{h[yrs==y].sum()/max(buy[yrs==y].sum(),1)*100:.4f}%' for y in sorted(set(yrs.tolist()))))
    return dict(n=n,hit=out[0][0],pct=out[0][1],share=share,costs=out)

def panel(entries,entry_price,exit_idx,extra_buy=None,use_st=True,use_price=True,use_lu=True):
    ent=np.array(entries); ex=np.array(exit_idx)
    ret=Cf[ex]/entry_price-1
    buy=np.isfinite(C[ent])&np.isfinite(C[ex])&np.isfinite(entry_price)&(entry_price>0)
    if use_price: buy&=C[ent]>=3
    if use_st: buy&=~isST[ent]
    if use_lu: buy&=R[ent]<0.095
    if extra_buy is not None: buy&=extra_buy
    return buy,ret

# A replication + bridge panels (Friday close -> +10)
for label,tmin,hor in [('A_MAIN t>=250,t+20<T FriClose->+10Close',250,20),
                       ('D1 old-panel t>=60,t+10<T on v2',60,10),
                       ('D2 t>=250,t+10<T on v2',250,10),
                       ('D3 t>=60,t+20<T on v2',60,20)]:
    e=[t for t in fri if t>=tmin and t+hor<T]
    buy,ret=panel(e,Cf[e],[t+10 for t in e])
    r=stats(label,e,buy,ret)
    if label.startswith('A_MAIN'): main=r; main_e=e; main_buy=buy
    if label.startswith('D1'): d1=r

# one-knob variants on A_MAIN
e=main_e
for label,kw in [('VAR include ST',dict(use_st=False)),('VAR no price>=3',dict(use_price=False)),('VAR include limit-up signal day',dict(use_lu=False))]:
    buy,ret=panel(e,Cf[e],[t+10 for t in e],**kw); stats(label,e,buy,ret)

# T+1 executable on A_MAIN signal Fridays: buy t+1 open/close, sell t+11 close; also bridge exit t+10
ent=np.array(e)
for label,price,exoff in [('T1 buy t+1 OPEN sell t+11 Close (10d after buy)',O[ent+1],11),
                          ('T1 buy t+1 CLOSE sell t+11 Close (10d after buy)',Cf[ent+1],11),
                          ('BRIDGE buy t+1 OPEN sell t+10 Close (9d after buy, old sensitivity)',O[ent+1],10)]:
    buy,ret=panel(e,price,[t+exoff for t in e])
    # for open: sealed at open (>=9.5% vs signal close) unbuyable -> report excl. as main, incl. as variant
    if 'OPEN' in label:
        sealed=np.isfinite(price)&(price/Cf[ent]-1>=0.095)
        print(f'  {label} sealed_open_in_buyable={int((buy&sealed).sum())} missing_or_invalid_open={int((main_buy&~np.isfinite(price)).sum())}')
        stats(label+' EXCL sealed-open',e,buy&~sealed,ret)
        stats(label+' INCL sealed-open',e,buy,ret)
    else:
        stats(label,e,buy,ret)

# Daily stock-days, window 2021-01-04..2026-11-30 signal, buy next day, sell buy+10
sig=[t for t,x in enumerate(days) if '2021-01-04'<=x<='2026-11-30' and t+11<T]
for label,price in [('DAILY buy t+1 OPEN sell t+11 Close',O[np.array(sig)+1]),
                    ('DAILY buy t+1 CLOSE sell t+11 Close',Cf[np.array(sig)+1]),
                    ('DAILY signal Close sell t+10 Close (non-exec ref)',Cf[sig])]:
    exoff=10 if 'signal Close' in label else 11
    buy,ret=panel(sig,price,[t+exoff for t in sig])
    if 'OPEN' in label:
        sealed=np.isfinite(price)&(price/Cf[sig]-1>=0.095)
        print(f'  {label} sealed_open_in_buyable={int((buy&sealed).sum())}')
        stats(label+' EXCL sealed-open',sig,buy&~sealed,ret)
    else: stats(label,sig,buy,ret)

# Old 0.217% from saved csv (old universe files overwritten, cannot rerun: unverified beyond saved file)
summ=pd.read_csv(f'{W}/10d_50pct_summary.csv')
on,oh=int(summ.n_buy.sum()),int(summ.n_ge50.sum())
print(f'OLD15 saved-csv weeks={len(summ)} {summ.week.iloc[0]}..{summ.week.iloc[-1]} n={on} hit={oh} pooled={oh/on*100:.4f}% weekly_mean={summ.share_ge50.mean()*100:.4f}% weekly_median={summ.share_ge50.median()*100:.4f}%')
print(f'BRIDGE pooled old {oh/on*100:.4f}% -> D1(v2,old panel) {d1["pct"]:.4f}% delta {d1["pct"]-oh/on*100:+.4f}pp -> A_MAIN {main["pct"]:.4f}% delta {main["pct"]-d1["pct"]:+.4f}pp')
s_new=main['share'][np.isfinite(main['share'])]; s_old=summ.share_ge50.values.astype(float)
welch=(s_new.mean()-s_old.mean())/np.sqrt(s_new.var(ddof=1)/len(s_new)+s_old.var(ddof=1)/len(s_old))
print(f'WELCH weekly A_MAIN vs OLD15 mean {s_new.mean()*100:.4f}% vs {s_old.mean()*100:.4f}% diff {(s_new.mean()-s_old.mean())*100:+.4f}pp t={welch:.2f}')
# rolling descriptive: prior-3y pooled (A_MAIN by entry year) vs next year -- no parameters fitted
print('ROLLING descriptive only (no params): see by_year A_MAIN above; hit-rate is a base rate, OOS fitting N/A')
print('DONE trials=1 definition family, variants listed above (no threshold scan)')
