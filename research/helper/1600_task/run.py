#!/usr/bin/env python3
"""1600 W4 parameter neighbourhood (single-param one-step neighbours, excl. centre judgement).
Frozen centre (P1_frozen_rules/report.md, sha 04845a0b): LU>=9.5% at en-1, no LU en-2
(frozen impl checks one day), valid & ~isST & Cf>=3 & rp60<=0.5; buy open en if
O[en]/Cf[en-1] in [0.96,0.97]; sell close en+1 (defer if suspended/limit-down -9.5%);
single slot 10k lot fraction, seeds 0..29 random pick same-day; factor=1+f*(r-cost).
Neighbours (9 cells total incl centre = 9 trials this item):
 open-lo 0.95 / 0.97, open-hi 0.96 / 0.98, rp60 0.4 / 0.6, LU thr 9.3% / 9.7%
 (LU thr applies to both LU[en-1] and ~LU[en-2]; exit-defer -9.5% kept frozen).
Note open-lo=0.97 and open-hi=0.96 collapse band to a point: literal one-step, flagged.
Data ~/workspace/18w-work/data/daily_bs.parquet; entry window 2021-01-04..2026-11-30.
Diagnostic only: no new optimum picked, no rule change.
"""
import json, math
import numpy as np, pandas as pd
from datetime import date
from numpy.lib.stride_tricks import sliding_window_view

DATA='/home/hatch/workspace/18w-work/data/daily_bs.parquet'; CAP=10000.0
MAIN=('600','601','603','605','000','001','002','003')
df=pd.read_parquet(DATA,columns=['date','code','open','high','low','close','volume','tradestatus','isST'])
df=df[df.code.str[3:6].isin(MAIN)].copy()
days=sorted(df.date.unique()); syms=sorted(df.code.unique()); T,N=len(days),len(syms)
di={d:i for i,d in enumerate(days)}; si={s:i for i,s in enumerate(syms)}
ti=df.date.map(di).to_numpy(); ni=df.code.map(si).to_numpy()
def mat(c):
    m=np.full((T,N),np.nan,dtype=np.float32); m[ti,ni]=df[c].to_numpy(dtype=np.float32); return m
O,C,H,L,V=mat('open'),mat('close'),mat('high'),mat('low'),mat('volume')
ISST=np.zeros((T,N),bool); ISST[ti,ni]=df.isST.to_numpy().astype(bool)
TS=np.zeros((T,N),dtype=np.float32); TS[ti,ni]=df.tradestatus.to_numpy(dtype=np.float32)
NROWS=len(df); del df,ti,ni
susp=(TS==0)|~(V>0)
for m in (O,C,H,L): m[susp]=np.nan
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; del TS,V
valid=np.isfinite(C)&(np.abs(R)<=0.25)
rp60=np.full_like(C,np.nan)
for a in range(0,N,256):
    b=min(N,a+256)
    hw=sliding_window_view(H[:,a:b],60,axis=0); lw=sliding_window_view(L[:,a:b],60,axis=0)
    with np.errstate(invalid='ignore'):
        h60=np.nanmax(hw,axis=2); l60=np.nanmin(lw,axis=2)
    rp60[59:,a:b]=(Cf[59:,a:b]-l60)/(h60-l60); del hw,lw,h60,l60
del H,L
s,e=di['2021-01-04'],di['2026-11-30']
yrs=np.array([int(d[:4]) for d in days])
iso=[date(int(d[:4]),int(d[5:7]),int(d[8:10])).isocalendar() for d in days]
week=np.array([f"{y}W{w:02d}" for y,w,_ in iso])

CELLS=[
 dict(name='centre',          lo=0.96,hi=0.97,rp=0.5,lu=0.095),
 dict(name='open_lo_0.95',    lo=0.95,hi=0.97,rp=0.5,lu=0.095),
 dict(name='open_lo_0.97',    lo=0.97,hi=0.97,rp=0.5,lu=0.095),
 dict(name='open_hi_0.96',    lo=0.96,hi=0.96,rp=0.5,lu=0.095),
 dict(name='open_hi_0.98',    lo=0.96,hi=0.98,rp=0.5,lu=0.095),
 dict(name='rp60_0.4',        lo=0.96,hi=0.97,rp=0.4,lu=0.095),
 dict(name='rp60_0.6',        lo=0.96,hi=0.97,rp=0.6,lu=0.095),
 dict(name='lu_9.3pct',       lo=0.96,hi=0.97,rp=0.5,lu=0.093),
 dict(name='lu_9.7pct',       lo=0.96,hi=0.97,rp=0.5,lu=0.097),
]

def build(p):
    LU=valid&(R>=p['lu']); sig={}; cand_n=0; cand_days=0
    for en in range(s,e+1):
        t=en-1
        cand=np.where(LU[t]&~LU[t-1]&valid[t]&~ISST[t]&(Cf[t]>=3)
                      &np.isfinite(rp60[t])&(rp60[t]<=p['rp']))[0]
        if len(cand):
            cand_days+=1; cand_n+=len(cand)
            op=O[en,cand]/Cf[t,cand]
            keep=cand[np.isfinite(op)&(op>=p['lo'])&(op<=p['hi'])]
            if len(keep): sig[en]=[int(i) for i in keep]
    return sig,cand_n,cand_days

def exit_defer(en,i):
    x=en+1
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x if x<T and np.isfinite(C[x,i]) else None

def lotf(p):
    if not np.isfinite(p) or p<=0: return 0.0
    sh=int(CAP//(p*100))*100
    return sh*p/CAP if sh>0 else 0.0

def run(sig,cost=0.005,seeds=range(30)):
    runs=[]
    for sd in seeds:
        rng=np.random.default_rng(sd); eq=1.0; free=s; tr=[]; curve=[1.0]
        for en in sorted(sig):
            if en<free or en>e: continue
            idx=[i for i in sig[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i=int(rng.choice(idx)); x=exit_defer(en,i)
            if x is None or x<=en: continue
            f=lotf(O[en,i])
            if f<=0: continue
            r=float(C[x,i]/O[en,i]-1); fac=1+f*(r-cost); eq*=fac; curve.append(eq)
            tr.append(dict(en=int(en),yr=int(yrs[en]),fac=float(fac),net=float(r-cost)))
            free=x+1
        runs.append(dict(seed=int(sd),terminal=float(eq),trades=tr,curve=curve))
    return runs

def maxdd(curve):
    c=np.array(curve); return float(np.min(c/np.maximum.accumulate(c)-1))

def weekly_t(sig,cost=0.005):
    byw={}
    for en,idxs in sig.items():
        for i in idxs:
            x=exit_defer(en,i)
            if x: byw.setdefault(str(week[en]),[]).append(float(C[x,i]/O[en,i]-1-cost))
    wk=np.array([np.mean(v) for v in byw.values()]) if byw else np.array([])
    if len(wk)<2: return dict(nweeks=int(len(wk)),mean=None,t=None)
    return dict(nweeks=int(len(wk)),mean=float(wk.mean()),
                t=float(wk.mean()/(wk.std(ddof=1)/math.sqrt(len(wk)))))

cells={}
for p in CELLS:
    sig,cand_n,cand_days=build(p)
    entry=dict(params=p,cand=cand_n,cand_days=cand_days,
               signals=int(sum(len(v) for v in sig.values())),sig_days=len(sig),costs={})
    for cost in (0.0025,0.005,0.01):
        runs=run(sig,cost=cost); terms=np.array([r['terminal'] for r in runs])
        entry['costs'][str(cost)]=dict(term_med=float(np.median(terms)),
            p10=float(np.percentile(terms,10)),p90=float(np.percentile(terms,90)),
            n_med=float(np.median([len(r['trades']) for r in runs])),
            n_min=int(min(len(r['trades']) for r in runs)),
            n_max=int(max(len(r['trades']) for r in runs)))
        if cost==0.005:
            med=runs[int(np.argsort(terms)[15])]
            entry['maxdd_medseed']=maxdd(med['curve'])
            entry['maxdd_worst']=float(min(maxdd(r['curve']) for r in runs))
            entry['weekly']=weekly_t(sig)
            ev=[]
            for en,idxs in sig.items():
                for i in idxs:
                    x=exit_defer(en,i)
                    if x: ev.append(float(C[x,i]/O[en,i]-1))
            ev=np.array(ev)
            entry['event']=dict(n=int(len(ev)),mean=float(ev.mean()) if len(ev) else None,
                median=float(np.median(ev)) if len(ev) else None,
                win=float(np.mean(ev>0)) if len(ev) else None)
            if p['name']=='centre':
                centre_runs=runs; centre_sig=sig
    cells[p['name']]=entry
    print(p['name'],json.dumps(entry,ensure_ascii=False))

# centre extras: two segments, yearly, controls
def seg(runs,fn):
    vals=[]
    for r in runs:
        tr=[t for t in r['trades'] if fn(t['yr'])]
        vals.append(float(np.prod([t['fac'] for t in tr])) if tr else 1.0)
    v=np.array(vals)
    return dict(term_med=float(np.median(v)),p10=float(np.percentile(v,10)),p90=float(np.percentile(v,90)))
two={'2021-23':seg(centre_runs,lambda y:y<=2023),'2024-26':seg(centre_runs,lambda y:y>=2024)}
years={str(y):seg(centre_runs,lambda yy,y=y:yy==y) for y in range(2021,2027)}
bench_mask=valid&~ISST
bench_daily=(np.where(bench_mask,R,0).sum(1)/np.maximum(bench_mask.sum(1),1)).astype(float)
def bench_term(idx): return float(np.prod(1+bench_daily[idx]))
bench=dict(full=bench_term(np.arange(s,e+1)),
    two={'2021-23':bench_term(np.where((yrs<=2023)&(np.arange(T)>=s)&(np.arange(T)<=e))[0]),
         '2024-26':bench_term(np.where((yrs>=2024)&(np.arange(T)>=s)&(np.arange(T)<=e))[0])})
pool={en:(valid[en-1]&~ISST[en-1]&(Cf[en-1]>=3)) for en in centre_sig}
rand_terms=[]
for sd in range(1000,1030):
    rng=np.random.default_rng(sd); eq=1.0; free=s
    for en in sorted(centre_sig):
        if en<free or en>e: continue
        idx=np.where(pool[en]&np.isfinite(O[en]))[0].tolist()
        if not idx: continue
        i=int(rng.choice(idx)); x=exit_defer(en,i)
        if x is None or x<=en: continue
        f=lotf(O[en,i])
        if f<=0: continue
        eq*=1+f*(float(C[x,i]/O[en,i]-1)-0.005); free=x+1
    rand_terms.append(eq)
rand_terms=np.array(rand_terms)
centre_terms=np.array([r['terminal'] for r in centre_runs])
logdiff=np.log(centre_terms)-np.log(rand_terms)
random_ctl=dict(term_med=float(np.median(rand_terms)),p10=float(np.percentile(rand_terms,10)),
    p90=float(np.percentile(rand_terms,90)),logdiff_mean=float(logdiff.mean()),
    diff_t=float(logdiff.mean()/(logdiff.std(ddof=1)/math.sqrt(len(logdiff)))))

neigh=[cells[p['name']]['costs']['0.005']['term_med'] for p in CELLS[1:]]
neigh_nondegen=[cells[n]['costs']['0.005']['term_med'] for n in
                ('open_lo_0.95','open_hi_0.98','rp60_0.4','rp60_0.6','lu_9.3pct','lu_9.7pct')]
summary=dict(trials_this_item=len(CELLS),centre_med=cells['centre']['costs']['0.005']['term_med'],
    neigh_med_of_meds=float(np.median(neigh)),neigh_min=float(min(neigh)),neigh_max=float(max(neigh)),
    neigh_nondegen_med=float(np.median(neigh_nondegen)),neigh_nondegen_min=float(min(neigh_nondegen)),
    neigh_nondegen_max=float(max(neigh_nondegen)),
    centre_over_neigh_med=float(cells['centre']['costs']['0.005']['term_med']/np.median(neigh)),
    centre_over_nondegen_med=float(cells['centre']['costs']['0.005']['term_med']/np.median(neigh_nondegen)),
    n_neigh_above_centre=int(sum(1 for v in neigh if v>cells['centre']['costs']['0.005']['term_med'])))
out=dict(data=dict(rows=int(NROWS),codes=int(N),days=[days[0],days[-1]],window=[days[s],days[e]]),
         cells=cells,two=two,years=years,bench=bench,random=random_ctl,summary=summary)
print('SUMMARY',json.dumps(summary,ensure_ascii=False))
print('CENTRE_TWO',json.dumps(two,ensure_ascii=False),'YEARS',json.dumps(years,ensure_ascii=False))
print('BENCH',json.dumps(bench,ensure_ascii=False),'RANDOM',json.dumps(random_ctl,ensure_ascii=False))
with open(__file__.rsplit('/',1)[0]+'/results.json','w') as fh:
    json.dump(out,fh,ensure_ascii=False,indent=1)
