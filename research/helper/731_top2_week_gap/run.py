"""711 low-count rest-6 composition after dropping deepest week (706 Q1 ex 2025-W25: 6 weeks all negative, mean -1.964%): per-week n/excess/net/bench/share of rest-6 negative sum, contrast vs all n<=4 8 weeks, judge whether rest deep-negative is still breadth (descriptive only, 0 new parameters; 711 section appended at end). Original pipeline docstring: 706 low-count Q1 deep-negative composition (701 rank-Q1 7 weeks all negative, mean -2.668%): per-week n/excess, drop-deepest-week contrast, breadth vs few weeks (descriptive only, 0 new parameters; 706 section appended at end). Original pipeline docstring: 701 cold positive-week event count vs excess magnitude: 696 positive weeks 11.50 events/week vs same-month negative weeks 5.88/week (full negative weeks 6.10/week); 27-week per-week count vs excess, positive/negative count distribution, judge whether high count is merely a positive-week composition marker (descriptive only, 0 new parameters). Reuses 696/691/686 pipeline verbatim (copied run.py, 701 section appended only). Paper only, no rule, no candidate claim.
Run: python research/helper/711_low_n_rest6/run.py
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
df["sym"]=[syms9[i] for i in df.i]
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



# ---- 671: 2025 residual composition (666 caliber), descriptive only, 0 new parameters ----
# Residual = 2025 interval>=10 events, delete top5 ISO weeks by week-mean net@0.5%, then delete
# top3 entry-date months by event net sum (2025-02/05/04). Split residual months by sign of month
# event-net sum (pos-month vs neg-month); single-stock concentration by event count and net sum.
analyse("INTERVAL_GE10",defs["INTERVAL_GE10_trading_days"])
sub=dfs[defs["INTERVAL_GE10_trading_days"]].sort_values(["t","i"]).reset_index(drop=True)
assert len(sub)==2502
def wkkey(d):
    y,w,_=_dt.date.fromisoformat(d).isocalendar(); return f"{y}-W{w:02d}"
sub["wk"]=[wkkey(d) for d in sub.date]
sub["month"]=sub.date.str[:7]
def tstat(x):
    x=np.asarray(x,float)
    if len(x)<3 or x.std(ddof=1)==0: return float("nan")
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))
def summ(lab,d):
    if len(d)==0:
        print(f"{lab} n=0"); return None
    wm=d.groupby("wk").net.mean(); em=d.groupby("wk").excess.mean(); dm=d.groupby("date").net.mean()
    print(f"{lab} n={len(d)} stocks={d.i.nunique()} entry_days={d.date.nunique()} weeks={d.wk.nunique()} entry={d.date.min()}..{d.date.max()} "
          f"event_mean_net@0.25%={(d.gross.mean()-0.0025)*100:+.3f}% @0.5%={d.net.mean()*100:+.3f}% @1%={(d.gross.mean()-0.01)*100:+.3f}% "
          f"event_med={d.net.median()*100:+.3f}% p10={d.net.quantile(.1)*100:+.3f}% p90={d.net.quantile(.9)*100:+.3f}% win={(d.net>0).mean()*100:.1f}% "
          f"event_sum_net={d.net.sum()*100:+.3f}pp week_equal_mean={wm.mean()*100:+.3f}% week_med={wm.median()*100:+.3f}% weekmean_sum={wm.sum()*100:+.3f}pp weekly_t={tstat(wm):+.3f} pos_weeks={int((wm>0).sum())}/{len(wm)} "
          f"day_equal_mean={dm.mean()*100:+.3f}% day_t={tstat(dm):+.3f} "
          f"bench_mean={d.bench.mean()*100:+.3f}% excess_event_mean={d.excess.mean()*100:+.3f}% excess_week_equal={em.mean()*100:+.3f}% weekly_t_excess={tstat(em):+.3f}")
    return wm

sy=sub[sub.year==2025].copy()
print("\n== 671 ANCHOR REPRO 666 (2025) ==")
summ("Y2025_ALL",sy)
wt=sy.groupby("wk").agg(n=("net","size"),mean_net=("net","mean")).reset_index().sort_values("mean_net",ascending=False)
top5=wt.head(5)
print(f"Y2025_TOP5WEEKS weeks={list(top5.wk)} n={int(top5.n.sum())} week_means={[round(v*100,3) for v in top5.mean_net]}")
resid5=sy[~sy.wk.isin(top5.wk)].copy()
summ("Y2025_EX_TOP5_RESID",resid5)
mr=resid5.groupby("month").agg(n=("net","size"),sum_net=("net","sum"),mean_net=("net","mean")).reset_index().sort_values("sum_net",ascending=False)
for r,row in enumerate(mr.itertuples(),1):
    print(f"Y2025_RESID_MONTH_RANK{r} {row.month} n={int(row.n)} event_sum={row.sum_net*100:+.3f}pp event_mean={row.mean_net*100:+.3f}%")
top3=list(mr.head(3).month)
res=resid5[~resid5.month.isin(top3)].copy()
summ("RESID210",res)
print(f"ANCHOR666_CHECK resid n={len(res)} weeks={res.wk.nunique()} emean={res.net.mean()*100:+.3f}% weekly_t={tstat(res.groupby('wk').net.mean()):+.3f} top3={top3} (666 ref n=210 weeks=30 emean=+0.301% weekly_t=+0.649 top3=['2025-02','2025-05','2025-04'])")
assert len(res)==210 and top3==['2025-02','2025-05','2025-04']

print("\n== 671 RESID MONTH TABLE (by entry month, net@0.5%) ==")
mg=res.groupby("month").agg(n=("net","size"),stocks=("i","nunique"),sum_net=("net","sum"),mean_net=("net","mean"),
                            med_net=("net","median"),win=("net",lambda x:(x>0).mean()),
                            bench=("bench","mean"),exc=("excess","mean")).reset_index().sort_values("sum_net",ascending=False)
for row in mg.itertuples():
    print(f"MONTH {row.month} sign={'POS' if row.sum_net>0 else 'NEG'} n={int(row.n)} ({row.n/len(res)*100:.1f}% resid) stocks={int(row.stocks)} "
          f"event_sum={row.sum_net*100:+.3f}pp share_resid_sum={row.sum_net/res.net.sum()*100:+.1f}% event_mean={row.mean_net*100:+.3f}% "
          f"event_med={row.med_net*100:+.3f}% win={row.win*100:.1f}% bench_mean={row.bench*100:+.3f}% excess_mean={row.exc*100:+.3f}%")
pos_months=list(mg[mg.sum_net>0].month); neg_months=list(mg[mg.sum_net<=0].month)
print(f"MONTH_SIGNS pos_months={pos_months} count={len(pos_months)} neg_months={neg_months} count={len(neg_months)} months_present={res.month.nunique()}")
posm=res[res.month.isin(pos_months)].copy(); negm=res[res.month.isin(neg_months)].copy()
summ("POS_MONTH_EVENTS",posm)
summ("NEG_MONTH_EVENTS",negm)
print(f"POSNEG_SPLIT pos_n={len(posm)} ({len(posm)/len(res)*100:.1f}%) pos_sum={posm.net.sum()*100:+.3f}pp pos_mean={posm.net.mean()*100:+.3f}% "
      f"neg_n={len(negm)} ({len(negm)/len(res)*100:.1f}%) neg_sum={negm.net.sum()*100:+.3f}pp neg_mean={negm.net.mean()*100:+.3f}% "
      f"resid_sum={res.net.sum()*100:+.3f}pp resid_mean={res.net.mean()*100:+.3f}% pos_sum_share_resid={posm.net.sum()/res.net.sum()*100:+.1f}% neg_sum_share_resid={negm.net.sum()/res.net.sum()*100:+.1f}%")
# event-level sign split (supplementary, distinct from month sign)
summ("POS_EVENT_NET_GT0",res[res.net>0])
summ("NEG_EVENT_NET_LE0",res[res.net<=0])

print("\n== 671 SINGLE-STOCK CONCENTRATION (resid210) ==")
def stock_table(d,lab):
    g=d.groupby(["i","sym"]).agg(n=("net","size"),sum_net=("net","sum"),mean_net=("net","mean"),
                                 months=("month","nunique")).reset_index()
    pos_sum=d.loc[d.net>0,"net"].sum(); tot=d.net.sum()
    print(f"{lab} stocks={len(g)} events={len(d)} events_per_stock_mean={len(d)/len(g):.3f} max_events_one_stock={int(g.n.max())} "
          f"stocks_n1={int((g.n==1).sum())} stocks_n2={int((g.n==2).sum())} stocks_n_ge3={int((g.n>=3).sum())} "
          f"count_HHI={float(((g.n/len(d))**2).sum()):.4f} eff_stocks_by_count={1/float(((g.n/len(d))**2).sum()):.1f}")
    by_sum=g.sort_values("sum_net",ascending=False)
    for r,row in enumerate(by_sum.head(10).itertuples(),1):
        print(f"{lab}_TOPSUM{r} sym={row.sym} n={int(row.n)} months={int(row.months)} sum_net={row.sum_net*100:+.3f}pp "
              f"share_resid_sum={row.sum_net/tot*100:+.1f}% share_pos_event_sum={row.sum_net/pos_sum*100:+.1f}% mean_net={row.mean_net*100:+.3f}%")
    for k in (1,3,5,10):
        top=by_sum.head(k)
        print(f"{lab}_TOP{k}_BYSUM stocks={k} n={int(top.n.sum())} ({top.n.sum()/len(d)*100:.1f}% events) sum_net={top.sum_net.sum()*100:+.3f}pp "
              f"share_resid_sum={top.sum_net.sum()/tot*100:+.1f}% share_pos_event_sum={top.sum_net.sum()/pos_sum*100:+.1f}%")
    by_cnt=g.sort_values(["n","sum_net"],ascending=False)
    for r,row in enumerate(by_cnt.head(5).itertuples(),1):
        print(f"{lab}_TOPCOUNT{r} sym={row.sym} n={int(row.n)} months={int(row.months)} sum_net={row.sum_net*100:+.3f}pp mean_net={row.mean_net*100:+.3f}%")
    bot=g.sort_values("sum_net")
    for r,row in enumerate(bot.head(5).itertuples(),1):
        print(f"{lab}_BOTSUM{r} sym={row.sym} n={int(row.n)} sum_net={row.sum_net*100:+.3f}pp share_resid_sum={row.sum_net/tot*100:+.1f}% mean_net={row.mean_net*100:+.3f}%")
    return g
g=stock_table(res,"RESID")
gp=stock_table(posm,"POSMONTH")
gn=stock_table(negm,"NEGMONTH")
# largest single events
ev=res.sort_values("net",ascending=False)
for r,row in enumerate(ev.head(5).itertuples(),1):
    print(f"RESID_TOPEVENT{r} sym={row.sym} date={row.date} month={row.month} net={row.net*100:+.3f}% share_resid_sum={row.net/res.net.sum()*100:+.1f}%")
for r,row in enumerate(ev.tail(5).iloc[::-1].itertuples(),1):
    print(f"RESID_BOTEVENT{r} sym={row.sym} date={row.date} month={row.month} net={row.net*100:+.3f}% share_resid_sum={row.net/res.net.sum()*100:+.1f}%")
# leave-out sensitivity (descriptive only): drop top-k stocks by sum / top-k events
by_sum=g.sort_values("sum_net",ascending=False)
for k in (1,3,5):
    drop=set(by_sum.head(k).i); d=res[~res.i.isin(drop)]
    print(f"LEAVEOUT_TOP{k}_STOCK_BYSUM dropped_syms={list(by_sum.head(k).sym)} n={len(d)} event_sum={d.net.sum()*100:+.3f}pp event_mean={d.net.mean()*100:+.3f}% weekly_t={tstat(d.groupby('wk').net.mean()):+.3f} weeks={d.wk.nunique()}")
for k in (1,3,5,10):
    d=res.drop(ev.head(k).index)
    print(f"LEAVEOUT_TOP{k}_EVENT n={len(d)} event_sum={d.net.sum()*100:+.3f}pp event_mean={d.net.mean()*100:+.3f}% weekly_t={tstat(d.groupby('wk').net.mean()):+.3f} weeks={d.wk.nunique()}")
# month leave-out: drop best remaining month
best_month=mg.iloc[0].month; d=res[res.month!=best_month]
print(f"LEAVEOUT_BEST_RESID_MONTH month={best_month} n={len(d)} event_sum={d.net.sum()*100:+.3f}pp event_mean={d.net.mean()*100:+.3f}% weekly_t={tstat(d.groupby('wk').net.mean()):+.3f} weeks={d.wk.nunique()}")
# within pos-months: top stock share of pos-month sum
print(f"POSMONTH_TOP1_SHARE top1_sum={gp.sort_values('sum_net',ascending=False).iloc[0].sum_net*100:+.3f}pp posmonth_sum={posm.net.sum()*100:+.3f}pp share={gp.sort_values('sum_net',ascending=False).iloc[0].sum_net/posm.net.sum()*100:+.1f}%")


print("\n== 676 EX-TOP1 (resid210 minus sz002871 single event) ==")
print(f"FUNNEL original_events=7923 dedup_interval_ge10=2502 y2025=358 ex_top5weeks=325 ex_top3months_resid210=210 ex_top1_event=209 trials_new_params=0")
top1=res.loc[res.net.idxmax()]
print(f"TOP1_EVENT sym={top1.sym} date={top1.date} month={top1.month} wk={top1.wk} net={top1.net*100:+.3f}% gross={top1.gross*100:+.3f}% bench={top1.bench*100:+.3f}% excess={top1.excess*100:+.3f}%")
assert top1.sym=="sz002871" and abs(top1.net*100-68.401)<0.001
ex=res.drop(top1.name).copy()
assert len(ex)==209
# anchor check vs 671
print(f"ANCHOR671_CHECK resid210 n={len(res)} sum={res.net.sum()*100:+.3f}pp mean={res.net.mean()*100:+.3f}% top1={top1.sym} {top1.net*100:+.3f}% ex209 n={len(ex)} sum={ex.net.sum()*100:+.3f}pp mean={ex.net.mean()*100:+.3f}% weekly_t={tstat(ex.groupby('wk').net.mean()):+.3f} (671 ref resid210 sum=+63.118pp mean=+0.301%; top1 +68.401%; ex209 sum=-5.283pp mean=-0.025% weekly_t=+0.283)")
summ("EX_TOP1_209",ex)
summ("RESID210_REF",res)
# monthly table ex-top1 (chronological + ranked sign)
print("\n== 676 EX209 MONTH TABLE chronological (net@0.5%) ==")
mgx=ex.groupby("month").agg(n=("net","size"),stocks=("i","nunique"),sum_net=("net","sum"),mean_net=("net","mean"),
                            med_net=("net","median"),win=("net",lambda x:(x>0).mean()),
                            bench=("bench","mean"),exc=("excess","mean"),weeks=("wk","nunique")).reset_index().sort_values("month")
for row in mgx.itertuples():
    print(f"EX_MONTH {row.month} sign={'POS' if row.sum_net>0 else 'NEG'} n={int(row.n)} ({row.n/len(ex)*100:.1f}% ex209) stocks={int(row.stocks)} weeks={int(row.weeks)} "
          f"event_sum={row.sum_net*100:+.3f}pp event_mean={row.mean_net*100:+.3f}% event_med={row.med_net*100:+.3f}% win={row.win*100:.1f}% "
          f"bench_mean={row.bench*100:+.3f}% excess_mean={row.exc*100:+.3f}% net@0.25%={(row.mean_net+0.0025)*100:+.3f}% net@1%={(row.mean_net-0.005)*100:+.3f}%")
pos_mx=list(mgx[mgx.sum_net>0].month); neg_mx=list(mgx[mgx.sum_net<=0].month)
print(f"EX_MONTH_SIGNS pos_months={pos_mx} count={len(pos_mx)}/9 neg_months={neg_mx} count={len(neg_mx)}/9")
summ("EX_POS_MONTH_EVENTS_resigned",ex[ex.month.isin(pos_mx)])
summ("EX_NEG_MONTH_EVENTS_resigned",ex[ex.month.isin(neg_mx)])
print(f"EX_POSNEG_SPLIT pos_n={int(mgx[mgx.sum_net>0].n.sum())} pos_sum={mgx[mgx.sum_net>0].sum_net.sum()*100:+.3f}pp neg_n={int(mgx[mgx.sum_net<=0].n.sum())} neg_sum={mgx[mgx.sum_net<=0].sum_net.sum()*100:+.3f}pp ex_sum={ex.net.sum()*100:+.3f}pp")
# original 671 pos/neg month membership, ex-top1 (2025-08 stays in original pos group)
summ("EX_ORIG_POS_MONTH_EVENTS",ex[ex.month.isin(pos_months)])
summ("EX_ORIG_NEG_MONTH_EVENTS",ex[ex.month.isin(neg_months)])
# 2025-08 before/after
summ("MONTH2025-08_BEFORE",res[res.month=="2025-08"])
summ("MONTH2025-08_AFTER_EX_TOP1",ex[ex.month=="2025-08"])
# weekly table ex
print("\n== 676 EX209 WEEK TABLE (ISO week, net@0.5%) ==")
wg=ex.groupby("wk").agg(n=("net","size"),mean_net=("net","mean"),sum_net=("net","sum"),bench=("bench","mean"),exc=("excess","mean")).reset_index().sort_values("wk")
for row in wg.itertuples():
    print(f"EX_WEEK {row.wk} n={int(row.n)} week_mean={row.mean_net*100:+.3f}% event_sum={row.sum_net*100:+.3f}pp bench_mean={row.bench*100:+.3f}% excess_mean={row.exc*100:+.3f}% sign={'POS' if row.mean_net>0 else 'NEG'}")
wmx=wg.mean_net; emx=wg.exc
print(f"EX_WEEKS weeks={len(wg)} pos_weeks={int((wmx>0).sum())}/{len(wg)} ({(wmx>0).mean()*100:.1f}%) week_equal_mean={wmx.mean()*100:+.3f}% week_med={wmx.median()*100:+.3f}% weekly_t={tstat(wmx):+.3f} "
      f"pos_weekmean_sum={wmx[wmx>0].sum()*100:+.3f}pp neg_weekmean_sum={wmx[wmx<=0].sum()*100:+.3f}pp weekmean_sum={wmx.sum()*100:+.3f}pp "
      f"excess_week_equal={emx.mean()*100:+.3f}% pos_excess_weeks={int((emx>0).sum())}/{len(wg)} weekly_t_excess={tstat(emx):+.3f}")
# compare weeks before
wgr=res.groupby("wk").net.mean()
print(f"RESID210_WEEKS weeks={len(wgr)} pos_weeks={int((wgr>0).sum())}/{len(wgr)} week_equal_mean={wgr.mean()*100:+.3f}% weekly_t={tstat(wgr):+.3f}")
# halves / quarters (calendar, descriptive)
ex["half"]=np.where(ex.month<="2025-06","2025H1","2025H2")
summ("EX_2025H1_months_le06",ex[ex.half=="2025H1"])
summ("EX_2025H2_months_ge07",ex[ex.half=="2025H2"])
for q,ms in [("Q1",["2025-01","2025-03"]),("Q2",["2025-06"]),("Q3",["2025-07","2025-08","2025-09"]),("Q4",["2025-10","2025-11","2025-12"])]:
    summ(f"EX_{q}_residmonths",ex[ex.month.isin(ms)])
# event sign + stock breadth ex
summ("EX_POS_EVENT_NET_GT0",ex[ex.net>0])
summ("EX_NEG_EVENT_NET_LE0",ex[ex.net<=0])
gx=stock_table(ex,"EX209")
evx=ex.sort_values("net",ascending=False)
for r,row in enumerate(evx.head(5).itertuples(),1):
    print(f"EX_TOPEVENT{r} sym={row.sym} date={row.date} month={row.month} net={row.net*100:+.3f}%")
for r,row in enumerate(evx.tail(5).iloc[::-1].itertuples(),1):
    print(f"EX_BOTEVENT{r} sym={row.sym} date={row.date} month={row.month} net={row.net*100:+.3f}%")
# further leave-out from ex209 (descriptive robustness of any positive body)
for k in (1,3,5,10):
    d=ex.drop(evx.head(k).index)
    print(f"EX_LEAVEOUT_NEXT_TOP{k}_EVENT n={len(d)} event_sum={d.net.sum()*100:+.3f}pp event_mean={d.net.mean()*100:+.3f}% weekly_t={tstat(d.groupby('wk').net.mean()):+.3f} weeks={d.wk.nunique()} pos_weeks={int((d.groupby('wk').net.mean()>0).sum())}/{d.wk.nunique()}")
# excess breadth
print(f"EX_EXCESS excess_event_mean={ex.excess.mean()*100:+.3f}% excess_med={ex.excess.median()*100:+.3f}% excess_pos_share={(ex.excess>0).mean()*100:.1f}% bench_mean={ex.bench.mean()*100:+.3f}% bench_med={ex.bench.median()*100:+.3f}%")
print(f"EX_MONTH_EXCESS_POS months_excess_pos={list(mgx[mgx.exc>0].month)} count={int((mgx.exc>0).sum())}/9")
# positive-body judgement inputs (all descriptive, no threshold rule invented: report signs jointly)
print(f"POSITIVE_BODY_INPUTS event_mean@0.5%={ex.net.mean()*100:+.3f}% event_mean@0.25%={(ex.gross.mean()-0.0025)*100:+.3f}% event_mean@1%={(ex.gross.mean()-0.01)*100:+.3f}% "
      f"event_med={ex.net.median()*100:+.3f}% win={(ex.net>0).mean()*100:.1f}% week_equal_mean={wmx.mean()*100:+.3f}% pos_weeks={int((wmx>0).sum())}/{len(wg)} weekly_t={tstat(wmx):+.3f} "
      f"excess_mean={ex.excess.mean()*100:+.3f}% weekly_t_excess={tstat(emx):+.3f} pos_months_resigned={len(pos_mx)}/9 pos_month_events={int(mgx[mgx.sum_net>0].n.sum())}/{len(ex)} "
      f"day_equal_mean={ex.groupby('date').net.mean().mean()*100:+.3f}% day_t={tstat(ex.groupby('date').net.mean()):+.3f}")

print("\n== 671 BACKGROUND POOLED/SEGMENTS (interval>=10, un-deleted) ==")
summ("ALL",sub)
for lab,m in [("SEG2021-23",(sub.year>=2021)&(sub.year<=2023)),("SEG2024-26",sub.year>=2024),("SEG2018-20",sub.year<=2020)]:
    summ(lab,sub[m])
_,nw,wm=wk_t(sub.date,sub.net.values); nav=np.cumprod(1+wm); peak=np.maximum.accumulate(nav)
print(f"WEEKMEAN_PSEUDO ALL weeks={nw} compounded_weekmean_terminal={nav[-1]:.4f}x max_dd={(nav/peak-1).min()*100:+.2f}% (descriptive only, overlapping, not executable NAV)")
print("\nTRIALS 676: 0 new parameters/filters; ex-top1 is the single pre-specified deletion of 671 top event sz002871; monthly/weekly/excess splits descriptive only, not selection rules")
print("TRIALS 671 (inherited): 0 new parameters/filters; construction/dedup/top5-week/top3-month deletion pre-specified by 641/651/656/661/666; pos/neg month sign, stock aggregation and leave-out are descriptive splits of same 210 events, not selection rules")
print("NOTE descriptive only; month sign by event-net sum within residual (post-hoc); share of resid sum inflated because resid sum is small (+63.118pp) vs gross pos/neg sums, judge with absolute pp; weekly t no HAC/multiple-testing correction, overlapping 10d holds; bench excess approx 635 caliber (lvl t->t+10, ignores exit deferral); no同期随机 control constructed (未核实); survivorship/delisted as inherited 9y panel (未核实). Paper only, no rule/candidate claimed.")
print("DONE")


# ---- 681: ex-top1 209 excess weekly distribution/concentration (676 caliber), descriptive only, 0 new parameters ----
# Week excess = ISO-week mean of event excess (net@0.5% - bench, 635 approx caliber inherited).
# No threshold/bin/filter invented: sign split, quantiles, ranked cumulative shares, leave-out worst/best weeks.
print("\n== 681 EX209 EXCESS WEEKLY DISTRIBUTION (ISO week mean excess, net@0.5%-bench) ==")
print(f"FUNNEL681 original_events=7923 dedup_interval_ge10=2502 y2025=358 ex_top5weeks=325 ex_top3months_resid210=210 ex_top1_event=209 weeks=30 trials_new_params=0")
wg681=(ex.groupby("wk").agg(n=("net","size"),stocks=("i","nunique"),entry_days=("date","nunique"),
        first_date=("date","min"),last_date=("date","max"),
        mean_net=("net","mean"),bench=("bench","mean"),exc=("excess","mean"),
        exc_sum=("excess","sum"),exc_med=("excess","median"),
        exc_pos=("excess",lambda x:(x>0).mean()))
       .reset_index().sort_values("wk").reset_index(drop=True))
assert len(wg681)==30 and int(wg681.n.sum())==209 and int((wg681.exc>0).sum())==9
for row in wg681.itertuples():
    print(f"EXCESS_WEEK {row.wk} {row.first_date}..{row.last_date} n={int(row.n)} stocks={int(row.stocks)} entry_days={int(row.entry_days)} "
          f"week_net={row.mean_net*100:+.3f}% bench={row.bench*100:+.3f}% week_excess={row.exc*100:+.3f}% exc_event_sum={row.exc_sum*100:+.3f}pp "
          f"exc_med={row.exc_med*100:+.3f}% exc_pos_share={row.exc_pos*100:.1f}% sign={'POS' if row.exc>0 else 'NEG'}")
e681=wg681.exc.values
pos681=wg681[wg681.exc>0].copy(); neg681=wg681[wg681.exc<=0].copy()
pos_sum681=float(pos681.exc.sum()); neg_sum681=float(neg681.exc.sum()); tot681=float(wg681.exc.sum()); abs681=float(wg681.exc.abs().sum())
qs681={q:float(np.quantile(e681,q)) for q in (0.0,0.1,0.25,0.5,0.75,0.9,1.0)}
print(f"EXCESS_DIST weeks=30 pos_weeks={len(pos681)}/30 ({len(pos681)/30*100:.1f}%) neg_weeks={len(neg681)}/30 ({len(neg681)/30*100:.1f}%) "
      f"week_equal_mean={e681.mean()*100:+.3f}% week_sd={e681.std(ddof=1)*100:.3f}% weekly_t={tstat(e681):+.3f} "
      f"min={qs681[0.0]*100:+.3f}% p10={qs681[0.1]*100:+.3f}% p25={qs681[0.25]*100:+.3f}% med={qs681[0.5]*100:+.3f}% "
      f"p75={qs681[0.75]*100:+.3f}% p90={qs681[0.9]*100:+.3f}% max={qs681[1.0]*100:+.3f}% "
      f"pos_week_excess_sum={pos_sum681*100:+.3f}pp neg_week_excess_sum={neg_sum681*100:+.3f}pp total_week_excess_sum={tot681*100:+.3f}pp "
      f"abs_week_excess_sum={abs681*100:.3f}pp pos_share_abs={pos_sum681/abs681*100:.1f}% neg_share_abs={abs(neg_sum681)/abs681*100:.1f}% "
      f"pos_week_mean={pos681.exc.mean()*100:+.3f}% pos_week_med={pos681.exc.median()*100:+.3f}% "
      f"neg_week_mean={neg681.exc.mean()*100:+.3f}% neg_week_med={neg681.exc.median()*100:+.3f}%")
print(f"EXCESS_EVENT_VS_WEEK event_excess_mean={ex.excess.mean()*100:+.3f}% event_excess_med={ex.excess.median()*100:+.3f}% "
      f"event_excess_pos={int((ex.excess>0).sum())}/{len(ex)} ({(ex.excess>0).mean()*100:.1f}%) event_excess_sum={ex.excess.sum()*100:+.3f}pp "
      f"week_equal_excess={e681.mean()*100:+.3f}% bench_event_mean={ex.bench.mean()*100:+.3f}% net_event_mean@0.5%={ex.net.mean()*100:+.3f}%")
# events inside pos/neg excess weeks
for lab681,d681 in [("POS_EXCESS_WEEKS_EVENTS",ex[ex.wk.isin(pos681.wk)]),("NEG_EXCESS_WEEKS_EVENTS",ex[ex.wk.isin(neg681.wk)])]:
    print(f"{lab681} weeks={d681.wk.nunique()} n={len(d681)} ({len(d681)/len(ex)*100:.1f}% events) stocks={d681.i.nunique()} entry_days={d681.date.nunique()} "
          f"event_net_mean={d681.net.mean()*100:+.3f}% bench_mean={d681.bench.mean()*100:+.3f}% excess_mean={d681.excess.mean()*100:+.3f}% "
          f"excess_med={d681.excess.median()*100:+.3f}% excess_pos_share={(d681.excess>0).mean()*100:.1f}% excess_sum={d681.excess.sum()*100:+.3f}pp win_net={(d681.net>0).mean()*100:.1f}%")
# ranked concentration: largest positive weeks / most negative weeks, cumulative shares
rank_pos681=pos681.sort_values("exc",ascending=False).reset_index(drop=True)
rank_neg681=neg681.sort_values("exc").reset_index(drop=True)
cum=0.0
for r681,row in enumerate(rank_pos681.itertuples(),1):
    cum+=float(row.exc)
    print(f"POS_EXCESS_RANK{r681} {row.wk} n={int(row.n)} week_excess={row.exc*100:+.3f}% share_pos_sum={row.exc/pos_sum681*100:.1f}% cum_share_pos_sum={cum/pos_sum681*100:.1f}% cum_share_abs={cum/abs681*100:.1f}% week_net={row.mean_net*100:+.3f}% bench={row.bench*100:+.3f}%")
cum=0.0
for r681,row in enumerate(rank_neg681.itertuples(),1):
    cum+=abs(float(row.exc))
    print(f"NEG_EXCESS_RANK{r681} {row.wk} n={int(row.n)} week_excess={row.exc*100:+.3f}% share_neg_abs={abs(row.exc)/abs(neg_sum681)*100:.1f}% cum_share_neg_abs={cum/abs(neg_sum681)*100:.1f}% cum_share_abs={cum/abs681*100:.1f}% week_net={row.mean_net*100:+.3f}% bench={row.bench*100:+.3f}%")
for k681 in (1,2,3,5,9):
    top681=rank_pos681.head(k681)
    print(f"POS_TOP{k681}_CONC weeks={list(top681.wk)} n={int(top681.n.sum())} excess_sum={top681.exc.sum()*100:+.3f}pp share_pos_sum={top681.exc.sum()/pos_sum681*100:.1f}% share_abs={top681.exc.sum()/abs681*100:.1f}%")
for k681 in (1,2,3,5,10,15,21):
    bot681=rank_neg681.head(k681)
    print(f"NEG_BOT{k681}_CONC weeks={list(bot681.wk)} n={int(bot681.n.sum())} excess_sum={bot681.exc.sum()*100:+.3f}pp share_neg_abs={abs(bot681.exc.sum())/abs(neg_sum681)*100:.1f}% share_abs={abs(bot681.exc.sum())/abs681*100:.1f}%")
# HHI-style concentration of absolute week excess (descriptive)
shares681=np.abs(e681)/abs681
print(f"EXCESS_ABS_HHI hhi={float((shares681**2).sum()):.4f} eff_weeks_by_abs={1/float((shares681**2).sum()):.1f}/30 "
      f"pos_hhi_within_pos={float(((pos681.exc/pos_sum681)**2).sum()):.4f} eff_pos_weeks={1/float(((pos681.exc/pos_sum681)**2).sum()):.1f}/{len(pos681)} "
      f"neg_hhi_within_neg={float(((neg681.exc.abs()/abs(neg_sum681))**2).sum()):.4f} eff_neg_weeks={1/float(((neg681.exc.abs()/abs(neg_sum681))**2).sum()):.1f}/{len(neg681)}")
# leave-out worst/best weeks: does negative excess survive removing few worst weeks?
for k681 in (1,2,3,5,10):
    drop681=set(rank_neg681.head(k681).wk); rest681=wg681[~wg681.wk.isin(drop681)]
    print(f"LEAVEOUT_WORST{k681}_EXCESS_WEEKS dropped={sorted(drop681)} weeks_left={len(rest681)} pos_weeks={int((rest681.exc>0).sum())}/{len(rest681)} "
          f"week_equal_excess={rest681.exc.mean()*100:+.3f}% week_med={rest681.exc.median()*100:+.3f}% weekly_t={tstat(rest681.exc):+.3f} total_week_excess_sum={rest681.exc.sum()*100:+.3f}pp")
for k681 in (1,2,3,5):
    drop681=set(rank_pos681.head(k681).wk); rest681=wg681[~wg681.wk.isin(drop681)]
    print(f"LEAVEOUT_BEST{k681}_EXCESS_WEEKS dropped={sorted(drop681)} weeks_left={len(rest681)} pos_weeks={int((rest681.exc>0).sum())}/{len(rest681)} "
          f"week_equal_excess={rest681.exc.mean()*100:+.3f}% week_med={rest681.exc.median()*100:+.3f}% weekly_t={tstat(rest681.exc):+.3f} total_week_excess_sum={rest681.exc.sum()*100:+.3f}pp")
# cross-tab net sign vs excess sign by week
for netlab681,netmask681 in [("NET_POS",wg681.mean_net>0),("NET_NEG",wg681.mean_net<=0)]:
    for exclab681,excmask681 in [("EXC_POS",wg681.exc>0),("EXC_NEG",wg681.exc<=0)]:
        cell681=wg681[netmask681&excmask681]
        print(f"CROSSTAB {netlab681}_{exclab681} weeks={len(cell681)}/30 n={int(cell681.n.sum()) if len(cell681) else 0} weeks_list={list(cell681.wk)} "
              f"mean_week_net={cell681.mean_net.mean()*100:+.3f}% mean_bench={cell681.bench.mean()*100:+.3f}% mean_week_excess={cell681.exc.mean()*100:+.3f}%" if len(cell681) else f"CROSSTAB {netlab681}_{exclab681} weeks=0/30 n=0")
# chronological breadth: first/second half of the 30 weeks, sign runs, transitions
for lab681,part681 in [("FIRST15_WEEKS",wg681.head(15)),("LAST15_WEEKS",wg681.tail(15))]:
    print(f"{lab681} {part681.wk.iloc[0]}..{part681.wk.iloc[-1]} n={int(part681.n.sum())} pos_excess_weeks={int((part681.exc>0).sum())}/{len(part681)} "
          f"week_equal_excess={part681.exc.mean()*100:+.3f}% week_med={part681.exc.median()*100:+.3f}% weekly_t={tstat(part681.exc):+.3f} excess_sum={part681.exc.sum()*100:+.3f}pp")
signs681=[1 if v>0 else -1 for v in e681]
runs681=[]; cur681=signs681[0]; ln681=1
for s681 in signs681[1:]:
    if s681==cur681: ln681+=1
    else: runs681.append((cur681,ln681)); cur681=s681; ln681=1
runs681.append((cur681,ln681))
print(f"EXCESS_SIGN_RUNS chronological={[('POS' if s>0 else 'NEG',l) for s,l in runs681]} transitions={len(runs681)-1} "
      f"longest_pos_run={max([l for s,l in runs681 if s>0],default=0)} longest_neg_run={max([l for s,l in runs681 if s<0],default=0)}")
# months represented among pos/neg excess-week events (event month, weeks may span months)
for lab681,d681 in [("POS_WEEK_EVENT_MONTHS",ex[ex.wk.isin(pos681.wk)]),("NEG_WEEK_EVENT_MONTHS",ex[ex.wk.isin(neg681.wk)])]:
    mm681=d681.groupby("month").size()
    print(f"{lab681} months={list(mm681.index)} count={len(mm681)}/9 n_by_month={ {k:int(v) for k,v in mm681.items()} }")
# halves by entry month (676 definition) excess weeks
for lab681,d681 in [("H1_MONTHS_LE06",ex[ex.month<='2025-06']),("H2_MONTHS_GE07",ex[ex.month>='2025-07'])]:
    w681=d681.groupby("wk").excess.mean()
    print(f"EXCESS_{lab681} n={len(d681)} weeks={len(w681)} pos_excess_weeks={int((w681>0).sum())}/{len(w681)} week_equal_excess={w681.mean()*100:+.3f}% weekly_t={tstat(w681):+.3f} event_excess_mean={d681.excess.mean()*100:+.3f}%")
print(f"BREADTH_INPUTS pos_excess_weeks={len(pos681)}/30 neg_excess_weeks={len(neg681)}/30 week_equal_excess={e681.mean()*100:+.3f}% week_med_excess={qs681[0.5]*100:+.3f}% "
      f"p25={qs681[0.25]*100:+.3f}% p75={qs681[0.75]*100:+.3f}% neg_sum={neg_sum681*100:+.3f}pp pos_sum={pos_sum681*100:+.3f}pp "
      f"worst1_share_neg_abs={abs(rank_neg681.iloc[0].exc)/abs(neg_sum681)*100:.1f}% worst3_share_neg_abs={abs(rank_neg681.head(3).exc.sum())/abs(neg_sum681)*100:.1f}% "
      f"worst5_share_neg_abs={abs(rank_neg681.head(5).exc.sum())/abs(neg_sum681)*100:.1f}% best1_share_pos={rank_pos681.iloc[0].exc/pos_sum681*100:.1f}% "
      f"best3_share_pos={rank_pos681.head(3).exc.sum()/pos_sum681*100:.1f}% eff_neg_weeks={1/float(((neg681.exc.abs()/abs(neg_sum681))**2).sum()):.1f}/{len(neg681)} "
      f"eff_pos_weeks={1/float(((pos681.exc/pos_sum681)**2).sum()):.1f}/{len(pos681)}")
print("TRIALS 681: 0 new parameters/filters/thresholds; week-excess sign/quantiles/ranked shares/leave-out are descriptive splits of same 209 events/30 weeks inherited from 676, not selection rules")
print("NOTE681 descriptive only; bench excess approx 635 caliber (lvl t->t+10, ignores exit deferral); weekly t no HAC/multiple-testing correction, overlapping 10d holds; week sign post-hoc; no同期随机 control constructed (未核实); survivorship/delisted as inherited 9y panel (未核实). Paper only, no rule/candidate claimed.")
print("DONE681")


# ---- 686: ex best-3 positive excess weeks, remaining 27 weeks (681 caliber), descriptive only, 0 new parameters ----
# Best3 pre-specified by 681: top-3 positive week-excess weeks (2025-W23/W39/W40, 89.0% of pos sum).
# Remove those weeks entirely (weeks+their events); describe remaining 27-week excess distribution,
# remaining positive-week composition, and whether negative side breadth is unchanged. No new scan.
print("\n== 686 EX BEST3 POSITIVE EXCESS WEEKS, REMAINING 27 WEEKS ==")
best3_686=list(rank_pos681.head(3).wk)
print(f"FUNNEL686 original_events=7923 dedup_interval_ge10=2502 y2025=358 ex_top5weeks=325 ex_top3months_resid210=210 ex_top1_event=209 weeks30 ex_best3_pos_excess_weeks={best3_686} weeks_left=27 trials_new_params=0")
print(f"ANCHOR681_CHECK best3={best3_686} best3_excess_sum={rank_pos681.head(3).exc.sum()*100:+.3f}pp share_pos_sum={rank_pos681.head(3).exc.sum()/pos_sum681*100:.1f}% pos_sum={pos_sum681*100:+.3f}pp neg_sum={neg_sum681*100:+.3f}pp pos_weeks=9/30 neg_weeks=21/30 week_equal_excess={e681.mean()*100:+.3f}% weekly_t_excess={tstat(e681):+.3f} (681 ref share=89.0% pos_sum=+21.663pp neg_sum=-40.653pp week_equal=-0.633% t=-1.148)")
assert best3_686==['2025-W23','2025-W39','2025-W40']
rem_wg=wg681[~wg681.wk.isin(best3_686)].copy().reset_index(drop=True)
rem_ex=ex[~ex.wk.isin(best3_686)].copy()
drop_ex=ex[ex.wk.isin(best3_686)].copy()
assert len(rem_wg)==27 and len(rem_ex)==197 and len(drop_ex)==12
summ("EX_BEST3_REM197",rem_ex)
summ("BEST3_DROPPED12",drop_ex)
for row in rem_wg.itertuples():
    print(f"REM_WEEK {row.wk} {row.first_date}..{row.last_date} n={int(row.n)} week_net={row.mean_net*100:+.3f}% bench={row.bench*100:+.3f}% week_excess={row.exc*100:+.3f}% sign={'POS' if row.exc>0 else 'NEG'}")
e686=rem_wg.exc.values
pos686=rem_wg[rem_wg.exc>0].copy(); neg686=rem_wg[rem_wg.exc<=0].copy()
pos_sum686=float(pos686.exc.sum()); neg_sum686=float(neg686.exc.sum()); tot686=float(rem_wg.exc.sum()); abs686=float(rem_wg.exc.abs().sum())
qs686={q:float(np.quantile(e686,q)) for q in (0.0,0.1,0.25,0.5,0.75,0.9,1.0)}
print(f"REM_EXCESS_DIST weeks=27 pos_weeks={len(pos686)}/27 ({len(pos686)/27*100:.1f}%) neg_weeks={len(neg686)}/27 ({len(neg686)/27*100:.1f}%) "
      f"week_equal_mean={e686.mean()*100:+.3f}% week_sd={e686.std(ddof=1)*100:.3f}% weekly_t={tstat(e686):+.3f} "
      f"min={qs686[0.0]*100:+.3f}% p10={qs686[0.1]*100:+.3f}% p25={qs686[0.25]*100:+.3f}% med={qs686[0.5]*100:+.3f}% "
      f"p75={qs686[0.75]*100:+.3f}% p90={qs686[0.9]*100:+.3f}% max={qs686[1.0]*100:+.3f}% "
      f"pos_week_excess_sum={pos_sum686*100:+.3f}pp neg_week_excess_sum={neg_sum686*100:+.3f}pp total_week_excess_sum={tot686*100:+.3f}pp "
      f"abs_week_excess_sum={abs686*100:.3f}pp pos_share_abs={pos_sum686/abs686*100:.1f}% neg_share_abs={abs(neg_sum686)/abs686*100:.1f}% "
      f"pos_week_mean={pos686.exc.mean()*100:+.3f}% pos_week_med={pos686.exc.median()*100:+.3f}% "
      f"neg_week_mean={neg686.exc.mean()*100:+.3f}% neg_week_med={neg686.exc.median()*100:+.3f}%")
print(f"REM_EXCESS_EVENT_VS_WEEK event_excess_mean={rem_ex.excess.mean()*100:+.3f}% event_excess_med={rem_ex.excess.median()*100:+.3f}% "
      f"event_excess_pos={int((rem_ex.excess>0).sum())}/{len(rem_ex)} ({(rem_ex.excess>0).mean()*100:.1f}%) event_excess_sum={rem_ex.excess.sum()*100:+.3f}pp "
      f"week_equal_excess={e686.mean()*100:+.3f}% bench_event_mean={rem_ex.bench.mean()*100:+.3f}% net_event_mean@0.5%={rem_ex.net.mean()*100:+.3f}% "
      f"net_event_med={rem_ex.net.median()*100:+.3f}% net_p10={rem_ex.net.quantile(.1)*100:+.3f}% net_p90={rem_ex.net.quantile(.9)*100:+.3f}% win={(rem_ex.net>0).mean()*100:.1f}%")
# remaining positive-week composition, ranked
rank_pos686=pos686.sort_values("exc",ascending=False).reset_index(drop=True)
cum=0.0
for r686,row in enumerate(rank_pos686.itertuples(),1):
    cum+=float(row.exc)
    print(f"REM_POS_RANK{r686} {row.wk} n={int(row.n)} week_excess={row.exc*100:+.3f}% share_rem_pos_sum={row.exc/pos_sum686*100:.1f}% cum_share_rem_pos_sum={cum/pos_sum686*100:.1f}% share_orig_pos_sum={row.exc/pos_sum681*100:.1f}% week_net={row.mean_net*100:+.3f}% bench={row.bench*100:+.3f}%")
for k686 in (1,2,3,6):
    top686=rank_pos686.head(k686)
    print(f"REM_POS_TOP{k686}_CONC weeks={list(top686.wk)} n={int(top686.n.sum())} excess_sum={top686.exc.sum()*100:+.3f}pp share_rem_pos_sum={top686.exc.sum()/pos_sum686*100:.1f}% share_orig_pos_sum={top686.exc.sum()/pos_sum681*100:.1f}%")
# negative side: identity check vs 681 (same 21 weeks untouched)
rank_neg686=neg686.sort_values("exc").reset_index(drop=True)
print(f"NEG_SIDE_IDENTITY neg_weeks_before={len(neg681)} neg_weeks_after={len(neg686)} same_week_list={list(neg681.wk)==list(neg686.wk)} "
      f"neg_sum_before={neg_sum681*100:+.3f}pp neg_sum_after={neg_sum686*100:+.3f}pp diff={(neg_sum686-neg_sum681)*100:+.6f}pp "
      f"neg_week_mean_before={neg681.exc.mean()*100:+.3f}% after={neg686.exc.mean()*100:+.3f}% neg_week_med_before={neg681.exc.median()*100:+.3f}% after={neg686.exc.median()*100:+.3f}%")
for k686 in (1,2,3,5,10,15,21):
    bot686=rank_neg686.head(k686)
    print(f"REM_NEG_BOT{k686}_CONC weeks={list(bot686.wk)} n={int(bot686.n.sum())} excess_sum={bot686.exc.sum()*100:+.3f}pp share_neg_abs={abs(bot686.exc.sum())/abs(neg_sum686)*100:.1f}% share_rem_abs={abs(bot686.exc.sum())/abs686*100:.1f}%")
shares686=np.abs(e686)/abs686
print(f"REM_EXCESS_ABS_HHI hhi={float((shares686**2).sum()):.4f} eff_weeks_by_abs={1/float((shares686**2).sum()):.1f}/27 "
      f"pos_hhi_within_pos={float(((pos686.exc/pos_sum686)**2).sum()):.4f} eff_pos_weeks={1/float(((pos686.exc/pos_sum686)**2).sum()):.1f}/{len(pos686)} "
      f"neg_hhi_within_neg={float(((neg686.exc.abs()/abs(neg_sum686))**2).sum()):.4f} eff_neg_weeks={1/float(((neg686.exc.abs()/abs(neg_sum686))**2).sum()):.1f}/{len(neg686)} "
      f"(681 ref eff_all=14.1/30 eff_pos=3.2/9 eff_neg=12.7/21)")
# events inside remaining pos/neg weeks + month coverage
for lab686,d686 in [("REM_POS_WEEKS_EVENTS",rem_ex[rem_ex.wk.isin(pos686.wk)]),("REM_NEG_WEEKS_EVENTS",rem_ex[rem_ex.wk.isin(neg686.wk)])]:
    print(f"{lab686} weeks={d686.wk.nunique()} n={len(d686)} ({len(d686)/len(rem_ex)*100:.1f}% rem_events) stocks={d686.i.nunique()} entry_days={d686.date.nunique()} "
          f"event_net_mean={d686.net.mean()*100:+.3f}% bench_mean={d686.bench.mean()*100:+.3f}% excess_mean={d686.excess.mean()*100:+.3f}% "
          f"excess_med={d686.excess.median()*100:+.3f}% excess_pos_share={(d686.excess>0).mean()*100:.1f}% excess_sum={d686.excess.sum()*100:+.3f}pp win_net={(d686.net>0).mean()*100:.1f}%")
for lab686,d686 in [("REM_POS_WEEK_EVENT_MONTHS",rem_ex[rem_ex.wk.isin(pos686.wk)]),("REM_NEG_WEEK_EVENT_MONTHS",rem_ex[rem_ex.wk.isin(neg686.wk)])]:
    mm686=d686.groupby("month").size()
    print(f"{lab686} months={list(mm686.index)} count={len(mm686)}/9 n_by_month={ {k:int(v) for k,v in mm686.items()} }")
# net-sign x excess-sign crosstab on remaining 27
for netlab686,netmask686 in [("NET_POS",rem_wg.mean_net>0),("NET_NEG",rem_wg.mean_net<=0)]:
    for exclab686,excmask686 in [("EXC_POS",rem_wg.exc>0),("EXC_NEG",rem_wg.exc<=0)]:
        cell686=rem_wg[netmask686&excmask686]
        print(f"REM_CROSSTAB {netlab686}_{exclab686} weeks={len(cell686)}/27 n={int(cell686.n.sum()) if len(cell686) else 0} weeks_list={list(cell686.wk)} "
              f"mean_week_net={cell686.mean_net.mean()*100:+.3f}% mean_bench={cell686.bench.mean()*100:+.3f}% mean_week_excess={cell686.exc.mean()*100:+.3f}%" if len(cell686) else f"REM_CROSSTAB {netlab686}_{exclab686} weeks=0/27 n=0")
# chronological breadth on remaining: original first15/last15 minus dropped, sign runs
orig_first=set(wg681.head(15).wk); orig_last=set(wg681.tail(15).wk)
for lab686,wset686 in [("REM_ORIG_FIRST15",orig_first),("REM_ORIG_LAST15",orig_last)]:
    part686=rem_wg[rem_wg.wk.isin(wset686)]
    print(f"{lab686} {part686.wk.iloc[0]}..{part686.wk.iloc[-1]} weeks={len(part686)} n={int(part686.n.sum())} pos_excess_weeks={int((part686.exc>0).sum())}/{len(part686)} "
          f"week_equal_excess={part686.exc.mean()*100:+.3f}% week_med={part686.exc.median()*100:+.3f}% weekly_t={tstat(part686.exc):+.3f} excess_sum={part686.exc.sum()*100:+.3f}pp")
signs686=[1 if v>0 else -1 for v in e686]
runs686=[]; cur686=signs686[0]; ln686=1
for s686 in signs686[1:]:
    if s686==cur686: ln686+=1
    else: runs686.append((cur686,ln686)); cur686=s686; ln686=1
runs686.append((cur686,ln686))
print(f"REM_EXCESS_SIGN_RUNS chronological={[('POS' if s>0 else 'NEG',l) for s,l in runs686]} transitions={len(runs686)-1} "
      f"longest_pos_run={max([l for s,l in runs686 if s>0],default=0)} longest_neg_run={max([l for s,l in runs686 if s<0],default=0)} (681 ref transitions=11 longest_pos=3 longest_neg=8)")
print(f"REM_NET_WEEKS weeks=27 pos_net_weeks={int((rem_wg.mean_net>0).sum())}/27 week_equal_net={rem_wg.mean_net.mean()*100:+.3f}% week_med_net={rem_wg.mean_net.median()*100:+.3f}% weekly_t_net={tstat(rem_wg.mean_net):+.3f} (681 ref pos_net=17/30 week_equal_net=+0.204% week_med=+0.699% t=+0.283)")
print(f"BREADTH686_INPUTS pos_excess_weeks={len(pos686)}/27 neg_excess_weeks={len(neg686)}/27 week_equal_excess={e686.mean()*100:+.3f}% week_med_excess={qs686[0.5]*100:+.3f}% "
      f"p25={qs686[0.25]*100:+.3f}% p75={qs686[0.75]*100:+.3f}% neg_sum={neg_sum686*100:+.3f}pp rem_pos_sum={pos_sum686*100:+.3f}pp orig_pos_sum={pos_sum681*100:+.3f}pp "
      f"neg_share_rem_abs={abs(neg_sum686)/abs686*100:.1f}% pos_share_rem_abs={pos_sum686/abs686*100:.1f}% "
      f"eff_neg_weeks={1/float(((neg686.exc.abs()/abs(neg_sum686))**2).sum()):.1f}/{len(neg686)} eff_pos_weeks={1/float(((pos686.exc/pos_sum686)**2).sum()):.1f}/{len(pos686)}")
print("TRIALS 686: 0 new parameters/filters/thresholds; best3 pre-specified by 681 ranked positive excess weeks; remaining-27 distribution/composition/neg-identity are descriptive splits of same 209 events/30 weeks, not selection rules")
print("NOTE686 descriptive only; deleting best weeks post-hoc, remaining stats contain selection bias and are not significance; bench excess approx 635 caliber (lvl t->t+10, ignores exit deferral); weekly t no HAC/multiple-testing correction, overlapping 10d holds; no同期随机 control constructed (未核实); survivorship/delisted as inherited 9y panel (未核实). Paper only, no rule/candidate claimed.")
print("DONE686")


# ---- 691: remaining 27 weeks positive-6 composition (686 caliber), descriptive only, 0 new parameters ----
# Positive week = ISO-week mean excess > 0 among 686 remaining 27 weeks. Week primary month =
# entry month of the week's first entry date (descriptive assignment; event-month split also printed).
# Same-month contrast = negative excess weeks assigned to same primary month. Cluster description =
# same-month concentration (count/excess-sum/n shares, HHI) + adjacency (ISO week-number gaps,
# neighbours in remaining-27 chronological sequence, sign runs inherited). No threshold/rule.
print("\n== 691 REM27 POSITIVE-6 COMPOSITION ==")
print(f"FUNNEL691 original_events=7923 dedup_interval_ge10=2502 y2025=358 ex_top5weeks=325 ex_top3months_resid210=210 ex_top1_event=209 weeks30 ex_best3_pos_excess_weeks={best3_686} rem_weeks=27 rem_events=197 pos6_weeks=6 trials_new_params=0")
print(f"ANCHOR686_CHECK rem_weeks={len(rem_wg)} rem_events={len(rem_ex)} pos_weeks={len(pos686)}/27 neg_weeks={len(neg686)}/27 pos_sum={pos_sum686*100:+.3f}pp neg_sum={neg_sum686*100:+.3f}pp max_pos_week={rank_pos686.iloc[0].wk} max_pos_excess={rank_pos686.iloc[0].exc*100:+.3f}% week_equal_excess={e686.mean()*100:+.3f}% (686 ref pos6/27 pos_sum=+2.376pp neg_sum=-40.653pp max=+0.958% week_equal=-1.418%)")
assert len(pos686)==6 and abs(pos686.exc.max()*100-0.958)<0.001
rem_wg691=rem_wg.copy().reset_index(drop=True)
rem_wg691["seq"]=range(1,len(rem_wg691)+1)
rem_wg691["primary_month"]=rem_wg691.first_date.str[:7]
rem_wg691["sign"]=np.where(rem_wg691.exc>0,"POS","NEG")
# event-month split per week
ev_month691={}
for wk691,d691 in rem_ex.groupby("wk"):
    mm691=d691.groupby("month").size()
    ev_month691[wk691]={k:int(v) for k,v in mm691.items()}
rem_wg691["event_months"]=[ev_month691[w] for w in rem_wg691.wk]
pos691=rem_wg691[rem_wg691.exc>0].copy()
neg691=rem_wg691[rem_wg691.exc<=0].copy()
print(f"POS6_SUMMARY weeks={len(pos691)}/27 n_events={int(pos691.n.sum())} ({pos691.n.sum()/len(rem_ex)*100:.1f}% rem_events) "
      f"pos_excess_sum={pos691.exc.sum()*100:+.3f}pp pos_week_mean={pos691.exc.mean()*100:+.3f}% pos_week_med={pos691.exc.median()*100:+.3f}% "
      f"max={pos691.exc.max()*100:+.3f}% min={pos691.exc.min()*100:+.3f}% primary_months={sorted(pos691.primary_month.unique())} month_count={pos691.primary_month.nunique()}")
for row in pos691.itertuples():
    d691=rem_ex[rem_ex.wk==row.wk]
    print(f"POS6_WEEK seq={int(row.seq)}/27 {row.wk} {row.first_date}..{row.last_date} primary_month={row.primary_month} event_months={row.event_months} "
          f"n={int(row.n)} ({row.n/len(rem_ex)*100:.1f}% rem_events, {row.n/pos691.n.sum()*100:.1f}% pos6_events) stocks={int(row.stocks)} entry_days={int(row.entry_days)} "
          f"week_excess={row.exc*100:+.3f}% share_pos_sum={row.exc/pos_sum686*100:.1f}% week_net={row.mean_net*100:+.3f}% bench={row.bench*100:+.3f}% "
          f"net_sign={'POS' if row.mean_net>0 else 'NEG'} exc_med_event={d691.excess.median()*100:+.3f}% exc_pos_share={(d691.excess>0).mean()*100:.1f}% win_net={(d691.net>0).mean()*100:.1f}%")
# month distribution of pos6 (primary month) + concentration
pm691=pos691.groupby("primary_month").agg(weeks=("wk","size"),n=("n","sum"),exc_sum=("exc","sum")).reset_index()
for row in pm691.itertuples():
    print(f"POS6_MONTH {row.primary_month} pos_weeks={int(row.weeks)}/6 ({row.weeks/6*100:.1f}%) n={int(row.n)} ({row.n/pos691.n.sum()*100:.1f}% pos6_events) "
          f"pos_excess_sum={row.exc_sum*100:+.3f}pp share_pos_sum={row.exc_sum/pos_sum686*100:.1f}% weeks_list={list(pos691[pos691.primary_month==row.primary_month].wk)}")
wk_shares691=pm691.weeks.values/6.0; exc_shares691=pm691.exc_sum.values/pos_sum686; n_shares691=pm691.n.values/pos691.n.sum()
print(f"POS6_MONTH_CONC months={len(pm691)} max_pos_weeks_one_month={int(pm691.weeks.max())}/6 max_month_week_share={wk_shares691.max()*100:.1f}% "
      f"max_month_excess_share={exc_shares691.max()*100:.1f}% max_month_n_share={n_shares691.max()*100:.1f}% "
      f"month_hhi_by_weeks={float((wk_shares691**2).sum()):.4f} eff_months_by_weeks={1/float((wk_shares691**2).sum()):.2f}/{len(pm691)} "
      f"month_hhi_by_excess={float((exc_shares691**2).sum()):.4f} eff_months_by_excess={1/float((exc_shares691**2).sum()):.2f}/{len(pm691)} "
      f"months_with_2plus_pos={int((pm691.weeks>=2).sum())} months_with_1_pos={int((pm691.weeks==1).sum())}")
# event-month distribution of pos6 events (vs primary-month assignment)
pos_ev691=rem_ex[rem_ex.wk.isin(pos691.wk)]
em691=pos_ev691.groupby("month").size()
print(f"POS6_EVENT_MONTHS months={list(em691.index)} count={len(em691)} n_by_month={ {k:int(v) for k,v in em691.items()} } "
      f"single_month_weeks={int(sum(1 for w in pos691.wk if len(ev_month691[w])==1))}/6")
# same-month contrast: every primary month present in rem27
print("\n== 691 SAME-MONTH POS/NEG WEEK CONTRAST (primary month = first entry month) ==")
for m691 in sorted(rem_wg691.primary_month.unique()):
    part691=rem_wg691[rem_wg691.primary_month==m691]
    p691=part691[part691.exc>0]; ng691=part691[part691.exc<=0]
    ev691=rem_ex[rem_ex.month==m691]
    print(f"MONTH691 {m691} weeks={len(part691)} pos_weeks={len(p691)} neg_weeks={len(ng691)} "
          f"pos_list={[(w,round(float(e)*100,3),int(n)) for w,e,n in zip(p691.wk,p691.exc,p691.n)]} "
          f"neg_list={[(w,round(float(e)*100,3),int(n)) for w,e,n in zip(ng691.wk,ng691.exc,ng691.n)]} "
          f"pos_excess_sum={p691.exc.sum()*100:+.3f}pp neg_excess_sum={ng691.exc.sum()*100:+.3f}pp month_week_excess_sum={part691.exc.sum()*100:+.3f}pp "
          f"week_equal_excess={part691.exc.mean()*100:+.3f}% n_pos_week_events={int(p691.n.sum())} n_neg_week_events={int(ng691.n.sum())} "
          f"event_month_events={len(ev691)} event_month_excess_mean={ev691.excess.mean()*100:+.3f}% event_month_net_mean@0.5%={ev691.net.mean()*100:+.3f}%")
pos_months691=sorted(pos691.primary_month.unique())
for m691 in pos_months691:
    part691=rem_wg691[rem_wg691.primary_month==m691]
    p691=part691[part691.exc>0]; ng691=part691[part691.exc<=0]
    print(f"POS_MONTH_CONTRAST {m691} pos_weeks={len(p691)}/{len(part691)} neg_weeks={len(ng691)}/{len(part691)} "
          f"pos_excess_sum={p691.exc.sum()*100:+.3f}pp neg_excess_sum={ng691.exc.sum()*100:+.3f}pp "
          f"neg_abs_over_pos={abs(ng691.exc.sum())/p691.exc.sum():.2f}x month_net_week_excess_sum={part691.exc.sum()*100:+.3f}pp "
          f"all_pos_months_net_negative_check={bool(part691.exc.sum()<0)}")
allpos691=rem_wg691[rem_wg691.primary_month.isin(pos_months691)]
print(f"POS_MONTHS_ALL primary_months={pos_months691} count={len(pos_months691)}/9 rem_primary_months={rem_wg691.primary_month.nunique()} "
      f"weeks_in_pos_months={len(allpos691)}/27 pos={int((allpos691.exc>0).sum())} neg={int((allpos691.exc<=0).sum())} "
      f"pos_excess_sum={allpos691[allpos691.exc>0].exc.sum()*100:+.3f}pp same_month_neg_excess_sum={allpos691[allpos691.exc<=0].exc.sum()*100:+.3f}pp "
      f"neg_abs_over_pos={abs(allpos691[allpos691.exc<=0].exc.sum())/allpos691[allpos691.exc>0].exc.sum():.2f}x "
      f"months_without_pos={sorted(set(rem_wg691.primary_month)-set(pos_months691))} "
      f"neg_weeks_in_no_pos_months={int(((rem_wg691.exc<=0)&(~rem_wg691.primary_month.isin(pos_months691))).sum())}/{len(neg691)}")
# adjacency: ISO week-number gaps (2026-W01 treated as 53 for gap arithmetic only), seq gaps, neighbours
def wknum691(w):
    y691,wn691=w.split("-W"); return (int(y691)-2025)*53+int(wn691)
pos_sorted691=pos691.sort_values("seq")
gaps691=[]; seqgaps691=[]
prev691=None
for row in pos_sorted691.itertuples():
    if prev691 is not None:
        gaps691.append(wknum691(row.wk)-wknum691(prev691.wk)); seqgaps691.append(int(row.seq)-int(prev691.seq))
        print(f"POS6_GAP {prev691.wk}->{row.wk} iso_week_gap={gaps691[-1]} rem_seq_gap={seqgaps691[-1]} neg_weeks_between={seqgaps691[-1]-1}")
    prev691=row
print(f"POS6_ADJACENCY iso_gaps={gaps691} min_iso_gap={min(gaps691)} adjacent_pairs_iso_gap1={int(sum(1 for g in gaps691 if g==1))}/5 "
      f"seq_gaps={seqgaps691} min_seq_gap={min(seqgaps691)} adjacent_pairs_in_rem_seq={int(sum(1 for g in seqgaps691 if g==1))}/5 "
      f"span_first_to_last={pos_sorted691.wk.iloc[0]}..{pos_sorted691.wk.iloc[-1]} iso_span={wknum691(pos_sorted691.wk.iloc[-1])-wknum691(pos_sorted691.wk.iloc[0])} "
      f"seq_span={int(pos_sorted691.seq.iloc[-1])-int(pos_sorted691.seq.iloc[0])}")
for row in pos_sorted691.itertuples():
    i691=int(row.seq)-1
    left691=rem_wg691.iloc[i691-1] if i691>0 else None
    right691=rem_wg691.iloc[i691+1] if i691<len(rem_wg691)-1 else None
    print(f"POS6_NEIGHBOURS {row.wk} seq={int(row.seq)} left={left691.wk+'/'+left691.sign+'/'+f'{left691.exc*100:+.3f}%' if left691 is not None else 'NONE'} "
          f"right={right691.wk+'/'+right691.sign+'/'+f'{right691.exc*100:+.3f}%' if right691 is not None else 'NONE'}")
# chronological sign sequence of rem27 (visual cluster check)
print(f"REM27_SIGN_SEQ {''.join('+' if s=='POS' else '-' for s in rem_wg691.sign)} weeks={list(rem_wg691.wk)}")
print(f"REM27_POS_SEQ_POSITIONS {list(pos_sorted691.seq)} of 27; first15_pos={int((pos691.seq<=15).sum())} last12_pos={int((pos691.seq>15).sum())} "
      f"pos_in_orig_first15={int((pos691.seq<=14).sum())} (686 orig-first15 rem14) pos_in_orig_last15={int((pos691.seq>14).sum())} (686 orig-last15 rem13)")
# halves by primary month / quarters descriptive
for lab691,ms691 in [("H1_primary_month_le2025-06",[m for m in sorted(rem_wg691.primary_month.unique()) if m<='2025-06']),
                     ("H2_primary_month_ge2025-07",[m for m in sorted(rem_wg691.primary_month.unique()) if m>='2025-07'])]:
    part691=rem_wg691[rem_wg691.primary_month.isin(ms691)]
    print(f"POS6_{lab691} months={ms691} weeks={len(part691)} pos_weeks={int((part691.exc>0).sum())}/{len(part691)} "
          f"pos_excess_sum={part691[part691.exc>0].exc.sum()*100:+.3f}pp neg_excess_sum={part691[part691.exc<=0].exc.sum()*100:+.3f}pp")
# magnitude context vs neg side (same rem27)
print(f"POS6_MAGNITUDE pos_sum={pos_sum686*100:+.3f}pp neg_sum={neg_sum686*100:+.3f}pp neg_abs_over_pos={abs(neg_sum686)/pos_sum686:.2f}x "
      f"max_pos={pos691.exc.max()*100:+.3f}% worst_neg={neg691.exc.min()*100:+.3f}% neg_weeks_abs_gt_max_pos={int((neg691.exc.abs()>pos691.exc.max()).sum())}/{len(neg691)} "
      f"pos_weeks_net_negative={int((pos691.mean_net<=0).sum())}/6 pos_weeks_net_positive={int((pos691.mean_net>0).sum())}/6 "
      f"pos6_event_excess_mean={pos_ev691.excess.mean()*100:+.3f}% pos6_event_excess_med={pos_ev691.excess.median()*100:+.3f}% "
      f"pos6_event_excess_pos={int((pos_ev691.excess>0).sum())}/{len(pos_ev691)} ({(pos_ev691.excess>0).mean()*100:.1f}%) "
      f"pos6_net_mean@0.25%={(pos_ev691.gross.mean()-0.0025)*100:+.3f}% @0.5%={pos_ev691.net.mean()*100:+.3f}% @1%={(pos_ev691.gross.mean()-0.01)*100:+.3f}% win={(pos_ev691.net>0).mean()*100:.1f}%")
print(f"CLUSTER_INPUTS pos_weeks=6/27 primary_months={len(pm691)} max_pos_one_month={int(pm691.weeks.max())}/6 max_month_excess_share={exc_shares691.max()*100:.1f}% "
      f"eff_months_by_weeks={1/float((wk_shares691**2).sum()):.2f} eff_months_by_excess={1/float((exc_shares691**2).sum()):.2f} "
      f"adjacent_iso_pairs={int(sum(1 for g in gaps691 if g==1))}/5 min_iso_gap={min(gaps691)} iso_gaps={gaps691} "
      f"adjacent_seq_pairs={int(sum(1 for g in seqgaps691 if g==1))}/5 longest_pos_run=1 (686) "
      f"same_month_neg_abs_over_pos={abs(allpos691[allpos691.exc<=0].exc.sum())/allpos691[allpos691.exc>0].exc.sum():.2f}x "
      f"pos_months_all_net_negative={bool(all(rem_wg691[rem_wg691.primary_month==m].exc.sum()<0 for m in pos_months691))} "
      f"pos_sum={pos_sum686*100:+.3f}pp max_pos={pos691.exc.max()*100:+.3f}%")
print("TRIALS 691: 0 new parameters/filters/thresholds; pos6/month/adjacency are descriptive splits of same 686 remaining 27 weeks/197 events, not selection rules")
print("NOTE691 descriptive only; primary month = first-entry month assignment (event-month split printed, pos6 weeks each single event-month); deleting best weeks post-hoc in 686, remaining stats contain selection bias and are not significance; bench excess approx 635 caliber (lvl t->t+10, ignores exit deferral); overlapping 10d holds, adjacent weeks not independent; no同期随机 control constructed (未核实); survivorship/delisted as inherited 9y panel (未核实). Paper only, no rule/candidate claimed.")
print("DONE691")

# ---- 696: pos6-month negative-week breadth (691 caliber), descriptive only, 0 new parameters ----
# Pos-month = primary month (first entry month) containing >=1 of 691 positive-6 weeks (5 months).
# Breadth compared on three pre-specified faces: week count, event count, negative-week mean/sum
# vs full-period negative weeks (21) and vs negative weeks in no-pos months (13). No threshold/rule.
print("\n== 696 POS6-MONTH NEGATIVE-WEEK BREADTH ==")
print(f"FUNNEL696 rem_weeks=27 rem_events=197 pos6_weeks=6 pos_months={len(pos_months691)} {pos_months691} trials_new_params=0")
print(f"ANCHOR691_CHECK pos_weeks={len(pos691)}/27 pos_events={int(pos691.n.sum())} pos_sum={pos691.exc.sum()*100:+.3f}pp pos_months={pos_months691} "
      f"same_month_neg_weeks={int((allpos691.exc<=0).sum())} same_month_neg_sum={allpos691[allpos691.exc<=0].exc.sum()*100:+.3f}pp "
      f"month_sums_all_neg={bool(all(rem_wg691[rem_wg691.primary_month==m].exc.sum()<0 for m in pos_months691))} "
      f"full_neg_weeks={len(neg691)}/27 full_neg_sum={neg691.exc.sum()*100:+.3f}pp "
      f"(691 ref pos6/27 69events +2.376pp 5months same-month-neg8/-10.495pp full-neg21/-40.653pp)")
assert len(pos691)==6 and int(pos691.n.sum())==69 and len(pos_months691)==5
assert abs(pos691.exc.sum()*100-2.376)<0.001 and abs(neg691.exc.sum()*100+40.653)<0.001
full_neg_mean696=neg691.exc.mean(); full_neg_med696=neg691.exc.median()
nopos696=rem_wg691[~rem_wg691.primary_month.isin(pos_months691)]
nopos_neg696=nopos696[nopos696.exc<=0]
same_neg696=allpos691[allpos691.exc<=0]
print(f"FULL_NEG696 weeks={len(neg691)}/27 ({len(neg691)/27*100:.1f}%) events={int(neg691.n.sum())} ({neg691.n.sum()/len(rem_ex)*100:.1f}% rem_events) "
      f"neg_sum={neg691.exc.sum()*100:+.3f}pp neg_week_mean={full_neg_mean696*100:+.3f}% neg_week_med={full_neg_med696*100:+.3f}% "
      f"min={neg691.exc.min()*100:+.3f}% max={neg691.exc.max()*100:+.3f}% events_per_neg_week={neg691.n.mean():.2f}")
for m696 in pos_months691:
    part696=rem_wg691[rem_wg691.primary_month==m696]
    p696=part696[part696.exc>0]; ng696=part696[part696.exc<=0]
    print(f"MONTH696 {m696} weeks={len(part696)} pos_weeks={len(p696)} ({len(p696)/len(part696)*100:.1f}%) neg_weeks={len(ng696)} ({len(ng696)/len(part696)*100:.1f}%) "
          f"neg_minus_pos_weeks={len(ng696)-len(p696):+d} pos_events={int(p696.n.sum())} ({p696.n.sum()/part696.n.sum()*100:.1f}%) "
          f"neg_events={int(ng696.n.sum())} ({ng696.n.sum()/part696.n.sum()*100:.1f}%) neg_minus_pos_events={int(ng696.n.sum()-p696.n.sum()):+d} "
          f"events_per_pos_week={p696.n.mean():.2f} events_per_neg_week={ng696.n.mean():.2f} "
          f"pos_sum={p696.exc.sum()*100:+.3f}pp neg_sum={ng696.exc.sum()*100:+.3f}pp month_sum={part696.exc.sum()*100:+.3f}pp "
          f"neg_week_mean={ng696.exc.mean()*100:+.3f}% neg_week_med={ng696.exc.median()*100:+.3f}% neg_min={ng696.exc.min()*100:+.3f}% neg_max={ng696.exc.max()*100:+.3f}% "
          f"neg_mean_vs_full_pp={(ng696.exc.mean()-full_neg_mean696)*100:+.3f} neg_mean_abs_ratio_vs_full={abs(ng696.exc.mean())/abs(full_neg_mean696):.3f} "
          f"share_full_neg_weeks={len(ng696)/len(neg691)*100:.1f}% share_full_neg_events={ng696.n.sum()/neg691.n.sum()*100:.1f}% share_full_neg_abs_sum={abs(ng696.exc.sum())/abs(neg691.exc.sum())*100:.1f}% "
          f"pos_list={[(w,round(float(e)*100,3),int(n)) for w,e,n in zip(p696.wk,p696.exc,p696.n)]} "
          f"neg_list={[(w,round(float(e)*100,3),int(n)) for w,e,n in zip(ng696.wk,ng696.exc,ng696.n)]}")
# all 9 primary months context (same faces, compact)
for m696 in sorted(rem_wg691.primary_month.unique()):
    part696=rem_wg691[rem_wg691.primary_month==m696]
    p696=part696[part696.exc>0]; ng696=part696[part696.exc<=0]
    print(f"ALLMONTH696 {m696} is_pos_month={m696 in pos_months691} weeks={len(part696)} pos_weeks={len(p696)} neg_weeks={len(ng696)} "
          f"pos_events={int(p696.n.sum())} neg_events={int(ng696.n.sum())} pos_sum={p696.exc.sum()*100:+.3f}pp neg_sum={ng696.exc.sum()*100:+.3f}pp "
          f"month_sum={part696.exc.sum()*100:+.3f}pp neg_week_mean={(ng696.exc.mean()*100 if len(ng696) else float('nan')):+.3f}%")
def grp696(lab696,part696):
    p696=part696[part696.exc>0]; ng696=part696[part696.exc<=0]
    print(f"GROUP696 {lab696} months={sorted(part696.primary_month.unique())} weeks={len(part696)}/27 ({len(part696)/27*100:.1f}%) "
          f"pos_weeks={len(p696)} ({len(p696)/len(part696)*100:.1f}% of group weeks) neg_weeks={len(ng696)} ({len(ng696)/len(part696)*100:.1f}%) "
          f"events={int(part696.n.sum())} pos_events={int(p696.n.sum())} ({(p696.n.sum()/part696.n.sum()*100 if len(part696) else 0):.1f}%) "
          f"neg_events={int(ng696.n.sum())} ({(ng696.n.sum()/part696.n.sum()*100 if len(part696) else 0):.1f}%) "
          f"pos_sum={p696.exc.sum()*100:+.3f}pp neg_sum={ng696.exc.sum()*100:+.3f}pp group_sum={part696.exc.sum()*100:+.3f}pp "
          f"neg_week_mean={ng696.exc.mean()*100:+.3f}% neg_week_med={ng696.exc.median()*100:+.3f}% neg_min={ng696.exc.min()*100:+.3f}% neg_max={ng696.exc.max()*100:+.3f}% "
          f"neg_mean_vs_full_pp={(ng696.exc.mean()-full_neg_mean696)*100:+.3f} neg_mean_abs_ratio_vs_full={abs(ng696.exc.mean())/abs(full_neg_mean696):.3f} "
          f"share_full_neg_weeks={len(ng696)/len(neg691)*100:.1f}% share_full_neg_events={ng696.n.sum()/neg691.n.sum()*100:.1f}% "
          f"share_full_neg_abs_sum={abs(ng696.exc.sum())/abs(neg691.exc.sum())*100:.1f}% events_per_neg_week={ng696.n.mean():.2f} events_per_pos_week={(p696.n.mean() if len(p696) else float('nan')):.2f}")
    return p696,ng696
grp696("pos_months_5",allpos691)
grp696("no_pos_months_4",nopos696)
# per-month breadth tallies within pos-months
rows696=[]
for m696 in pos_months691:
    part696=rem_wg691[rem_wg691.primary_month==m696]
    p696=part696[part696.exc>0]; ng696=part696[part696.exc<=0]
    rows696.append((m696,len(p696),len(ng696),int(p696.n.sum()),int(ng696.n.sum()),float(ng696.exc.mean())))
print(f"BREADTH696 pos_months={len(rows696)} neg_weeks_gt_pos_months={sum(1 for r in rows696 if r[2]>r[1])}/5 "
      f"neg_weeks_eq_pos_months={sum(1 for r in rows696 if r[2]==r[1])}/5 neg_weeks_ge_pos_months={sum(1 for r in rows696 if r[2]>=r[1])}/5 "
      f"neg_events_gt_pos_months={sum(1 for r in rows696 if r[4]>r[3])}/5 neg_events_lt_pos_months={sum(1 for r in rows696 if r[4]<r[3])}/5 "
      f"neg_mean_shallower_than_full_months={sum(1 for r in rows696 if r[5]>full_neg_mean696)}/5 "
      f"neg_mean_deeper_than_full_months={sum(1 for r in rows696 if r[5]<full_neg_mean696)}/5 "
      f"month_sum_neg_months={sum(1 for m in pos_months691 if rem_wg691[rem_wg691.primary_month==m].exc.sum()<0)}/5")
print(f"CONTRAST696 same_month_neg_mean={same_neg696.exc.mean()*100:+.3f}% full_neg_mean={full_neg_mean696*100:+.3f}% diff_pp={(same_neg696.exc.mean()-full_neg_mean696)*100:+.3f} "
      f"abs_ratio={abs(same_neg696.exc.mean())/abs(full_neg_mean696):.3f} nopos_neg_mean={nopos_neg696.exc.mean()*100:+.3f}% "
      f"same_vs_nopos_diff_pp={(same_neg696.exc.mean()-nopos_neg696.exc.mean())*100:+.3f} abs_ratio_vs_nopos={abs(same_neg696.exc.mean())/abs(nopos_neg696.exc.mean()):.3f} "
      f"same_neg_med={same_neg696.exc.median()*100:+.3f}% full_neg_med={full_neg_med696*100:+.3f}% nopos_neg_med={nopos_neg696.exc.median()*100:+.3f}% "
      f"same_neg_weeks_share={len(same_neg696)/len(neg691)*100:.1f}% same_neg_events_share={same_neg696.n.sum()/neg691.n.sum()*100:.1f}% "
      f"same_neg_abs_sum_share={abs(same_neg696.exc.sum())/abs(neg691.exc.sum())*100:.1f}%")
# event-level faces for pos-month neg weeks vs full neg weeks
same_neg_ev696=rem_ex[rem_ex.wk.isin(same_neg696.wk)]; full_neg_ev696=rem_ex[rem_ex.wk.isin(neg691.wk)]
pos_ev696=rem_ex[rem_ex.wk.isin(pos691.wk)]
print(f"EVENT696 pos6_events={len(pos_ev696)} exc_mean={pos_ev696.excess.mean()*100:+.3f}% net_mean@0.5%={pos_ev696.net.mean()*100:+.3f}% win={(pos_ev696.net>0).mean()*100:.1f}% | "
      f"same_month_neg_events={len(same_neg_ev696)} exc_mean={same_neg_ev696.excess.mean()*100:+.3f}% exc_med={same_neg_ev696.excess.median()*100:+.3f}% "
      f"net_mean@0.25%={(same_neg_ev696.gross.mean()-0.0025)*100:+.3f}% @0.5%={same_neg_ev696.net.mean()*100:+.3f}% @1%={(same_neg_ev696.gross.mean()-0.01)*100:+.3f}% win={(same_neg_ev696.net>0).mean()*100:.1f}% | "
      f"full_neg_events={len(full_neg_ev696)} exc_mean={full_neg_ev696.excess.mean()*100:+.3f}% net_mean@0.5%={full_neg_ev696.net.mean()*100:+.3f}% win={(full_neg_ev696.net>0).mean()*100:.1f}%")
print("TRIALS 696: 0 new parameters/filters/thresholds; pos-month/neg-breadth splits are descriptive of same 691/686 remaining 27 weeks/197 events, not selection rules")
print("NOTE696 descriptive only; primary month = first-entry month assignment inherited from 691 (cross-month week 2025-W27 assigned 2025-06); deleting best weeks/months post-hoc in 686/691, stats contain selection bias and are not significance; bench excess approx 635 caliber (lvl t->t+10, ignores exit deferral); overlapping 10d holds, adjacent weeks not independent; no同期随机 control constructed (未核实); survivorship/delisted as inherited 9y panel (未核实). Paper only, no rule/candidate claimed.")
print("DONE696")


# ---- 701: per-week event count vs excess magnitude, remaining 27 weeks (696 caliber) ----
# Positive week = week mean excess > 0 (6 weeks/69 events); negative = <=0 (21/128).
# 696 headline 5.88 events/week is same-month negative weeks only (47/8); full negative
# weeks are 128/21=6.10. Faces pre-specified by task: 27-week count vs excess correlation,
# pos/neg count distribution, count vs |excess| magnitude, between-sign vs within-sign
# decomposition (composition-marker judgement). Rank quartiles descriptive only, ties split
# by chronological seq; no threshold/rule derived. 0 new parameters.
print("\n== 701 POS-WEEK EVENT COUNT VS EXCESS MAGNITUDE ==")
w701=rem_wg691.copy().reset_index(drop=True)
pos701=w701[w701.exc>0].copy(); neg701=w701[w701.exc<=0].copy()
print(f"FUNNEL701 rem_weeks=27 rem_events=197 pos_weeks={len(pos701)} pos_events={int(pos701.n.sum())} "
      f"neg_weeks={len(neg701)} neg_events={int(neg701.n.sum())} trials_new_params=0")
print(f"ANCHOR696_CHECK pos_events_per_week={pos701.n.mean():.2f} same_month_neg_events_per_week={same_neg696.n.mean():.2f} "
      f"full_neg_events_per_week={neg701.n.mean():.2f} nopos_neg_events_per_week={nopos_neg696.n.mean():.2f} "
      f"rem_weeks={len(w701)} rem_events={int(w701.n.sum())} pos_sum={pos701.exc.sum()*100:+.3f}pp neg_sum={neg701.exc.sum()*100:+.3f}pp "
      f"(696 ref pos11.50 same-month-neg5.88 full-neg6.10 nopos-neg6.23 weeks27 events197 pos_sum=+2.376pp neg_sum=-40.653pp)")
assert len(w701)==27 and int(w701.n.sum())==197 and len(pos701)==6 and len(neg701)==21
assert abs(pos701.n.mean()-11.50)<0.005 and abs(same_neg696.n.mean()-5.88)<0.005 and abs(neg701.n.mean()-6.10)<0.005
for row in w701.itertuples():
    print(f"WEEK701 seq={int(row.seq)}/27 {row.wk} {row.first_date}..{row.last_date} primary_month={row.primary_month} "
          f"n={int(row.n)} sign={'POS' if row.exc>0 else 'NEG'} week_excess={row.exc*100:+.3f}% abs_excess={abs(row.exc)*100:.3f}% "
          f"week_net={row.mean_net*100:+.3f}% bench={row.bench*100:+.3f}%")
def dist701(lab701,d701):
    q701=d701.n.quantile([0,.25,.5,.75,1])
    print(f"DIST701 {lab701} weeks={len(d701)} events={int(d701.n.sum())} n_mean={d701.n.mean():.2f} n_med={d701.n.median():.1f} "
          f"n_sd={d701.n.std(ddof=1):.2f} n_min={int(q701[0])} n_p25={q701[.25]:.2f} n_p75={q701[.75]:.2f} n_max={int(q701[1])} "
          f"n_sorted={sorted(int(x) for x in d701.n)} exc_mean={d701.exc.mean()*100:+.3f}% exc_med={d701.exc.median()*100:+.3f}% "
          f"abs_exc_mean={d701.exc.abs().mean()*100:.3f}% abs_exc_med={d701.exc.abs().median()*100:.3f}% exc_sum={d701.exc.sum()*100:+.3f}pp")
dist701("all27",w701); dist701("pos6",pos701); dist701("neg21",neg701)
dist701("same_month_neg8",same_neg696); dist701("nopos_neg13",nopos_neg696)
def corr701(lab701,d701):
    def sp(a,b): return float(pd.Series(a).rank().corr(pd.Series(b).rank()))
    print(f"CORR701 {lab701} weeks={len(d701)} pearson_n_exc={d701.n.corr(d701.exc):+.3f} spearman_n_exc={sp(d701.n.values,d701.exc.values):+.3f} "
          f"pearson_n_abs_exc={d701.n.corr(d701.exc.abs()):+.3f} spearman_n_abs_exc={sp(d701.n.values,d701.exc.abs().values):+.3f} "
          f"pearson_n_bench={d701.n.corr(d701.bench):+.3f} pearson_n_week_net={d701.n.corr(d701.mean_net):+.3f}")
corr701("all27",w701); corr701("pos6",pos701); corr701("neg21",neg701)
# covariance decomposition: total = within-sign + between-sign (composition)
tot701=float(((w701.n-w701.n.mean())*(w701.exc-w701.exc.mean())).sum())
within701=float(sum(((d.n-d.n.mean())*(d.exc-d.exc.mean())).sum() for d in (pos701,neg701)))
between701=tot701-within701
print(f"DECOMP701 cov_sum_total={tot701*100:+.3f} cov_sum_within_sign={within701*100:+.3f} ({within701/tot701*100:.1f}% of total) "
      f"cov_sum_between_sign={between701*100:+.3f} ({between701/tot701*100:.1f}% of total) "
      f"within_pos={float(((pos701.n-pos701.n.mean())*(pos701.exc-pos701.exc.mean())).sum())*100:+.3f} "
      f"within_neg={float(((neg701.n-neg701.n.mean())*(neg701.exc-neg701.exc.mean())).sum())*100:+.3f}")
def ols701(lab701,cols701):
    X701=np.column_stack([np.ones(len(w701))]+[((w701.exc>0).astype(float).values if c701=="pos" else w701[c701].values.astype(float)) for c701 in cols701])
    y701=w701.exc.values*100
    b701=np.linalg.lstsq(X701,y701,rcond=None)[0]; pred701=X701@b701
    r2_701=1-float(((y701-pred701)**2).sum())/float(((y701-y701.mean())**2).sum())
    print(f"OLS701 {lab701} intercept={b701[0]:+.3f}pp "+" ".join(f"{c701}_coef={v701:+.3f}pp" for c701,v701 in zip(cols701,b701[1:]))+f" R2={r2_701:.3f}")
    return r2_701
r2n701=ols701("exc_on_n",["n"]); r2p701=ols701("exc_on_pos_dummy",["pos"]); r2np701=ols701("exc_on_n_plus_pos_dummy",["n","pos"])
print(f"OLS701_R2 n_only={r2n701:.3f} pos_only={r2p701:.3f} n_plus_pos={r2np701:.3f} increment_adding_n_to_pos={r2np701-r2p701:+.3f} increment_adding_pos_to_n={r2np701-r2n701:+.3f}")
# overlap / descriptive AUC of n for pos sign (no threshold chosen, not a rule)
auc701=float(sum((float((p701>neg701.n).sum())+0.5*float((p701==neg701.n).sum())) for p701 in pos701.n)/(len(pos701)*len(neg701)))
print(f"OVERLAP701 auc_n_for_pos={auc701:.3f} pos_n_min={int(pos701.n.min())} pos_n_med={pos701.n.median():.1f} neg_n_max={int(neg701.n.max())} "
      f"neg_weeks_n_ge_pos_min={int((neg701.n>=pos701.n.min()).sum())}/21 neg_weeks_n_ge_pos_med={int((neg701.n>=pos701.n.median()).sum())}/21 "
      f"neg_weeks_n_ge_9={int((neg701.n>=9).sum())}/21 pos_weeks_n_le_9={int((pos701.n<=9).sum())}/6 "
      f"largest_neg_n_weeks={[(w,int(n),round(float(e)*100,3)) for w,n,e in zip(neg701.sort_values('n',ascending=False).head(3).wk,neg701.sort_values('n',ascending=False).head(3).n,neg701.sort_values('n',ascending=False).head(3).exc)]}")
# magnitude face: biggest |excess| weeks and their counts
big701=w701.reindex(w701.exc.abs().sort_values(ascending=False).index)
print(f"MAG701 pos_abs_mean={pos701.exc.abs().mean()*100:.3f}% neg_abs_mean={neg701.exc.abs().mean()*100:.3f}% "
      f"abs_ratio_neg_over_pos={neg701.exc.abs().mean()/pos701.exc.abs().mean():.2f} "
      f"top5_abs_weeks={[(w,int(n),round(float(e)*100,3)) for w,n,e in zip(big701.head(5).wk,big701.head(5).n,big701.head(5).exc)]} "
      f"top5_abs_n_mean={big701.head(5).n.mean():.2f} bottom5_abs_weeks={[(w,int(n),round(float(e)*100,3)) for w,n,e in zip(big701.tail(5).wk,big701.tail(5).n,big701.tail(5).exc)]} "
      f"bottom5_abs_n_mean={big701.tail(5).n.mean():.2f}")
# rank quartiles by n (descriptive; ties split by seq, not a threshold rule)
s701=w701.sort_values(["n","seq"]).reset_index(drop=True)
s701["quartile701"]=pd.qcut(s701.index,4,labels=["Q1_low_n","Q2","Q3","Q4_high_n"])
for q701,d701 in s701.groupby("quartile701",observed=True):
    print(f"QUARTILE701 {q701} weeks={len(d701)} n_range={int(d701.n.min())}-{int(d701.n.max())} n_mean={d701.n.mean():.2f} "
          f"pos_weeks={int((d701.exc>0).sum())}/{len(d701)} exc_mean={d701.exc.mean()*100:+.3f}% exc_med={d701.exc.median()*100:+.3f}% "
          f"abs_exc_mean={d701.exc.abs().mean()*100:.3f}% weeks_list={list(d701.wk)}")
# leave-one-week-out correlation stability (descriptive)
loo701=[(float(w701.drop(i701).n.corr(w701.drop(i701).exc)),w701.loc[i701,"wk"]) for i701 in w701.index]
print(f"LOO701 pearson_n_exc_full={w701.n.corr(w701.exc):+.3f} loo_min={min(loo701)[0]:+.3f} (drop {min(loo701)[1]}) "
      f"loo_max={max(loo701)[0]:+.3f} (drop {max(loo701)[1]})")
# event-weighted vs week-equal excess (big pos weeks get more weight)
print(f"EVENTW701 week_equal_exc={w701.exc.mean()*100:+.3f}% event_weighted_exc={float((w701.n*w701.exc).sum()/w701.n.sum())*100:+.3f}% "
      f"diff_pp={(float((w701.n*w701.exc).sum()/w701.n.sum())-w701.exc.mean())*100:+.3f} "
      f"pos_event_share={pos701.n.sum()/w701.n.sum()*100:.1f}% pos_week_share={len(pos701)/len(w701)*100:.1f}% "
      f"rem_event_exc_mean={rem_ex.excess.mean()*100:+.3f}% rem_event_net_mean@0.25%={(rem_ex.gross.mean()-0.0025)*100:+.3f}% "
      f"@0.5%={rem_ex.net.mean()*100:+.3f}% @1%={(rem_ex.gross.mean()-0.01)*100:+.3f}% win@0.5%={(rem_ex.net>0).mean()*100:.1f}%")
print("TRIALS 701: 0 new parameters/filters/thresholds; count/excess correlation, pos/neg distribution, covariance decomposition and rank quartiles are descriptive splits of same 696 remaining 27 weeks/197 events, not selection rules")
print("NOTE701 descriptive only; 5.88/week in 696 is same-month negative weeks (47/8), full negative weeks 6.10/week (128/21); deleting best weeks/months post-hoc in 686/691/696, stats contain selection bias and are not significance; pos dummy in OLS is ex-post sign itself, decomposition only; bench excess approx 635 caliber (lvl t->t+10, ignores exit deferral); overlapping 10d holds, adjacent weeks not independent; no同期随机 control constructed (未核实); survivorship/delisted as inherited 9y panel (未核实). Paper only, no rule/candidate claimed.")
print("DONE701")


# ---- 706: low-count (701 rank-Q1) deep-negative composition, descriptive only ----
# Q1 defined exactly as 701: remaining 27 weeks sorted by (n, seq), rank quartile
# via qcut on sorted index (ties split by chronological seq). Task faces: per-week
# n/excess for the 7 Q1 weeks, drop-deepest-week contrast, judge breadth vs few
# weeks. Tie sensitivity (all n<=4 weeks) shown because one n=4 week falls in Q2
# by the seq tie-split. 0 new parameters, no threshold/rule derived.
print("\n== 706 LOW-COUNT Q1 DEEP-NEGATIVE COMPOSITION ==")
q1_706=s701[s701.quartile701=="Q1_low_n"].copy()
rest_706=w701[~w701.wk.isin(q1_706.wk)].copy()
neg_rest_706=rest_706[rest_706.exc<=0].copy()
print(f"FUNNEL706 rem_weeks=27 rem_events=197 q1_weeks={len(q1_706)} q1_events={int(q1_706.n.sum())} "
      f"rest_weeks={len(rest_706)} rest_events={int(rest_706.n.sum())} trials_new_params=0")
print(f"ANCHOR701_CHECK q1_weeks_list={list(q1_706.wk)} q1_n_range={int(q1_706.n.min())}-{int(q1_706.n.max())} "
      f"q1_n_mean={q1_706.n.mean():.2f} q1_pos_weeks={int((q1_706.exc>0).sum())}/{len(q1_706)} "
      f"q1_exc_mean={q1_706.exc.mean()*100:+.3f}% q1_exc_med={q1_706.exc.median()*100:+.3f}% "
      f"(701 ref Q1 7weeks n2-4 n_mean2.86 pos0/7 exc_mean-2.668% exc_med-2.231%)")
assert len(q1_706)==7 and int(q1_706.n.sum())==20 and int((q1_706.exc>0).sum())==0
assert abs(q1_706.exc.mean()*100+2.668)<0.001 and abs(q1_706.exc.median()*100+2.231)<0.001
assert list(q1_706.wk)==['2025-W38','2025-W46','2025-W05','2025-W25','2025-W47','2026-W01','2025-W27']
q1_by_exc=q1_706.sort_values("exc").reset_index(drop=True)
q1_abs_sum=float(q1_706.exc.abs().sum())
cum706=0.0
for i706,row in enumerate(q1_by_exc.itertuples(),1):
    share706=abs(float(row.exc))/q1_abs_sum*100; cum706+=share706
    print(f"WEEK706_DEEP_RANK rank={i706}/7 {row.wk} seq={int(row.seq)}/27 {row.first_date}..{row.last_date} "
          f"primary_month={row.primary_month} n={int(row.n)} week_excess={row.exc*100:+.3f}% "
          f"week_net={row.mean_net*100:+.3f}% bench={row.bench*100:+.3f}% "
          f"share_q1_abs_sum={share706:.1f}% cum_share={cum706:.1f}%")
for row in q1_706.sort_values("seq").itertuples():
    print(f"WEEK706_CHRONO seq={int(row.seq)}/27 {row.wk} {row.first_date}..{row.last_date} "
          f"primary_month={row.primary_month} n={int(row.n)} week_excess={row.exc*100:+.3f}% "
          f"week_net={row.mean_net*100:+.3f}% bench={row.bench*100:+.3f}%")
def grp706(lab706,d706):
    print(f"GROUP706 {lab706} weeks={len(d706)} events={int(d706.n.sum())} n_mean={d706.n.mean():.2f} "
          f"pos_weeks={int((d706.exc>0).sum())}/{len(d706)} exc_mean={d706.exc.mean()*100:+.3f}% "
          f"exc_med={d706.exc.median()*100:+.3f}% exc_min={d706.exc.min()*100:+.3f}% exc_max={d706.exc.max()*100:+.3f}% "
          f"exc_sum={d706.exc.sum()*100:+.3f}pp bench_mean={d706.bench.mean()*100:+.3f}% week_net_mean={d706.mean_net.mean()*100:+.3f}%")
grp706("Q1_low_n",q1_706); grp706("rest20_Q2Q3Q4",rest_706); grp706("neg_ex_Q1",neg_rest_706)
grp706("all27",w701); grp706("neg21",neg701)
for q706 in ["Q2","Q3","Q4_high_n"]:
    grp706(q706,s701[s701.quartile701==q706])
deep706=q1_by_exc.iloc[0]; deep2_706=q1_by_exc.iloc[1]
ex_deep706=q1_706[q1_706.wk!=deep706.wk]
ex_deep2_706=q1_706[~q1_706.wk.isin([deep706.wk,deep2_706.wk])]
print(f"DROP_DEEPEST706 deepest={deep706.wk} n={int(deep706.n)} exc={deep706.exc*100:+.3f}% "
      f"share_q1_abs_sum={abs(float(deep706.exc))/q1_abs_sum*100:.1f}% "
      f"q1_mean_full={q1_706.exc.mean()*100:+.3f}% q1_mean_ex_deepest={ex_deep706.exc.mean()*100:+.3f}% "
      f"lift_pp={(q1_706.exc.mean()-ex_deep706.exc.mean())*100:+.3f} "
      f"ex_deepest_weeks={len(ex_deep706)} pos_weeks={int((ex_deep706.exc>0).sum())}/{len(ex_deep706)} "
      f"ex_deepest_med={ex_deep706.exc.median()*100:+.3f}% ex_deepest_sum={ex_deep706.exc.sum()*100:+.3f}pp "
      f"rest20_mean={rest_706.exc.mean()*100:+.3f}% ex_deepest_vs_rest_pp={(ex_deep706.exc.mean()-rest_706.exc.mean())*100:+.3f} "
      f"abs_ratio_vs_rest={abs(ex_deep706.exc.mean())/abs(rest_706.exc.mean()):.2f} "
      f"neg_ex_q1_mean={neg_rest_706.exc.mean()*100:+.3f}% ex_deepest_vs_neg_ex_q1_pp={(ex_deep706.exc.mean()-neg_rest_706.exc.mean())*100:+.3f}")
print(f"DROP_TWO_DEEPEST706 second={deep2_706.wk} exc={deep2_706.exc*100:+.3f}% "
      f"top2_share_q1_abs_sum={float(q1_by_exc.head(2).exc.abs().sum())/q1_abs_sum*100:.1f}% "
      f"q1_mean_ex_top2={ex_deep2_706.exc.mean()*100:+.3f}% weeks={len(ex_deep2_706)} "
      f"pos_weeks={int((ex_deep2_706.exc>0).sum())}/{len(ex_deep2_706)} med={ex_deep2_706.exc.median()*100:+.3f}% "
      f"vs_rest_pp={(ex_deep2_706.exc.mean()-rest_706.exc.mean())*100:+.3f}")
loo706=[(float(q1_706.drop(i706).exc.mean())*100,q1_706.loc[i706,"wk"]) for i706 in q1_706.index]
print(f"LOO706 q1_mean_full={q1_706.exc.mean()*100:+.3f}% loo_mean_min={min(loo706)[0]:+.3f}% (drop {min(loo706)[1]}) "
      f"loo_mean_max={max(loo706)[0]:+.3f}% (drop {max(loo706)[1]}) all_loo_neg={bool(all(v<0 for v,_ in loo706))}")
shares706=(q1_706.exc.abs()/q1_abs_sum).values
print(f"BREADTH706 neg_weeks={int((q1_706.exc<=0).sum())}/7 "
      f"deeper_than_rest20_mean({rest_706.exc.mean()*100:+.3f}%)={int((q1_706.exc<rest_706.exc.mean()).sum())}/7 "
      f"deeper_than_neg21_mean({neg701.exc.mean()*100:+.3f}%)={int((q1_706.exc<neg701.exc.mean()).sum())}/7 "
      f"deeper_than_all27_med({w701.exc.median()*100:+.3f}%)={int((q1_706.exc<w701.exc.median()).sum())}/7 "
      f"primary_months={sorted(q1_706.primary_month.unique())} n_primary_months={q1_706.primary_month.nunique()} "
      f"eff_weeks_by_abs_share={1/float((shares706**2).sum()):.2f} of 7 "
      f"q1_share_all27_abs_neg_sum={q1_abs_sum/float(neg701.exc.abs().sum())*100:.1f}% "
      f"q1_week_share={len(q1_706)/27*100:.1f}% q1_event_share={int(q1_706.n.sum())/197*100:.1f}%")
# tie sensitivity: Q1 max n=4, one more n=4 week sits in Q2 by seq tie-split
tie706=w701[w701.n<=int(q1_706.n.max())].copy()
extra706=tie706[~tie706.wk.isin(q1_706.wk)]
print(f"TIE706 n_le_{int(q1_706.n.max())}_weeks={len(tie706)} extra_outside_q1={[(w,int(n),round(float(e)*100,3)) for w,n,e in zip(extra706.wk,extra706.n,extra706.exc)]} "
      f"tie_all_pos_weeks={int((tie706.exc>0).sum())}/{len(tie706)} tie_all_exc_mean={tie706.exc.mean()*100:+.3f}% "
      f"tie_all_exc_med={tie706.exc.median()*100:+.3f}% tie_all_events={int(tie706.n.sum())}")
# event-level faces inside Q1 (20 events) and ex-deepest-week
for lab706,wks706 in [("q1",list(q1_706.wk)),("q1_ex_deepest",list(ex_deep706.wk)),("rest20",list(rest_706.wk))]:
    ev706=rem_ex[rem_ex.wk.isin(wks706)]
    print(f"EVENT706 {lab706} events={len(ev706)} exc_mean={ev706.excess.mean()*100:+.3f}% exc_med={ev706.excess.median()*100:+.3f}% "
          f"net_mean@0.25%={(ev706.gross.mean()-0.0025)*100:+.3f}% @0.5%={ev706.net.mean()*100:+.3f}% @1%={(ev706.gross.mean()-0.01)*100:+.3f}% "
          f"win@0.5%={(ev706.net>0).mean()*100:.1f}% bench_mean={ev706.bench.mean()*100:+.3f}%")
print("TRIALS 706: 0 new parameters/filters/thresholds; Q1 is 701 rank quartile reused verbatim, drop-deepest/LOO/tie faces are descriptive composition checks of same 27 weeks/197 events, not selection rules")
print("NOTE706 descriptive only; Q1 ties split by chronological seq in 701 (extra n=4 week in Q2, tie face printed); deleting best weeks/months post-hoc in 686/691/696, stats contain selection bias and are not significance; bench excess approx 635 caliber (lvl t->t+10, ignores exit deferral); overlapping 10d holds, adjacent weeks not independent; no同期随机 control constructed (未核实); survivorship/delisted as inherited 9y panel (未核实). Paper only, no rule/candidate claimed.")
print("DONE706")


# ---- 711: low-count rest-6 (706 Q1 ex deepest 2025-W25) composition ----
# Rest-6 defined exactly as 706 ex_deep706: 701 rank-Q1 7 weeks minus deepest
# week 2025-W25 (n=3, exc -6.895%). Task faces: per-week n/excess of rest-6,
# contrast vs all n<=4 weeks (8, tie706 incl. 2025-W44 split into Q2 by seq),
# judge whether rest deep-negative is still breadth. LOO / drop-deepest-of-rest
# / event-layer cost faces descriptive only. 0 new parameters, no rule derived.
print("\n== 711 LOW-COUNT REST-6 COMPOSITION (Q1 ex 2025-W25) ==")
rest6_711=ex_deep706.copy()
tie8_711=tie706.copy()
tie8_exdeep_711=tie8_711[tie8_711.wk!=deep706.wk].copy()
print(f"FUNNEL711 rem_weeks=27 rem_events=197 q1_weeks={len(q1_706)} q1_events={int(q1_706.n.sum())} "
      f"deepest_dropped={deep706.wk} n={int(deep706.n)} exc={deep706.exc*100:+.3f}% "
      f"rest6_weeks={len(rest6_711)} rest6_events={int(rest6_711.n.sum())} "
      f"tie8_n_le_4_weeks={len(tie8_711)} tie8_events={int(tie8_711.n.sum())} trials_new_params=0")
print(f"ANCHOR706_CHECK rest6_weeks={len(rest6_711)} rest6_events={int(rest6_711.n.sum())} "
      f"rest6_pos_weeks={int((rest6_711.exc>0).sum())}/{len(rest6_711)} "
      f"rest6_exc_mean={rest6_711.exc.mean()*100:+.3f}% rest6_exc_med={rest6_711.exc.median()*100:+.3f}% "
      f"rest6_exc_sum={rest6_711.exc.sum()*100:+.3f}pp "
      f"q1_exc_mean={q1_706.exc.mean()*100:+.3f}% deepest={deep706.wk} deepest_exc={deep706.exc*100:+.3f}% "
      f"tie8_weeks={len(tie8_711)} tie8_events={int(tie8_711.n.sum())} "
      f"tie8_pos_weeks={int((tie8_711.exc>0).sum())}/{len(tie8_711)} "
      f"tie8_exc_mean={tie8_711.exc.mean()*100:+.3f}% tie8_exc_med={tie8_711.exc.median()*100:+.3f}% "
      f"rest20_exc_mean={rest_706.exc.mean()*100:+.3f}% neg_ex_q1_exc_mean={neg_rest_706.exc.mean()*100:+.3f}% "
      f"(706 ref rest6 6weeks/17events pos0/6 mean-1.964% med-1.993% sum-11.782pp; "
      f"q1 mean-2.668%; deepest 2025-W25 -6.895%; tie8 8weeks/24events pos0/8 mean-2.603% med-2.189%; "
      f"rest20 mean-0.980%; neg_ex_q1 mean-1.570%)")
assert len(rest6_711)==6 and int(rest6_711.n.sum())==17 and int((rest6_711.exc>0).sum())==0
assert abs(rest6_711.exc.mean()*100+1.964)<0.001 and abs(rest6_711.exc.median()*100+1.993)<0.001
assert abs(rest6_711.exc.sum()*100+11.782)<0.001
assert deep706.wk=="2025-W25" and int(deep706.n)==3 and abs(deep706.exc*100+6.895)<0.001
assert abs(q1_706.exc.mean()*100+2.668)<0.001
assert len(tie8_711)==8 and int(tie8_711.n.sum())==24 and int((tie8_711.exc>0).sum())==0
assert abs(tie8_711.exc.mean()*100+2.603)<0.001 and abs(tie8_711.exc.median()*100+2.189)<0.001
assert abs(rest_706.exc.mean()*100+0.980)<0.001 and abs(neg_rest_706.exc.mean()*100+1.570)<0.001
assert sorted(rest6_711.wk)==sorted(['2025-W05','2025-W27','2025-W38','2025-W46','2025-W47','2026-W01'])
rest6_by_exc=rest6_711.sort_values("exc").reset_index(drop=True)
rest6_abs_sum=float(rest6_711.exc.abs().sum())
cum711=0.0
for i711,row in enumerate(rest6_by_exc.itertuples(),1):
    share711=abs(float(row.exc))/rest6_abs_sum*100; cum711+=share711
    print(f"WEEK711_REST6_DEEP_RANK rank={i711}/6 {row.wk} seq={int(row.seq)}/27 {row.first_date}..{row.last_date} "
          f"primary_month={row.primary_month} n={int(row.n)} week_excess={row.exc*100:+.3f}% "
          f"week_net={row.mean_net*100:+.3f}% bench={row.bench*100:+.3f}% "
          f"share_rest6_abs_sum={share711:.1f}% cum_share={cum711:.1f}%")
for row in rest6_711.sort_values("seq").itertuples():
    print(f"WEEK711_REST6_CHRONO seq={int(row.seq)}/27 {row.wk} {row.first_date}..{row.last_date} "
          f"primary_month={row.primary_month} n={int(row.n)} week_excess={row.exc*100:+.3f}% "
          f"week_net={row.mean_net*100:+.3f}% bench={row.bench*100:+.3f}% "
          f"share_rest6_abs_sum={abs(float(row.exc))/rest6_abs_sum*100:.1f}%")
# all n<=4 weeks (8) per-week contrast table, marking membership
for row in tie8_711.sort_values("exc").itertuples():
    tag711="REST6" if row.wk in set(rest6_711.wk) else ("DROPPED_DEEPEST" if row.wk==deep706.wk else "EXTRA_TIE_Q2")
    print(f"WEEK711_TIE8_DEEP_RANK {row.wk} seq={int(row.seq)}/27 {row.first_date}..{row.last_date} "
          f"primary_month={row.primary_month} n={int(row.n)} week_excess={row.exc*100:+.3f}% "
          f"week_net={row.mean_net*100:+.3f}% bench={row.bench*100:+.3f}% member={tag711} "
          f"share_tie8_abs_sum={abs(float(row.exc))/float(tie8_711.exc.abs().sum())*100:.1f}%")
def grp711(lab711,d711):
    print(f"GROUP711 {lab711} weeks={len(d711)} events={int(d711.n.sum())} n_mean={d711.n.mean():.2f} "
          f"n_range={int(d711.n.min())}-{int(d711.n.max())} "
          f"pos_weeks={int((d711.exc>0).sum())}/{len(d711)} exc_mean={d711.exc.mean()*100:+.3f}% "
          f"exc_med={d711.exc.median()*100:+.3f}% exc_min={d711.exc.min()*100:+.3f}% exc_max={d711.exc.max()*100:+.3f}% "
          f"exc_sum={d711.exc.sum()*100:+.3f}pp bench_mean={d711.bench.mean()*100:+.3f}% "
          f"week_net_mean={d711.mean_net.mean()*100:+.3f}% pos_net_weeks={int((d711.mean_net>0).sum())}/{len(d711)}")
grp711("rest6_q1_ex_deepest",rest6_711); grp711("tie8_n_le_4_all",tie8_711)
grp711("tie8_ex_deepest_rest6_plus_W44",tie8_exdeep_711)
grp711("q1_full7",q1_706); grp711("rest20_Q2Q3Q4",rest_706); grp711("neg_ex_Q1",neg_rest_706)
grp711("all27",w701); grp711("neg21",neg701)
print(f"CONTRAST711 rest6_vs_tie8_pp={(rest6_711.exc.mean()-tie8_711.exc.mean())*100:+.3f} "
      f"rest6_vs_tie8_ex_deepest_pp={(rest6_711.exc.mean()-tie8_exdeep_711.exc.mean())*100:+.3f} "
      f"tie8_ex_deepest_weeks={len(tie8_exdeep_711)} tie8_ex_deepest_events={int(tie8_exdeep_711.n.sum())} "
      f"tie8_ex_deepest_pos_weeks={int((tie8_exdeep_711.exc>0).sum())}/{len(tie8_exdeep_711)} "
      f"tie8_ex_deepest_exc_mean={tie8_exdeep_711.exc.mean()*100:+.3f}% "
      f"tie8_ex_deepest_exc_med={tie8_exdeep_711.exc.median()*100:+.3f}% "
      f"extra_tie_week={[(w,int(n),round(float(e)*100,3)) for w,n,e in zip(extra706.wk,extra706.n,extra706.exc)]} "
      f"rest6_vs_rest20_pp={(rest6_711.exc.mean()-rest_706.exc.mean())*100:+.3f} "
      f"abs_ratio_vs_rest20={abs(rest6_711.exc.mean())/abs(rest_706.exc.mean()):.2f} "
      f"rest6_vs_neg_ex_q1_pp={(rest6_711.exc.mean()-neg_rest_706.exc.mean())*100:+.3f} "
      f"rest6_vs_neg21_pp={(rest6_711.exc.mean()-neg701.exc.mean())*100:+.3f} "
      f"tie8_vs_rest20_pp={(tie8_711.exc.mean()-rest_706.exc.mean())*100:+.3f}")
# breadth faces within rest-6
shares711=(rest6_711.exc.abs()/rest6_abs_sum).values
top1_711=rest6_by_exc.iloc[0]; top2_711=rest6_by_exc.iloc[1]
print(f"BREADTH711 rest6_neg_weeks={int((rest6_711.exc<=0).sum())}/6 "
      f"deeper_than_rest20_mean({rest_706.exc.mean()*100:+.3f}%)={int((rest6_711.exc<rest_706.exc.mean()).sum())}/6 "
      f"deeper_than_neg_ex_q1_mean({neg_rest_706.exc.mean()*100:+.3f}%)={int((rest6_711.exc<neg_rest_706.exc.mean()).sum())}/6 "
      f"deeper_than_neg21_mean({neg701.exc.mean()*100:+.3f}%)={int((rest6_711.exc<neg701.exc.mean()).sum())}/6 "
      f"deeper_than_all27_med({w701.exc.median()*100:+.3f}%)={int((rest6_711.exc<w701.exc.median()).sum())}/6 "
      f"primary_months={sorted(rest6_711.primary_month.unique())} n_primary_months={rest6_711.primary_month.nunique()} "
      f"eff_weeks_by_abs_share={1/float((shares711**2).sum()):.2f} of 6 "
      f"top1_week={top1_711.wk} top1_share={abs(float(top1_711.exc))/rest6_abs_sum*100:.1f}% "
      f"top2_share={float(rest6_by_exc.head(2).exc.abs().sum())/rest6_abs_sum*100:.1f}% "
      f"pos_net_weeks={int((rest6_711.mean_net>0).sum())}/6 "
      f"rest6_share_all27_abs_neg_sum={rest6_abs_sum/float(neg701.exc.abs().sum())*100:.1f}% "
      f"rest6_week_share={len(rest6_711)/27*100:.1f}% rest6_event_share={int(rest6_711.n.sum())/197*100:.1f}% "
      f"tie8_neg_weeks={int((tie8_711.exc<=0).sum())}/8 "
      f"tie8_deeper_than_rest20_mean={int((tie8_711.exc<rest_706.exc.mean()).sum())}/8 "
      f"tie8_n_primary_months={tie8_711.primary_month.nunique()}")
# drop deepest of rest-6 (2025-W38), then next (2026-W01): rest5/rest4
rest5_711=rest6_711[rest6_711.wk!=top1_711.wk]
rest4_711=rest6_711[~rest6_711.wk.isin([top1_711.wk,top2_711.wk])]
print(f"DROP_REST6_DEEPEST711 deepest_rest6={top1_711.wk} n={int(top1_711.n)} exc={top1_711.exc*100:+.3f}% "
      f"share_rest6_abs_sum={abs(float(top1_711.exc))/rest6_abs_sum*100:.1f}% "
      f"rest6_mean_full={rest6_711.exc.mean()*100:+.3f}% rest5_mean_ex_deepest={rest5_711.exc.mean()*100:+.3f}% "
      f"lift_pp={(rest6_711.exc.mean()-rest5_711.exc.mean())*100:+.3f} "
      f"rest5_weeks={len(rest5_711)} rest5_events={int(rest5_711.n.sum())} "
      f"pos_weeks={int((rest5_711.exc>0).sum())}/{len(rest5_711)} med={rest5_711.exc.median()*100:+.3f}% "
      f"sum={rest5_711.exc.sum()*100:+.3f}pp vs_rest20_pp={(rest5_711.exc.mean()-rest_706.exc.mean())*100:+.3f} "
      f"(706 ref rest5=q1_ex_top2 mean-1.714% weeks5 pos0/5 med-1.756%)")
assert abs(rest5_711.exc.mean()*100+1.714)<0.001 and len(rest5_711)==5 and int((rest5_711.exc>0).sum())==0
print(f"DROP_REST6_TWO_DEEPEST711 second_rest6={top2_711.wk} exc={top2_711.exc*100:+.3f}% "
      f"top2_share_rest6_abs_sum={float(rest6_by_exc.head(2).exc.abs().sum())/rest6_abs_sum*100:.1f}% "
      f"rest4_mean_ex_top2={rest4_711.exc.mean()*100:+.3f}% weeks={len(rest4_711)} events={int(rest4_711.n.sum())} "
      f"pos_weeks={int((rest4_711.exc>0).sum())}/{len(rest4_711)} med={rest4_711.exc.median()*100:+.3f}% "
      f"sum={rest4_711.exc.sum()*100:+.3f}pp vs_rest20_pp={(rest4_711.exc.mean()-rest_706.exc.mean())*100:+.3f}")
loo711=[(float(rest6_711.drop(i711).exc.mean())*100,rest6_711.loc[i711,"wk"]) for i711 in rest6_711.index]
for v711,w711 in sorted(loo711):
    print(f"LOO711 drop={w711} rest5_mean={v711:+.3f}%")
print(f"LOO711_SUMMARY rest6_mean_full={rest6_711.exc.mean()*100:+.3f}% loo_mean_min={min(loo711)[0]:+.3f}% (drop {min(loo711)[1]}) "
      f"loo_mean_max={max(loo711)[0]:+.3f}% (drop {max(loo711)[1]}) all_loo_neg={bool(all(v<0 for v,_ in loo711))} "
      f"all_loo_deeper_than_rest20={bool(all(v<rest_706.exc.mean()*100 for v,_ in loo711))}")
loo_tie8_711=[(float(tie8_711.drop(i711).exc.mean())*100,tie8_711.loc[i711,"wk"]) for i711 in tie8_711.index]
print(f"LOO711_TIE8 tie8_mean_full={tie8_711.exc.mean()*100:+.3f}% loo_mean_min={min(loo_tie8_711)[0]:+.3f}% (drop {min(loo_tie8_711)[1]}) "
      f"loo_mean_max={max(loo_tie8_711)[0]:+.3f}% (drop {max(loo_tie8_711)[1]}) all_loo_neg={bool(all(v<0 for v,_ in loo_tie8_711))}")
for lab711,wks711 in [("rest6",list(rest6_711.wk)),("tie8_n_le_4",list(tie8_711.wk)),
                      ("tie8_ex_deepest",list(tie8_exdeep_711.wk)),("q1_full7",list(q1_706.wk)),
                      ("rest20",list(rest_706.wk))]:
    ev711=rem_ex[rem_ex.wk.isin(wks711)]
    print(f"EVENT711 {lab711} events={len(ev711)} exc_mean={ev711.excess.mean()*100:+.3f}% exc_med={ev711.excess.median()*100:+.3f}% "
          f"net_mean@0.25%={(ev711.gross.mean()-0.0025)*100:+.3f}% @0.5%={ev711.net.mean()*100:+.3f}% @1%={(ev711.gross.mean()-0.01)*100:+.3f}% "
          f"win@0.5%={(ev711.net>0).mean()*100:.1f}% bench_mean={ev711.bench.mean()*100:+.3f}%")
print("TRIALS 711: 0 new parameters/filters/thresholds; rest-6 is 706 Q1 ex-deepest (2025-W25) reused verbatim, n<=4 tie-8 contrast/LOO/drop-deepest-of-rest faces are descriptive composition checks of same 27 weeks/197 events, not selection rules")
print("NOTE711 descriptive only; rest-6 is post-hoc ex-deepest subset of post-hoc rank-Q1 (ties split by chronological seq in 701, extra n=4 week 2025-W44 in Q2, tie-8 face printed); deleting best weeks/months post-hoc in 686/691/696, stats contain selection bias and are not significance; only 6 weeks/17 events, mean still sensitive to deepest rest week; bench excess approx 635 caliber (lvl t->t+10, ignores exit deferral); overlapping 10d holds, adjacent weeks not independent; week-equal weighting amplifies low-n weeks vs event layer; no同期随机 control constructed (未核实); survivorship/delisted as inherited 9y panel (未核实). Paper only, no rule/candidate claimed.")
print("DONE711")


# ---- 716: rest-6 pos-net vs neg-net excess composition ----
# Rest-6 exactly as 711 (706 Q1 ex deepest 2025-W25). Task faces: 3/6 weeks
# week-net positive yet excess all negative; per-week net/bench split
# (exc = week_net - bench) contrasted with the 3 neg-net weeks; judge whether
# rest deep-negative is underperforming a rising bench or own decline.
# Split is by sign of week_net only (pre-specified face), 0 new parameters.
print("\n== 716 REST-6 POS-NET vs NEG-NET EXCESS COMPOSITION ==")
posnet716=rest6_711[rest6_711.mean_net>0].copy()
negnet716=rest6_711[rest6_711.mean_net<=0].copy()
print(f"FUNNEL716 rem_weeks=27 rem_events=197 rest6_weeks={len(rest6_711)} "
      f"rest6_events={int(rest6_711.n.sum())} posnet_weeks={len(posnet716)} "
      f"posnet_events={int(posnet716.n.sum())} negnet_weeks={len(negnet716)} "
      f"negnet_events={int(negnet716.n.sum())} trials_new_params=0")
print(f"ANCHOR711_CHECK rest6_weeks={len(rest6_711)} rest6_events={int(rest6_711.n.sum())} "
      f"rest6_pos_exc_weeks={int((rest6_711.exc>0).sum())}/{len(rest6_711)} "
      f"rest6_exc_mean={rest6_711.exc.mean()*100:+.3f}% rest6_exc_med={rest6_711.exc.median()*100:+.3f}% "
      f"rest6_exc_sum={rest6_711.exc.sum()*100:+.3f}pp rest6_bench_mean={rest6_711.bench.mean()*100:+.3f}% "
      f"rest6_week_net_mean={rest6_711.mean_net.mean()*100:+.3f}% "
      f"pos_net_weeks={len(posnet716)}/{len(rest6_711)} "
      f"posnet_list={sorted(posnet716.wk)} negnet_list={sorted(negnet716.wk)} "
      f"(711 ref rest6 6weeks/17events pos_exc0/6 mean-1.964% med-1.993% sum-11.782pp "
      f"bench_mean+0.606% week_net_mean-1.357% pos_net_weeks3/6)")
assert len(rest6_711)==6 and int(rest6_711.n.sum())==17 and int((rest6_711.exc>0).sum())==0
assert abs(rest6_711.exc.mean()*100+1.964)<0.001 and abs(rest6_711.exc.median()*100+1.993)<0.001
assert abs(rest6_711.exc.sum()*100+11.782)<0.001
assert abs(rest6_711.bench.mean()*100-0.606)<0.001 and abs(rest6_711.mean_net.mean()*100+1.357)<0.001
assert len(posnet716)==3 and len(negnet716)==3
assert sorted(posnet716.wk)==['2025-W05','2025-W27','2026-W01']
assert sorted(negnet716.wk)==['2025-W38','2025-W46','2025-W47']
# per-week 711 anchors: wk -> (n, exc%, net%, bench%)
ref716={'2025-W38':(2,-3.213,-4.070,-0.857),'2026-W01':(3,-2.918,2.164,5.083),
        '2025-W05':(3,-2.231,1.773,4.003),'2025-W47':(3,-1.756,-3.872,-2.116),
        '2025-W46':(2,-1.063,-5.751,-4.688),'2025-W27':(4,-0.602,1.612,2.214)}
for row in rest6_711.itertuples():
    rn716,re716,rnet716,rb716=ref716[row.wk]
    assert int(row.n)==rn716 and abs(row.exc*100-re716)<0.001
    assert abs(row.mean_net*100-rnet716)<0.001 and abs(row.bench*100-rb716)<0.001
    assert abs((row.mean_net-row.bench)-row.exc)<1e-9
# sign structure: posnet weeks bench>net>0; negnet weeks net<bench<0
assert bool(((posnet716.bench>posnet716.mean_net)&(posnet716.mean_net>0)).all())
assert bool(((negnet716.mean_net<negnet716.bench)&(negnet716.bench<0)).all())
rest6_exc_abs716=float(rest6_711.exc.abs().sum())
for row in rest6_711.sort_values("exc").itertuples():
    typ716="POSNET_BENCH_UP_MORE" if row.mean_net>0 else "NEGNET_OWN_FALL_MORE"
    print(f"WEEK716 {row.wk} seq={int(row.seq)}/27 {row.first_date}..{row.last_date} "
          f"primary_month={row.primary_month} n={int(row.n)} type={typ716} "
          f"week_net={row.mean_net*100:+.3f}% bench={row.bench*100:+.3f}% "
          f"week_excess={row.exc*100:+.3f}% net_minus_bench_check={(row.mean_net-row.bench)*100:+.3f}% "
          f"net_over_bench={row.mean_net/row.bench:.3f} "
          f"share_rest6_abs_exc_sum={abs(float(row.exc))/rest6_exc_abs716*100:.1f}%")
def grp716(lab716,d716,share716=False):
    print(f"GROUP716 {lab716} weeks={len(d716)} events={int(d716.n.sum())} "
          f"pos_exc_weeks={int((d716.exc>0).sum())}/{len(d716)} "
          f"exc_mean={d716.exc.mean()*100:+.3f}% exc_med={d716.exc.median()*100:+.3f}% "
          f"exc_min={d716.exc.min()*100:+.3f}% exc_max={d716.exc.max()*100:+.3f}% "
          f"exc_sum={d716.exc.sum()*100:+.3f}pp "+(f"share_rest6_abs_exc_sum={abs(float(d716.exc.sum()))/rest6_exc_abs716*100:.1f}% " if share716 else "")+
          f"week_net_mean={d716.mean_net.mean()*100:+.3f}% week_net_sum={d716.mean_net.sum()*100:+.3f}pp "
          f"bench_mean={d716.bench.mean()*100:+.3f}% bench_sum={d716.bench.sum()*100:+.3f}pp "
          f"primary_months={sorted(d716.primary_month.unique())}")
grp716("posnet3",posnet716,True); grp716("negnet3",negnet716,True); grp716("rest6",rest6_711,True)
grp716("rest20_posnet",rest_706[rest_706.mean_net>0]); grp716("rest20_negnet",rest_706[rest_706.mean_net<=0])
grp716("neg_ex_q1_posnet",neg_rest_706[neg_rest_706.mean_net>0])
grp716("neg_ex_q1_negnet",neg_rest_706[neg_rest_706.mean_net<=0])
grp716("rest20",rest_706)
# signed decomposition exc_sum = net_sum - bench_sum, overall and by subgroup
for lab716,d716 in [("posnet3",posnet716),("negnet3",negnet716),("rest6",rest6_711)]:
    print(f"DECOMP716 {lab716} exc_sum={d716.exc.sum()*100:+.3f}pp = net_sum{d716.mean_net.sum()*100:+.3f}pp "
          f"- bench_sum{d716.bench.sum()*100:+.3f}pp net_component_pp={d716.mean_net.sum()*100:+.3f} "
          f"minus_bench_component_pp={-d716.bench.sum()*100:+.3f} "
          f"exc_mean={d716.exc.mean()*100:+.3f}% = net_mean{d716.mean_net.mean()*100:+.3f}% "
          f"- bench_mean{d716.bench.mean()*100:+.3f}%")
print(f"CONTRAST716 posnet_vs_negnet_exc_mean_pp={(posnet716.exc.mean()-negnet716.exc.mean())*100:+.3f} "
      f"posnet_exc_sum_share={abs(float(posnet716.exc.sum()))/rest6_exc_abs716*100:.1f}% "
      f"negnet_exc_sum_share={abs(float(negnet716.exc.sum()))/rest6_exc_abs716*100:.1f}% "
      f"net_mean_diff_pp={(posnet716.mean_net.mean()-negnet716.mean_net.mean())*100:+.3f} "
      f"bench_mean_diff_pp={(posnet716.bench.mean()-negnet716.bench.mean())*100:+.3f} "
      f"posnet_deeper_than_rest20_mean({rest_706.exc.mean()*100:+.3f}%)={int((posnet716.exc<rest_706.exc.mean()).sum())}/3 "
      f"negnet_deeper_than_rest20_mean={int((negnet716.exc<rest_706.exc.mean()).sum())}/3 "
      f"posnet_deeper_than_neg21_mean({neg701.exc.mean()*100:+.3f}%)={int((posnet716.exc<neg701.exc.mean()).sum())}/3 "
      f"negnet_deeper_than_neg21_mean={int((negnet716.exc<neg701.exc.mean()).sum())}/3")
# drop deepest week within each subgroup (descriptive sensitivity, 2 weeks left)
for lab716,d716 in [("posnet3",posnet716),("negnet3",negnet716)]:
    deep716=d716.sort_values("exc").iloc[0]; left716=d716[d716.wk!=deep716.wk]
    print(f"DROP716 {lab716} deepest={deep716.wk} exc={deep716.exc*100:+.3f}% "
          f"left_weeks={len(left716)} left_exc_mean={left716.exc.mean()*100:+.3f}% "
          f"left_pos_exc_weeks={int((left716.exc>0).sum())}/{len(left716)} "
          f"left_week_net_mean={left716.mean_net.mean()*100:+.3f}% left_bench_mean={left716.bench.mean()*100:+.3f}%")
# event layer inside posnet / negnet weeks + sign cross of events
for lab716,wks716 in [("posnet3",list(posnet716.wk)),("negnet3",list(negnet716.wk)),
                      ("rest6",list(rest6_711.wk))]:
    ev716=rem_ex[rem_ex.wk.isin(wks716)]
    print(f"EVENT716 {lab716} events={len(ev716)} exc_mean={ev716.excess.mean()*100:+.3f}% "
          f"exc_med={ev716.excess.median()*100:+.3f}% "
          f"net_mean@0.25%={(ev716.gross.mean()-0.0025)*100:+.3f}% @0.5%={ev716.net.mean()*100:+.3f}% "
          f"@1%={(ev716.gross.mean()-0.01)*100:+.3f}% win@0.5%={(ev716.net>0).mean()*100:.1f}% "
          f"bench_mean={ev716.bench.mean()*100:+.3f}% "
          f"events_net_pos_exc_neg={int(((ev716.net>0)&(ev716.excess<0)).sum())}/{len(ev716)} "
          f"events_net_pos_exc_pos={int(((ev716.net>0)&(ev716.excess>0)).sum())}/{len(ev716)} "
          f"events_net_neg_exc_neg={int(((ev716.net<=0)&(ev716.excess<0)).sum())}/{len(ev716)} "
          f"events_net_neg_exc_pos={int(((ev716.net<=0)&(ev716.excess>0)).sum())}/{len(ev716)}")
ev_rest6_716=rem_ex[rem_ex.wk.isin(list(rest6_711.wk))]
assert len(ev_rest6_716)==17
assert abs(ev_rest6_716.excess.mean()*100+1.863)<0.001 and abs(ev_rest6_716.excess.median()*100+1.409)<0.001
assert abs((ev_rest6_716.gross.mean()-0.0025)*100+0.515)<0.001
assert abs(ev_rest6_716.net.mean()*100+0.765)<0.001
assert abs((ev_rest6_716.gross.mean()-0.01)*100+1.265)<0.001
assert abs((ev_rest6_716.net>0).mean()*100-58.8)<0.05
assert abs(ev_rest6_716.bench.mean()*100-1.098)<0.001
print("TRIALS 716: 0 new parameters/filters/thresholds; rest-6 reused verbatim from 711, pos/neg split is sign of week_net only (task pre-specified face), net/bench decomposition and event sign-cross are descriptive splits of same 6 weeks/17 events, not selection rules")
print("NOTE716 descriptive only; rest-6 is post-hoc ex-deepest subset of post-hoc rank-Q1 and pos/neg-net split is ex-post sign, stats contain selection bias and are not significance; only 3+3 weeks/10+7 events; bench excess approx 635 caliber (lvl t->t+10, ignores exit deferral); overlapping 10d holds, adjacent weeks not independent; week-equal weighting amplifies low-n weeks vs event layer; no同期随机 control constructed (未核实); survivorship/delisted as inherited 9y panel (未核实). Paper only, no rule/candidate claimed.")
print("DONE716")


# ---- 721: posnet-3 bench concentration ----
# Posnet-3 exactly as 716. Task faces: per-week bench/net magnitudes and
# drop-max-bench-week contrast; judge whether the ~half (48.8%) of rest-6
# negative excess from posnet weeks is driven by a single-week bench surge.
# Concentration shares / HHI / LOO / bench ranks are descriptive arithmetic
# on the same 3 weeks, 0 new parameters/filters/thresholds.
print("\n== 721 POSNET-3 BENCH CONCENTRATION ==")
pos721=posnet716.copy(); neg721=negnet716.copy(); rest6_721=rest6_711.copy()
print(f"FUNNEL721 rest6_weeks={len(rest6_721)} rest6_events={int(rest6_721.n.sum())} "
      f"posnet_weeks={len(pos721)} posnet_events={int(pos721.n.sum())} "
      f"negnet_weeks={len(neg721)} negnet_events={int(neg721.n.sum())} trials_new_params=0")
# anchors to 716 output.txt verbatim values
ref721={'2026-W01':(3,2.164,5.083,-2.918),'2025-W05':(3,1.773,4.003,-2.231),
        '2025-W27':(4,1.612,2.214,-0.602)}
for row in pos721.itertuples():
    rn721,rnet721,rb721,re721=ref721[row.wk]
    assert int(row.n)==rn721 and abs(row.mean_net*100-rnet721)<0.001
    assert abs(row.bench*100-rb721)<0.001 and abs(row.exc*100-re721)<0.001
assert abs(pos721.bench.mean()*100-3.767)<0.001 and abs(pos721.bench.sum()*100-11.300)<0.001
assert abs(pos721.mean_net.mean()*100-1.850)<0.001 and abs(pos721.mean_net.sum()*100-5.549)<0.001
assert abs(pos721.exc.mean()*100+1.917)<0.001 and abs(pos721.exc.sum()*100+5.751)<0.001
assert abs(abs(float(pos721.exc.sum()))/rest6_exc_abs716*100-48.8)<0.05
assert abs(rest6_721.exc.sum()*100+11.782)<0.001 and abs(neg721.exc.sum()*100+6.031)<0.001
print(f"ANCHOR716_CHECK posnet_weeks={len(pos721)} posnet_events={int(pos721.n.sum())} "
      f"bench_by_week={[(w,round(float(b)*100,3)) for w,b in zip(pos721.sort_values('bench',ascending=False).wk,pos721.sort_values('bench',ascending=False).bench)]} "
      f"bench_mean={pos721.bench.mean()*100:+.3f}% bench_sum={pos721.bench.sum()*100:+.3f}pp "
      f"net_mean={pos721.mean_net.mean()*100:+.3f}% net_sum={pos721.mean_net.sum()*100:+.3f}pp "
      f"exc_mean={pos721.exc.mean()*100:+.3f}% exc_sum={pos721.exc.sum()*100:+.3f}pp "
      f"share_rest6_abs_exc_sum={abs(float(pos721.exc.sum()))/rest6_exc_abs716*100:.1f}% "
      f"(716 ref bench 5.083/4.003/2.214 mean+3.767% sum+11.300pp net_mean+1.850% "
      f"exc_mean-1.917% exc_sum-5.751pp share48.8%)")
bench_sum721=float(pos721.bench.sum()); net_sum721=float(pos721.mean_net.sum())
exc_abs721=float(pos721.exc.abs().sum())
# bench ranks within rem27 / rest20-posnet (descriptive placement, no cutoff)
rest20pos721=rest_706[rest_706.mean_net>0]
for row in pos721.sort_values("bench",ascending=False).itertuples():
    rank27_721=int((w701.bench>row.bench).sum())+1
    rank_r20p721=int((rest20pos721.bench>row.bench).sum())+1
    print(f"WEEK721 {row.wk} {row.first_date}..{row.last_date} primary_month={row.primary_month} "
          f"n={int(row.n)} week_net={row.mean_net*100:+.3f}% bench={row.bench*100:+.3f}% "
          f"week_excess={row.exc*100:+.3f}% gap_bench_minus_net={(row.bench-row.mean_net)*100:+.3f}pp "
          f"net_over_bench={row.mean_net/row.bench:.3f} "
          f"share_posnet_bench_sum={float(row.bench)/bench_sum721*100:.1f}% "
          f"share_posnet_net_sum={float(row.mean_net)/net_sum721*100:.1f}% "
          f"share_posnet_abs_exc_sum={abs(float(row.exc))/exc_abs721*100:.1f}% "
          f"share_rest6_abs_exc_sum={abs(float(row.exc))/rest6_exc_abs716*100:.1f}% "
          f"bench_rank_in_rem27={rank27_721}/27 bench_rank_vs_rest20posnet_plus_self={rank_r20p721}/{len(rest20pos721)+1} "
          f"bench_minus_rest20posnet_mean_pp={(row.bench-rest20pos721.bench.mean())*100:+.3f}")
def conc721(lab721,vals721):
    s721=vals721.sort_values(ascending=False); tot721=float(s721.sum())
    shares721=(s721/tot721).values
    print(f"CONC721 {lab721} sum={tot721*100:+.3f}pp top1_share={shares721[0]*100:.1f}% "
          f"top2_share={shares721[:2].sum()*100:.1f}% smallest_share={shares721[-1]*100:.1f}% "
          f"hhi={float((shares721**2).sum()):.3f} eff_weeks={1/float((shares721**2).sum()):.2f} of {len(s721)} "
          f"max={float(s721.iloc[0])*100:+.3f}% med={float(s721.median())*100:+.3f}% min={float(s721.iloc[-1])*100:+.3f}% "
          f"max_over_min={float(s721.iloc[0])/float(s721.iloc[-1]):.2f} max_over_med={float(s721.iloc[0])/float(s721.median()):.2f} "
          f"range_pp={(float(s721.iloc[0])-float(s721.iloc[-1]))*100:.3f}")
    return shares721
conc721("posnet_bench",pos721.bench); conc721("posnet_net",pos721.mean_net)
conc721("posnet_abs_exc",pos721.exc.abs()); conc721("negnet_abs_bench",neg721.bench.abs())
print(f"MAGNITUDE721 posnet bench_mean={pos721.bench.mean()*100:+.3f}% bench_med={pos721.bench.median()*100:+.3f}% "
      f"net_mean={pos721.mean_net.mean()*100:+.3f}% capture_net_sum_over_bench_sum={net_sum721/bench_sum721:.3f} "
      f"weeks_bench_above_rest20posnet_mean({rest20pos721.bench.mean()*100:+.3f}%)={int((pos721.bench>rest20pos721.bench.mean()).sum())}/3 "
      f"bench_mean_minus_rest20posnet_pp={(pos721.bench.mean()-rest20pos721.bench.mean())*100:+.3f} "
      f"bench_mean_minus_neg_ex_q1_posnet_pp={(pos721.bench.mean()-neg_rest_706[neg_rest_706.mean_net>0].bench.mean())*100:+.3f} "
      f"bench_mean_minus_rem27_pp={(pos721.bench.mean()-w701.bench.mean())*100:+.3f} "
      f"rem27_bench_mean={w701.bench.mean()*100:+.3f}% rem27_bench_max={w701.bench.max()*100:+.3f}% "
      f"rest20posnet_bench_mean={rest20pos721.bench.mean()*100:+.3f}% rest20posnet_bench_max={rest20pos721.bench.max()*100:+.3f}% "
      f"event_layer_posnet_bench_mean={rem_ex[rem_ex.wk.isin(list(pos721.wk))].bench.mean()*100:+.3f}% "
      f"week_equal_bench_mean={pos721.bench.mean()*100:+.3f}%")
# drop max-bench week (2026-W01; also deepest-exc posnet week) + full LOO
maxb721=pos721.sort_values("bench",ascending=False).iloc[0]
assert maxb721.wk=='2026-W01' and abs(float(maxb721.bench)*100-5.083)<0.001
for row in pos721.sort_values("bench",ascending=False).itertuples():
    left721=pos721[pos721.wk!=row.wk]
    rest_left721=rest6_721[rest6_721.wk!=row.wk]
    print(f"DROP721 drop={row.wk} dropped_bench={row.bench*100:+.3f}% dropped_net={row.mean_net*100:+.3f}% "
          f"dropped_exc={row.exc*100:+.3f}% left_weeks={len(left721)} left_events={int(left721.n.sum())} "
          f"left_bench_mean={left721.bench.mean()*100:+.3f}% left_bench_sum={left721.bench.sum()*100:+.3f}pp "
          f"left_net_mean={left721.mean_net.mean()*100:+.3f}% left_net_sum={left721.mean_net.sum()*100:+.3f}pp "
          f"left_exc_mean={left721.exc.mean()*100:+.3f}% left_exc_sum={left721.exc.sum()*100:+.3f}pp "
          f"left_pos_exc_weeks={int((left721.exc>0).sum())}/{len(left721)} "
          f"left_capture={float(left721.mean_net.sum())/float(left721.bench.sum()):.3f} "
          f"left_exc_share_of_original_rest6_abs={abs(float(left721.exc.sum()))/rest6_exc_abs716*100:.1f}% "
          f"left_exc_share_of_rest_ex_dropped_abs={abs(float(left721.exc.sum()))/float(rest_left721.exc.abs().sum())*100:.1f}% "
          f"negnet_share_of_rest_ex_dropped_abs={abs(float(neg721.exc.sum()))/float(rest_left721.exc.abs().sum())*100:.1f}% "
          f"bench_mean_lift_vs_full_pp={(left721.bench.mean()-pos721.bench.mean())*100:+.3f} "
          f"exc_mean_lift_vs_full_pp={(left721.exc.mean()-pos721.exc.mean())*100:+.3f}")
left_maxb721=pos721[pos721.wk!=maxb721.wk]
assert abs(left_maxb721.bench.mean()*100-3.109)<0.001
assert abs(left_maxb721.mean_net.mean()*100-1.692)<0.001
assert abs(left_maxb721.exc.mean()*100+1.416)<0.001
print(f"DROPMAX721 max_bench_week={maxb721.wk} bench={float(maxb721.bench)*100:+.3f}% "
      f"share_posnet_bench_sum={float(maxb721.bench)/bench_sum721*100:.1f}% "
      f"share_posnet_abs_exc_sum={abs(float(maxb721.exc))/exc_abs721*100:.1f}% "
      f"share_rest6_abs_exc_sum={abs(float(maxb721.exc))/rest6_exc_abs716*100:.1f}% "
      f"full_posnet_share_rest6=48.8% left2_share_of_rest_ex_dropped="
      f"{abs(float(left_maxb721.exc.sum()))/float(rest6_721[rest6_721.wk!=maxb721.wk].exc.abs().sum())*100:.1f}% "
      f"left2_bench_mean={left_maxb721.bench.mean()*100:+.3f}% left2_net_mean={left_maxb721.mean_net.mean()*100:+.3f}% "
      f"left2_exc_mean={left_maxb721.exc.mean()*100:+.3f}% left2_pos_exc=0/2 "
      f"(716 DROP716 posnet3 left_bench_mean+3.109% left_week_net_mean+1.692% left_exc_mean-1.416%)")
# event layer per posnet week (bench/net magnitudes at event grain)
for row in pos721.sort_values("bench",ascending=False).itertuples():
    ev721=rem_ex[rem_ex.wk==row.wk]
    print(f"EVENT721 {row.wk} events={len(ev721)} net_mean@0.25%={(ev721.gross.mean()-0.0025)*100:+.3f}% "
          f"@0.5%={ev721.net.mean()*100:+.3f}% @1%={(ev721.gross.mean()-0.01)*100:+.3f}% "
          f"win@0.5%={(ev721.net>0).mean()*100:.1f}% bench_mean={ev721.bench.mean()*100:+.3f}% "
          f"exc_mean={ev721.excess.mean()*100:+.3f}% exc_med={ev721.excess.median()*100:+.3f}% "
          f"events_net_pos_exc_neg={int(((ev721.net>0)&(ev721.excess<0)).sum())}/{len(ev721)}")
ev_pos721=rem_ex[rem_ex.wk.isin(list(pos721.wk))]
print(f"EVENT721 posnet3 events={len(ev_pos721)} net_mean@0.25%={(ev_pos721.gross.mean()-0.0025)*100:+.3f}% "
      f"@0.5%={ev_pos721.net.mean()*100:+.3f}% @1%={(ev_pos721.gross.mean()-0.01)*100:+.3f}% "
      f"win@0.5%={(ev_pos721.net>0).mean()*100:.1f}% bench_mean={ev_pos721.bench.mean()*100:+.3f}% "
      f"exc_mean={ev_pos721.excess.mean()*100:+.3f}% (716 EVENT716 posnet3 ref +2.076%/+1.826%/+1.326% win100.0% bench+3.611% exc-1.785%)")
assert abs(ev_pos721.bench.mean()*100-3.611)<0.001 and abs(ev_pos721.net.mean()*100-1.826)<0.001
print("TRIALS 721: 0 new parameters/filters/thresholds; posnet-3 reused verbatim from 716, bench/net shares, HHI/eff-weeks, bench ranks, drop-max-bench/LOO are descriptive arithmetic on same 3 weeks/10 events, not selection rules")
print("NOTE721 descriptive only; posnet-3 is ex-post sign split of post-hoc rest-6, concentration stats contain selection bias and are not significance; only 3 weeks/10 events, shares move mechanically when a week is dropped (both denominators printed); bench excess approx 635 caliber (lvl t->t+10, ignores exit deferral); overlapping 10d holds, adjacent weeks not independent; week-equal weighting vs event layer both printed; no同期随机 control constructed (未核实); survivorship/delisted as inherited 9y panel (未核实). Paper only, no rule/candidate claimed.")
print("DONE721")


# ---- 726: posnet top2 bench vs week-net magnitude contrast ----
# Top2 = two largest-bench posnet weeks exactly as ranked in 721
# (2026-W01, 2025-W05); rem1 = remaining posnet week (2025-W27);
# negnet3 exactly as 716. Task faces: net/bench ratios of top2 vs rem1
# vs negnet3; judge whether top2 joint force comes from bench side or
# net side. All descriptive arithmetic, 0 new parameters/filters.
print("\n== 726 POSNET TOP2 BENCH VS NET MAGNITUDE ==")
pos726=posnet716.copy(); neg726=negnet716.copy(); rest6_726=rest6_711.copy()
top2_726=pos726.sort_values("bench",ascending=False).head(2).copy()
rem1_726=pos726.sort_values("bench",ascending=False).tail(1).copy()
assert list(top2_726.wk)==['2026-W01','2025-W05'] and list(rem1_726.wk)==['2025-W27']
print(f"FUNNEL726 posnet_weeks={len(pos726)} posnet_events={int(pos726.n.sum())} "
      f"top2_weeks={list(top2_726.wk)} top2_events={int(top2_726.n.sum())} "
      f"rem1_week={list(rem1_726.wk)} rem1_events={int(rem1_726.n.sum())} "
      f"negnet_weeks={len(neg726)} negnet_events={int(neg726.n.sum())} trials_new_params=0")
# anchors to 721 output.txt verbatim values
bench_sum726=float(pos726.bench.sum()); net_sum726=float(pos726.mean_net.sum())
exc_abs726=float(pos726.exc.abs().sum())
assert abs(float(top2_726.bench.sum())/bench_sum726*100-80.4)<0.05
assert abs(float(top2_726.exc.abs().sum())/exc_abs726*100-89.5)<0.05
assert abs(float(top2_726.mean_net.sum())/net_sum726*100-71.0)<0.05
print(f"ANCHOR721_CHECK top2_bench_sum={top2_726.bench.sum()*100:+.3f}pp "
      f"share_posnet_bench_sum={float(top2_726.bench.sum())/bench_sum726*100:.1f}% "
      f"top2_net_sum={top2_726.mean_net.sum()*100:+.3f}pp "
      f"share_posnet_net_sum={float(top2_726.mean_net.sum())/net_sum726*100:.1f}% "
      f"top2_exc_sum={top2_726.exc.sum()*100:+.3f}pp "
      f"share_posnet_abs_exc_sum={float(top2_726.exc.abs().sum())/exc_abs726*100:.1f}% "
      f"share_rest6_abs_exc_sum={float(top2_726.exc.abs().sum())/rest6_exc_abs716*100:.1f}% "
      f"(721 ref bench top2 80.4% net top2 71.0% abs_exc top2 89.5%)")
def grp726(lab726,d726):
    ratios726=(d726.mean_net/d726.bench)
    print(f"GROUP726 {lab726} weeks={len(d726)} events={int(d726.n.sum())} "
          f"week_net_mean={d726.mean_net.mean()*100:+.3f}% week_net_sum={d726.mean_net.sum()*100:+.3f}pp "
          f"bench_mean={d726.bench.mean()*100:+.3f}% bench_sum={d726.bench.sum()*100:+.3f}pp "
          f"exc_mean={d726.exc.mean()*100:+.3f}% exc_sum={d726.exc.sum()*100:+.3f}pp "
          f"capture_net_sum_over_bench_sum={float(d726.mean_net.sum())/float(d726.bench.sum()):.3f} "
          f"weekly_net_over_bench_mean={ratios726.mean():.3f} weekly_net_over_bench_med={ratios726.median():.3f} "
          f"weekly_net_over_bench_min={ratios726.min():.3f} weekly_net_over_bench_max={ratios726.max():.3f} "
          f"net_range_pp={(d726.mean_net.max()-d726.mean_net.min())*100:.3f} "
          f"bench_range_pp={(d726.bench.max()-d726.bench.min())*100:.3f} "
          f"abs_net_mean_over_abs_bench_mean={abs(float(d726.mean_net.mean()))/abs(float(d726.bench.mean())):.3f} "
          f"share_posnet_bench_sum={(f'{float(d726.bench.sum())/bench_sum726*100:.1f}%' if lab726 in ('top2','rem1') else 'NA')} "
          f"share_posnet_net_sum={(f'{float(d726.mean_net.sum())/net_sum726*100:.1f}%' if lab726 in ('top2','rem1') else 'NA')} "
          f"share_posnet_abs_exc_sum={(f'{float(d726.exc.abs().sum())/exc_abs726*100:.1f}%' if lab726 in ('top2','rem1') else 'NA')} "
          f"share_rest6_abs_exc_sum={float(d726.exc.abs().sum())/rest6_exc_abs716*100:.1f}%")
grp726("top2",top2_726); grp726("rem1",rem1_726)
grp726("posnet3",pos726); grp726("negnet3",neg726)
for lab726,d726 in [("top2",top2_726),("rem1",rem1_726),("negnet3",neg726)]:
    for row in d726.sort_values("bench",ascending=False).itertuples():
        print(f"WEEK726 {lab726} {row.wk} {row.first_date}..{row.last_date} n={int(row.n)} "
              f"week_net={row.mean_net*100:+.3f}% bench={row.bench*100:+.3f}% "
              f"week_excess={row.exc*100:+.3f}% net_over_bench={row.mean_net/row.bench:.3f} "
              f"abs_net_over_abs_bench={abs(float(row.mean_net))/abs(float(row.bench)):.3f} "
              f"gap_abs_bench_minus_abs_net_pp={(abs(float(row.bench))-abs(float(row.mean_net)))*100:+.3f}")
# decomposition of mean differences: exc_diff = net_diff - bench_diff
def decomp726(lab726,a726,b726):
    nd726=(a726.mean_net.mean()-b726.mean_net.mean())*100
    bd726=(a726.bench.mean()-b726.bench.mean())*100
    ed726=(a726.exc.mean()-b726.exc.mean())*100
    print(f"DECOMP726 {lab726} exc_mean_diff_pp={ed726:+.3f} = net_mean_diff_pp{nd726:+.3f} "
          f"- bench_mean_diff_pp{bd726:+.3f} bench_side_pp={-bd726:+.3f} "
          f"bench_side_share_of_exc_diff={(-bd726/ed726*100 if ed726!=0 else float('nan')):.1f}% "
          f"net_side_share_of_exc_diff={(nd726/ed726*100 if ed726!=0 else float('nan')):.1f}% "
          f"net_mean_ratio={float(a726.mean_net.mean())/float(b726.mean_net.mean()):.3f} "
          f"bench_mean_ratio={float(a726.bench.mean())/float(b726.bench.mean()):.3f} "
          f"abs_net_mean_ratio={abs(float(a726.mean_net.mean()))/abs(float(b726.mean_net.mean())):.3f} "
          f"abs_bench_mean_ratio={abs(float(a726.bench.mean()))/abs(float(b726.bench.mean())):.3f}")
decomp726("top2_minus_rem1",top2_726,rem1_726)
# within top2: larger-bench week minus smaller-bench week
t2a726=top2_726.sort_values("bench",ascending=False).head(1)
t2b726=top2_726.sort_values("bench",ascending=False).tail(1)
decomp726("top2_week1_minus_week2",t2a726,t2b726)
decomp726("top2_minus_negnet3",top2_726,neg726)
decomp726("rem1_minus_negnet3",rem1_726,neg726)
# event layer for top2 / rem1 / negnet3
for lab726,d726 in [("top2",top2_726),("rem1",rem1_726),("negnet3",neg726)]:
    ev726=rem_ex[rem_ex.wk.isin(list(d726.wk))]
    print(f"EVENT726 {lab726} events={len(ev726)} net_mean@0.25%={(ev726.gross.mean()-0.0025)*100:+.3f}% "
          f"@0.5%={ev726.net.mean()*100:+.3f}% @1%={(ev726.gross.mean()-0.01)*100:+.3f}% "
          f"win@0.5%={(ev726.net>0).mean()*100:.1f}% bench_mean={ev726.bench.mean()*100:+.3f}% "
          f"exc_mean={ev726.excess.mean()*100:+.3f}% exc_med={ev726.excess.median()*100:+.3f}% "
          f"events_net_pos_exc_neg={int(((ev726.net>0)&(ev726.excess<0)).sum())}/{len(ev726)} "
          f"events_net_neg_exc_neg={int(((ev726.net<=0)&(ev726.excess<0)).sum())}/{len(ev726)}")
print("TRIALS 726: 0 new parameters/filters/thresholds; top2/rem1 split is 721 bench ranking verbatim, negnet3 reused from 716, net/bench ratios and mean-difference decomposition are descriptive arithmetic on same 6 weeks/17 events, not selection rules")
print("NOTE726 descriptive only; top2 is ex-post bench-rank split of ex-post sign split of post-hoc rest-6, stats contain selection bias and are not significance; only 2+1+3 weeks/6+4+7 events; bench excess approx 635 caliber (lvl t->t+10, ignores exit deferral); overlapping 10d holds, adjacent weeks not independent; week-equal weighting vs event layer both printed; no同期随机 control constructed (未核实); survivorship/delisted as inherited 9y panel (未核实). Paper only, no rule/candidate claimed.")
print("DONE726")


# ---- 731: top2 two-week bench-gap composition, per-event net/bench ----
# 726 top2 internal: 2026-W01 minus 2025-W05 exc diff -0.688pp =
# net diff +0.392pp - bench diff +1.079pp, bench side 156.9%.
# This section lists every event of the two weeks and of rem1
# (2025-W27), pairwise cross-week differences, within-week ranges vs
# between-week gaps, and leave-one-event-out (LOO) decomposition
# stability. Descriptive arithmetic only, 0 new parameters/filters.
print("\n== 731 TOP2 WEEK GAP PER-EVENT ==")
ev731={wk: rem_ex[rem_ex.wk==wk].sort_values(["date","sym"]).copy()
       for wk in ["2026-W01","2025-W05","2025-W27"]}
assert [len(ev731[w]) for w in ev731]==[3,3,4]
# anchor to 726 WEEK726/DECOMP726 printed values
for wk,net_r,bench_r,exc_r in [("2026-W01",2.164,5.083,-2.918),
                               ("2025-W05",1.773,4.003,-2.231),
                               ("2025-W27",1.612,2.214,-0.602)]:
    e=ev731[wk]
    assert abs(e.net.mean()*100-net_r)<0.001
    assert abs(e.bench.mean()*100-bench_r)<0.001
    assert abs(e.excess.mean()*100-exc_r)<0.001
nd731=(ev731["2026-W01"].net.mean()-ev731["2025-W05"].net.mean())*100
bd731=(ev731["2026-W01"].bench.mean()-ev731["2025-W05"].bench.mean())*100
ed731=(ev731["2026-W01"].excess.mean()-ev731["2025-W05"].excess.mean())*100
assert abs(nd731-0.392)<0.001 and abs(bd731-1.079)<0.001 and abs(ed731+0.688)<0.001
assert abs(-bd731/ed731*100-156.9)<0.05
print(f"ANCHOR726_CHECK W01-W05 net_diff_pp={nd731:+.3f} bench_diff_pp={bd731:+.3f} "
      f"exc_diff_pp={ed731:+.3f} bench_side_share={-bd731/ed731*100:.1f}% "
      f"net_side_share={nd731/ed731*100:.1f}% (726 DECOMP726 top2_week1_minus_week2 ref "
      f"+0.392/+1.079/-0.688 bench 156.9% net -56.9%) trials_new_params=0")
for wk in ["2026-W01","2025-W05","2025-W27"]:
    e=ev731[wk]
    for r in e.itertuples():
        print(f"EV731 {wk} {r.date} {r.sym} net@0.5%={r.net*100:+.3f}% bench={r.bench*100:+.3f}% "
              f"exc={r.excess*100:+.3f}% net_over_bench={r.net/r.bench:.3f}")
    for col in ["net","bench","excess"]:
        s=e[col]*100
        print(f"STAT731 {wk} {col} n={len(e)} entry_days={e.date.nunique()} mean={s.mean():+.3f}% "
              f"med={s.median():+.3f}% min={s.min():+.3f}% max={s.max():+.3f}% "
              f"range_pp={s.max()-s.min():.3f} sd_pp={(s.std(ddof=1) if len(s)>1 else 0.0):.3f}")
    rat=e.net/e.bench
    print(f"STAT731 {wk} net_over_bench mean={rat.mean():.3f} med={rat.median():.3f} "
          f"min={rat.min():.3f} max={rat.max():.3f} events_net_pos_exc_neg="
          f"{int(((e.net>0)&(e.excess<0)).sum())}/{len(e)}")
def decomp731(lab,a,b):
    nd=(a.net.mean()-b.net.mean())*100; bd=(a.bench.mean()-b.bench.mean())*100
    ed=(a.excess.mean()-b.excess.mean())*100
    print(f"DECOMP731 {lab} exc_diff_pp={ed:+.3f} = net_diff_pp{nd:+.3f} - bench_diff_pp{bd:+.3f} "
          f"bench_side_share={(-bd/ed*100 if ed!=0 else float('nan')):.1f}% "
          f"net_side_share={(nd/ed*100 if ed!=0 else float('nan')):.1f}%")
    return nd,bd,ed
decomp731("W01_minus_W05",ev731["2026-W01"],ev731["2025-W05"])
decomp731("W01_minus_rem1",ev731["2026-W01"],ev731["2025-W27"])
decomp731("W05_minus_rem1",ev731["2025-W05"],ev731["2025-W27"])
# median contrast (medians need not decompose exactly; printed as-is)
for lab,a,b in [("W01_minus_W05",ev731["2026-W01"],ev731["2025-W05"]),
                ("W01_minus_rem1",ev731["2026-W01"],ev731["2025-W27"]),
                ("W05_minus_rem1",ev731["2025-W05"],ev731["2025-W27"])]:
    print(f"MED731 {lab} med_net_diff_pp={(a.net.median()-b.net.median())*100:+.3f} "
          f"med_bench_diff_pp={(a.bench.median()-b.bench.median())*100:+.3f} "
          f"med_exc_diff_pp={(a.excess.median()-b.excess.median())*100:+.3f}")
# all cross-week event pairs
for lab,a,b in [("W01xW05",ev731["2026-W01"],ev731["2025-W05"]),
                ("W01xrem1",ev731["2026-W01"],ev731["2025-W27"]),
                ("W05xrem1",ev731["2025-W05"],ev731["2025-W27"])]:
    pr=[((x.net-y.net)*100,(x.bench-y.bench)*100,(x.excess-y.excess)*100)
        for x in a.itertuples() for y in b.itertuples()]
    print(f"PAIR731 {lab} pairs={len(pr)} net_diff_pos={sum(p[0]>0 for p in pr)}/{len(pr)} "
          f"net_diff_range_pp=[{min(p[0] for p in pr):+.3f},{max(p[0] for p in pr):+.3f}] "
          f"bench_diff_pos={sum(p[1]>0 for p in pr)}/{len(pr)} "
          f"bench_diff_range_pp=[{min(p[1] for p in pr):+.3f},{max(p[1] for p in pr):+.3f}] "
          f"exc_diff_neg={sum(p[2]<0 for p in pr)}/{len(pr)} "
          f"bench_diff_gt_net_diff={sum(p[1]>p[0] for p in pr)}/{len(pr)}")
# within-week range vs between-week mean gap (W01 vs W05)
for col,gap in [("net",nd731),("bench",bd731)]:
    r1=(ev731["2026-W01"][col].max()-ev731["2026-W01"][col].min())*100
    r2=(ev731["2025-W05"][col].max()-ev731["2025-W05"][col].min())*100
    print(f"RANGE731 {col} W01_within_range_pp={r1:.3f} W05_within_range_pp={r2:.3f} "
          f"between_mean_gap_pp={gap:+.3f} W01_range_over_gap={r1/abs(gap):.2f} "
          f"W05_range_over_gap={r2/abs(gap):.2f}")
# leave-one-event-out stability of the W01-W05 decomposition
loo731=[]
for side in ["2026-W01","2025-W05"]:
    e=ev731[side]
    for idx in e.index:
        a=ev731["2026-W01"].drop(idx) if side=="2026-W01" else ev731["2026-W01"]
        b=ev731["2025-W05"].drop(idx) if side=="2025-W05" else ev731["2025-W05"]
        nd=(a.net.mean()-b.net.mean())*100; bd=(a.bench.mean()-b.bench.mean())*100
        ed=nd-bd; loo731.append((nd,bd,ed))
        r=e.loc[idx]
        print(f"LOO731 drop {side} {r.date} {r.sym} net_diff_pp={nd:+.3f} bench_diff_pp={bd:+.3f} "
              f"exc_diff_pp={ed:+.3f} bench_side_share={(-bd/ed*100 if ed!=0 else float('nan')):.1f}%")
print(f"LOO731_SUMMARY drops={len(loo731)} net_diff_range_pp=[{min(x[0] for x in loo731):+.3f},"
      f"{max(x[0] for x in loo731):+.3f}] bench_diff_range_pp=[{min(x[1] for x in loo731):+.3f},"
      f"{max(x[1] for x in loo731):+.3f}] exc_diff_neg={sum(x[2]<0 for x in loo731)}/{len(loo731)} "
      f"bench_diff_pos={sum(x[1]>0 for x in loo731)}/{len(loo731)} "
      f"net_diff_pos={sum(x[0]>0 for x in loo731)}/{len(loo731)}")
print("TRIALS 731: 0 new parameters/filters/thresholds; top2/rem1 weeks reused verbatim from 726/721, per-event listing, pairwise differences, within-vs-between ranges and LOO are descriptive arithmetic on same 3 weeks/10 events, not selection rules")
print("NOTE731 descriptive only; top2 is ex-post bench-rank split of ex-post sign split of post-hoc rest-6, stats contain selection bias and are not significance; only 3+3+4 events, mean decomposition shares are mechanically sensitive to single events (LOO printed); bench is entry-date level (lvl t->t+10, 635 approx caliber, ignores exit deferral) so same-entry-date events share one bench value; overlapping 10d holds, weeks not independent; no同期随机 control constructed (未核实); survivorship/delisted as inherited 9y panel (未核实). Paper only, no rule/candidate claimed.")
print("DONE731")
