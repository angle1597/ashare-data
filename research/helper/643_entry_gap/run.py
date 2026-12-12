"""643 cold entry-day open-gap bins vs 10d net return (626/638 panel caliber). Descriptive only, no filter. Paper only."""
import os, hashlib, time, datetime as _dt
import numpy as np, pandas as pd
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(FILES[1],allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL9Y T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"):
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
pr,pa,po=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(pr>0.6)&(po<=0.2)&(pa<=0.2)
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
di={x:i for i,x in enumerate(days)}
exit_idx=np.full((T,N),T-1,dtype=int); ok_exit=traded&~dnS
for t in range(T-11,-1,-1):
    e=t+10; ex=np.full(N,e); bad_e=~ok_exit[e]
    for k in range(e+1,min(e+61,T)):
        fix=bad_e&ok_exit[k]; ex=np.where(fix,k,ex); bad_e=bad_e&~ok_exit[k]
        if not bad_e.any(): break
    exit_idx[t]=ex
cand_cold=np.zeros_like(mask)
cand_cold[1:]=mask[:-1]&traded[1:]&~luS[1:]
ev_cold=[np.array([]) for _ in range(T)]
for t in range(1,T-1):
    idx=np.where(cand_cold[t])[0]
    if len(idx): ev_cold[t]=P[exit_idx[t,idx],idx]/P[t,idx]-1.0
gate_open_entry=np.zeros(T,bool); gate_open_entry[1:]=above[:-1]

# ---- 643 appended: entry-day open gap bins, descriptive only ----
# Frozen cold events identical to 626/638: signal s=t-1 mask, gate above[s],
# entry t close (traded, not sealed limit-up), exit t+10 close deferred <=60d
# past suspension/sealed limit-down. Gap = O[t]/Cf[t-1]-1 (known at t open,
# before t-close entry; NOT used as filter). Bins pre-defined by task.
from collections import defaultdict, Counter
ev_t=[];ev_j=[];ev_g=[];ev_x=[]
for t in range(1,T-1):
    if not gate_open_entry[t]: continue
    idx=np.where(cand_cold[t])[0]
    if len(idx):
        ev_t += [t]*len(idx); ev_j += list(idx)
        ev_g += list(P[exit_idx[t,idx],idx]/P[t,idx]-1.0)
        ev_x += list(exit_idx[t,idx])
ev_t=np.array(ev_t);ev_j=np.array(ev_j);ev_g=np.array(ev_g);ev_x=np.array(ev_x)
print(f"REPRO643 gate_open_cold_events={len(ev_g)} net_mean@0.5%={(ev_g.mean()-0.005)*100:+.3f}% net_med={(np.median(ev_g)-0.005)*100:+.3f}% win={(ev_g-0.005>0).mean()*100:.1f}% (626/638 ref n=7923 mean+0.104% med-0.230% win48.6%)")
assert len(ev_g)==7923 and abs((ev_g.mean()-0.005)*100-0.104)<0.0005
gap=O[ev_t,ev_j]/Cf[ev_t-1,ev_j]-1.0
print(f"GAP643 finite={np.isfinite(gap).sum()}/{len(gap)} missing={np.sum(~np.isfinite(gap))} gap_mean={np.nanmean(gap)*100:+.3f}% gap_median={np.nanmedian(gap)*100:+.3f}% gap_p10={np.nanquantile(gap,.1)*100:+.2f}% gap_p90={np.nanquantile(gap,.9)*100:+.2f}% min={np.nanmin(gap)*100:+.2f}% max={np.nanmax(gap)*100:+.2f}% |gap|>11%:{np.sum(np.abs(gap)>0.11)}")
years=np.array([int(days[t][:4]) for t in ev_t])
weeks=np.array([f"{_dt.date.fromisoformat(days[t]).isocalendar()[0]}-{_dt.date.fromisoformat(days[t]).isocalendar()[1]:02d}" for t in ev_t])
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>1 and x.std(ddof=1)>0 else float("nan")
def cluster_t(vals,keys):
    df=pd.DataFrame({"v":vals,"k":keys}); m=df.groupby("k").v.mean().values
    return tstat(m),len(m)
BINS=[("lt-3%",gap<-0.03),("-3to0%",(gap>=-0.03)&(gap<0)),("0to3%",(gap>=0)&(gap<0.03)),("gt3%",gap>=0.03),("ALL",np.isfinite(gap))]
for lab,m in BINS:
    g=ev_g[m]
    for cost in [0.0025,0.005,0.01]:
        net=g-cost; dt,nd=cluster_t(net,ev_t[m]); wt,nw=cluster_t(net,weeks[m])
        print(f"BIN643 {lab} cost={cost*100:.2f}% n={m.sum()} share={m.mean()*100:.1f}% days={nd} weeks={nw} gap_mean={np.nanmean(gap[m])*100:+.2f}% gap_med={np.nanmedian(gap[m])*100:+.2f}% net_mean={net.mean()*100:+.3f}% net_median={np.median(net)*100:+.3f}% net_p10={np.quantile(net,.1)*100:+.2f}% net_p90={np.quantile(net,.9)*100:+.2f}% win={(net>0).mean()*100:.1f}% t_event={tstat(net):+.3f} t_daily={dt:+.3f} t_weekly={wt:+.3f} worst={net.min()*100:+.2f}% best={net.max()*100:+.2f}%")
# open-entry counterfactual (approx: exit_close/O[t]-1 via P-ratio*Cf[t]/O[t]; bad-return clipping inherited)
g_open=(1+ev_g)*Cf[ev_t,ev_j]/O[ev_t,ev_j]-1.0
for lab,m in BINS:
    net=g_open[m]-0.005; wt,nw=cluster_t(net,weeks[m])
    print(f"OPEN643 {lab} n={m.sum()} net_mean@0.5%_if_bought_at_open={net.mean()*100:+.3f}% net_median={np.median(net)*100:+.3f}% win={(net>0).mean()*100:.1f}% t_event={tstat(net):+.3f} t_weekly={wt:+.3f} (vs close-entry net_mean@0.5%={(ev_g[m]-0.005).mean()*100:+.3f}%)")
for lab,m in BINS:
    for slab,ym in [("2018-20",years<=2020),("2021-23",(years>=2021)&(years<=2023)),("2024-26",(years>=2024)&(years<=2026))]:
        sel=m&ym; net=ev_g[sel]-0.005; wt,nw=cluster_t(net,weeks[sel]) if sel.sum() else (float('nan'),0)
        print(f"SEG643 {lab} {slab} n={sel.sum()} net_mean@0.5%={net.mean()*100:+.3f}% net_median={np.median(net)*100:+.3f}% win={(net>0).mean()*100:.1f}% t_event={tstat(net):+.3f} t_weekly={wt:+.3f}(weeks={nw})")
for y in range(2018,2027):
    parts=[]
    for lab,m in BINS[:-1]:
        sel=m&(years==y); net=ev_g[sel]-0.005
        parts.append(f"{lab} n={sel.sum()} mean={net.mean()*100:+.3f}% t={tstat(net):+.2f}" if sel.sum() else f"{lab} n=0 mean=NA t=NA")
    sel=years==y
    print(f"YEAR643 {y} net@0.5% ALL n={sel.sum()} mean={(ev_g[sel]-0.005).mean()*100:+.3f}% | "+" | ".join(parts))
# Cohort NAV (630/632 caliber: entry-day equal cohort, 10% NAV per cohort, exit-day booking)
def cohort_nav(events,start,end,cost,alloc=0.10):
    cnt=Counter(t for t,x,g in events if start<=t<=end)
    exits=defaultdict(list)
    for t,x,g in events:
        if start<=t<=end and x<=end: exits[x].append(alloc/cnt[t]*(g-cost))
    nav=np.ones(end-start+1); cur=1.0
    for k,t in enumerate(range(start,end+1)):
        if t in exits: cur*=max(0.0,1+sum(exits[t]))
        nav[k]=cur
    return nav
def maxdd(nav): return float(np.min(nav/np.maximum.accumulate(nav)-1))
def weekly_ret(nav,start):
    wk={}
    for k,t in enumerate(range(start,start+len(nav))):
        y,w,_=_dt.date.fromisoformat(days[t]).isocalendar(); wk[(y,w)]=nav[k]
    vals=np.array(list(wk.values())); return vals[1:]/vals[:-1]-1,len(wk)
def seg_range(a,b):
    idx=[t for t,d in enumerate(days) if a<=d<=b]; return idx[0],idx[-1]
s,e=seg_range("2021-01-01","2026-12-31")
ew=lvl[s:e+1]/lvl[s-1]; ewr,enw=weekly_ret(ew,s)
print(f"CONTROL643 mainboard_EW 2021-26 terminal={ew[-1]:.4f} maxDD={maxdd(ew)*100:.2f}% weeks={enw} weekly_t={tstat(ewr):+.3f}")
rand_pool=main&traded&(~ISST)&(Cf>=3)&(~luS)
for lab,m in BINS:
    events=[(int(ev_t[i]),int(ev_x[i]),float(ev_g[i])) for i in np.where(m)[0]]
    n21=sum(1 for t,x,g in events if s<=t<=e)
    for cost in [0.0025,0.005,0.01]:
        nav=cohort_nav(events,s,e,cost); wr,nw=weekly_ret(nav,s)
        print(f"NAV643 {lab} 2021-26 n={n21} cost={cost*100:.2f}% terminal={nav[-1]:.4f} maxDD={maxdd(nav)*100:.2f}% weeks={nw} weekly_t={tstat(wr):+.3f} weekly_diff_vs_EW_t={tstat(wr-ewr):+.3f}")
    for slab,a,b in [("2021-23","2021-01-01","2023-12-31"),("2024-26","2024-01-01","2026-12-31")]:
        ss,ee=seg_range(a,b); nav=cohort_nav(events,ss,ee,0.005); wr,nw=weekly_ret(nav,ss)
        print(f"NAVSEG643 {lab} {slab} cost=0.50% terminal={nav[-1]:.4f} maxDD={maxdd(nav)*100:.2f}% weekly_t={tstat(wr):+.3f}")
    # random same-cohort control (same entry dates/counts, 200 seeds)
    cnt=Counter(t for t,x,g in events if s<=t<=e and x<=e)
    pools={t:np.where(rand_pool[t])[0] for t in cnt}
    strat=cohort_nav(events,s,e,0.005); sw,_=weekly_ret(strat,s)
    terms={c:[] for c in [0.0025,0.005,0.01]}; diffs=[]; dds=[]
    for seed in range(200):
        rng=np.random.default_rng(seed); rev=[]
        for t,n in sorted(cnt.items()):
            pool=pools[t]
            if len(pool)==0: continue
            for i in rng.choice(pool,size=min(n,len(pool)),replace=False):
                x=int(exit_idx[t,i]); rev.append((t,x,float(P[x,i]/P[t,i]-1)))
        for c in terms: terms[c].append(cohort_nav(rev,s,e,c)[-1])
        rnav=cohort_nav(rev,s,e,0.005); rw,_=weekly_ret(rnav,s)
        diffs.append(tstat(sw-rw)); dds.append(maxdd(rnav))
    for c in terms:
        q=np.quantile(terms[c],[.1,.5,.9])
        print(f"RAND643 {lab} cost={c*100:.2f}% seeds=200 terminal_p10={q[0]:.4f} median={q[1]:.4f} p90={q[2]:.4f}")
    print(f"RAND643 {lab} maxDD_median={np.median(dds)*100:.2f}% weekly_diff_vs_random_t_median={np.median(diffs):+.3f} p10={np.quantile(diffs,.1):+.3f} p90={np.quantile(diffs,.9):+.3f}")
print("TRIALS 1 frozen cold rule x 4 pre-defined gap bins (<-3/-3~0/0~3/>3, task-given, no bin scan) x 3 costs + open-entry counterfactual; 0 new filters, descriptive only")
print("NOTE gap known at entry-day open, entry booked at entry-day close (frozen caliber); binning is ex-post description, not a tradable filter; event t naive (overlap/clustering) - daily/weekly cluster t also reported, no HAC/multiple-testing correction; cohort NAV per bin uses 10% per cohort-day regardless of bin frequency (not allocation-comparable across bins); survivorship/delisted unverified; extra slippage/impact unverified. Paper only.")
print(f"Elapsed {time.time()-t0:.0f}s")
print("DONE")
