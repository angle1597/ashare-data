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

# ---- 608 appended: top5-week concentration by year, same caliber as 603 CONC ----
# 603 caliber: weeks ranked by week sum_net (sum of event net in ISO week);
# share = top-k weeks sum_net / total event net sum of that year. When the yearly
# total is <=0 or near zero this share flips sign / explodes, so also report
# top5 sum / sum of positive weeks only (well-defined every year) as auxiliary.
print("\n=== 608 top-k week concentration by year (603 caliber) ===")
assert st['n']==1154 and st['days']==174 and st['weeks']==44
assert abs(st['mean']*100-1.973)<0.0005 and abs(day['day_net'].mean()*100-2.430)<0.0005
assert abs(st['t']-3.191)<0.0005 and abs(st['se']*100-0.618)<0.0005
for kk,ref in [(1,17.1),(3,36.8),(5,53.9),(10,87.0)]:
    sh=wk.nlargest(kk,'sum_net')['sum_net'].sum()/tot_ev*100
    assert round(sh,1)==ref, (kk,sh,ref)
assert round(wk.nsmallest(5,'sum_net')['sum_net'].sum()/tot_ev*100,1)==-35.4
print("ASSERT603 OK 2025 events=1154 days=174 weeks=44 mean=+1.973% dayeq=+2.430% t=+3.191 se=0.618% top1/3/5/10=17.1/36.8/53.9/87.0% bottom5=-35.4%")

rows608=[]
for y in range(2018,2027):
    part=df[df["year"]==y]
    if not len(part): continue
    s=cluster_stats(part); ww=week_frame(part); tot=part["net"].sum()
    pos_sum=ww.loc[ww["sum_net"]>0,"sum_net"].sum(); neg_sum=ww.loc[ww["sum_net"]<0,"sum_net"].sum()
    def share(k,top=True):
        if len(ww)<k: return np.nan
        v=(ww.nlargest(k,"sum_net") if top else ww.nsmallest(k,"sum_net"))["sum_net"].sum()
        return v/tot*100 if tot!=0 else np.nan
    top5=ww.nlargest(5,"sum_net"); k10=int(np.ceil(0.10*len(ww)))
    drop5=cluster_stats(part[~part["wk"].isin(top5["wk"])]) if len(ww)>5 else None
    r=dict(year=y,events=s['n'],weeks=len(ww),mean=s['mean'],t=s['t'],tot_pp=tot*100,
           top1=share(1),top3=share(3),top5=share(5),top10=share(10),bot5=share(5,False),
           top5_pp=top5["sum_net"].sum()*100,pos_pp=pos_sum*100,neg_pp=neg_sum*100,
           top5_of_pos=top5["sum_net"].sum()/pos_sum*100 if pos_sum>0 else np.nan,
           top5_ev_share=top5["events"].sum()/s['n']*100,k10=k10,top10pct=share(k10),
           top10pct_of_pos=ww.nlargest(k10,"sum_net")["sum_net"].sum()/pos_sum*100 if pos_sum>0 else np.nan,
           t_drop_top5=drop5['t'] if drop5 else np.nan,
           mean_drop_top5=drop5['mean'] if drop5 else np.nan,
           top5_wks=list(top5["wk"]))
    rows608.append(r)
    print(f"YEARCONC {y} events={r['events']} weeks={r['weeks']} event_mean={r['mean']*100:+.3f}% cluster_week_t={r['t']:+.3f} "
          f"total_net_sum={r['tot_pp']:+.1f}pp top1={r['top1']:.1f}% top3={r['top3']:.1f}% top5={r['top5']:.1f}% top10={r['top10']:.1f}% bottom5={r['bot5']:.1f}% "
          f"top5_sum={r['top5_pp']:+.1f}pp pos_weeks_sum={r['pos_pp']:+.1f}pp neg_weeks_sum={r['neg_pp']:+.1f}pp top5_of_pos={r['top5_of_pos']:.1f}% "
          f"top5_events_share={r['top5_ev_share']:.1f}% top5_of_weeks={5/r['weeks']*100:.1f}% k10pct={r['k10']} top10pct={r['top10pct']:.1f}% top10pct_of_pos={r['top10pct_of_pos']:.1f}% "
          f"drop_top5_mean={r['mean_drop_top5']*100:+.3f}% drop_top5_t={r['t_drop_top5']:+.3f} top5_wks={r['top5_wks']}")
pos_years=[r for r in rows608 if r['tot_pp']>0]; neg_years=[r for r in rows608 if r['tot_pp']<=0]
r25=[r for r in rows608 if r['year']==2025][0]
assert round(r25['top5'],1)==53.9 and round(r25['t_drop_top5'],3)==1.791
def med(vals): return float(np.median(vals))
print(f"SUMMARY608 positive_total_years={[r['year'] for r in pos_years]} top5_shares={[round(r['top5'],1) for r in pos_years]} "
      f"median_top5_pos_years={med([r['top5'] for r in pos_years]):.1f}% median_top5_pos_years_excl2025={med([r['top5'] for r in pos_years if r['year']!=2025]):.1f}% "
      f"2025_rank_top5_among_pos_years={1+sum(1 for r in pos_years if r['top5']>r25['top5'])}/{len(pos_years)} (1=most concentrated)")
print(f"SUMMARY608 nonpositive_total_years={[r['year'] for r in neg_years]} top5_shares_raw={[round(r['top5'],1) for r in neg_years]} "
      f"(share sign flips/explodes when yearly total<=0 or near zero; not comparable as concentration)")
print(f"SUMMARY608 top5_of_pos_all_years={[(r['year'],round(r['top5_of_pos'],1)) for r in rows608]} "
      f"median={med([r['top5_of_pos'] for r in rows608]):.1f}% median_excl2025={med([r['top5_of_pos'] for r in rows608 if r['year']!=2025]):.1f}% "
      f"2025={r25['top5_of_pos']:.1f}% 2025_rank={1+sum(1 for r in rows608 if r['top5_of_pos']>r25['top5_of_pos'])}/{len(rows608)}")
print(f"SUMMARY608 top10pct_of_pos_all_years={[(r['year'],r['k10'],round(r['top10pct_of_pos'],1)) for r in rows608]} "
      f"median={med([r['top10pct_of_pos'] for r in rows608]):.1f}% median_excl2025={med([r['top10pct_of_pos'] for r in rows608 if r['year']!=2025]):.1f}% 2025={r25['top10pct_of_pos']:.1f}%")
print(f"SUMMARY608 weeks_by_year={[(r['year'],r['weeks']) for r in rows608]} top5_events_share={[(r['year'],round(r['top5_ev_share'],1)) for r in rows608]}")

# ---- 614 appended: yearly t after dropping each year's top-5 weeks (608 caliber) ----
# Top-5 = 5 ISO weeks with largest week sum_net within that entry year (608/603 caliber).
# One-sided post-hoc trim: mechanically lowers the mean, and removes an unequal share of
# weeks/events across years, so ex-top5 t is a descriptive body check, NOT an unbiased
# significance test. Bands are descriptive only: t>=1.96 / 1.00<=t<1.96 / 0<=t<1.00 / t<0.
# tcrit = two-sided 5% Student-t critical value with G-1 df (G=remaining weeks), shown
# because small-G years (e.g. 2018 ex G=7) make the normal 1.96 too lenient.
from scipy.stats import t as _student_t
print("\n=== 614 yearly ex-top5-week t full table (608 caliber, descriptive) ===")
REF608={2018:(-0.986,-3.268,-2.686,12),2019:(-0.017,-1.692,-1.627,32),
        2020:(-2.258,-3.024,-4.907,37),2021:(2.202,0.152,0.328,39),
        2022:(2.598,0.403,0.713,34),2023:(1.337,-0.459,-0.869,32),
        2024:(-0.803,-7.639,-3.462,30),2025:(3.191,1.162,1.791,44),
        2026:(1.151,-1.181,-1.341,24)}
def band(tt):
    return "t>=1.96" if tt>=1.96 else ("1.00<=t<1.96" if tt>=1.00 else ("0<=t<1.00" if tt>=0 else "t<0"))
rows614=[]; drop_keys=set()
for y in range(2018,2027):
    part=df[df["year"]==y]
    if not len(part): continue
    s=cluster_stats(part); ww=week_frame(part)
    top5=ww.nlargest(5,"sum_net"); bot5=ww.nsmallest(5,"sum_net")
    for w in top5["wk"]: drop_keys.add((y,w))
    ex=part[~part["wk"].isin(top5["wk"])]; se_=cluster_stats(ex)
    ex_day=day_frame(ex); ex_wk=week_frame(ex)
    sb=cluster_stats(part[~part["wk"].isin(bot5["wk"])])
    ref=REF608[y]
    assert round(s['t'],3)==ref[0] and round(se_['mean']*100,3)==ref[1] \
        and round(se_['t'],3)==ref[2] and s['weeks']==ref[3], (y,s,se_,ref)
    r=dict(year=y,events=s['n'],days=s['days'],weeks=s['weeks'],mean=s['mean'],se=s['se'],t=s['t'],
           tcrit=float(_student_t.ppf(0.975,s['weeks']-1)),
           rm_events=s['n']-se_['n'],rm_weeks=5,ex_events=se_['n'],ex_days=se_['days'],
           ex_weeks=se_['weeks'],ex_mean=se_['mean'],ex_se=se_['se'],ex_t=se_['t'],
           ex_tcrit=float(_student_t.ppf(0.975,se_['weeks']-1)),
           ex_dayeq=ex_day["day_net"].mean(),ex_dayeq_med=ex_day["day_net"].median(),
           ex_week_pos=(ex_wk["event_mean"]>0).mean()*100,
           bot5_mean=sb['mean'],bot5_t=sb['t'],top5_wks=list(top5["wk"]))
    r['dt']=r['ex_t']-r['t']; r['dmean_pp']=(r['ex_mean']-r['mean'])*100
    r['rm_week_share']=5/r['weeks']*100; r['rm_ev_share']=r['rm_events']/r['events']*100
    r['mean_retain']=r['ex_mean']/r['mean']*100 if r['mean']>0 else np.nan
    rows614.append(r)
    print(f"YEAR614 {y} full_events={r['events']} full_days={r['days']} full_weeks={r['weeks']} "
          f"full_mean={r['mean']*100:+.3f}% full_se={r['se']*100:.3f}% full_t={r['t']:+.3f} full_tcrit_Gm1={r['tcrit']:.3f} band_full={band(r['t'])} | "
          f"removed_weeks=5 ({r['rm_week_share']:.1f}%of_weeks) removed_events={r['rm_events']} ({r['rm_ev_share']:.1f}%of_events) top5_wks={r['top5_wks']} | "
          f"ex_events={r['ex_events']} ex_days={r['ex_days']} ex_weeks={r['ex_weeks']} ex_mean={r['ex_mean']*100:+.3f}% ex_se={r['ex_se']*100:.3f}% "
          f"ex_t={r['ex_t']:+.3f} ex_tcrit_Gm1={r['ex_tcrit']:.3f} band_ex={band(r['ex_t'])} dt={r['dt']:+.3f} dmean={r['dmean_pp']:+.3f}pp "
          f"mean_retain_vs_full={r['mean_retain']:.1f}% ex_dayeq_mean={r['ex_dayeq']*100:+.3f}% ex_dayeq_median={r['ex_dayeq_med']*100:+.3f}% "
          f"ex_week_pos={r['ex_week_pos']:.1f}% | drop_bottom5_mean={r['bot5_mean']*100:+.3f}% drop_bottom5_t={r['bot5_t']:+.3f}")
print("ASSERT608 OK yearly full_t/ex_mean/ex_t/weeks match 608 YEARCONC for all 9 years")
full_sig=[r['year'] for r in rows614 if r['t']>=1.96]
ex_sig=[r['year'] for r in rows614 if r['ex_t']>=1.96]
ex_mid=[r['year'] for r in rows614 if 1.00<=r['ex_t']<1.96]
ex_weak=[r['year'] for r in rows614 if 0<=r['ex_t']<1.00]
ex_neg=[r['year'] for r in rows614 if r['ex_t']<0]
ex_posmean=[r['year'] for r in rows614 if r['ex_mean']>0]
print(f"SUMMARY614 full_t>=1.96 years={full_sig} ({len(full_sig)}/9); ex_top5 t>=1.96 years={ex_sig} ({len(ex_sig)}/9); "
      f"ex 1.00<=t<1.96={ex_mid}; ex 0<=t<1.00={ex_weak}; ex t<0={ex_neg}; ex_mean>0={ex_posmean} ({len(ex_posmean)}/9)")
print(f"SUMMARY614 ex_t_by_year={[(r['year'],round(r['ex_t'],3)) for r in rows614]} "
      f"ex_weeks_by_year={[(r['year'],r['ex_weeks']) for r in rows614]} "
      f"removed_week_share={[(r['year'],round(r['rm_week_share'],1)) for r in rows614]} "
      f"removed_event_share={[(r['year'],round(r['rm_ev_share'],1)) for r in rows614]}")
r25_614=[r for r in rows614 if r['year']==2025][0]
others614=[r for r in rows614 if r['year']!=2025]
print(f"SUMMARY614 2025 ex_t={r25_614['ex_t']:+.3f} is max ex_t of 9 years={r25_614['ex_t']==max(r['ex_t'] for r in rows614)}; "
      f"next_highest_ex_t={max(r['ex_t'] for r in others614):+.3f} (2022); "
      f"2025 ex_mean_retain={r25_614['mean_retain']:.1f}% vs other positive-full-mean years "
      f"{[(r['year'],round(r['mean_retain'],1)) for r in rows614 if r['mean']>0 and r['year']!=2025]}")
# Pooled segments: drop each year's own top-5 weeks (45 weeks total over 9 years)
keep=np.array([(y,w) not in drop_keys for y,w in zip(df["year"],df["wk"])])
for lab,sel in [("2021-23",(df["year"]>=2021)&(df["year"]<=2023)),
                ("2024-26",df["year"]>=2024),
                ("all_excl2025",df["year"]!=2025),("all",np.ones(len(df),bool))]:
    sel=np.asarray(sel); s=cluster_stats(df[sel]); se_=cluster_stats(df[sel&keep])
    print(f"POOLED614 {lab} full_events={s['n']} full_weeks={s['weeks']} full_mean={s['mean']*100:+.3f}% full_t={s['t']:+.3f} | "
          f"ex_ownyear_top5_events={se_['n']} ex_weeks={se_['weeks']} ex_mean={se_['mean']*100:+.3f}% ex_se={se_['se']*100:.3f}% ex_t={se_['t']:+.3f} "
          f"ex_tcrit_Gm1={float(_student_t.ppf(0.975,se_['weeks']-1)):.3f} band_ex={band(se_['t'])}")


# ---- 619 appended: two-era pooled ex-top5 boundary full table (614 caliber) ----
# Eras 2021-23 vs 2024-26; drop each entry-year's own top-5 weeks by week sum_net
# (15 weeks per era). Retention = ex/full for weeks/events/days/mean/sum (mean/sum
# retention only interpretable when full>0; raw ratio still printed, flagged).
# Cost columns shift gross by flat cost (SE unchanged), deterministic, no scan.
print("\n=== 619 two-era pooled ex-top5 boundary (614 caliber, descriptive) ===")
REF619={"2021-23":(2655,105,1.254,3.541,1956,90,0.111,0.347),
        "2024-26":(3474,98,-0.238,-0.168,2265,83,-2.978,-1.920)}
def era_stats(part):
    s=cluster_stats(part); dd=day_frame(part); ww=week_frame(part)
    return dict(n=s['n'],days=s['days'],weeks=s['weeks'],mean=s['mean'],se=s['se'],t=s['t'],
                tcrit=float(_student_t.ppf(0.975,s['weeks']-1)),sum_pp=part["net"].sum()*100,
                dayeq=dd["day_net"].mean(),dayeq_med=dd["day_net"].median(),
                wk_med=ww["event_mean"].median(),wk_pos_n=int((ww["event_mean"]>0).sum()),
                wk_pos=(ww["event_mean"]>0).mean()*100,ev_win=(part["net"]>0).mean()*100,
                ev_med=part["net"].median())
rows619={}
for lab,sel in [("2021-23",(df["year"]>=2021)&(df["year"]<=2023)),
                ("2024-26",df["year"]>=2024),
                ("all_excl2025",df["year"]!=2025),("all",np.ones(len(df),bool))]:
    sel=np.asarray(sel); full=df[sel]; ex=df[sel&keep]; rm=df[sel&~keep]
    f=era_stats(full); e=era_stats(ex)
    rm_mean=rm["net"].mean() if len(rm) else np.nan; rm_sum=rm["net"].sum()*100
    # reverse control: drop each year's own bottom-5 weeks
    bot_keys=set()
    for y in sorted(full["year"].unique()):
        part_y=df[df["year"]==y]; ww_y=week_frame(part_y)
        for w in ww_y.nsmallest(5,"sum_net")["wk"]: bot_keys.add((y,w))
    keep_bot=np.array([(y,w) not in bot_keys for y,w in zip(df["year"],df["wk"])])
    b=cluster_stats(df[sel&keep_bot])
    r=dict(f=f,e=e,rm_n=len(rm),rm_weeks=f['weeks']-e['weeks'],rm_mean=rm_mean,rm_sum=rm_sum,
           bot_mean=b['mean'],bot_t=b['t'],bot_n=b['n'],bot_weeks=b['weeks'])
    rows619[lab]=r
    if lab in REF619:
        ref=REF619[lab]
        assert (f['n'],f['weeks'],round(f['mean']*100,3),round(f['t'],3),
                e['n'],e['weeks'],round(e['mean']*100,3),round(e['t'],3))==ref,(lab,f,e,ref)
    mean_ret=e['mean']/f['mean']*100 if f['mean']!=0 else np.nan
    sum_ret=e['sum_pp']/f['sum_pp']*100 if f['sum_pp']!=0 else np.nan
    print(f"ERA619 {lab} FULL events={f['n']} days={f['days']} weeks={f['weeks']} mean={f['mean']*100:+.3f}% se={f['se']*100:.3f}% t={f['t']:+.3f} tcrit_Gm1={f['tcrit']:.3f} band={band(f['t'])} sum={f['sum_pp']:+.1f}pp dayeq_mean={f['dayeq']*100:+.3f}% dayeq_median={f['dayeq_med']*100:+.3f}% week_mean_median={f['wk_med']*100:+.3f}% week_pos={f['wk_pos_n']}/{f['weeks']}({f['wk_pos']:.1f}%) event_win={f['ev_win']:.1f}% event_median={f['ev_med']*100:+.3f}%")
    print(f"ERA619 {lab} REMOVED weeks={r['rm_weeks']}({r['rm_weeks']/f['weeks']*100:.1f}%of_weeks) events={r['rm_n']}({r['rm_n']/f['n']*100:.1f}%of_events) removed_mean={rm_mean*100:+.3f}% removed_sum={rm_sum:+.1f}pp removed_sum_share_of_full={rm_sum/f['sum_pp']*100:.1f}% (raw; sign flips if full sum<=0)")
    print(f"ERA619 {lab} EX events={e['n']} days={e['days']} weeks={e['weeks']} mean={e['mean']*100:+.3f}% se={e['se']*100:.3f}% t={e['t']:+.3f} tcrit_Gm1={e['tcrit']:.3f} band={band(e['t'])} sum={e['sum_pp']:+.1f}pp dayeq_mean={e['dayeq']*100:+.3f}% dayeq_median={e['dayeq_med']*100:+.3f}% week_mean_median={e['wk_med']*100:+.3f}% week_pos={e['wk_pos_n']}/{e['weeks']}({e['wk_pos']:.1f}%) event_win={e['ev_win']:.1f}% event_median={e['ev_med']*100:+.3f}%")
    print(f"ERA619 {lab} RETAIN week_retain={e['weeks']/f['weeks']*100:.1f}% event_retain={e['n']/f['n']*100:.1f}% day_retain={e['days']/f['days']*100:.1f}% mean_retain_raw={mean_ret:.1f}% sum_retain_raw={sum_ret:.1f}% dmean={(e['mean']-f['mean'])*100:+.3f}pp dt={e['t']-f['t']:+.3f} full_mean_positive={f['mean']>0} (mean/sum retain interpretable only if True)")
    for cst in (0.0025,0.005,0.01):
        fm=f['mean']+0.005-cst; em=e['mean']+0.005-cst
        print(f"COST619 {lab} cost={cst*100:.2f}% full_mean={fm*100:+.3f}% full_t={fm/f['se']:+.3f} ex_mean={em*100:+.3f}% ex_t={em/e['se']:+.3f} (se full={f['se']*100:.3f}% ex={e['se']*100:.3f}%, unchanged by flat cost)")
    print(f"CONTROL619 {lab} drop_ownyear_bottom5 events={b['n']} weeks={b['weeks']} mean={b['mean']*100:+.3f}% t={b['t']:+.3f} (reverse one-sided trim, descriptive control)")
print("ASSERT614 OK two-era full/ex events,weeks,mean,t match 614 POOLED614 (+0.347/-1.920)")
# per-year decomposition inside each era
for lab,years in [("2021-23",[2021,2022,2023]),("2024-26",[2024,2025,2026])]:
    era_ex_sum=rows619[lab]['e']['sum_pp']; era_rm_sum=rows619[lab]['rm_sum']
    for y in years:
        part=df[df["year"]==y]; ex_y=part[np.array([(yy,w) not in drop_keys for yy,w in zip(part["year"],part["wk"])])]
        rm_y=part[~part.index.isin(ex_y.index)]
        sf=cluster_stats(part); se_y=cluster_stats(ex_y); dd=day_frame(ex_y); ww=week_frame(ex_y)
        r614=[r for r in rows614 if r['year']==y][0]
        print(f"YEAR619 {lab} {y} full_events={sf['n']} full_weeks={sf['weeks']} full_mean={sf['mean']*100:+.3f}% full_t={sf['t']:+.3f} full_sum={part['net'].sum()*100:+.1f}pp | "
              f"removed_weeks=5({5/sf['weeks']*100:.1f}%) removed_events={len(rm_y)}({len(rm_y)/sf['n']*100:.1f}%) removed_mean={rm_y['net'].mean()*100:+.3f}% removed_sum={rm_y['net'].sum()*100:+.1f}pp removed_share_of_era_removed_sum={rm_y['net'].sum()*100/era_rm_sum*100:.1f}% top5_wks={r614['top5_wks']} | "
              f"ex_events={se_y['n']} ex_weeks={se_y['weeks']} ex_mean={se_y['mean']*100:+.3f}% ex_t={se_y['t']:+.3f} ex_sum={ex_y['net'].sum()*100:+.1f}pp ex_sum_share_of_era_ex_sum={ex_y['net'].sum()*100/era_ex_sum*100:.1f}% (raw; era ex sum may be near zero/negative) "
              f"mean_retain_raw={se_y['mean']/sf['mean']*100:.1f}% week_retain={se_y['weeks']/sf['weeks']*100:.1f}% event_retain={se_y['n']/sf['n']*100:.1f}% ex_dayeq_mean={dd['day_net'].mean()*100:+.3f}% ex_week_pos={(ww['event_mean']>0).mean()*100:.1f}%")
early=rows619["2021-23"]['e']; late=rows619["2024-26"]['e']
print(f"VERDICT619 early_2021-23 ex_mean={early['mean']*100:+.3f}% (>0:{early['mean']>0}) ex_t={early['t']:+.3f} band={band(early['t'])} ex_dayeq_mean={early['dayeq']*100:+.3f}% (>0:{early['dayeq']>0}) ex_dayeq_median={early['dayeq_med']*100:+.3f}% ex_week_median={early['wk_med']*100:+.3f}% ex_week_pos={early['wk_pos']:.1f}% ex_event_median={early['ev_med']*100:+.3f}% mean_retain={early['mean']/rows619['2021-23']['f']['mean']*100:.1f}% sum_retain={early['sum_pp']/rows619['2021-23']['f']['sum_pp']*100:.1f}%")
print(f"VERDICT619 late_2024-26 ex_mean={late['mean']*100:+.3f}% (>0:{late['mean']>0}) ex_t={late['t']:+.3f} band={band(late['t'])} ex_dayeq_mean={late['dayeq']*100:+.3f}% ex_week_pos={late['wk_pos']:.1f}% full_mean={rows619['2024-26']['f']['mean']*100:+.3f}% (full already <=0, retain ratios not interpretable)")

print("\nTRIALS 1 frozen rule; descriptive two-era pooled ex-top5 boundary (614 caliber) + 614/608/603 sections; 0 new parameter sets, 0 filters derived, no parameter scan")
print("NOTE week-cluster t is 593/598 cluster-robust t for EVENT-weighted mean (cluster=ISO week); ex-top5 is a one-sided post-hoc trim removing each year's own top-5 weeks, descriptive body check only, not an unbiased significance test; retain ratios raw and uninterpretable when full mean/sum<=0; |t|>=1.96 and G-1 tcrit descriptive only, no p-value/multiple-testing/HAC correction; 10d overlap across weeks remains; pooled overlapping events not a portfolio (no terminal/drawdown); net=gross-flat cost, extra slippage unverified; survivorship/delisted unverified. Paper only, no candidate.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
