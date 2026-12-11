#!/usr/bin/env python3
"""377: W4 gap-band neighbourhood (2-3/3-4/4-5/5-6% low open) x entry price
(open vs first-5-min VWAP). Paper only.

Base W4 (359): t-1 limit-up >=9.5%, t-2 not, rp60<=0.5, main board,
PIT non-ST at t-1, prev close>=3. Entry t, exit en+1 close (defer
missing/limit-down), single stock 10000 yuan, 100-share lot, sequential
free=exit+1, uniform pick among candidates, 5000 draws/band.
Bands by open/prevclose: 2-3% (0.97,0.98], 3-4% [0.96,0.97] (original),
4-5% [0.95,0.96), 5-6% [0.94,0.95). Non-overlapping.
5-min VWAP: only from pre-existing local minute extracts (119 W4 slip,
36 open VWAP; HF vessel888 1-min, ends 2026-08-07). Coverage per band
printed; a band's full-sample VWAP terminal is reported only as
mixed/fill sensitivity and labelled 未核实 when coverage<95% or missing
is time-concentrated. Daily typical-price (H+L+C)/3 is a labelled
diagnostic proxy only, never called VWAP (uses full-day info).
Trials: 4 bands x 2 entry prices = 8 cells (+4 shape-matched random
arms, costs/segments/yearly are re-reads of same cells). Picking the
best cell ex post inflates significance; Bonferroni note printed.
"""
import os, hashlib, math, time, glob
from datetime import date
import numpy as np, pandas as pd
from scipy import stats

t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
NSIM=5000; NRAND=2000
COSTS=np.array([0.0025,0.005,0.01]); CLAB=["0.25%","0.5%","1%"]
BANDS=[("2-3%",0.97,0.98,False,True),("3-4%",0.96,0.97,True,True),
       ("4-5%",0.95,0.96,True,False),("5-6%",0.94,0.95,True,False)]
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print(f"MANIFEST nsim_band={NSIM} nrand_band={NRAND} cells=8 (4band x 2entry) trials_note=best-cell selection not corrected beyond Bonferroni note")

# minute coverage sources
MIN={}
for src in [os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-119/119_w4_slip/results/minute_extract.csv"),
            os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-36/36_open_vwap/results/minute_extract.csv")]:
    if os.path.exists(src):
        m=pd.read_csv(src); n0=len(MIN)
        for _,r in m.iterrows():
            if np.isfinite(r.get("vwap5",np.nan)) and np.isfinite(r.get("min_open",np.nan)) and r["min_open"]>0:
                MIN.setdefault((str(r["sym"]),str(r["date"])[:10]),float(r["vwap5"]/r["min_open"]))
        print(f"MINUTE_SRC {src} rows={len(m)} syms={m['sym'].nunique()} {m['date'].min()}..{m['date'].max()} new_keys={len(MIN)-n0}")
hf=glob.glob(os.path.expanduser("~/workspace/expert-lane-B/hfdata/*.parquet"))
print(f"MINUTE_LOCAL hfdata_parquet_files={len(hf)} crawl_hf_m5_exists={os.path.exists(os.path.expanduser('~/workspace/.crawl-tmp/run/hf_backfill/data/hf_m5_s00.parquet'))} union_extract_keys={len(MIN)}")

d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape; di={x:i for i,x in enumerate(days)}
yrs=np.array([int(x[:4]) for x in days])
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
s0=di["2021-01-04"]; e0=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0-1]} (t<2026-11-30 as 359) days={e0-s0}")
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy(); L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
elig=np.zeros_like(valid); elig[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig.sum(1); ew_r=np.where(cnt>0,np.where(elig,R,0).sum(1)/np.maximum(cnt,1),0.); ew_r[0]=0
ew_term=float(np.prod(1+ew_r[s0:e0])); ew_eq=np.cumprod(1+ew_r[s0:e0])
print(f"BENCH main_EW terminal={ew_term:.4f} mdd={float((ew_eq/np.maximum.accumulate(ew_eq)-1).min()):.4f}")
wk_key={t:date(*map(int,days[t].split('-'))).isocalendar()[:2] for t in range(s0,e0)}
weeks=sorted(set(wk_key.values())); wk_idx={k:i for i,k in enumerate(weeks)}
ew_wk=np.zeros(len(weeks))
for t in range(s0,e0): ew_wk[wk_idx[wk_key[t]]]+=math.log1p(ew_r[t])

def inband(x,lo,hi,ilo,ihi): return ((x>=lo) if ilo else (x>lo))&((x<=hi) if ihi else (x<hi))
# funnel + signals
base_by_day={}; funnel=dict(days_scanned=0,lu_prev=0,not_lu_prev2=0,main_valid_nonst_price=0,rp60=0)
sig={b[0]:{} for b in BANDS}
for t in range(2,T):
    if t<s0 or t>=e0: continue
    funnel["days_scanned"]+=1
    a=np.where(LU[t-1])[0]; funnel["lu_prev"]+=len(a)
    a=a[~LU[t-2,a]]; funnel["not_lu_prev2"]+=len(a)
    a=a[main[a]&valid[t-1,a]&~ISST[t-1,a]&(Cf[t-1,a]>=3)]; funnel["main_valid_nonst_price"]+=len(a)
    a=a[np.isfinite(rp60[t-1,a])&(rp60[t-1,a]<=0.5)]; funnel["rp60"]+=len(a)
    if len(a):
        base_by_day[t]=a; op=O[t,a]/Cf[t-1,a]
        for lab,lo,hi,ilo,ihi in BANDS:
            k=a[inband(op,lo,hi,ilo,ihi)&np.isfinite(O[t,a])]
            if len(k): sig[lab][t]=k.astype(int)
print("FUNNEL "+" ".join(f"{k}={v}" for k,v in funnel.items()))
for lab,*_ in BANDS:
    n=sum(len(v) for v in sig[lab].values()); wk=len({wk_key[t] for t in sig[lab]})
    print(f"FUNNEL band={lab} signals={n} entry_days={len(sig[lab])} indep_weeks={wk} cand_day_mean={n/max(len(sig[lab]),1):.3f}")

def prep(cand,mult=None):
    """mult: dict (en,idx)->entry price multiplier vs open (VWAP slip ratio); None=open."""
    out={}
    for en,idx in cand.items():
        idx=np.asarray(idx,int); x=np.full(len(idx),en+1,int)
        for _ in range(T):
            xc=np.minimum(x,T-1)
            bad=(x<T)&(~np.isfinite(C[xc,idx])|(valid[xc,idx]&(R[xc,idx]<=-0.095)))
            if not bad.any(): break
            x=np.where(bad,x+1,x)
        ok=(x<T)&np.isfinite(C[np.minimum(x,T-1),idx])&(x>en); xc=np.minimum(x,T-1)
        p=O[en,idx].copy()
        if mult is not None: p=p*np.array([mult.get((en,int(i)),1.0) for i in idx])
        r=np.where(ok,C[xc,idx]/p-1,0.)
        sh=np.where(np.isfinite(p)&(p>0),(10000.//(np.where(p>0,p,np.nan)*100))*100,0)
        f=np.where(sh>0,sh*p/10000.,0.)
        out[en]=(x,r,f,ok,p)
    return out

def simulate(cand,PRE,seed,entry_days,nsim,want_wk=False,want_yr=False):
    rng=np.random.default_rng(seed); n=nsim; free=np.full(n,s0,int)
    logt=np.zeros((n,3)); eq=np.ones((n,3)); peak=np.ones((n,3)); mdd=np.zeros((n,3)); ntr=np.zeros(n,int)
    wk=np.zeros((n,len(weeks))) if want_wk else None
    yr=np.zeros((n,6)) if want_yr else None
    for en in entry_days:
        idx=cand.get(en,[])
        if len(idx)==0: continue
        x,r,f,ok,p=PRE[en]; j=rng.integers(len(idx),size=n)
        act=(en>=free)&ok[j]
        if not act.any(): continue
        free=np.where(act,x[j]+1,free); rec=act&(f[j]>0)
        if rec.any():
            fac=np.where(rec[:,None],1+f[j][:,None]*(r[j][:,None]-COSTS[None,:]),1.)
            logt+=np.log(fac); eq*=fac; peak=np.maximum(peak,eq); mdd=np.minimum(mdd,eq/peak-1); ntr+=rec
            if want_wk: wk[:,wk_idx[wk_key[en]]]+=np.log(fac[:,1])
            if want_yr: yr[:,yrs[en]-2021]+=np.log(fac[:,1])
    return dict(term=np.exp(logt),mdd=mdd,ntr=ntr,wk=wk,yr=np.exp(yr) if want_yr else None)

def summ(tag,o):
    for ci in range(3):
        v=o["term"][:,ci]
        print(f"{tag} cost={CLAB[ci]} term_med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} mean={v.mean():.4f} share>1={np.mean(v>1):.3f} share>2={np.mean(v>2):.3f} MDDmed={np.median(o['mdd'][:,ci]):.4f}")
    print(f"{tag} ntr_med={np.median(o['ntr']):.0f} ntr_mean={o['ntr'].mean():.1f}")

results={}
for bi,(lab,lo,hi,ilo,ihi) in enumerate(BANDS):
    cand=sig[lab]; edays=sorted(cand); PRE=prep(cand)
    tot=sum(len(v[0]) for v in PRE.values()); inv=sum(int((~v[3]).sum()) for v in PRE.values())
    f0=sum(int((v[2]<=0).sum()) for v in PRE.values()); defer=sum(int((v[0]>en+1).sum()) for en,v in PRE.items())
    # event layer + minute coverage
    ev=[]; rows=[]
    for en,idx in cand.items():
        x,r,f,ok,p=PRE[en]
        for jj,i in enumerate(idx):
            if not ok[jj]: continue
            key=(syms[i],days[en]); slip=MIN.get(key)
            typ=(H[en,i]+L[en,i]+C[en,i])/3
            rows.append((en,int(i),float(O[en,i]/Cf[en-1,i]-1),float(r[jj]),slip,
                         float(C[x[jj],i]/typ-1) if typ>0 else np.nan,int(x[jj]-en)))
            ev.append(r[jj])
    ev=np.array(ev); cov=[x for x in rows if x[4] is not None]
    print(f"BAND {lab} prep_cand={tot} no_exit={inv} lot_f0={f0} exit_deferred={defer} event_n={len(ev)} "
          f"event_mean={ev.mean():.4f} med={np.median(ev):.4f} win={np.mean(ev>0):.3f} sd={ev.std(ddof=1):.4f} "
          f"t={ev.mean()/(ev.std(ddof=1)/math.sqrt(len(ev))):.2f} net05_mean={ev.mean()-0.005:.4f} "
          f"minute_cov={len(cov)}/{len(rows)}={len(cov)/max(len(rows),1):.4f}")
    if cov:
        sl=np.array([x[4]-1 for x in cov]); rv=np.array([(1+x[3])/x[4]-1 for x in cov]); ro=np.array([x[3] for x in cov])
        print(f"BAND {lab} VWAP5_covered n={len(cov)} slip_mean={sl.mean():.4f} slip_med={np.median(sl):.4f} "
              f"event_open_mean_cov={ro.mean():.4f} event_vwap5_mean={rv.mean():.4f} med={np.median(rv):.4f} win={np.mean(rv>0):.3f} "
              f"paired_diff_mean={np.mean(rv-ro):.4f} paired_t={stats.ttest_rel(rv,ro).statistic:.2f} cov_dates={days[min(x[0] for x in cov)]}..{days[max(x[0] for x in cov)]}")
    else:
        print(f"BAND {lab} VWAP5_covered n=0 未核实")
    typ_r=np.array([x[5] for x in rows if np.isfinite(x[5])])
    print(f"BAND {lab} DAILY_TYPICAL_PROXY_DIAGNOSTIC_ONLY n={len(typ_r)} event_mean={typ_r.mean():.4f} med={np.median(typ_r):.4f} (not VWAP, full-day info)")
    # open arm
    o=simulate(cand,PRE,377001+bi,edays,NSIM,True,True); results[(lab,"open")]=o
    summ(f"OPEN band={lab}",o)
    # VWAP arm: mixed (uncovered=open) + mean-slip fill; only if any coverage
    if cov:
        mean_ratio=float(np.mean([x[4] for x in cov]))
        mult_m={(en,int(i)):MIN.get((syms[i],days[en]),1.0) for en,idx in cand.items() for i in idx}
        mult_f={(en,int(i)):MIN.get((syms[i],days[en]),mean_ratio) for en,idx in cand.items() for i in idx}
        for tag,mult in (("VWAP5_MIXED_UNCOV_OPEN",mult_m),("VWAP5_FILL_MEANSLIP",mult_f)):
            ov=simulate(cand,prep(cand,mult),377001+bi,edays,NSIM)
            summ(f"{tag} band={lab} cov={len(cov)}/{len(rows)}",ov)
    else:
        print(f"VWAP5 band={lab} terminal=未核实 (zero minute coverage)")
    # shape-matched random same band excl candidates
    pool={}
    for t in edays:
        bp=np.where(main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(O[t]))[0]
        g=O[t,bp]/Cf[t-1,bp]; bp=bp[inband(g,lo,hi,ilo,ihi)]
        pool[t]=np.array([i for i in bp if i not in set(cand[t].tolist())],int)
    orr=simulate(pool,prep(pool),377101+bi,edays,NRAND,True)
    results[(lab,"rand")]=orr; summ(f"RANDOM_SHAPE band={lab} pool_mean={np.mean([len(v) for v in pool.values()]):.1f}",orr)
    med=float(np.median(o["term"][:,1])); ge=int((orr["term"][:,1]>=med).sum())
    print(f"RANDOM_CMP band={lab} cost=0.5% open_med={med:.4f} rand_med={np.median(orr['term'][:,1]):.4f} pctile={100*np.mean(orr['term'][:,1]<med):.2f} n_ge={ge}/{NRAND}")
    # weekly t median draw vs EW / random median draw
    mi=int(np.argsort(o["term"][:,1])[NSIM//2]); diff=o["wk"][mi]-ew_wk
    tt,pp=stats.ttest_1samp(diff,0)
    ri=int(np.argsort(orr["term"][:,1])[NRAND//2]); dd=o["wk"][mi]-orr["wk"][ri]
    t2,p2=stats.ttest_1samp(dd,0)
    print(f"WEEKLY band={lab} weeks={len(weeks)} vsEW mean_diff={diff.mean():.5f} t={tt:.2f} p={pp:.4f} vsRANDmed mean_diff={dd.mean():.5f} t={t2:.2f} p={p2:.4f}")
    # segments + rolling 3y + yearly (open, 0.5% med)
    for lab2,yset in [("2021-23",{2021,2022,2023}),("2024-26",{2024,2025,2026}),
                      ("roll2022-24",{2022,2023,2024}),("roll2023-25",{2023,2024,2025})]:
        ed=[t for t in edays if yrs[t] in yset]
        os_=simulate(cand,PRE,377201+bi,ed,NSIM)
        print(f"SEGMENT band={lab} {lab2} entry_days={len(ed)} ntr_med={np.median(os_['ntr']):.0f} term05_med={np.median(os_['term'][:,1]):.4f} p10={np.percentile(os_['term'][:,1],10):.4f}")
    print(f"YEARLY band={lab} "+" ".join(f"{y}={np.median(o['yr'][:,y-2021]):.4f}" for y in range(2021,2027)))
    # extremes
    srt=sorted(rows,key=lambda x:x[3])
    print(f"WORST10 band={lab} "+" | ".join(f"{syms[i]} {days[en]} gap={g:.3f} r={r:.3f}" for en,i,g,r,*_ in srt[:10]))
    print(f"BEST10 band={lab} "+" | ".join(f"{syms[i]} {days[en]} gap={g:.3f} r={r:.3f}" for en,i,g,r,*_ in srt[-10:][::-1]))

print("ANCHOR359 3-4% open med 0.25/0.5/1% = 5.1714/3.6649/1.8365 (10000 draws); this run 5000 draws, compare BAND 3-4% OPEN above")
print("MULTITEST 8 cells; Bonferroni alpha=0.05/8=0.00625 for cell-wise claims; best band ex post is selection, not confirmation. Adjacent bands share base pool/days, correlated.")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE VWAP full-sample terminal 未核实 where coverage<95%/time-concentrated; mixed/fill are sensitivity only. No true rolling OOS: bands are neighbourhood of full-sample-chosen W4; segments/rolling are within-sample splits. Auction fill/slippage beyond VWAP5 未核实. Paper only.")
