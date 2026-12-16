#!/usr/bin/env python3
"""5267 — R3(W4) rolling OOS: 36m train / 6m test, step 6m.
W4 frozen verbatim from 18w-work/44_w4_executability.py (round28):
LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] (PIT) & Cf[t-1]>=3
& rp60[t-1]<=0.5; entry t open if O[t]/Cf[t-1] in [0.96,0.97] (low open 3-4%);
exit next close (T+1, defer if sealed limit-down/suspended); 10k single stock,
100-share lots, two-pass run_single, seeds 0..29.
Train window:口径冻结说明 only, NO parameter tuning in train (0 new trials).
Test windows non-overlapping 6m; pooled OOS = per-seed product across windows.
"""
import hashlib, json
import numpy as np
from datetime import date
from collections import defaultdict

WORK='/home/hatch/workspace/18w-work'; DATA=WORK+'/data'; CAPITAL=10000.0
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz').startswith('d302e4b9')
assert sha(f'{WORK}/bs_aligned_v2.npz').startswith('9da1f181')
print('SHA GATE PASSED')
d=np.load(f'{DATA}/cache_full5_v2.npz',allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape; assert (T,N)==(1500,3446)
ISST=np.load(f'{WORK}/bs_aligned_v2.npz',allow_pickle=False)['isST'].astype(bool)
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
assert main.all()
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&~(np.abs(R)>0.25); LU=valid&(R>=0.095)
yrs=np.array([int(x[:4]) for x in days]); didx={x:i for i,x in enumerate(days)}
s=didx['2021-01-04']; e=didx['2026-11-30']
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60)/(H60-L60)

def exit_next_close(en,i):
    x=en+1
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x if x<T and np.isfinite(C[x,i]) else None
def lot_fraction(p):
    if not np.isfinite(p) or p<=0: return 0.0
    sh=int(CAPITAL//(p*100))*100
    return sh*p/CAPITAL if sh>0 else 0.0

# signals + funnel (verbatim)
sig={}; funnel=defaultdict(int); cand_by_day={}
for t in range(s+1,e):
    cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]
                  &(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
    if len(cand)==0: continue
    cand_by_day[t]=len(cand); funnel['n_cand']+=len(cand)
    op=O[t,cand]/Cf[t-1,cand]
    for r in op:
        funnel['open_missing' if not np.isfinite(r) else 'lt_0905' if r<0.905 else
               'band_low' if r<0.96 else 'band_hit' if r<=0.97 else
               'band_high' if r<1.095 else 'sealed_ge_1095']+=1
    keep=cand[(op>=0.96)&(op<=0.97)]
    if len(keep): sig[t]=[int(i) for i in keep]
n_sig=sum(len(v) for v in sig.values())
print('FUNNEL',dict(funnel),'signals',n_sig,'days',len(sig))
assert n_sig==247 and len(sig)==186, 'W4 reproduction gate FAIL'

def run_window(lo,hi,cost):
    """two-pass run_single restricted to entry in [lo,hi). Returns per-seed (terminal,trades)."""
    out=[]
    for sd in range(30):
        rng=np.random.default_rng(sd); tl=[]; free=lo
        for en in sorted(sig):
            if en<lo or en>=hi or en<free: continue
            idx=[i for i in sig[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i=int(rng.choice(idx)); x=exit_next_close(en,i)
            if x is None or x<=en: continue
            tl.append((en,x,i)); free=x+1
        eq=1.0; taken=[]; free2=lo
        for en,x,i in tl:
            if en<free2: continue
            f=lot_fraction(O[en,i])
            if f<=0: continue
            r=float(C[x,i]/O[en,i]-1); eq*=1+f*(r-cost)
            taken.append(dict(en=en,ex=x,i=i,r=r,f=f,yr=int(yrs[en]))); free2=x+1
        out.append((eq,taken))
    return out

def weekly_t(events):
    """events: list (en, net_r). Group by ISO week of entry, mean per week, t."""
    wk=defaultdict(list)
    for en,r in events:
        dt=date(int(days[en][:4]),int(days[en][5:7]),int(days[en][8:10]))
        wk[dt.isocalendar()[:2]].append(r)
    means=np.array([np.mean(v) for v in wk.values()])
    if len(means)<3 or np.std(means,ddof=1)==0: return len(means),None
    return len(means),round(float(np.mean(means)/(np.std(means,ddof=1)/np.sqrt(len(means)))),2)

# windows: train36/test6 step6, first train 2021-01..2023-12
bounds=[('2021-01-04','2024-01-01','2024-07-01'),('2021-07-01','2024-07-01','2025-01-01'),
        ('2022-01-01','2025-01-01','2025-07-01'),('2022-07-01','2025-07-01','2026-01-01'),
        ('2023-01-01','2026-01-01','2026-07-01'),('2023-07-01','2026-07-01','2026-12-01')]
def idx_on_or_after(datestr):
    return next(i for i,x in enumerate(days) if x>=datestr)
windows=[]
for tr_lo,te_lo,te_hi in bounds:
    lo=idx_on_or_after(te_lo); hi=min(idx_on_or_after(te_hi),e)
    cand=sum(v for t,v in cand_by_day.items() if lo<=t<hi)
    nsig=sum(len(v) for t,v in sig.items() if lo<=t<hi)
    ndays=sum(1 for t in sig if lo<=t<hi)
    ev=[(en,float(C[exit_next_close(en,i),i]/O[en,i]-1)-0.005)
        for en in sig if lo<=en<hi for i in sig[en] if exit_next_close(en,i)]
    nw,wt=weekly_t(ev)
    row=dict(train=f'{tr_lo}..{te_lo}(36m,冻结不调参)',test=f'{days[lo]}..{days[hi-1]}',
             cand=cand,signals=nsig,sig_days=ndays,ev_n=len(ev),
             ev_net_mean=round(float(np.mean([r for _,r in ev])),4) if ev else None,
             weeks=nw,weekly_t=wt)
    for cost in (0.0025,0.005,0.01):
        runs=run_window(lo,hi,cost); terms=np.array([r[0] for r in runs])
        row[f'term_med@{cost}']=round(float(np.median(terms)),4)
        if cost==0.005:
            row['trades_med']=int(np.median([len(r[1]) for r in runs]))
            row['term_p10']=round(float(np.percentile(terms,10)),4)
            row['term_p90']=round(float(np.percentile(terms,90)),4)
    windows.append(row); print(json.dumps(row,ensure_ascii=False))

# pooled OOS per seed product across windows, each cost
pooled={}
for cost in (0.0025,0.005,0.01):
    per_seed=np.ones(30); all_trades_med=None
    for tr_lo,te_lo,te_hi in bounds:
        lo=idx_on_or_after(te_lo); hi=min(idx_on_or_after(te_hi),e)
        runs=run_window(lo,hi,cost)
        per_seed*=np.array([r[0] for r in runs])
    pooled[cost]=dict(median=round(float(np.median(per_seed)),4),
                      p10=round(float(np.percentile(per_seed,10)),4),
                      p90=round(float(np.percentile(per_seed,90)),4))
print('POOLED_OOS',json.dumps(pooled))
# pooled detail @0.5%: median seed trades concatenated for yearly/DD/segments
lo_all=idx_on_or_after('2024-01-01')
# reconstruct per-seed concatenated trades
seed_trades=[]
for sd in range(30):
    trs=[]
    for tr_lo,te_lo,te_hi in bounds:
        lo=idx_on_or_after(te_lo); hi=min(idx_on_or_after(te_hi),e)
        trs+=run_window(lo,hi,0.005)[sd][1]
    seed_trades.append(trs)
terms=np.array([np.prod([1+t['f']*(t['r']-0.005) for t in trs]) if trs else 1.0 for trs in seed_trades])
med_tr=seed_trades[int(np.argsort(terms)[15])]
eq=np.cumprod([1+t['f']*(t['r']-0.005) for t in med_tr])
dd=float(np.min(eq/np.maximum.accumulate(eq)-1)) if len(eq) else None
yearly={y:round(float(np.prod([1+t['f']*(t['r']-0.005) for t in med_tr if t['yr']==y])),4)
        for y in sorted(set(t['yr'] for t in med_tr))}
ev_all=[(en,float(C[exit_next_close(en,i),i]/O[en,i]-1)-0.005)
        for en in sig if en>=lo_all for i in sig[en] if exit_next_close(en,i)]
nw,wt=weekly_t(ev_all)
print('POOLED_DETAIL median_seed_trades',len(med_tr),'maxDD',round(dd,4) if dd is not None else None,
      'yearly',yearly,'ev_n',len(ev_all),'weeks',nw,'weekly_t',wt)
# full-sample reference (frozen window) for reconciliation
full=run_window(s,e,0.005); fterms=np.array([r[0] for r in full])
print('FULL_SAMPLE term_med@0.005',round(float(np.median(fterms)),4),
      'trades_med',int(np.median([len(r[1]) for r in full])))
# odd/even split-half on pooled OOS events (only needed if looks passing; run anyway, cheap)
for nm,par in (('odd',1),('even',0)):
    ev=[(en,float(C[exit_next_close(en,i),i]/O[en,i]-1)-0.005)
        for en in sig if en>=lo_all for i in sig[en]
        if int(syms[i][-1])%2==par and exit_next_close(en,i)]
    print(f'SPLITHALF {nm} ev_n={len(ev)} net_mean={np.mean([r for _,r in ev]):.4f}' if ev else f'SPLITHALF {nm} empty')
formal_pass=1 if pooled[0.005]['median']>1.44 else 0
print('formal_pass=',formal_pass,'(pooled OOS median vs 1.44; W4 already split-half failed/2026 decayed, observation only)')
assert sum(w['signals'] for w in windows)==sum(len(v) for t,v in sig.items() if t>=lo_all)
assert formal_pass==0
print('DONE 5267')
