#!/usr/bin/env python3
"""3038 K1: 10d +50% random hit rate, 0.221% vs 0.217%.
Definition (18w-work/30_target_10d50_prereg.md + 32_pool_split.py BASE):
 Friday close entry t>=250, t+20<T; buyable: C[t],C[t+10] finite, C[t]>=3,
 v2: ~isST[t] (bs_aligned_v2); BASE also R[t]<0.095 (entry day not limit-up);
 hit: Cf[t+10]/Cf[t]-1>=0.5, Cf=ffill(C).
Old universe: cache_full5_stfiltered.npz (3223 syms), same panel, no isST array
 (ST names pre-removed from universe) -- hypothesis for 0.217%, tested below.
Paper only, local read-only."""
import numpy as np
from datetime import datetime
W='/home/hatch/workspace/18w-work'

def panel(cache, isst=None):
    d=np.load(cache,allow_pickle=False); C=d['C'].astype(float)
    days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
    T,N=C.shape; Cf=C.copy()
    for t in range(1,T):
        m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
    R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
    fri=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4]
    ent=np.array([t for t in fri if t>=250 and t+20<T]); ex=ent+10
    ret=Cf[ex]/Cf[ent]-1
    sel=np.isfinite(C[ent])&np.isfinite(C[ex])&(C[ent]>=3)&(R[ent]<0.095)
    if isst is not None: sel&=~isst[ent]
    return days,syms,ent,ret,sel

b=np.load(f'{W}/bs_aligned_v2.npz',allow_pickle=False)
res={}
for name,cache,isst in [('v2',f'{W}/data/cache_full5_v2.npz',b['isST']),
                       ('old_stfiltered',f'{W}/data/cache_full5_stfiltered.npz',None)]:
    days,syms,ent,ret,sel=panel(cache,isst)
    hit=sel&(ret>=0.5); n=int(sel.sum()); h=int(hit.sum()); p=h/n
    yrs=np.array([int(days[t][:4]) for t in ent])
    print(f'{name}: syms={len(syms)} weeks={len(ent)} {days[ent[0]]}..{days[ent[-1]]} exit_last={days[ent[-1]+10]}')
    print(f'{name}: n={n} hit={h} hit_pct={p*100:.4f}% (3dp {p*100:.3f}%)')
    for c in (0.0025,0.005,0.01):
        hc=int((sel&(ret>=0.5+c)).sum()); print(f'{name} cost{ c*100:.2f}%: hit_net={hc} {hc/n*100:.4f}%')
    r=ret[sel]
    print(f'{name} ret10: mean={r.mean()*100:.4f}% median={np.median(r)*100:.4f}% p10={np.percentile(r,10)*100:.4f}% p90={np.percentile(r,90)*100:.4f}%')
    print(f'{name} terminal1+ret10 median={1+np.median(r):.4f} p10={1+np.percentile(r,10):.4f} p90={1+np.percentile(r,90):.4f}')
    for lab,m in [('2021-23',yrs<=2023),('2024-26',yrs>=2024)]:
        nn=int(sel[m].sum()); hh=int(hit[m].sum()); print(f'{name} {lab}: n={nn} hit={hh} {hh/nn*100:.4f}%')
    for y in sorted(set(yrs)):
        m=yrs==y; nn=int(sel[m].sum()); hh=int(hit[m].sum())
        print(f'{name} {y}: weeks={int(m.sum())} n={nn} hit={hh} {hh/nn*100:.4f}%')
    # weekly hit-rate t (mean weekly rate / SE) and de-overlap
    wr=np.array([hit[i].sum()/sel[i].sum() for i in range(len(ent))])
    tstat=wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr)))
    print(f'{name} weekly_hit_mean={wr.mean()*100:.4f}% weekly_t_vs0={tstat:.2f}')
    nn=int(sel[::2].sum()); hh=int(hit[::2].sum()); print(f'{name} deoverlap[::2]: n={nn} hit={hh} {hh/nn*100:.4f}%')
    res[name]=(n,h,p,wr)
n1,h1,p1,_=res['v2']; n2,h2,p2,_=res['old_stfiltered']
se=np.sqrt(p1*(1-p1)/n1+p2*(1-p2)/n2)
print(f'diff_pp={(p1-p2)*100:.4f} welch_t={(p1-p2)/se:.2f} syms_diff={3446-3223}')
print(f'old_reported: 0.217% (1661 hits per HELPER_TODO K1 line) -> implied n={1661/0.00217:.0f} if exact')
print('checks: v2 1519/687993 expected:', (h1,n1)==(1519,687993))
print('formal_pass=0 (descriptive hit-rate, no strategy)')

# variants: panel start / tail (old-universe 0.217% reconciliation)
def variant(cache,isst,tmin,tail):
    d=np.load(cache,allow_pickle=False);C=d['C'].astype(float)
    days=[str(x)[:10] for x in d['days']];T,N=C.shape;Cf=C.copy()
    for t in range(1,T):
        m=~np.isfinite(Cf[t]);Cf[t,m]=Cf[t-1,m]
    R=np.zeros((T,N));R[1:]=Cf[1:]/Cf[:-1]-1;R[~np.isfinite(R)]=0
    fri=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4]
    ent=np.array([t for t in fri if t>=tmin and t+tail<T]);ex=ent+10;ret=Cf[ex]/Cf[ent]-1
    sel=np.isfinite(C[ent])&np.isfinite(C[ex])&(C[ent]>=3)&(R[ent]<0.095)
    if isst is not None: sel&=~isst[ent]
    n=int(sel.sum());h=int((sel&(ret>=0.5)).sum())
    print(f'variant {cache.split("/")[-1]} tmin={tmin} tail={tail}: weeks={len(ent)} {days[ent[0]]}..{days[ent[-1]]} n={n} hit={h} {h/n*100:.4f}%')
variant(f'{W}/data/cache_full5_stfiltered.npz',None,60,10)
variant(f'{W}/data/cache_full5_stfiltered.npz',None,60,20)
variant(f'{W}/data/cache_full5_v2.npz',b['isST'],60,10)
print('note: reported 1661 hits not reproduced by any variant above -> 未核实 (extra filter e.g. earnings, source not in local files)')
