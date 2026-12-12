"""656 cold dedup interval yearly ex-top5-week (descriptive only). build_cold copied verbatim from ~/workspace/helper635_636/635_run.py (635 caliber). Dedup definitions aligned to 641 anchors: cluster-first = same stock consecutive-trading-day entry cluster, keep first; interval>=10 = greedy keep if >=10 trading days since last kept entry of same stock. Alternatives (all-period first, >=10 calendar days) computed only for anchor alignment. Paper only, no rule, no candidate claim.
Run: python3 ~/workspace/goals/goal-4/hidden_files/helper-1157/656_dedup_ex_top5/run.py > ~/workspace/goals/goal-4/hidden_files/helper-1157/656_dedup_ex_top5/output.txt
"""
import os, datetime as _dt, gc
import numpy as np, pandas as pd

def build_cold():
    """619 cold two-era ex-top5 pooled boundary (614 caliber), descriptive only; copied from 614 (608/603...). 608 cold top5-week concentration by year, descriptive only; copied from 603 (construction verbatim from 598/593/588), appended yearly top-k week sum-share section with 2025 reproduction asserts. Event construction verbatim from 588 (582/551/577/579, zero new params): 9y panel elig/mask, gate above[s], s=t-1, buy t close (skip sealed limit-up/suspended), sell +10d close (defer sealed limit-down/suspended up to 60d/panel end), gate-open events only, net=gross-0.5% (cost sensitivity 0.25/1% by shifting gross). Compare event-weighted vs entry-day-equal-weighted (mean within entry day, then mean over days); weekly-t: event version = ISO-week mean of events; day version = ISO-week mean of day-means; t across weeks. Also entry-day cluster-robust SE/t for event mean, one-way ICC/design-effect/effective-n by entry day, day-mean autocorrelation lags1/5/10 (overlap diagnostic). Eras 2018-20/2021-23/2024-26 + full + 2021-26 + yearly. Paper only, no filter derived."""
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

    def seg_bounds(a,b):
        return di[next(x for x in days if x>=a)], max(i for i,x in enumerate(days) if x<=b)
    ev_t=[]; ev_gross=[]
    for t in range(1,T-1):
        if gate_open_entry[t] and len(ev_cold[t]):
            ev_t.extend([t]*len(ev_cold[t])); ev_gross.extend(ev_cold[t].tolist())
    ev_t=np.array(ev_t); ev_gross=np.array(ev_gross); ev_net=ev_gross-0.005
    years=np.array([int(days[t][:4]) for t in ev_t])
    wk_key=np.array([f"{_dt.date.fromisoformat(days[t]).isocalendar()[0]}-{_dt.date.fromisoformat(days[t]).isocalendar()[1]:02d}" for t in ev_t])

    print(f"REPRO n={len(ev_net)} net_mean={ev_net.mean()*100:+.3f}% net_med={np.median(ev_net)*100:+.3f}% win={(ev_net>0).mean()*100:.1f}%  (593 ref n=7923 mean~+0.104% med~-0.230%)")


    return days,P,cand_cold,gate_open_entry,exit_idx,ev_t,ev_gross

days,P,cand,gate,exidx,ev_t,ev_gross=build_cold(); gc.collect()
# reconstruct events with stock id (same order as build_cold ev_t/ev_gross)
rows=[]
for t in range(1,len(days)-1):
    if gate[t]:
        for i in np.where(cand[t])[0]:
            rows.append((t,int(i),P[exidx[t,i],i]/P[t,i]-1.0))
df=pd.DataFrame(rows,columns=["t","i","gross"])
assert len(df)==7923 and np.allclose(df.gross.values,ev_gross)
df["net"]=df.gross-0.005; df["date"]=[days[t] for t in df.t]; df["year"]=df.date.str[:4].astype(int)
print(f"ANCHOR635 n={len(df)} net_mean@0.5%={df.net.mean()*100:+.3f}% (ref 7923/+0.104%) entry {df.date.min()}..{df.date.max()} distinct_stocks={df.i.nunique()} entry_days={df.t.nunique()}")
# bench approx 635 caliber: main-board EW lvl (9y panel), bench=lvl[min(t+10,T-1)]/lvl[t]-1, ignores deferral
W=os.path.expanduser("~/workspace/18w-work")
d9=np.load(f"{W}/data/cache_full5_9y.npz",allow_pickle=False)
C9=d9["C"].astype(float); V9=d9["V"].astype(float)
days9=[str(x)[:10] for x in d9["days"]]; syms9=[str(s) for s in d9["syms"]]; T9,N9=C9.shape
assert days9==days
main9=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms9])
traded9=np.isfinite(C9)&(np.nan_to_num(V9)>0)
Cf9=C9.copy()
for t in range(1,T9): Cf9[t]=np.where(np.isfinite(Cf9[t]),Cf9[t],Cf9[t-1])
R9=np.zeros_like(C9); R9[1:]=Cf9[1:]/Cf9[:-1]-1; R9[~np.isfinite(R9)]=0; R9[0]=0
bad9=np.abs(R9)>0.25; Rc9=np.where(bad9,0.0,R9)
m9=main9&traded9&~bad9&(np.arange(T9)[:,None]>0)
mret=np.array([Rc9[t,m9[t]].mean() if m9[t].any() else 0 for t in range(T9)])
lvl=np.cumprod(1+mret)
df["bench"]=[lvl[min(t+10,T9-1)]/lvl[t]-1.0 for t in df.t]
df["excess"]=df.net-df.bench
del d9,C9,V9,Cf9,R9,Rc9,m9,traded9,bad9; gc.collect()

dfs=df.sort_values(["i","t"]).reset_index(drop=True)
def keep_cluster(d):
    prev=d.groupby("i").t.shift(); return (prev.isna()|((d.t-prev)>1)).values
def keep_allfirst(d):
    return (d.groupby("i").cumcount()==0).values
def keep_interval(d,gap,calendar=False):
    keep=np.zeros(len(d),bool); last={}
    keys=[_dt.date.fromisoformat(x) for x in d.date] if calendar else list(d.t)
    for k,(key,i) in enumerate(zip(keys,d.i)):
        if i not in last or ((key-last[i]).days if calendar else key-last[i])>=gap:
            keep[k]=True; last[i]=key
    return keep
defs={"CLUSTER_FIRST_consec_trading_day":keep_cluster(dfs),
      "ALLPERIOD_FIRST_alt":keep_allfirst(dfs),
      "INTERVAL_GE10_trading_days":keep_interval(dfs,10),
      "INTERVAL_GE10_calendar_days_alt":keep_interval(dfs,10,calendar=True)}
for name,k in defs.items():
    sub=dfs[k]; print(f"ANCHOR641_TRIAL {name} n={len(sub)} removed={len(dfs)-len(sub)} net_mean@0.5%={sub.net.mean()*100:+.3f}% net_med={sub.net.median()*100:+.3f}%")
print("ANCHOR641_MATCH cluster_first=-0.076% ref / interval_ge10_trading=+0.031% ref; alternatives do not match")

def wk_t(dates,vals):
    wk={}
    for d,v in zip(dates,vals):
        y,w,_=_dt.date.fromisoformat(d).isocalendar(); wk.setdefault((y,w),[]).append(v)
    m=np.array([np.mean(v) for _,v in sorted(wk.items())],dtype=float)
    if len(m)<3 or m.std(ddof=1)==0: return float("nan"),len(m),m
    return float(m.mean()/(m.std(ddof=1)/np.sqrt(len(m)))),len(m),m
def line(lab,sub):
    if len(sub)==0: print(f"{lab} n=0"); return
    t,nw,_=wk_t(sub.date,sub.net.values); te,nwe,_=wk_t(sub.date,sub.excess.values)
    print(f"{lab} n={len(sub)} net@0.25%={(sub.gross.mean()-0.0025)*100:+.3f}% net@0.5%={sub.net.mean()*100:+.3f}% net@1%={(sub.gross.mean()-0.01)*100:+.3f}% net_med={sub.net.median()*100:+.3f}% p10={sub.net.quantile(.1)*100:+.3f}% p90={sub.net.quantile(.9)*100:+.3f}% win={(sub.net>0).mean()*100:.1f}% weekly_t_net={t:+.3f} weeks={nw} bench_mean={sub.bench.mean()*100:+.3f}% excess_mean={sub.excess.mean()*100:+.3f}% excess_med={sub.excess.median()*100:+.3f}% weekly_t_excess_diff={te:+.3f}")
def analyse(name,k):
    sub=dfs[k].sort_values(["t","i"]).reset_index(drop=True)
    print(f"\n== {name} ==")
    line(f"ALL {name}",sub)
    # descriptive pseudo drawdown: compound ISO-week mean net (overlapping holds, not a portfolio NAV)
    _,nw,wm=wk_t(sub.date,sub.net.values); nav=np.cumprod(1+wm); peak=np.maximum.accumulate(nav)
    print(f"WEEKMEAN_PSEUDO {name} weeks={nw} compounded_weekmean_terminal={nav[-1]:.4f}x max_dd={(nav/peak-1).min()*100:+.2f}% (descriptive only, overlapping, not executable NAV)")
    for lab,m in [("SEG2021-23",(sub.year>=2021)&(sub.year<=2023)),("SEG2024-26",sub.year>=2024),("SEG2018-20",sub.year<=2020)]:
        line(f"{lab} {name}",sub[m])
    pos=[]
    for y in range(2018,2027):
        s=sub[sub.year==y]; line(f"YEAR{y} {name}",s)
        if len(s) and s.net.mean()>0: pos.append(y)
    print(f"POSITIVE_NETMEAN_YEARS {name} {pos} count={len(pos)}/9")
    for y0 in range(2018,2025):
        line(f"ROLL3Y{y0}-{y0+2} {name}",sub[(sub.year>=y0)&(sub.year<=y0+2)])

# ---- 656: interval>=10, yearly delete top-5 weeks by week-mean (651 caliber), descriptive only ----
analyse("INTERVAL_GE10",defs["INTERVAL_GE10_trading_days"])
sub=dfs[defs["INTERVAL_GE10_trading_days"]].sort_values(["t","i"]).reset_index(drop=True)
assert len(sub)==2502
def wkkey(d):
    y,w,_=_dt.date.fromisoformat(d).isocalendar(); return f"{y}-W{w:02d}"
sub["wk"]=[wkkey(d) for d in sub.date]
def tstat(x):
    x=np.asarray(x,float)
    if len(x)<3 or x.std(ddof=1)==0: return float("nan")
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))
def summ(lab,d):
    wm=d.groupby("wk").net.mean(); em=d.groupby("wk").excess.mean(); dm=d.groupby("date").net.mean()
    print(f"{lab} n={len(d)} stocks={d.i.nunique()} entry_days={d.date.nunique()} weeks={d.wk.nunique()} "
          f"event_mean_net@0.25%={(d.gross.mean()-0.0025)*100:+.3f}% @0.5%={d.net.mean()*100:+.3f}% @1%={(d.gross.mean()-0.01)*100:+.3f}% "
          f"event_med={d.net.median()*100:+.3f}% p10={d.net.quantile(.1)*100:+.3f}% p90={d.net.quantile(.9)*100:+.3f}% win={(d.net>0).mean()*100:.1f}% "
          f"week_equal_mean={wm.mean()*100:+.3f}% week_med={wm.median()*100:+.3f}% weekly_t={tstat(wm):+.3f} pos_weeks={int((wm>0).sum())}/{len(wm)} "
          f"day_equal_mean={dm.mean()*100:+.3f}% day_t={tstat(dm):+.3f} "
          f"bench_mean={d.bench.mean()*100:+.3f}% excess_event_mean={d.excess.mean()*100:+.3f}% excess_week_equal={em.mean()*100:+.3f}% weekly_t_excess={tstat(em):+.3f}")
    return wm
print("\n== 656 YEARLY EX-TOP5-WEEK (by week mean net@0.5%, within entry year) ==")
for y in range(2018,2027):
    s=sub[sub.year==y].copy()
    wm=summ(f"Y{y}_ALL",s)
    wt=s.groupby("wk").agg(n=("net","size"),mean_net=("net","mean"),sum_net=("net","sum")).reset_index().sort_values("mean_net",ascending=False)
    top=wt.head(5)
    print(f"Y{y}_TOP5 weeks={list(top.wk)} n={int(top.n.sum())} ({top.n.sum()/len(s)*100:.1f}% events) share_event_sum={top.sum_net.sum()/s.net.sum()*100:+.1f}% share_weekmean_sum={top.mean_net.sum()/wm.sum()*100:+.1f}% top_week_means={[round(v*100,3) for v in top.mean_net]}")
    summ(f"Y{y}_EX_TOP5",s[~s.wk.isin(top.wk)])
    # robustness: delete top5 by event-sum
    top2=wt.sort_values("sum_net",ascending=False).head(5)
    print(f"Y{y}_TOP5_BY_EVENTSUM weeks={list(top2.wk)} n={int(top2.n.sum())}")
    summ(f"Y{y}_EX_TOP5_BY_EVENTSUM",s[~s.wk.isin(top2.wk)])
# pooled / segments: delete each year's top5 weeks jointly
keep=np.ones(len(sub),bool)
for y in range(2018,2027):
    s=sub[sub.year==y]
    top=s.groupby("wk").net.mean().nlargest(5).index
    keep &= ~((sub.year==y)&sub.wk.isin(top)).values
print("\n== 656 POOLED (each year own top5 removed) ==")
summ("ALL",sub); summ("ALL_EX_YEARLY_TOP5",sub[keep])
for lab,m in [("SEG2021-23",(sub.year>=2021)&(sub.year<=2023)),("SEG2024-26",sub.year>=2024),("SEG2018-20",sub.year<=2020)]:
    summ(lab,sub[m]); summ(lab+"_EX_YEARLY_TOP5",sub[m.values&keep])
print("\nTRIALS 656: 0 new parameters/filters; interval>=10 and top5-week deletion pre-specified by 641/646/651; yearly table 2018-2026 + top5-by-eventsum robustness are descriptive splits of same 2502 events, not selection rules")
print("NOTE descriptive only; weekly t no HAC/multiple-testing correction, overlapping 10d holds; bench excess approx 635 caliber; no同期随机 control constructed (未核实); survivorship/delisted as inherited 9y panel (未核实). Paper only, no rule/candidate claimed.")
print("DONE")
