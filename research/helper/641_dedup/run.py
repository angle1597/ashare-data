"""641 cold-pool overlap dedup: RAW vs run-first-only vs >=10d spacing (638 events, 626 portfolio machine). Paper only."""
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

# ---- 641 appended: dedup variants on 638 gate-open cold events ----
# RAW = 638 events verbatim. D_RUN: per stock, keep first of each run of
#   consecutive-trading-day entries (drop if same stock had raw event at t-1).
# D10: per stock, keep event only if >=10 trading days since last KEPT event.
# Both pre-specified in task; no spacing scan, no selection between them.
ev_t=[];ev_j=[];ev_g=[]
for t in range(1,T-1):
    if not gate_open_entry[t]: continue
    idx=np.where(cand_cold[t])[0]
    if len(idx):
        ev_t += [t]*len(idx); ev_j += list(idx)
        ev_g += list(P[exit_idx[t,idx],idx]/P[t,idx]-1.0)
ev_t=np.array(ev_t);ev_j=np.array(ev_j);ev_g=np.array(ev_g)
print(f"REPRO641 gate_open_cold_events={len(ev_g)} net_mean@0.5%={(ev_g.mean()-0.005)*100:+.3f}% net_med={(np.median(ev_g)-0.005)*100:+.3f}% win={(ev_g-0.005>0).mean()*100:.1f}% (638 ref n=7923 mean+0.104% med-0.230% win48.6%)")
assert len(ev_g)==7923 and abs((ev_g.mean()-0.005)*100-0.104)<0.0005
years=np.array([int(days[t][:4]) for t in ev_t])
weeks=np.array([f"{_dt.date.fromisoformat(days[t]).isocalendar()[0]}-{_dt.date.fromisoformat(days[t]).isocalendar()[1]:02d}" for t in ev_t])
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>1 and x.std(ddof=1)>0 else float("nan")
def cluster_t(vals,keys):
    df=pd.DataFrame({"v":vals,"k":keys}); m=df.groupby("k").v.mean().values
    return tstat(m),len(m)
order_t=np.lexsort((ev_t,ev_j))  # by stock then entry day
keep_run=np.zeros(len(ev_g),bool); keep10=np.zeros(len(ev_g),bool)
prev_raw={}; last_kept={}
run_len={}; max_run=0; runs=0
for o in order_t:
    j,t=int(ev_j[o]),int(ev_t[o])
    if prev_raw.get(j,-10**9)==t-1:
        run_len[j]+=1
    else:
        keep_run[o]=True; run_len[j]=1; runs+=1
    max_run=max(max_run,run_len[j]); prev_raw[j]=t
    if t-last_kept.get(j,-10**9)>=10:
        keep10[o]=True; last_kept[j]=t
VARIANTS={"RAW":np.ones(len(ev_g),bool),"D_RUN":keep_run,"D10":keep10}
cnt_per_stock=pd.Series(ev_j).value_counts()
print(f"OVERLAP641 distinct_stocks={len(cnt_per_stock)} events_per_stock median={cnt_per_stock.median():.0f} p90={cnt_per_stock.quantile(.9):.0f} max={cnt_per_stock.max()} stocks_with_>=5events={int((cnt_per_stock>=5).sum())} stocks_with_1event={int((cnt_per_stock==1).sum())} consecutive_runs={runs} max_run_len={max_run}")
raw_top5=np.argsort(ev_g)[::-1][:5]
for name,keep in VARIANTS.items():
    sel=np.where(keep)[0]; drop=np.where(~keep)[0]
    net=ev_g[sel]-0.005
    top=np.argsort(ev_g[sel])[::-1]
    print(f"KEEP641 {name} n={len(sel)} dropped={len(drop)} keep_share={len(sel)/len(ev_g)*100:.1f}% "
          f"dropped_net_mean@0.5%={((ev_g[drop]-0.005).mean()*100 if len(drop) else float('nan')):+.3f}% "
          f"raw_top5_surviving={int(keep[raw_top5].sum())}/5 "
          f"top1_share_of_net_sum={net[top[:1]].sum()/net.sum()*100:.1f}% top5_share={net[top[:5]].sum()/net.sum()*100:.1f}% top10_share={net[top[:10]].sum()/net.sum()*100:.1f}% net_sum={net.sum():+.3f}")
    print(f"TOP641 {name} "+" | ".join(f"#{i+1} {days[ev_t[sel[o]]]} {syms[ev_j[sel[o]]]} gross={ev_g[sel[o]]*100:+.2f}%" for i,o in enumerate(top[:5])))
    for cost in [0.0025,0.005,0.01]:
        n_=ev_g[sel]-cost
        dt,nd=cluster_t(n_,ev_t[sel]); wt,nw=cluster_t(n_,weeks[sel])
        print(f"EV641 {name} cost={cost*100:.2f}% n={len(sel)} net_mean={n_.mean()*100:+.3f}% net_median={np.median(n_)*100:+.3f}% "
              f"net_p10={np.quantile(n_,.1)*100:+.2f}% net_p90={np.quantile(n_,.9)*100:+.2f}% win={(n_>0).mean()*100:.1f}% "
              f"t_event={tstat(n_):+.3f} t_daily={dt:+.3f}(days={nd}) t_weekly={wt:+.3f}(weeks={nw}) worst={n_.min()*100:+.2f}%")
    for lab,ym in [("2018-20",years<=2020),("2021-23",(years>=2021)&(years<=2023)),("2024-26",(years>=2024)&(years<=2026))]:
        s2=sel[ym[sel]]; net2=ev_g[s2]-0.005; wt,nw=cluster_t(net2,weeks[s2])
        print(f"SEG641 {name} {lab} n={len(s2)} net_mean@0.5%={net2.mean()*100:+.3f}% t_event={tstat(net2):+.3f} t_weekly={wt:+.3f}(weeks={nw})")
    for y in range(2018,2027):
        s2=sel[years[sel]==y]; net2=ev_g[s2]-0.005
        print(f"YEAR641 {name} {y} n={len(s2)} net_mean@0.5%={net2.mean()*100:+.3f}% t_event={tstat(net2):+.2f}")
# ---- Portfolio: 626 machine verbatim (daily new buys<=2, 5% NAV, pooled cash,
# 200 seeds 0..199, 3 costs same picks), pools restricted to dedup-kept events.
def pools_of(keep):
    pools=[[] for _ in range(T)]
    for o in np.where(keep)[0]: pools[int(ev_t[o])].append(int(ev_j[o]))
    return [np.array(sorted(p),dtype=int) for p in pools]
rand_pool=main&traded&(~ISST)&(Cf>=3)&(~luS)
rand_list=[np.where(rand_pool[t])[0] if gate_open_entry[t] else np.array([],dtype=int) for t in range(T)]
COSTS=(0.0025,0.005,0.01); SEEDS=200; N_DAY=2; POS_FRAC=1.0/(N_DAY*10)
def simulate(pools, seed):
    rng=np.random.default_rng(seed)
    cash=np.ones(len(COSTS)); pos=[]
    nav=np.ones((len(COSTS),T)); trades=0; npos=np.zeros(T); cashshare=np.zeros((len(COSTS),T))
    capped_days=0; cash_short_picks=0; buy_days=0
    for t in range(T):
        keep=[]
        for sym,ent,ext,basis in pos:
            if ext==t:
                gross=P[t,sym]/P[ent,sym]-1.0
                cash=cash+basis*(1.0+gross-np.array(COSTS))
            else: keep.append([sym,ent,ext,basis])
        pos=keep
        if t<T-1 and len(pools[t]):
            held={p[0] for p in pos}
            avail=np.array([s for s in pools[t] if s not in held],dtype=int)
            if len(avail):
                if len(avail)>N_DAY: capped_days+=1
                k=min(N_DAY,len(avail)); picks=rng.choice(avail,size=k,replace=False)
                bought=False
                for s in picks:
                    nav_now=cash.copy()
                    for sym,ent,ext,basis in pos: nav_now=nav_now+basis*P[t,sym]/P[ent,sym]
                    size=np.minimum(POS_FRAC*nav_now,cash); size=np.where(size>1e-12,size,0.0)
                    if (size<=0).any(): cash_short_picks+=1
                    if size.max()>0:
                        cash=cash-size; pos.append([int(s),t,int(exit_idx[t,s]),size]); trades+=1; bought=True
                if bought: buy_days+=1
        npos[t]=len(pos)
        v=cash.copy()
        for sym,ent,ext,basis in pos: v=v+basis*P[t,sym]/P[ent,sym]
        nav[:,t]=v; cashshare[:,t]=np.where(v>0,cash/np.maximum(v,1e-12),0.0)
    return nav,trades,npos,cashshare,capped_days,cash_short_picks,buy_days
def maxdd(x):
    peak=np.maximum.accumulate(x); return float(np.min(x/peak-1.0))
def seg_slice(a,b):
    i0=next(i for i,x in enumerate(days) if x>=a); i1=max(i for i,x in enumerate(days) if x<=b)
    return i0,i1
def seg_stats(nav,a,b):
    i0,i1=seg_slice(a,b); base=nav[i0-1] if i0>0 else 1.0
    x=np.concatenate([[base],nav[i0:i1+1]])/base
    return float(x[-1]),maxdd(x)
seen={}
for i,x in enumerate(days): seen[f"{_dt.date.fromisoformat(x).isocalendar()[0]}-{_dt.date.fromisoformat(x).isocalendar()[1]:02d}"]=i
wk_last=np.array(sorted(seen.values()))
def weekly_t(nav):
    w=nav[wk_last]; r=w[1:]/w[:-1]-1.0
    return float(r.mean()/(r.std(ddof=1)/np.sqrt(len(r)))),r
def qs(x): return np.quantile(x,[.10,.50,.90])
ew_term=float(lvl[-1]/lvl[0]); ew_dd=maxdd(lvl/lvl[0])
ew_s1=seg_stats(lvl/lvl[0],"2021-01-01","2023-12-31"); ew_s2=seg_stats(lvl/lvl[0],"2024-01-01","2026-12-31")
ew_wt,ew_wr=weekly_t(lvl/lvl[0])
print(f"CONTROL641 mainboard_equal_weight terminal={ew_term:.4f} maxDD={ew_dd*100:.1f}% seg2021-23={ew_s1[0]:.4f}/DD{ew_s1[1]*100:.1f}% seg2024-26={ew_s2[0]:.4f}/DD{ew_s2[1]*100:.1f}% weekly_t={ew_wt:+.3f} (no cost, fully invested)")
allnavs={}
for name,keep in list(VARIANTS.items())+[("RANDOM",None)]:
    pools=rand_list if keep is None else pools_of(keep)
    navs=np.zeros((SEEDS,len(COSTS),T)); tr=np.zeros(SEEDS); avgcash=np.zeros((SEEDS,len(COSTS))); buyd=np.zeros(SEEDS)
    for sd in range(SEEDS):
        nav,trades,npos,cashshare,capped,short,buy=simulate(pools,sd)
        navs[sd]=nav; tr[sd]=trades; avgcash[sd]=cashshare.mean(axis=1); buyd[sd]=buy
    allnavs[name]=navs
    for ci,c in enumerate(COSTS):
        if name=="RANDOM" and ci!=1: continue
        term=navs[:,ci,-1]; dd=np.array([maxdd(navs[s,ci]) for s in range(SEEDS)])
        s1=np.array([seg_stats(navs[s,ci],"2021-01-01","2023-12-31") for s in range(SEEDS)])
        s2=np.array([seg_stats(navs[s,ci],"2024-01-01","2026-12-31") for s in range(SEEDS)])
        wt=np.array([weekly_t(navs[s,ci])[0] for s in range(SEEDS)])
        print(f"PORT641 {name} Nday={N_DAY} posfrac={POS_FRAC*100:.1f}% cost={c*100:.2f}% seeds={SEEDS} terminal p10={qs(term)[0]:.4f} median={qs(term)[1]:.4f} p90={qs(term)[2]:.4f} "
              f"maxDD p10={qs(dd)[0]*100:.1f}% median={qs(dd)[1]*100:.1f}% p90={qs(dd)[2]*100:.1f}% "
              f"seg2021-23_term_median={np.median(s1[:,0]):.4f} seg2021-23_DD_median={np.median(s1[:,1])*100:.1f}% "
              f"seg2024-26_term_median={np.median(s2[:,0]):.4f} seg2024-26_DD_median={np.median(s2[:,1])*100:.1f}% "
              f"weekly_t_median={np.median(wt):+.3f} weekly_t_p10={qs(wt)[0]:+.3f} weekly_t_p90={qs(wt)[2]:+.3f} weeks={len(wk_last)-1} "
              f"avg_cash_share_median={np.median(avgcash[:,ci])*100:.1f}% trades_median={np.median(tr):.0f} buy_days_median={np.median(buyd):.0f}",flush=True)
    if name!="RANDOM":
        for y in range(2018,2027):
            yy=np.array([seg_stats(navs[s,1],f"{y}-01-01",f"{y}-12-31") for s in range(SEEDS)])
            print(f"PORTYEAR641 {name} {y} cost=0.50% term_median={np.median(yy[:,0]):.4f} term_p10={qs(yy[:,0])[0]:.4f} term_p90={qs(yy[:,0])[2]:.4f} DD_median={np.median(yy[:,1])*100:.1f}%")
for name in VARIANTS:
    for label,ref in (("EW",None),("RANDOM",allnavs["RANDOM"])):
        diffs=[]
        for s in range(SEEDS):
            _,wr=weekly_t(allnavs[name][s,1]); rr=ew_wr if ref is None else weekly_t(ref[s,1])[1]
            d=wr-rr; diffs.append(d.mean()/(d.std(ddof=1)/np.sqrt(len(d))))
        print(f"DIFF641 {name} cost=0.50% weekly_diff_vs_{label}_t_median={np.median(diffs):+.3f} p10={qs(np.array(diffs))[0]:+.3f} p90={qs(np.array(diffs))[2]:+.3f}")
print("REF626 RAW-check: 626 PORT cost0.50% terminal median=1.4197 p10=1.2930 p90=1.5593 (626 output.txt); RAW above must match (same pools/seeds/machine)")
print("\nTRIALS 1 frozen cold rule x 2 pre-specified dedup variants (D_RUN consecutive-run-first, D10 >=10d spacing; no spacing scan, no variant selection) + RAW baseline x 3 costs; portfolio 626 machine Nday=2/5%NAV x 200 seeds + random control; 0 new filters")
print("NOTE dedup is ex-ante implementable (uses only past entries of same stock); event t naive (overlapping holds/clustering across stocks), daily/weekly cluster t also reported, no HAC/multiple-testing correction; portfolio random draw among same-day kept candidates, seed dispersion=within-pool luck; cost flat round-trip at exit, extra slippage/impact unverified; survivorship/delisted unverified. Paper only.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
