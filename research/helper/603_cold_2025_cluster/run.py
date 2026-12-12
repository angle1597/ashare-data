"""603 cold 2025 significant-year decomposition, descriptive only; construction verbatim from 598/593/588. Event construction verbatim from 588 (582/551/577/579, zero new params): 9y panel elig/mask, gate above[s], s=t-1, buy t close (skip sealed limit-up/suspended), sell +10d close (defer sealed limit-down/suspended up to 60d/panel end), gate-open events only, net=gross-0.5% (cost sensitivity 0.25/1% by shifting gross). Compare event-weighted vs entry-day-equal-weighted (mean within entry day, then mean over days); weekly-t: event version = ISO-week mean of events; day version = ISO-week mean of day-means; t across weeks. Also entry-day cluster-robust SE/t for event mean, one-way ICC/design-effect/effective-n by entry day, day-mean autocorrelation lags1/5/10 (overlap diagnostic). Eras 2018-20/2021-23/2024-26 + full + 2021-26 + yearly. Paper only, no filter derived."""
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

# ---- 603 analysis: decompose 2025 (598 week-cluster t=+3.191), descriptive only ----
dates=np.array([days[t] for t in ev_t])
df=pd.DataFrame({"t":ev_t,"date":dates,"year":years,"month":np.array([x[:7] for x in dates]),
                 "wk":wk_key,"net":ev_net,"gross":ev_gross})
def cluster_stats(sub):
    n=len(sub); m=sub["net"].mean(); resid=sub["net"]-m
    S=resid.groupby(sub["wk"]).sum().values; G=len(S)
    var=(G/(G-1))*np.sum(S**2)/n**2 if G>1 else np.nan
    se=np.sqrt(var)
    # day cluster
    Sd=resid.groupby(sub["t"]).sum().values; Gd=len(Sd)
    vard=(Gd/(Gd-1))*np.sum(Sd**2)/n**2 if Gd>1 else np.nan
    naive_t=m/(sub["net"].std(ddof=1)/np.sqrt(n))
    return dict(n=n,days=sub["t"].nunique(),weeks=G,mean=m,se=se,t=m/se,
                t_day=m/np.sqrt(vard),naive_t=naive_t)
def day_frame(sub):
    return sub.groupby(["t","date","wk","month"],as_index=False).agg(
        day_net=("net","mean"),day_gross=("gross","mean"),cnt=("net","size"))
def week_frame(sub):
    d=day_frame(sub)
    w=sub.groupby("wk").agg(events=("net","size"),event_mean=("net","mean"),sum_net=("net","sum"),
                            first=("date","min"),last=("date","max")).reset_index()
    wd=d.groupby("wk").agg(entry_days=("t","nunique"),dayeq_mean=("day_net","mean"),
                           day_min=("day_net","min"),day_max=("day_net","max")).reset_index()
    w=w.merge(wd,on="wk")
    w["S_resid"]=w["sum_net"]-w["events"]*sub["net"].mean()  # cluster score contribution vs sub mean
    return w
def qstr(x):
    qs=[0,.05,.10,.25,.50,.75,.90,.95,1]
    return " ".join(f"p{int(q*100)}={np.quantile(x,q)*100:+.3f}%" for q in qs)
def dist_line(lab,x):
    x=np.asarray(x,float)
    print(f"DIST {lab} n={len(x)} mean={x.mean()*100:+.3f}% sd={x.std(ddof=1)*100:.3f}% {qstr(x)} "
          f"pos={(x>0).mean()*100:.1f}% lt-10%={(x<-0.10).mean()*100:.1f}% lt-5%={(x<-0.05).mean()*100:.1f}% "
          f"lt-2%={(x<-0.02).mean()*100:.1f}% gt+5%={(x>0.05).mean()*100:.1f}% gt+10%={(x>0.10).mean()*100:.1f}%")

sub=df[df["year"]==2025].copy(); st=cluster_stats(sub)
day=day_frame(sub); wk=week_frame(sub)
print(f"\nCHECK2025 events={st['n']} entry_days={st['days']} weeks={st['weeks']} event_net_mean={st['mean']*100:+.3f}% "
      f"dayeq_net_mean={day['day_net'].mean()*100:+.3f}% cluster_week_t={st['t']:+.3f} cluster_week_se={st['se']*100:.3f}% "
      f"cluster_day_t={st['t_day']:+.3f} naive_t={st['naive_t']:+.3f} ref598 events=1154 days=174 weeks=44 mean=+1.973% dayeq=+2.430% t=+3.191 se=0.618%")
print(f"COST2025 event_mean@0.25%={(sub['gross'].mean()-0.0025)*100:+.3f}% @0.5%={st['mean']*100:+.3f}% @1%={(sub['gross'].mean()-0.01)*100:+.3f}% "
      f"dayeq@0.25%={(day['day_gross'].mean()-0.0025)*100:+.3f}% @0.5%={day['day_net'].mean()*100:+.3f}% @1%={(day['day_gross'].mean()-0.01)*100:+.3f}%")

print("\n=== 2025 structure: events/day, days/week, events/week ===")
for lab,x in [("events_per_entry_day",day["cnt"].values),("entry_days_per_week",wk["entry_days"].values),
              ("events_per_week",wk["events"].values)]:
    x=np.asarray(x,float)
    print(f"STRUCT {lab} mean={x.mean():.2f} median={np.median(x):.1f} p10={np.quantile(x,.1):.1f} p90={np.quantile(x,.9):.1f} min={x.min():.0f} max={x.max():.0f}")
print(f"STRUCT weeks_with_1day={(wk['entry_days']==1).sum()}/{len(wk)} weeks_with_5days={(wk['entry_days']==5).sum()}/{len(wk)} "
      f"months_present={sub['month'].nunique()} first={sub['date'].min()} last={sub['date'].max()}")

print("\n=== 2025 distributions (net, 0.5% cost) ===")
dist_line("2025_event",sub["net"].values)
dist_line("2025_dayeq",day["day_net"].values)
dist_line("2025_week_event_mean",wk["event_mean"].values)
dist_line("2025_week_dayeq_mean",wk["dayeq_mean"].values)
# trimmed dayeq means (descriptive robustness, fixed 5% each tail)
ds=np.sort(day["day_net"].values); k=int(np.floor(0.05*len(ds)))
print(f"TRIM dayeq drop_top{k}_days_mean={ds[:-k].mean()*100:+.3f}% drop_bottom{k}_days_mean={ds[k:].mean()*100:+.3f}% "
      f"trim_both{k}_mean={ds[k:-k].mean()*100:+.3f}% median={np.median(ds)*100:+.3f}%")
print(f"WEEKSIGN week_event_mean_pos={(wk['event_mean']>0).sum()}/{len(wk)} ({(wk['event_mean']>0).mean()*100:.1f}%) "
      f"week_dayeq_pos={(wk['dayeq_mean']>0).sum()}/{len(wk)} ({(wk['dayeq_mean']>0).mean()*100:.1f}%) "
      f"week_event_median={wk['event_mean'].median()*100:+.3f}% week_dayeq_median={wk['dayeq_mean'].median()*100:+.3f}%")

print("\n=== 2025 worst/best weeks (by week event mean) ===")
for tag,part in [("WORST",wk.nsmallest(5,"event_mean")),("BEST",wk.nlargest(5,"event_mean"))]:
    for _,r in part.iterrows():
        print(f"{tag}WEEK {r['wk']} {r['first']}..{r['last']} events={int(r['events'])} entry_days={int(r['entry_days'])} "
              f"event_mean={r['event_mean']*100:+.3f}% dayeq_mean={r['dayeq_mean']*100:+.3f}% sum_net={r['sum_net']*100:+.1f}pp S_resid={r['S_resid']*100:+.1f}pp day_min={r['day_min']*100:+.3f}%")
print("\n=== 2025 worst/best entry days (day-equal mean) ===")
for tag,part in [("WORST",day.nsmallest(5,"day_net")),("BEST",day.nlargest(5,"day_net"))]:
    for _,r in part.iterrows():
        print(f"{tag}DAY {r['date']} wk={r['wk']} events={int(r['cnt'])} day_net={r['day_net']*100:+.3f}%")

print("\n=== concentration & leave-out (descriptive) ===")
tot_ev=sub["net"].sum(); tot_day=day["day_net"].sum()
for kk in (1,3,5,10):
    print(f"CONC top{kk}_weeks_sum_share={wk.nlargest(kk,'sum_net')['sum_net'].sum()/tot_ev*100:.1f}%of_event_sum "
          f"bottom{kk}_weeks_sum_share={wk.nsmallest(kk,'sum_net')['sum_net'].sum()/tot_ev*100:.1f}% "
          f"top{kk}_days_share={day.nlargest(kk,'day_net')['day_net'].sum()/tot_day*100:.1f}%of_dayeq_sum "
          f"bottom{kk}_days_share={day.nsmallest(kk,'day_net')['day_net'].sum()/tot_day*100:.1f}%")
loo=[]
for w in wk["wk"]:
    s=cluster_stats(sub[sub["wk"]!=w]); loo.append((w,s["t"],s["mean"],s["n"]))
loo_sorted=sorted(loo,key=lambda z:z[1])
print(f"LOO_WEEK cluster_t_min={loo_sorted[0][1]:+.3f} (drop {loo_sorted[0][0]}) cluster_t_max={loo_sorted[-1][1]:+.3f} (drop {loo_sorted[-1][0]}) "
      f"loo_t_below_1.96={sum(1 for _,tt,_,_ in loo if tt<1.96)}/{len(loo)}")
for kk in (1,3,5):
    for tag,drop in [("drop_top",wk.nlargest(kk,"sum_net")["wk"]),("drop_bottom",wk.nsmallest(kk,"sum_net")["wk"])]:
        s=cluster_stats(sub[~sub["wk"].isin(drop)])
        print(f"DROPWEEK {tag}{kk} weeks={list(drop)} events={s['n']} event_mean={s['mean']*100:+.3f}% cluster_week_t={s['t']:+.3f} se={s['se']*100:.3f}%")

print("\n=== 2025 monthly ===")
for m,part in sub.groupby("month"):
    s=cluster_stats(part); dd=day_frame(part)
    print(f"MONTH {m} events={s['n']} entry_days={s['days']} weeks={s['weeks']} event_mean={s['mean']*100:+.3f}% "
          f"dayeq_mean={dd['day_net'].mean()*100:+.3f}% dayeq_median={dd['day_net'].median()*100:+.3f}% day_min={dd['day_net'].min()*100:+.3f}%")

print("\n=== comparators: yearly + pooled (body vs left-tail) ===")
def comp(lab,part):
    s=cluster_stats(part); dd=day_frame(part); ww=week_frame(part); x=dd["day_net"].values
    worst=ww.loc[ww["event_mean"].idxmin()]
    print(f"COMP {lab} events={s['n']} entry_days={s['days']} weeks={s['weeks']} event_mean={s['mean']*100:+.3f}% cluster_week_t={s['t']:+.3f} se={s['se']*100:.3f}% "
          f"dayeq_mean={x.mean()*100:+.3f}% dayeq_p5={np.quantile(x,.05)*100:+.3f}% p10={np.quantile(x,.10)*100:+.3f}% p25={np.quantile(x,.25)*100:+.3f}% "
          f"median={np.median(x)*100:+.3f}% p75={np.quantile(x,.75)*100:+.3f}% min={x.min()*100:+.3f}% "
          f"day_pos={(x>0).mean()*100:.1f}% day_lt-5%={(x<-0.05).mean()*100:.1f}% week_pos={(ww['event_mean']>0).mean()*100:.1f}% "
          f"worst_week={worst['wk']} worst_week_event_mean={worst['event_mean']*100:+.3f}% (n={int(worst['events'])})")
for y in range(2018,2027):
    part=df[df["year"]==y]
    if len(part): comp(str(y),part)
comp("2021-22sig",df[df["year"].isin([2021,2022])])
comp("2021-23",df[(df["year"]>=2021)&(df["year"]<=2023)])
comp("2024-26",df[df["year"]>=2024])
comp("all_excl2025",df[df["year"]!=2025])
comp("all",df)

print("\nTRIALS 1 frozen rule; descriptive decomposition of 2025 only + yearly/pooled comparators; 0 new parameter sets, 0 filters derived, no parameter scan")
print("NOTE week-cluster t is 593/598 cluster-robust t for EVENT-weighted mean (cluster=ISO week); dayeq distribution reported alongside, different weighting; |t|>=1.96 descriptive only, no p-value/multiple-testing/HAC correction; 10d overlap across weeks remains; pooled overlapping events not a portfolio (no terminal/drawdown); net=gross-flat cost, extra slippage unverified; survivorship/delisted unverified. Paper only, no candidate.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
