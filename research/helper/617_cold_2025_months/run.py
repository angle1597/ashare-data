"""617 cold 2025 monthly composition of broad body (positive months 9/12 in 612): per-month day-equal mean / week counts, judge uniform across months vs few months, descriptive only; copied from 612 (itself from 608/603), appended 617 section with 2025 reproduction asserts vs 612. Original 612 docstring follows: 612 cold 2021 vs 2025 body comparison, descriptive only; copied from 608 (itself from 603), appended 612 section with 2021/2025 reproduction asserts vs 608. Original 608 docstring follows: 608 cold top5-week concentration by year, descriptive only; copied from 603 (construction verbatim from 598/593/588), appended yearly top-k week sum-share section with 2025 reproduction asserts. Event construction verbatim from 588 (582/551/577/579, zero new params): 9y panel elig/mask, gate above[s], s=t-1, buy t close (skip sealed limit-up/suspended), sell +10d close (defer sealed limit-down/suspended up to 60d/panel end), gate-open events only, net=gross-0.5% (cost sensitivity 0.25/1% by shifting gross). Compare event-weighted vs entry-day-equal-weighted (mean within entry day, then mean over days); weekly-t: event version = ISO-week mean of events; day version = ISO-week mean of day-means; t across weeks. Also entry-day cluster-robust SE/t for event mean, one-way ICC/design-effect/effective-n by entry day, day-mean autocorrelation lags1/5/10 (overlap diagnostic). Eras 2018-20/2021-23/2024-26 + full + 2021-26 + yearly. Paper only, no filter derived."""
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

# ---- 612 appended: 2021 vs 2025 body comparison (607 flip relies on these two years) ----
# Same frozen construction / 608 caliber throughout: dayeq = mean within entry day then
# over days; week cluster t = 593/598 cluster-robust t of EVENT mean (cluster=ISO week);
# plain week t (auxiliary, labelled) = mean of week means / (sd/sqrt(weeks));
# top5 concentration = 603/608 sum_net caliber + top5_of_pos auxiliary.
print("\n=== 612 cold 2021 vs 2025 body comparison (descriptive only) ===")
def plain_t(x):
    x=np.asarray(x,float); return x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))
Y612={}
for y in (2021,2025):
    sy=df[df["year"]==y].copy(); sty=cluster_stats(sy); dy=day_frame(sy); wy=week_frame(sy)
    tot_y=sy["net"].sum(); tot_dy=dy["day_net"].sum()
    pos_y=wy.loc[wy["sum_net"]>0,"sum_net"].sum()
    top5y=wy.nlargest(5,"sum_net"); drop5y=cluster_stats(sy[~sy["wk"].isin(top5y["wk"])])
    loo_y=sorted((cluster_stats(sy[sy["wk"]!=w])["t"],w) for w in wy["wk"])
    mon_y=sy.groupby("month").agg(ev_mean=("net","mean"),events=("net","size")).reset_index()
    mon_dy=dy.groupby("month").agg(dayeq_mean=("day_net","mean"),days=("t","nunique")).reset_index()
    mon_y=mon_y.merge(mon_dy,on="month")
    ds_y=np.sort(dy["day_net"].values); k_y=int(np.floor(0.05*len(ds_y)))
    Y612[y]=dict(sub=sy,st=sty,day=dy,wk=wy,tot=tot_y,top5=top5y,drop5=drop5y,loo=loo_y,mon=mon_y)
    print(f"YEAR612 {y} events={sty['n']} entry_days={sty['days']} weeks={sty['weeks']} months={sy['month'].nunique()} "
          f"first={sy['date'].min()} last={sy['date'].max()} event_mean={sty['mean']*100:+.3f}% event_median={sy['net'].median()*100:+.3f}% "
          f"dayeq_mean={dy['day_net'].mean()*100:+.3f}% dayeq_median={dy['day_net'].median()*100:+.3f}% "
          f"cluster_week_t={sty['t']:+.3f} cluster_week_se={sty['se']*100:.3f}% cluster_day_t={sty['t_day']:+.3f} naive_t={sty['naive_t']:+.3f} "
          f"plain_week_event_t={plain_t(wy['event_mean'].values):+.3f} plain_week_dayeq_t={plain_t(wy['dayeq_mean'].values):+.3f} "
          f"week_event_mean_of_means={wy['event_mean'].mean()*100:+.3f}% week_dayeq_mean_of_means={wy['dayeq_mean'].mean()*100:+.3f}%")
    print(f"COST612 {y} event@0.25%={(sy['gross'].mean()-0.0025)*100:+.3f}% @0.5%={sty['mean']*100:+.3f}% @1%={(sy['gross'].mean()-0.01)*100:+.3f}% "
          f"dayeq@0.25%={(dy['day_gross'].mean()-0.0025)*100:+.3f}% @0.5%={dy['day_net'].mean()*100:+.3f}% @1%={(dy['day_gross'].mean()-0.01)*100:+.3f}%")
    for lab,x in [("events_per_entry_day",dy["cnt"].values),("entry_days_per_week",wy["entry_days"].values),
                  ("events_per_week",wy["events"].values)]:
        x=np.asarray(x,float)
        print(f"STRUCT612 {y} {lab} mean={x.mean():.2f} median={np.median(x):.1f} p10={np.quantile(x,.1):.1f} p90={np.quantile(x,.9):.1f} min={x.min():.0f} max={x.max():.0f}")
    dist_line(f"{y}_event",sy["net"].values)
    dist_line(f"{y}_dayeq",dy["day_net"].values)
    dist_line(f"{y}_week_event_mean",wy["event_mean"].values)
    dist_line(f"{y}_week_dayeq_mean",wy["dayeq_mean"].values)
    print(f"TRIM612 {y} dayeq drop_top{k_y}_days_mean={ds_y[:-k_y].mean()*100:+.3f}% drop_bottom{k_y}_days_mean={ds_y[k_y:].mean()*100:+.3f}% "
          f"trim_both{k_y}_mean={ds_y[k_y:-k_y].mean()*100:+.3f}% median={np.median(ds_y)*100:+.3f}%")
    print(f"WEEKSIGN612 {y} week_event_pos={(wy['event_mean']>0).sum()}/{len(wy)} ({(wy['event_mean']>0).mean()*100:.1f}%) "
          f"week_dayeq_pos={(wy['dayeq_mean']>0).sum()}/{len(wy)} ({(wy['dayeq_mean']>0).mean()*100:.1f}%) "
          f"week_event_median={wy['event_mean'].median()*100:+.3f}% week_dayeq_median={wy['dayeq_mean'].median()*100:+.3f}% "
          f"month_event_pos={(mon_y['ev_mean']>0).sum()}/{len(mon_y)} month_dayeq_pos={(mon_y['dayeq_mean']>0).sum()}/{len(mon_y)}")
    for kk in (1,3,5,10):
        print(f"CONC612 {y} top{kk}_weeks_share={wy.nlargest(kk,'sum_net')['sum_net'].sum()/tot_y*100:.1f}%of_event_sum "
              f"bottom{kk}_weeks_share={wy.nsmallest(kk,'sum_net')['sum_net'].sum()/tot_y*100:.1f}% "
              f"top{kk}_days_share={dy.nlargest(kk,'day_net')['day_net'].sum()/tot_dy*100:.1f}%of_dayeq_sum "
              f"bottom{kk}_days_share={dy.nsmallest(kk,'day_net')['day_net'].sum()/tot_dy*100:.1f}%")
    print(f"CONC612 {y} total_net_sum={tot_y*100:+.1f}pp top5_sum={top5y['sum_net'].sum()*100:+.1f}pp pos_weeks_sum={pos_y*100:+.1f}pp "
          f"neg_weeks_sum={wy.loc[wy['sum_net']<0,'sum_net'].sum()*100:+.1f}pp top5_of_pos={top5y['sum_net'].sum()/pos_y*100:.1f}% "
          f"top5_events_share={top5y['events'].sum()/sty['n']*100:.1f}% top5_of_weeks={5/len(wy)*100:.1f}% top5_wks={list(top5y['wk'])} "
          f"drop_top5_events={drop5y['n']} drop_top5_mean={drop5y['mean']*100:+.3f}% drop_top5_t={drop5y['t']:+.3f} drop_top5_se={drop5y['se']*100:.3f}% "
          f"loo_week_t_min={loo_y[0][0]:+.3f}(drop {loo_y[0][1]}) loo_week_t_max={loo_y[-1][0]:+.3f}(drop {loo_y[-1][1]}) loo_t_below_1.96={sum(1 for tt,_ in loo_y if tt<1.96)}/{len(loo_y)}")
    for _,r in mon_y.iterrows():
        print(f"MONTH612 {r['month']} events={int(r['events'])} entry_days={int(r['days'])} event_mean={r['ev_mean']*100:+.3f}% dayeq_mean={r['dayeq_mean']*100:+.3f}%")
    for tag,part in [("WORST",wy.nsmallest(3,"event_mean")),("BEST",wy.nlargest(3,"event_mean"))]:
        for _,r in part.iterrows():
            print(f"{tag}WEEK612 {y} {r['wk']} {r['first']}..{r['last']} events={int(r['events'])} entry_days={int(r['entry_days'])} "
                  f"event_mean={r['event_mean']*100:+.3f}% dayeq_mean={r['dayeq_mean']*100:+.3f}% sum_net={r['sum_net']*100:+.1f}pp")

a,b=Y612[2021],Y612[2025]
# reproduction asserts vs 608 YEARCONC / COMP rows (2021 and 2025)
assert a['st']['n']==886 and a['st']['days']==156 and a['st']['weeks']==39
assert abs(a['st']['mean']*100-1.101)<0.0005 and abs(a['st']['t']-2.202)<0.0005 and abs(a['st']['se']*100-0.500)<0.0005
assert abs(a['day']['day_net'].mean()*100-0.678)<0.0005
assert round(a['top5']['sum_net'].sum()/a['tot']*100,1)==89.6 and round(a['drop5']['t'],3)==0.328
assert b['st']['n']==1154 and b['st']['days']==174 and b['st']['weeks']==44
assert abs(b['st']['mean']*100-1.973)<0.0005 and abs(b['st']['t']-3.191)<0.0005 and abs(b['st']['se']*100-0.618)<0.0005
assert abs(b['day']['day_net'].mean()*100-2.430)<0.0005
assert round(b['top5']['sum_net'].sum()/b['tot']*100,1)==53.9 and round(b['drop5']['t'],3)==1.791
print("ASSERT612 OK 2021 events=886 days=156 weeks=39 mean=+1.101% dayeq=+0.678% t=+2.202 se=0.500% top5=89.6% drop_top5_t=+0.328; "
      "2025 events=1154 days=174 weeks=44 mean=+1.973% dayeq=+2.430% t=+3.191 se=0.618% top5=53.9% drop_top5_t=+1.791 (608 YEARCONC/COMP)")
xa,xb=a['day']['day_net'].values,b['day']['day_net'].values
qs=[0,.05,.10,.25,.50,.75,.90,.95,1]
print("DIFF612 dayeq_quantile_2025minus2021 "+" ".join(f"p{int(q*100)}={(np.quantile(xb,q)-np.quantile(xa,q))*100:+.3f}pp" for q in qs))
print(f"DIFF612 dayeq_mean={ (xb.mean()-xa.mean())*100:+.3f}pp dayeq_sd={(xb.std(ddof=1)-xa.std(ddof=1))*100:+.3f}pp "
      f"day_pos={((xb>0).mean()-(xa>0).mean())*100:+.1f}pp day_lt-5%={((xb<-0.05).mean()-(xa<-0.05).mean())*100:+.1f}pp "
      f"day_gt+5%={((xb>0.05).mean()-(xa>0.05).mean())*100:+.1f}pp event_mean={(b['st']['mean']-a['st']['mean'])*100:+.3f}pp "
      f"cluster_week_t={b['st']['t']-a['st']['t']:+.3f} cluster_week_se={(b['st']['se']-a['st']['se'])*100:+.3f}pp "
      f"top5_share={b['top5']['sum_net'].sum()/b['tot']*100-a['top5']['sum_net'].sum()/a['tot']*100:+.1f}pp "
      f"drop_top5_t={b['drop5']['t']-a['drop5']['t']:+.3f} drop_top5_mean={(b['drop5']['mean']-a['drop5']['mean'])*100:+.3f}pp")
pool612=df[df["year"].isin([2021,2025])]
comp("2021+2025pool",pool612)


# ---- 617 appended: 2025 monthly composition of the broad body (612: positive months 9/12) ----
# Same frozen construction / 612 caliber: events partitioned by ENTRY month (date[:7]);
# dayeq = mean within entry day, then mean over entry days in the month;
# week = ISO week key of entry date (612 week_frame). A week can span two entry months, so
# weeks_touched = distinct ISO weeks with an entry day in the month (sums to >44 across months),
# while weeks_assigned partitions the 44 weeks uniquely by month of the week's first 2025 entry
# date (sums to 44); both reported, neither is a new rule. Contribution share: month dayeq_sum
# (sum of day_net over entry days) / annual dayeq_sum, and / sum over positive months only
# (auxiliary, well-defined); same for event net sum. Drop-top-k months ranked by dayeq_sum.
# Descriptive only: no parameter scan, no filter derived, no month selection rule.
print("\n=== 617 cold 2025 monthly composition (descriptive only) ===")
sub25=df[df["year"]==2025].copy(); st25=cluster_stats(sub25)
day25=day_frame(sub25); wk25=week_frame(sub25)
wk25["assign_month"]=wk25["first"].str[:7]
tot_dayeq_sum=day25["day_net"].sum(); tot_ev_sum=sub25["net"].sum()
months617=sorted(sub25["month"].unique())
rows617=[]
for m in months617:
    part=sub25[sub25["month"]==m]; dpart=day25[day25["month"]==m]
    wass=wk25[wk25["assign_month"]==m]
    s_m=cluster_stats(part)
    rows617.append(dict(month=m,events=len(part),days=len(dpart),
        weeks_touched=part["wk"].nunique(),weeks_assigned=len(wass),
        pos_wk_assigned=int((wass["event_mean"]>0).sum()),
        pos_wk_dayeq_assigned=int((wass["dayeq_mean"]>0).sum()),
        ev_mean=part["net"].mean(),ev_median=part["net"].median(),
        dayeq_mean=dpart["day_net"].mean(),dayeq_median=dpart["day_net"].median(),
        dayeq_sd=dpart["day_net"].std(ddof=1),pos_day_share=(dpart["day_net"]>0).mean(),
        pos_days=int((dpart["day_net"]>0).sum()),
        dayeq_sum=dpart["day_net"].sum(),ev_sum=part["net"].sum(),
        cluster_t=s_m["t"],cluster_se=s_m["se"],
        dayeq_gross_mean=dpart["day_gross"].mean(),ev_gross_mean=part["gross"].mean(),
        first=part["date"].min(),last=part["date"].max()))
pos_months=[r for r in rows617 if r["dayeq_mean"]>0]
neg_months=[r for r in rows617 if r["dayeq_mean"]<=0]
pos_dayeq_sum=sum(r["dayeq_sum"] for r in pos_months); neg_dayeq_sum=sum(r["dayeq_sum"] for r in neg_months)
pos_ev_sum=sum(r["ev_sum"] for r in pos_months); neg_ev_sum=sum(r["ev_sum"] for r in neg_months)
# reproduction asserts vs 612 (2025 totals, 9/12 positive months, negative months 03/09/11 event means)
assert st25['n']==1154 and st25['days']==174 and st25['weeks']==44 and len(months617)==12
assert abs(st25['mean']*100-1.973)<0.0005 and abs(day25['day_net'].mean()*100-2.430)<0.0005
assert abs(st25['t']-3.191)<0.0005 and abs(st25['se']*100-0.618)<0.0005
assert len(pos_months)==9 and [r["month"] for r in neg_months]==["2025-03","2025-09","2025-11"]
assert sum(1 for r in rows617 if r["ev_mean"]>0)==9
for m,ref in [("2025-03",-0.596),("2025-09",-1.009),("2025-11",-2.718)]:
    assert abs([r for r in rows617 if r["month"]==m][0]["ev_mean"]*100-ref)<0.0005
assert sum(r["events"] for r in rows617)==1154 and sum(r["days"] for r in rows617)==174
assert sum(r["weeks_assigned"] for r in rows617)==44
assert abs(sum(r["dayeq_sum"] for r in rows617)-tot_dayeq_sum)<1e-9
assert abs(sum(r["ev_sum"] for r in rows617)-tot_ev_sum)<1e-9
print("ASSERT617 OK 2025 events=1154 days=174 weeks=44 months=12 event_mean=+1.973% dayeq=+2.430% "
      "t=+3.191 se=0.618% pos_months_dayeq=9/12 pos_months_event=9/12 neg_months=2025-03/09/11 "
      "neg_event_means=-0.596/-1.009/-2.718% (612 MONTH612/WEEKSIGN612); months partition events/days/sums, assigned weeks sum to 44")
print(f"YEAR617 2025 events={st25['n']} entry_days={st25['days']} weeks={st25['weeks']} months={len(months617)} "
      f"first={sub25['date'].min()} last={sub25['date'].max()} event_mean={st25['mean']*100:+.3f}% "
      f"event_median={sub25['net'].median()*100:+.3f}% dayeq_mean={day25['day_net'].mean()*100:+.3f}% "
      f"dayeq_median={day25['day_net'].median()*100:+.3f}% cluster_week_t={st25['t']:+.3f} se={st25['se']*100:.3f}% "
      f"dayeq_sum={tot_dayeq_sum*100:+.1f}pp event_sum={tot_ev_sum*100:+.1f}pp "
      f"pos_months_dayeq={len(pos_months)}/12 pos_months_event={sum(1 for r in rows617 if r['ev_mean']>0)}/12")
print(f"COST617 2025 event@0.25%={(sub25['gross'].mean()-0.0025)*100:+.3f}% @0.5%={st25['mean']*100:+.3f}% "
      f"@1%={(sub25['gross'].mean()-0.01)*100:+.3f}% dayeq@0.25%={(day25['day_gross'].mean()-0.0025)*100:+.3f}% "
      f"@0.5%={day25['day_net'].mean()*100:+.3f}% @1%={(day25['day_gross'].mean()-0.01)*100:+.3f}% "
      f"pos_months_dayeq@0.25%={sum(1 for r in rows617 if r['dayeq_gross_mean']-0.0025>0)}/12 "
      f"@0.5%={len(pos_months)}/12 @1%={sum(1 for r in rows617 if r['dayeq_gross_mean']-0.01>0)}/12 "
      f"pos_months_event@0.25%={sum(1 for r in rows617 if r['ev_gross_mean']-0.0025>0)}/12 "
      f"@1%={sum(1 for r in rows617 if r['ev_gross_mean']-0.01>0)}/12")
for r in rows617:
    print(f"MONTH617 {r['month']} {r['first']}..{r['last']} events={r['events']} entry_days={r['days']} "
          f"weeks_touched={r['weeks_touched']} weeks_assigned={r['weeks_assigned']} "
          f"pos_weeks_assigned_event={r['pos_wk_assigned']}/{r['weeks_assigned']} "
          f"pos_weeks_assigned_dayeq={r['pos_wk_dayeq_assigned']}/{r['weeks_assigned']} "
          f"event_mean={r['ev_mean']*100:+.3f}% event_median={r['ev_median']*100:+.3f}% "
          f"dayeq_mean={r['dayeq_mean']*100:+.3f}% dayeq_median={r['dayeq_median']*100:+.3f}% "
          f"dayeq_sd={r['dayeq_sd']*100:.3f}% pos_days={r['pos_days']}/{r['days']}({r['pos_day_share']*100:.1f}%) "
          f"dayeq_sum={r['dayeq_sum']*100:+.1f}pp share_of_annual_dayeq_sum={r['dayeq_sum']/tot_dayeq_sum*100:+.1f}% "
          f"share_of_pos_months_dayeq_sum={r['dayeq_sum']/pos_dayeq_sum*100:+.1f}% "
          f"event_sum={r['ev_sum']*100:+.1f}pp share_of_annual_event_sum={r['ev_sum']/tot_ev_sum*100:+.1f}% "
          f"month_cluster_week_t={r['cluster_t']:+.3f} month_cluster_se={r['cluster_se']*100:.3f}%")
mm=np.array([r["dayeq_mean"] for r in rows617]); me=np.array([r["ev_mean"] for r in rows617])
print(f"MONTHDIST617 monthly_dayeq_mean month_equal_mean={mm.mean()*100:+.3f}% median={np.median(mm)*100:+.3f}% "
      f"sd={mm.std(ddof=1)*100:.3f}% min={mm.min()*100:+.3f}%({rows617[int(np.argmin(mm))]['month']}) "
      f"max={mm.max()*100:+.3f}%({rows617[int(np.argmax(mm))]['month']}) "
      f"p25={np.quantile(mm,.25)*100:+.3f}% p75={np.quantile(mm,.75)*100:+.3f}% "
      f"pos={int((mm>0).sum())}/12 gt_annual_dayeq_mean={int((mm>day25['day_net'].mean()).sum())}/12 "
      f"monthly_event_mean month_equal_mean={me.mean()*100:+.3f}% median={np.median(me)*100:+.3f}% "
      f"min={me.min()*100:+.3f}% max={me.max()*100:+.3f}% pos={int((me>0).sum())}/12")
print(f"POSNEG617 pos_months={[r['month'] for r in pos_months]} neg_months={[r['month'] for r in neg_months]} "
      f"pos_dayeq_sum={pos_dayeq_sum*100:+.1f}pp neg_dayeq_sum={neg_dayeq_sum*100:+.1f}pp "
      f"neg_offset_share_of_pos={neg_dayeq_sum/pos_dayeq_sum*100:+.1f}% "
      f"pos_event_sum={pos_ev_sum*100:+.1f}pp neg_event_sum={neg_ev_sum*100:+.1f}pp "
      f"events_in_pos_months={sum(r['events'] for r in pos_months)}/{st25['n']} "
      f"days_in_pos_months={sum(r['days'] for r in pos_months)}/{st25['days']} "
      f"assigned_weeks_in_pos_months={sum(r['weeks_assigned'] for r in pos_months)}/44 "
      f"pos_assigned_weeks_in_pos_months={sum(r['pos_wk_assigned'] for r in pos_months)}/{sum(r['weeks_assigned'] for r in pos_months)} "
      f"pos_assigned_weeks_in_neg_months={sum(r['pos_wk_assigned'] for r in neg_months)}/{sum(r['weeks_assigned'] for r in neg_months)}")
ranked=sorted(rows617,key=lambda r:-r["dayeq_sum"])
print("RANK617 by_dayeq_sum "+" ".join(f"{r['month']}:{r['dayeq_sum']*100:+.1f}pp({r['dayeq_sum']/tot_dayeq_sum*100:+.1f}%annual,"
      f"{r['dayeq_sum']/pos_dayeq_sum*100:+.1f}%pos)" for r in ranked))
ranked_mean=sorted(rows617,key=lambda r:-r["dayeq_mean"])
print("RANK617 by_dayeq_mean "+" ".join(f"{r['month']}:{r['dayeq_mean']*100:+.3f}%(days={r['days']})" for r in ranked_mean))
for kk in (1,2,3,6):
    top=ranked[:kk]
    print(f"TOPMONTH617 top{kk}_by_dayeq_sum months={[r['month'] for r in top]} "
          f"dayeq_sum={sum(r['dayeq_sum'] for r in top)*100:+.1f}pp "
          f"share_annual_dayeq_sum={sum(r['dayeq_sum'] for r in top)/tot_dayeq_sum*100:.1f}% "
          f"share_pos_months_dayeq_sum={sum(r['dayeq_sum'] for r in top)/pos_dayeq_sum*100:.1f}% "
          f"share_annual_event_sum={sum(r['ev_sum'] for r in top)/tot_ev_sum*100:.1f}% "
          f"events_share={sum(r['events'] for r in top)/st25['n']*100:.1f}% "
          f"days_share={sum(r['days'] for r in top)/st25['days']*100:.1f}% "
          f"assigned_weeks={sum(r['weeks_assigned'] for r in top)}/44")
for kk in (1,2,3):
    drop=[r["month"] for r in ranked[:kk]]
    rest=sub25[~sub25["month"].isin(drop)]; drest=day25[~day25["month"].isin(drop)]
    s_rest=cluster_stats(rest)
    print(f"DROPMONTH617 drop_top{kk}_by_dayeq_sum months={drop} remaining_months={12-kk} "
          f"events={s_rest['n']} entry_days={s_rest['days']} weeks={s_rest['weeks']} "
          f"event_mean={s_rest['mean']*100:+.3f}% dayeq_mean={drest['day_net'].mean()*100:+.3f}% "
          f"dayeq_median={drest['day_net'].median()*100:+.3f}% cluster_week_t={s_rest['t']:+.3f} se={s_rest['se']*100:.3f}% "
          f"pos_months_remaining={sum(1 for r in rows617 if r['month'] not in drop and r['dayeq_mean']>0)}/{12-kk}")
for lab,ms in [("2025H1",months617[:6]),("2025H2",months617[6:]),
               ("2025Q1",months617[0:3]),("2025Q2",months617[3:6]),
               ("2025Q3",months617[6:9]),("2025Q4",months617[9:12])]:
    part=sub25[sub25["month"].isin(ms)]; dpart=day25[day25["month"].isin(ms)]
    s_p=cluster_stats(part)
    print(f"PERIOD617 {lab} months={ms} events={s_p['n']} entry_days={s_p['days']} weeks={s_p['weeks']} "
          f"event_mean={s_p['mean']*100:+.3f}% dayeq_mean={dpart['day_net'].mean()*100:+.3f}% "
          f"dayeq_median={dpart['day_net'].median()*100:+.3f}% cluster_week_t={s_p['t']:+.3f} se={s_p['se']*100:.3f}% "
          f"dayeq_sum={dpart['day_net'].sum()*100:+.1f}pp share_annual_dayeq_sum={dpart['day_net'].sum()/tot_dayeq_sum*100:+.1f}% "
          f"pos_months={sum(1 for r in rows617 if r['month'] in ms and r['dayeq_mean']>0)}/{len(ms)}")

print("\nTRIALS 1 frozen rule; descriptive 2025 monthly composition (per-month dayeq mean / week counts / contribution shares / drop-top-months) on top of 612/608/603; 0 new parameter sets, 0 filters derived, no parameter scan, no month-selection rule")
print("NOTE month = entry month; weeks_touched can double-count cross-month ISO weeks, weeks_assigned partitions 44 weeks by first-entry month; month cluster t uses only that month's few week clusters, descriptive only; week-cluster t is 593/598 cluster-robust t for EVENT-weighted mean (cluster=ISO week), dayeq different weighting; |t|>=1.96 descriptive only, no p-value/multiple-testing/HAC correction; 10d overlap across weeks/months remains (exit can fall in a later month); pooled overlapping events not a portfolio (no terminal/drawdown); net=gross-flat cost, extra slippage unverified; survivorship/delisted unverified. Paper only, no candidate.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
