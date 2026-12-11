#!/usr/bin/env python3
"""276 W4 open-band [0.96,0.97] neighbourhood 0.95-0.98 grid platform check.
Frozen design (written before running):
- W4 rule/engine verbatim from round44/28: prev-day limit-up (R>=0.095), no LU
  2 days ago, main-board, point-in-time non-ST, C>=3, rp60<=0.5; buy entry-day
  open if O/Cprev in band; sell next close (defer if missing/limit-down);
  single stock 10k, 100-share lot, TWO-PASS run_single (44 amendment A),
  seeds 0-29, cost 0.5% main (baseline also 0.25/1.0%).
- Grid: lo in {0.95,0.955,0.96,0.965} x hi in {0.965,0.97,0.975,0.98}, lo<hi
  => 15 cells (baseline [0.96,0.97] included). Each: signals/days, event
  mean/med/win/t, basket median/p10/p90, segments 21-23/24-26, trades,
  random control (same signal days, ALL pool), bootstrap p10, five-line count.
- Non-overlapping slices of ratio in [0.95,0.98] (6 bins width 0.005,
  [a,b) except last closed; note exact 0.97 falls in [0.97,0.975) slice while
  baseline band includes it - boundary counts printed).
- Platform read: 4 direct neighbours (lo+-0.005 / hi+-0.005), pass count /15,
  median range; best cell is in-sample max of 15, NOT adopted as new rule.
Paper only. No network. SHA gate + baseline reproduction gate (247/186/3.7996).
"""
import hashlib, json, math
import numpy as np
from datetime import date

WORK='/home/hatch/workspace/18w-work'; DATA=WORK+'/data'; CAPITAL=10000.0
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()
gc=sha(f'{DATA}/cache_full5_v2.npz'); gb=sha(f'{WORK}/bs_aligned_v2.npz')
print('SHA cache',gc); print('SHA bs',gb)
assert gc=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert gb=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA GATE PASSED')
d=np.load(f'{DATA}/cache_full5_v2.npz',allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(x) for x in d['syms']]
T,N=C.shape; assert (T,N)==(1500,3446)
b=np.load(f'{WORK}/bs_aligned_v2.npz',allow_pickle=False)
ISST=b['isST'].astype(bool); assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
assert main.all()
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&~(np.abs(R)>0.25); LU=valid&(R>=0.095)
yrs=np.array([int(x[:4]) for x in days]); didx={x:i for i,x in enumerate(days)}
s=didx['2021-01-04']; e=didx['2026-11-30']
print(f'universe T={T} N={N} {days[s]}..{days[e]} window_days={e-s+1}')
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60)/(H60-L60)

def exit_next(en,i):
    x=en+1
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x if x<T and np.isfinite(C[x,i]) else None
def lotf(p):
    if not np.isfinite(p) or p<=0: return 0.0
    sh=int(CAPITAL//(p*100))*100
    return sh*p/CAPITAL if sh>0 else 0.0

# candidates pre-band, per entry day: (idx array, ratio array); allpool per day
cand={}; allpool={}
for t in range(s+1,e):
    c=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)
               &np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
    if len(c): cand[t]=(c,O[t,c]/Cf[t-1,c])
    allpool[t]=np.where(main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3))[0]
ncand=sum(len(v[0]) for v in cand.values())
print(f'FUNNEL pre-band candidates={ncand} cand_days={len(cand)}')
allratio=np.concatenate([v[1][np.isfinite(v[1])] for v in cand.values()])
for edge in (0.95,0.955,0.96,0.965,0.97,0.975,0.98):
    print(f'BOUNDARY exact ratio=={edge}: {int(np.sum(allratio==edge))}')

def signals(lo,hi):
    sig={}
    for t,(c,r) in cand.items():
        k=c[(r>=lo)&(r<=hi)]
        if len(k): sig[t]=[int(i) for i in k]
    return sig

def run_single(sig,cost=0.005,seeds=range(30)):
    runs=[]
    for sd in seeds:
        rng=np.random.default_rng(sd); tl=[]; free=s
        for en in sorted(sig):
            if en<free or en>=e: continue
            idx=[i for i in sig[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i=int(rng.choice(idx)); x=exit_next(en,i)
            if x is None or x<=en: continue
            tl.append((en,x,i)); free=x+1
        taken=[]; free2=s
        for en,x,i in tl:
            if en<free2: continue
            f=lotf(O[en,i])
            if f<=0: continue
            taken.append(dict(en=en,ex=x,i=i,r=float(C[x,i]/O[en,i]-1),f=float(f),
                              cost=cost,yr=int(yrs[en]))); free2=x+1
        eq=1.0
        for tr in taken: eq*=1+tr['f']*(tr['r']-cost)
        runs.append(dict(terminal=float(eq),trades=taken))
    return runs

def summarize(runs):
    terms=np.array([r['terminal'] for r in runs])
    med_i=int(np.argsort(terms)[15]); mrun=runs[med_i]
    seg={}
    for nm,m in (('21-23',lambda y:y<=2023),('24-26',lambda y:y>=2024)):
        vals=[float(np.prod([1+t['f']*(t['r']-t['cost']) for t in r['trades'] if m(t['yr'])]))
              if any(m(t['yr']) for t in r['trades']) else np.nan for r in runs]
        seg[nm]=round(float(np.nanmedian(vals)),4)
    # median-seed trade-equity max drawdown + yearly factors (median across seeds)
    eq=1.0; peak=1.0; dd=0.0
    for tr in mrun['trades']:
        eq*=1+tr['f']*(tr['r']-tr['cost']); peak=max(peak,eq); dd=min(dd,eq/peak-1)
    yr={}
    for y in range(2021,2027):
        vals=[float(np.prod([1+t['f']*(t['r']-t['cost']) for t in r['trades'] if t['yr']==y]))
              if any(t['yr']==y for t in r['trades']) else 1.0 for r in runs]
        yr[y]=round(float(np.median(vals)),4)
    return dict(median=round(float(np.median(terms)),4),p10=round(float(np.percentile(terms,10)),4),
                p90=round(float(np.percentile(terms,90)),4),seg=seg,yr=yr,
                trades_med=int(np.median([len(r['trades']) for r in runs])),
                dd_median_seed=round(float(dd),4),med_run=mrun)

def random_control(sig,cost=0.005):
    terms=[]
    for sd in range(30):
        rng=np.random.default_rng(1000+sd); tl=[]; free=s
        for en in sorted(sig):
            if en<free or en>=e: continue
            pool=allpool[en]; pool=pool[np.isfinite(O[en,pool])]
            if len(pool)==0: continue
            i=int(pool[rng.integers(len(pool))]); x=exit_next(en,i)
            if x is None or x<=en: continue
            tl.append((en,x,i)); free=x+1
        eq=1.0; free2=s
        for en,x,i in tl:
            if en<free2: continue
            f=lotf(O[en,i])
            if f<=0: continue
            eq*=1+f*(float(C[x,i]/O[en,i]-1)-cost); free2=x+1
        terms.append(eq)
    return round(float(np.median(terms)),4)

def boot_p10(runs):
    terms=np.array([r['terminal'] for r in runs]); tr=runs[int(np.argsort(terms)[15])]['trades']
    if not tr: return None
    fac=np.array([1+t['f']*(t['r']-t['cost']) for t in tr])
    rng=np.random.default_rng(20261211)
    idx=rng.integers(0,len(fac),size=(500,len(fac)))
    return round(float(np.percentile(np.prod(fac[idx],axis=1),10)),4)

def event_stats(sig):
    ev=[]
    for en,idxs in sig.items():
        for i in idxs:
            x=exit_next(en,i)
            if x is not None and x>en and np.isfinite(O[en,i]):
                ev.append(float(C[x,i]/O[en,i]-1))
    ev=np.array(ev)
    if len(ev)<2: return dict(n=int(len(ev)))
    return dict(n=int(len(ev)),mean=round(float(ev.mean()),4),med=round(float(np.median(ev)),4),
                win=round(float(np.mean(ev>0)),3),
                t=round(float(ev.mean()/(ev.std(ddof=1)/math.sqrt(len(ev)))),2),
                mean_net05=round(float(ev.mean()-0.005),4))

def evaluate(lo,hi,cost=0.005,with_random=True):
    sig=signals(lo,hi); runs=run_single(sig,cost); sm=summarize(runs)
    ev=event_stats(sig)
    rc=random_control(sig,cost) if with_random else None
    bp=boot_p10(runs)
    inc=round(sm['median']-rc,4) if rc is not None else None
    lines=sum([sm['median']>1.44,sm['seg']['21-23']>1,sm['seg']['24-26']>1,
               sm['p10']>1.0,(inc or -9)>0.2,(bp or 0)>1.0])
    return dict(lo=lo,hi=hi,cost=cost,n_sig=sum(len(v) for v in sig.values()),
                n_days=len(sig),ev=ev,median=sm['median'],p10=sm['p10'],p90=sm['p90'],
                seg=sm['seg'],yr=sm['yr'],trades=sm['trades_med'],dd=sm['dd_median_seed'],
                rc=rc,inc=inc,boot=bp,lines=f'{lines}/6',_runs=runs,_sm=sm)

# baseline reproduction gate
base=evaluate(0.96,0.97)
print('BASELINE',json.dumps({k:v for k,v in base.items() if not k.startswith('_')},ensure_ascii=False))
assert base['n_sig']==247 and base['n_days']==186, 'signal repro fail STOP'
assert abs(base['median']-3.7996)<=0.002 and abs(base['p10']-2.8857)<=0.002
assert abs(base['seg']['21-23']-2.6825)<=0.002 and abs(base['seg']['24-26']-1.3892)<=0.002
assert abs(base['rc']-0.6756)<=0.01, base['rc']  # rng stream differs from 44 choice(); tol widened, noted
print('REPRODUCTION GATE PASSED (247/186, median 3.7996, p10, segments; rc tol 0.01 rng-stream note)')

for c in (0.0025,0.01):
    r=evaluate(0.96,0.97,cost=c,with_random=False)
    print(f"BASELINE_COST {c} median={r['median']} p10={r['p10']} p90={r['p90']} seg={r['seg']} dd={r['dd']} trades={r['trades']}")

# grid 15
print('\nGRID lo hi n_sig n_days ev_n ev_mean ev_med ev_win ev_t median p10 p90 seg21 seg24 trades rc inc boot lines')
grid=[]
for lo in (0.95,0.955,0.96,0.965):
    for hi in (0.965,0.97,0.975,0.98):
        if lo>=hi: continue
        r=base if (lo,hi)==(0.96,0.97) else evaluate(lo,hi)
        grid.append(r); ev=r['ev']
        print(f"GRID {lo:.3f} {hi:.3f} {r['n_sig']} {r['n_days']} {ev.get('n')} {ev.get('mean')} {ev.get('med')} {ev.get('win')} {ev.get('t')} "
              f"{r['median']} {r['p10']} {r['p90']} {r['seg']['21-23']} {r['seg']['24-26']} {r['trades']} {r['rc']} {r['inc']} {r['boot']} {r['lines']}",flush=True)

meds=np.array([r['median'] for r in grid])
print(f"\nPLATFORM cells={len(grid)} median_min={meds.min():.4f} median_max={meds.max():.4f} "
      f"cells_median>1.44={int(np.sum(meds>1.44))} cells_5of6plus={sum(1 for r in grid if int(r['lines'][0])>=5)} "
      f"cells_6of6={sum(1 for r in grid if r['lines']=='6/6')}")
best=max(grid,key=lambda r:r['median'])
print(f"BEST_CELL in-sample max of 15 (NOT adopted): [{best['lo']},{best['hi']}] median={best['median']} n_sig={best['n_sig']}")
for lo,hi in ((0.955,0.97),(0.965,0.97),(0.96,0.965),(0.96,0.975)):
    r=[g for g in grid if g['lo']==lo and g['hi']==hi][0]
    print(f"NEIGHBOUR [{lo},{hi}] median={r['median']} ratio_vs_base={r['median']/base['median']:.4f} "
          f"p10={r['p10']} seg={r['seg']} n_sig={r['n_sig']} lines={r['lines']}")
# width view
for lo,hi in ((0.95,0.96),(0.96,0.97),(0.97,0.98)):
    if (lo,hi)==(0.97,0.98):
        r=evaluate(lo,hi)
        print(f"SLIDE [{lo},{hi}] median={r['median']} p10={r['p10']} seg={r['seg']} n_sig={r['n_sig']} ev={r['ev']} lines={r['lines']}")
for lo,hi in ((0.95,0.97),(0.96,0.98),(0.95,0.98),(0.955,0.975)):
    r=[g for g in grid if g['lo']==lo and g['hi']==hi]
    if r: r=r[0]
    else: r=evaluate(lo,hi)
    print(f"WIDE [{lo},{hi}] median={r['median']} p10={r['p10']} seg={r['seg']} n_sig={r['n_sig']} lines={r['lines']}")

# non-overlapping slices
print('\nSLICES [a,b) last closed; event + basket 0.5% (no random/boot: diagnostic)')
edges=[0.95,0.955,0.96,0.965,0.97,0.975,0.98]
for a,bb in zip(edges[:-1],edges[1:]):
    sig={}
    for t,(c,r) in cand.items():
        k=c[(r>=a)&(r<bb)] if bb<0.98 else c[(r>=a)&(r<=bb)]
        if len(k): sig[t]=[int(i) for i in k]
    runs=run_single(sig); sm=summarize(runs); ev=event_stats(sig)
    print(f"SLICE [{a:.3f},{bb:.3f}{']' if bb==0.98 else ')'} n_sig={sum(len(v) for v in sig.values())} n_days={len(sig)} "
          f"ev={ev} basket_median={sm['median']} p10={sm['p10']} seg={sm['seg']} trades={sm['trades_med']}",flush=True)

# baseline weekly paired t vs main-board EW (median seed, realised on exit day)
mrun=base['_sm']['med_run']
strat=np.zeros(T)
for tr in mrun['trades']: strat[tr['ex']]=tr['f']*(tr['r']-0.005)
ew=np.zeros(T)
for t in range(s,e+1):
    m=valid[t]&~ISST[t]
    ew[t]=float(np.mean(R[t,m])) if m.sum() else 0.0
weeks={}
for t in range(s,e+1):
    iso=date.fromisoformat(days[t]).isocalendar(); weeks.setdefault((iso[0],iso[1]),[]).append(t)
sw=[]; ew_w=[]
for k in sorted(weeks):
    idx=weeks[k]; sw.append(float(np.prod(1+strat[idx])-1)); ew_w.append(float(np.prod(1+ew[idx])-1))
sw=np.array(sw); ew_w=np.array(ew_w); diff=sw-ew_w
def tstat(x): return float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))
print(f"\nWEEKLY baseline median-seed weeks={len(sw)} strat_mean={sw.mean():.5f} ew_mean={ew_w.mean():.5f} "
      f"excess_mean={diff.mean():.5f} t_excess={tstat(diff):.2f} t_vs0={tstat(sw):.2f} "
      f"ew_terminal={float(np.prod(1+ew_w)):.4f}")
print(f"BASELINE_YR {base['yr']} dd_median_seed={base['dd']}")
print('TRIALS grid15 + slide1(0.97-0.98) + slices6 + baseline cost2; cumulative prior ~15000+ (see report)')
print('DONE 276')
