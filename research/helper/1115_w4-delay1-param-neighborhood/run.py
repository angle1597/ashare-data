#!/usr/bin/env python3
"""1115 W4-delay-1-day (exit en+2) parameter neighborhood, OAT +/-1 step
(paper only, no orders).

Center (1103/1047 en+2, itself 1033 post-hoc highest of 15 cells):
prev-day limit-up & none t-2, main board, PIT non-ST at en-1, price>=3,
rp60<=0.5, entry open/prev-close in [0.960,0.970], exit en+2 close
(deferred past missing/limit-down), single ticket K=1 picked at random
(seed) among that day's signals, 10000-yuan lot fraction f, holding
blocks new entry until after exit day. NO stop-loss parameter exists in
981 run_w4 / 1103 w4_events_param, so per task the stop axis is replaced
by entry low-open band WIDTH around centre 0.965, step 0.5pp total width:
narrow [0.9625,0.9675] (w=0.5pp), centre [0.960,0.970] (w=1.0pp),
wide [0.9575,0.9725] (w=1.5pp).
Candidate-count axis: centre K=1 concurrent ticket; K-1=0 is degenerate
cash (terminal 1.0 by construction, no information), so probe K=2,K=3
(+1/+2, asymmetric, declared) as equal capital sleeves 1/K each, picks
without replacement among the day's signals, no duplicate held symbol,
lot notional 10000/K per sleeve, per-sleeve blocking as centre.
Hold axis: en+1 / en+2(centre) / en+3.
One-at-a-time neighbourhood only: 7 unique cells (centre shared),
trials=7; x3 cost tiers sensitivity, x30 seeds. No optimum picking,
no rule change; judge plateau vs spike from neighbour/centre ratios.
Asserts: centre en+2 0.5% term_med=4.9594 and hold-1 neighbour en+1
=3.4146 (1103 PORT1103; note 3.4146 is the en+1 neighbour, NOT the
en+2 centre). K=1 cells use 981 run_w4 verbatim.
Panel helper942 ext 2021-01-04..2026-12-11 (12-09..11 isST placeholder
False, amount/turnover NaN, unverified). Offline."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_w4 = h.Panel, h.run_w4
summarize, weekly_log, mdd, stats = h.summarize, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]

def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def events(p,a,b,hold,lo,hi):
    by={}
    for en in range(max(a,2),b):
        cnd=np.where(p.LU[en-1] & ~p.LU[en-2] & p.main & p.valid[en-1] & ~p.ISST[en-1]
                     & (p.Cf[en-1]>=3) & np.isfinite(p.rp60[en-1]) & (p.rp60[en-1]<=0.5))[0]
        lst=[]
        for i in cnd:
            if not np.isfinite(p.O[en,i]) or p.O[en,i]<=0: continue
            op=p.O[en,i]/p.Cf[en-1,i]
            if not (lo<=op<=hi): continue
            x=en+hold
            while x<p.T and (not np.isfinite(p.C[x,i]) or (p.valid[x,i] and p.R[x,i]<=-0.095)): x+=1
            if x>=p.T: continue
            lst.append((int(i),float(op),x))
        if lst: by[en]=lst
    return by

def run_k(p,a,b,cost,seed,by,K):
    """K equal sleeves; K=1 delegated to 981 run_w4 verbatim by caller."""
    rng=np.random.default_rng(seed)
    cap=np.full(K,1.0/K); cur=[None]*K; free_after=[-1]*K
    eq=np.ones(b-a+1); trades=[]
    for t in range(a,b+1):
        for j in range(K):
            if cur[j] and t>=cur[j][2]:
                i,en,x,px,f,capb=cur[j]; r=p.Cf[x,i]/px-1; cap[j]*=(1+f*(r-cost))
                trades.append((en,x,i,float(r))); free_after[j]=x; cur[j]=None
        if t<b and t in by:
            free=[j for j in range(K) if cur[j] is None and t>free_after[j]]
            held={cur[j][0] for j in range(K) if cur[j]}
            lst=[e for e in by[t] if e[0] not in held]
            if free and lst:
                m=min(len(free),len(lst))
                idx=rng.choice(len(lst),size=m,replace=False)
                for j,ii in zip(free,idx):
                    i,op,x=lst[int(ii)]; px=p.O[t,i]
                    notional=10000.0/K; sh=int(notional//(px*100))*100
                    f=sh*px/notional if sh>0 else 0.0
                    cur[j]=(i,t,min(x,b),px,f,cap[j])
        v=0.0
        for j in range(K):
            v+=cap[j]*(1+cur[j][4]*(p.Cf[t,cur[j][0]]/cur[j][3]-1)) if cur[j] else cap[j]
        eq[t-a]=v
    for j in range(K):
        if cur[j]:
            i,en,x,px,f,capb=cur[j]; r=p.Cf[b,i]/px-1
            trades.append((en,b,i,float(r)))
            cap[j]*=(1+f*(r-cost))
    if any(cur): eq[-1]=cap.sum()
    return eq,trades

def run_random(p,a,b,cost,seed,signal_days,hold=2):
    """Matched-timing random control: on centre signal days, random main/
    non-ST/price>=3/open-finite stock, same exit deferral, K=1 lot f."""
    rng=np.random.default_rng(seed); cap=1.0; eq=np.ones(b-a+1); trades=[]
    cur=None; free_after=-1
    for t in range(a,b+1):
        if cur and t>=cur[2]:
            i,en,x,px,f=cur; r=p.Cf[x,i]/px-1; cap*=(1+f*(r-cost))
            trades.append((en,x,i,float(r))); free_after=x; cur=None
        if cur is None and t>free_after and t in signal_days and t<b:
            pool=np.where(p.main&p.valid[t-1]&~p.ISST[t-1]&(p.Cf[t-1]>=3)
                          &np.isfinite(p.O[t])&(p.O[t]>0))[0]
            i=int(rng.choice(pool)); x=t+hold
            while x<p.T and (not np.isfinite(p.C[x,i]) or (p.valid[x,i] and p.R[x,i]<=-0.095)): x+=1
            if x<p.T:
                px=p.O[t,i]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.0
                cur=(i,t,min(x,b),px,f)
        eq[t-a]=cap*(1+cur[4]*(p.Cf[t,cur[0]]/cur[3]-1)) if cur else cap
    if cur:
        i,en,x,px,f=cur; r=p.Cf[b,i]/px-1; trades.append((en,b,i,float(r)))
        eq[-1]=cap*(1+f*(r-cost))
    return eq,trades

# cell: (name, axis, hold, lo, hi, K)
CELLS=[
 ("centre","centre",2,0.960,0.970,1),
 ("hold-1_en+1","hold",1,0.960,0.970,1),
 ("hold+1_en+3","hold",3,0.960,0.970,1),
 ("bandwidth-1_narrow","bandwidth",2,0.9625,0.9675,1),
 ("bandwidth+1_wide","bandwidth",2,0.9575,0.9725,1),
 ("cand+1_K2","candidate",2,0.960,0.970,2),
 ("cand+2_K3","candidate",2,0.960,0.970,3),
]

def main():
    ext=os.path.expanduser('~/workspace/helper942')
    p=Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST1115 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a=p.di["2021-01-04"]; b=p.di["2026-12-11"]; dates=p.days[a:b+1]
    ret_yrs=np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW1115 {dates[0]}..{dates[-1]} ndays={b-a+1}")
    print("CONV1115 centre=W4-delay-1 exit en+2 band[0.960,0.970] K=1 seed-random single ticket "
          "(1103 en+2; 1033 post-hoc highest of 15); NO stop-loss param in 981/1103 -> stop axis replaced by "
          "band width around 0.965 step0.5pp: narrow[0.9625,0.9675]/centre[0.960,0.970]/wide[0.9575,0.9725]; "
          "candidate K=1 centre, K-1=0 degenerate cash excluded, probe K=2/K=3 equal sleeves 1/K lot-notional "
          "10000/K picks w/o replacement no dup held (asymmetric, declared); hold en+1/en+2/en+3; "
          "OAT neighbourhood 7 cells trials=7, 30 seeds paired nominally (pool/K changes cascade picks), "
          "costs 0.25/0.5/1% sensitivity 0.5% main; judge plateau/spike only, no optimum, no rule change")
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]); ew_w=weekly_log(ew,dates)
    print(f"EW1115 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} yr2026={np.prod(1+p.mret[a+1:b+1][ret_yrs==2026]):.4f}")

    results={}  # (cell,cost)->(eqs,ntr)
    for name,axis,hold,lo,hi,K in CELLS:
        by=events(p,a,b,hold,lo,hi)
        nsig=sum(len(v) for v in by.values())
        for cost in COSTS:
            eqs,ntr=[],[]
            for sd in range(30):
                if K==1: eq,tr=run_w4(p,a,b,cost,sd,by)
                else: eq,tr=run_k(p,a,b,cost,sd,by,K)
                eqs.append(eq); ntr.append(len(tr))
            eqs=np.array(eqs); results[(name,cost)]=(eqs,ntr,by)
            tm,t10,t90=stats(eqs[:,-1]); dm,_,_=stats([mdd(e) for e in eqs])
            print(f"CELL1115 cell={name} axis={axis} hold=en+{hold} band=[{lo:.4f},{hi:.4f}] K={K} "
                  f"cost={cost:.3%} signals={nsig} signal_days={len(by)} ntr_med={np.median(ntr):.0f} "
                  f"ntr_min={min(ntr)} ntr_max={max(ntr)} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f}")
    # asserts vs 1103
    c05=float(np.median(results[("centre",0.005)][0][:,-1]))
    h05=float(np.median(results[("hold-1_en+1",0.005)][0][:,-1]))
    assert abs(c05-4.9594)<5e-5, c05
    assert abs(h05-3.4146)<5e-5, h05
    for cost,exp in [(0.0025,6.6627),(0.01,2.7422)]:
        assert abs(float(np.median(results[("centre",cost)][0][:,-1]))-exp)<5e-5
    for cost,exp in [(0.0025,4.8644),(0.01,1.6782)]:
        assert abs(float(np.median(results[("hold-1_en+1",cost)][0][:,-1]))-exp)<5e-5
    print(f"ASSERT1115 centre_en+2_cost0.5 term_med={c05:.4f} expected1103=4.9594 MATCH; "
          f"hold-1_en+1_cost0.5 term_med={h05:.4f} expected1103_W4=3.4146 MATCH "
          f"(calibre note: 3.4146 is en+1 neighbour/frozen W4, centre en+2 is 4.9594); "
          f"centre 0.25/1% and en+1 0.25/1% also match 1103 4dp")
    # centre curve summary (P2) + random control
    summarize("centre_en+2_1115",results[("centre",0.005)][0],dates,ret_yrs,ew_w)
    summarize("hold-1_en+1_1115",results[("hold-1_en+1",0.005)][0],dates,ret_yrs,ew_w)
    byc=results[("centre",0.005)][2]
    reqs,rntr=[],[]
    for sd in range(30):
        eq,tr=run_random(p,a,b,0.005,sd,set(byc.keys()),hold=2); reqs.append(eq); rntr.append(len(tr))
    reqs=np.array(reqs)
    tm,t10,t90=stats(reqs[:,-1])
    print(f"RAND1115 matched-timing random K=1 hold=en+2 cost=0.500% ntr_med={np.median(rntr):.0f} "
          f"term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={np.median([mdd(e) for e in reqs]):.4f}")
    summarize("random_matched_1115",reqs,dates,ret_yrs,ew_w)
    # weekly diff t centre vs random (paired seeds) and centre vs EW already in summarize
    ceqs=results[("centre",0.005)][0]; ts=[]
    for k in range(30):
        lw=weekly_log(ceqs[k],dates); rw=weekly_log(reqs[k],dates)
        df=pd.concat([lw,rw],axis=1,join='inner').dropna()
        diff=(df.iloc[:,0]-df.iloc[:,1]).values
        ts.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
    print(f"DIFF1115 centre_vs_random weekly_logdiff_t_pairedseed med={np.median(ts):.2f} "
          f"p10={np.percentile(ts,10):.2f} p90={np.percentile(ts,90):.2f} nweeks={len(diff)}")
    # heat table 0.5% + ratios + plateau/spike descriptors
    print("HEAT1115 cost=0.500% cell term_med(p10,p90) mdd_med ntr_med ratio_to_centre log_ratio")
    for name,axis,hold,lo,hi,K in CELLS:
        eqs,ntr,_=results[(name,0.005)]
        tm,t10,t90=stats(eqs[:,-1]); dm=float(np.median([mdd(e) for e in eqs]))
        print(f"HEAT1115 {name} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} "
              f"ntr_med={np.median(ntr):.0f} ratio_to_centre={tm/c05:.4f} log_ratio={np.log(tm/c05):+.4f}")
    for axis in ("hold","bandwidth","candidate"):
        vals=[float(np.median(results[(n,0.005)][0][:,-1])) for n,ax,*_ in CELLS if ax in (axis,"centre")]
        print(f"AXIS1115 axis={axis} cells_incl_centre={len(vals)} term_med_min={min(vals):.4f} "
              f"max={max(vals):.4f} centre={c05:.4f} min_ratio_to_centre={min(vals)/c05:.4f} "
              f"neighbours_below_centre={sum(v<c05 for v in vals if v!=c05)}/{len(vals)-1}")
    allv=[float(np.median(results[(n,0.005)][0][:,-1])) for n,*_ in CELLS]
    print(f"RANGE1115 0.5% term_med over 7 cells min={min(allv):.4f} max={max(allv):.4f} centre={c05:.4f} "
          f"centre_is_max={int(c05==max(allv))} neighbours_below_centre={sum(v<c05 for v in allv[1:])}/6 "
          f"neighbour_median_ratio={np.median([v/c05 for v in allv[1:]]):.4f}")
    print("TRIALS1115 trials=7 unique OAT cells (centre+hold+/-1+bandwidth+/-1+K+1/+2; K-1 degenerate excluded) "
          "x3 cost tiers (sensitivity) x30 seeds; descriptive neighbourhood only, no optimum selection, no rule change; "
          "centre inherited as 1033 post-hoc highest of 15 cells, historical ~15000 parameter sets")
    print("NOTE1115 2026 partial to 2026-12-11; 2026-12-09..11 isST placeholder False/amount NaN unverified (942); "
          "band-width step 0.5pp and K sleeve/lot convention are this item's declared neighbourhood definitions, "
          "not frozen rule params; longer hold/K blocking changes trade count (mixes timing with fewer/more trades); "
          "pool changes cascade seed picks, not same-ticket comparison; dividends/slippage beyond fixed cost/"
          "auction-band fill/limit-down deferral fill/delisted tail unverified; true OOS unverified. Paper only, no orders.")
    print("DONE1115")

if __name__=="__main__":
    main()
