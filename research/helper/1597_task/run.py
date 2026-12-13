#!/usr/bin/env python3
"""1597 W4 buy-side slippage stress (near-end 2024-26) + breakeven.
Frozen W4 (P1_frozen_rules, sha 04845a0b): prior-day limit-up >=9.5%, day before
that not limit-up (frozen impl checks t-2 only), main-board, non-ST (point-in-time
isST at signal day), close>=3, rp60<=0.5 (60d incl. signal day, (C-minL)/(maxH-minL));
entry next open in [0.96,0.97]*prev close; single slot, 10k, 100-share lots;
exit next trading day close, defer if limit-down/suspended; same-day multi-signal
random pick 1, seeds 0-29, median/p10/p90. Sell day must pass before re-buy.
Slippage s: buy price = open*(1+s), counted ONCE via entry price. The 0.5%
round-trip判定成本 is deducted separately as packaged fees/taxes; s is treated as
INCREMENTAL buy-side slippage beyond that package (stress interpretation; if the
0.5% already embeds average slippage this table is conservative). s is NOT also
subtracted from return (no double count). Lot fraction uses slipped buy price.
Data: ~/workspace/18w-work/data/daily_bs.parquet (only source). Window entry
2021-01-04..2026-11-30 (exclusive end index = 2026-11-30, as frozen replay).
"""
import numpy as np, pandas as pd, json, os
DATA='/home/hatch/workspace/18w-work/data/daily_bs.parquet'
CAP=10000.0
df=pd.read_parquet(DATA)
codes=sorted(df['code'].unique()); days=sorted(df['date'].unique())
print(f"panel rows={len(df)} codes={len(codes)} days={len(days)} {days[0]}..{days[-1]}")
def piv(col):
    return df.pivot(index='date',columns='code',values=col).reindex(index=days,columns=codes).to_numpy(float)
O,H,L,C=piv('open'),piv('high'),piv('low'),piv('close')
ISST=piv('isST')>0
T,N=C.shape
main=np.array([c[-6:][:3] in ('600','601','603','605','000','001','002','003') for c in codes])
print(f"main-board codes={main.sum()}/{N} prefixes={sorted(set(c[-6:][:3] for c in codes))}")
Cf=pd.DataFrame(C).ffill().to_numpy()
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25)
LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60).max().to_numpy(); L60=pd.DataFrame(L).rolling(60).min().to_numpy()
rp60=(Cf-L60)/(H60-L60)
yrs=np.array([int(d[:4]) for d in days]); didx={d:i for i,d in enumerate(days)}
s,e=didx['2021-01-04'],didx['2026-11-30']
print(f"window entry {days[s]}..{days[e-1]} (end-exclusive {days[e]})")

sig={}; allpool={}; n_cand=n_band=0
for t in range(s+1,e):
    cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)
                  &np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
    U=np.where(main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3))[0]
    allpool[t]=[int(i) for i in U]
    if len(cand)==0: continue
    n_cand+=len(cand)
    op=O[t,cand]/Cf[t-1,cand]
    keep=cand[(op>=0.96)&(op<=0.97)]
    n_band+=len(keep)
    if len(keep): sig[t]=[int(i) for i in keep]
print(f"FUNNEL candidates={n_cand} band_hits={n_band} signal_days={len(sig)}")

def exit_day(en,i):
    x=en+1
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x if x<T and np.isfinite(C[x,i]) else None

def pick_trades(pool,seed0):
    """Two-pass as frozen impl: pass1 random pick + busy advance; pass2 lot filter
    is slip-dependent, so return pass1 list and apply lot filter per slip."""
    runs=[]
    for sd in range(30):
        rng=np.random.default_rng(seed0+sd); tl=[]; free=s
        for en in sorted(sig):
            if en<free or en>=e: continue
            idx=[i for i in pool[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i=int(rng.choice(idx)); x=exit_day(en,i)
            if x is None or x<=en: continue
            tl.append((en,x,i)); free=x+1
        runs.append(tl)
    return runs
W4=pick_trades(sig,0); RAND=pick_trades(allpool,1000)

def factors(tl,slip,cost,year_lo=None,year_hi=None):
    out=[]; free=s
    for en,x,i in tl:
        if en<free: continue
        bp=O[en,i]*(1+slip); sh=int(CAP//(bp*100))*100
        if sh<=0: continue
        f=sh*bp/CAP; r=C[x,i]/bp-1
        free=x+1
        if year_lo is not None and not (year_lo<=yrs[en]<=year_hi): continue
        out.append((en,1+f*(r-cost)))
    return out

def stats(runs,slip,cost,ylo=None,yhi=None):
    terms=[]; dds=[]; ns=[]
    for tl in runs:
        fac=factors(tl,slip,cost,ylo,yhi); ns.append(len(fac))
        eq=np.cumprod([f for _,f in fac]) if fac else np.array([1.0])
        terms.append(eq[-1]); peak=np.maximum.accumulate(np.r_[1.0,eq])
        dds.append(np.min(np.r_[1.0,eq]/peak-1))
    terms=np.array(terms)
    return dict(n_med=float(np.median(ns)),med=float(np.median(terms)),
                p10=float(np.percentile(terms,10)),p90=float(np.percentile(terms,90)),
                dd_med=float(np.median(dds)),terms=terms)

def fmt(st): return f"n_med={st['n_med']:.0f} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd_med={st['dd_med']:.4f}"

print("\n== W4 slip tiers, cost=0.5% round-trip, near-end 2024-26 (entry year) ==")
for slip in (0.0,0.002,0.0043,0.006):
    print(f"slip={slip*100:.2f}% near {fmt(stats(W4,slip,0.005,2024,2026))} | full {fmt(stats(W4,slip,0.005))} | 21-23 {fmt(stats(W4,slip,0.005,2021,2023))}")
print("\n== cost sensitivity (round-trip), near-end ==")
for slip in (0.002,0.0043,0.006):
    for cost in (0.0025,0.005,0.01):
        print(f"slip={slip*100:.2f}% cost={cost*100:.2f}% near {fmt(stats(W4,slip,cost,2024,2026))}")
print("\n== yearly (slip=0.43%, cost=0.5%) ==")
for y in range(2021,2027):
    print(f"{y} {fmt(stats(W4,0.0043,0.005,y,y))}")
print("\n== yearly near-end at each slip (cost=0.5%) ==")
for slip in (0.002,0.0043,0.006):
    print(f"slip={slip*100:.2f}% "+" ".join(f"{y}:{stats(W4,slip,0.005,y,y)['med']:.4f}" for y in (2024,2025,2026)))

# benchmark main-board equal weight (eligibility at t-1, no cost)
bench=np.zeros(T)
for t in range(1,T):
    m=main&valid[t]&~ISST[t-1]&(Cf[t-1]>=3)
    bench[t]=np.mean(R[t,m]) if m.sum() else 0.0
def bench_term(ylo,yhi):
    idx=[t for t in range(s,e) if ylo<=yrs[t]<=yhi]
    eq=np.cumprod(1+bench[idx]); peak=np.maximum.accumulate(np.r_[1.0,eq])
    return float(eq[-1]),float(np.min(np.r_[1.0,eq]/peak-1)),len(idx)
for ylo,yhi in ((2021,2026),(2021,2023),(2024,2026)):
    bt,bd,bn=bench_term(ylo,yhi); print(f"BENCH eqw {ylo}-{yhi} term={bt:.4f} dd={bd:.4f} days={bn}")

print("\n== random control same signal days (cost=0.5%) near-end ==")
for slip in (0.002,0.0043,0.006):
    st=stats(RAND,slip,0.005,2024,2026); w=stats(W4,slip,0.005,2024,2026)
    print(f"slip={slip*100:.2f}% rand {fmt(st)} W4-rand_med_diff={w['med']-st['med']:.4f}")

# weekly t: all ISO weeks in window, no-trade week = 0; median-seed run (seed by full terminal median rank15 at slip .43)
def weekly_series(fac_list,ylo,yhi):
    wk={}
    for en,f in fac_list:
        if ylo<=yrs[en]<=yhi:
            iso=pd.Timestamp(days[en]).isocalendar(); wk[(iso[0],iso[1])]=wk.get((iso[0],iso[1]),1.0)*f
    allwk=[]
    for t in range(s,e):
        if ylo<=yrs[t]<=yhi:
            iso=pd.Timestamp(days[t]).isocalendar(); k=(iso[0],iso[1])
            if k not in allwk: allwk.append(k)
    return np.array([wk.get(k,1.0)-1 for k in allwk]),allwk
full_terms=stats(W4,0.0043,0.005)['terms']; med_seed=int(np.argsort(full_terms)[15])
print(f"\nmedian seed (full, slip0.43)={med_seed}")
for slip_w in (0.002,0.0043,0.006):
 for ylo,yhi in ((2021,2026),(2024,2026)):
    w,_=weekly_series(factors(W4[med_seed],slip_w,0.005),ylo,yhi)
    tstat=w.mean()/(w.std(ddof=1)/np.sqrt(len(w)))
    # bench weekly paired
    bw={}
    for t in range(s,e):
        if ylo<=yrs[t]<=yhi:
            iso=pd.Timestamp(days[t]).isocalendar(); k=(iso[0],iso[1]); bw[k]=bw.get(k,1.0)*(1+bench[t])
    _,allwk=weekly_series(factors(W4[med_seed],slip_w,0.005),ylo,yhi)
    b=np.array([bw.get(k,1.0)-1 for k in allwk]); d=w-b
    dt=d.mean()/(d.std(ddof=1)/np.sqrt(len(d)))
    print(f"WEEKLY slip={slip_w*100:.2f}% {ylo}-{yhi} weeks={len(w)} W4 mean={w.mean()*100:.4f}% t={tstat:.3f} bench_mean={b.mean()*100:.4f}% diff_mean={d.mean()*100:.4f}% diff_t={dt:.3f}")

# breakeven slip, near-end median terminal = 1 (cost 0.5%); grid + bisection
print("\n== breakeven slip scan near-end median (cost=0.5%) ==")
grid=[(sl,stats(W4,sl,0.005,2024,2026)['med']) for sl in np.arange(0,0.0301,0.001)]
print(" ".join(f"{sl*100:.1f}%:{m:.4f}" for sl,m in grid))
cross=None
for (a,ma),(b,mb) in zip(grid,grid[1:]):
    if ma>=1>=mb: cross=(a,b); break
if cross:
    lo,hi=cross
    for _ in range(40):
        mid=(lo+hi)/2
        if stats(W4,mid,0.005,2024,2026)['med']>=1: lo=mid
        else: hi=mid
    be=(lo+hi)/2
    years=(pd.Timestamp(days[e-1])-pd.Timestamp('2024-01-01')).days/365.25
    print(f"BREAKEVEN terminal=1 slip={be*100:.4f}% (bracket {cross[0]*100:.1f}-{cross[1]*100:.1f}%) med_at_be={stats(W4,be,0.005,2024,2026)['med']:.6f}")
    print(f"BREAKEVEN near-end annualized=0 slip={be*100:.4f}% (ann=term^(1/{years:.3f})-1; ann=0 iff term=1, same root)")
else:
    print("BREAKEVEN none in [0,3%] scan")
# also p10 breakeven descriptive
grid10=[(sl,stats(W4,sl,0.005,2024,2026)['p10']) for sl in np.arange(0,0.0201,0.001)]
print("p10 scan "+" ".join(f"{sl*100:.1f}%:{m:.4f}" for sl,m in grid10))
# event-level near-end gross/net at slips (all band hits, no slot)
print("\n== event level near-end (all band hits) ==")
for slip in (0.0,0.002,0.0043,0.006):
    ev=[]
    for en,idxs in sig.items():
        if yrs[en]<2024: continue
        for i in idxs:
            x=exit_day(en,i)
            if x: ev.append(C[x,i]/(O[en,i]*(1+slip))-1-0.005)
    ev=np.array(ev); print(f"slip={slip*100:.2f}% n={len(ev)} mean_net={ev.mean()*100:.4f}% med_net={np.median(ev)*100:.4f}% win_net={np.mean(ev>0):.3f}")
print("\nTRIALS: 1 frozen rule, 3 slip tiers (+0 baseline), 3 cost tiers, 30 seeds, 30 random; no parameter search")
