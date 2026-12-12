"""597 cold crowded entry days: marginal stats by entry-day candidate-count decile (ex-ante known at entry), descriptive only, no filter. Event construction verbatim from 593/588 (zero new params): 9y panel elig/mask, gate above[s], s=t-1, buy t close (skip sealed limit-up/suspended), sell +10d close (defer sealed limit-down/suspended up to 60d/panel end), gate-open events only, net=gross-0.5%. Benchmark per 592: main-board daily equal-weight mret cumulated lvl[t+10]/lvl[t]-1, gross no cost. Bins: (A) rank deciles D1-D10 over 1078 entry days sorted by candidate count (ties split by date order, disclosed); (B) threshold top-decile cnt>=p90 value vs rest. Report event-weighted and day-equal net mean, benchmark, excess. Paper only."""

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
print(f"REPRO n={len(ev_net)} net_mean={ev_net.mean()*100:+.3f}% net_med={np.median(ev_net)*100:+.3f}% win={(ev_net>0).mean()*100:.1f}%  (588 ref n=7923 mean~+0.104% med~-0.230%)")

# benchmark (592 def): lvl[t+10]/lvl[t]-1, nan if t+10 beyond panel
bench_day=np.full(T,np.nan)
bench_day[:T-10]=lvl[10:]/lvl[:T-10]-1
ev_bench=bench_day[ev_t]
print(f"BENCH finite={np.isfinite(ev_bench).sum()}/{len(ev_bench)} bench_event_mean={np.nanmean(ev_bench)*100:+.3f}% excess_event_mean={np.nanmean(ev_net-ev_bench)*100:+.3f}pp (592 ref finite=7920 bench +0.006% excess +0.097pp)")

df=pd.DataFrame({"t":ev_t,"net":ev_net,"gross":ev_gross,"bench":ev_bench,"year":years})
day=df.groupby("t").agg(cnt=("net","size"),day_net=("net","mean"),day_gross=("gross","mean"),
                        bench=("bench","first"),year=("year","first")).reset_index()
day["day_excess"]=day["day_net"]-day["bench"]
nd=len(day)
print(f"DAYS entry_days={nd} cnt mean={day.cnt.mean():.2f} med={day.cnt.median():.0f} p90={np.percentile(day.cnt,90):.0f} p95={np.percentile(day.cnt,95):.0f} max={day.cnt.max()} (593 ref 1078 days mean7.35 med5 p90 13 max104)")
for q in (50,80,90,95,99):
    print(f"CNT_PCT p{q}={np.percentile(day.cnt,q):.1f} days_cnt>={np.percentile(day.cnt,q):.0f}: {int((day.cnt>=np.percentile(day.cnt,q)).sum())} ({(day.cnt>=np.percentile(day.cnt,q)).mean()*100:.1f}% of days, {day.loc[day.cnt>=np.percentile(day.cnt,q),'cnt'].sum()/day.cnt.sum()*100:.1f}% of events)")

def stats(lab, dsel):
    """dsel: boolean over day rows. Event stats via merge back."""
    dd=day[dsel]; ts=set(dd.t)
    ev=df[df.t.isin(ts)]
    evf=ev[np.isfinite(ev.bench)]; ddf=dd[np.isfinite(dd.bench)]
    print(f"BIN {lab} days={len(dd)}({len(dd)/nd*100:.1f}%) events={len(ev)}({len(ev)/len(df)*100:.1f}%) "
          f"cnt_range={dd.cnt.min()}-{dd.cnt.max()} cnt_mean={dd.cnt.mean():.2f} "
          f"ev_net_mean={ev.net.mean()*100:+.3f}% ev_net_med={ev.net.median()*100:+.3f}% ev_win={(ev.net>0).mean()*100:.1f}% "
          f"day_net_mean={dd.day_net.mean()*100:+.3f}% day_net_med={dd.day_net.median()*100:+.3f}% day_win={(dd.day_net>0).mean()*100:.1f}% "
          f"ev_bench={evf.bench.mean()*100:+.3f}% day_bench={ddf.bench.mean()*100:+.3f}% "
          f"ev_excess={(evf.net-evf.bench).mean()*100:+.3f}pp day_excess={ddf.day_excess.mean()*100:+.3f}pp "
          f"ev_net@0.25%={(ev.gross.mean()-0.0025)*100:+.3f}% ev_net@1%={(ev.gross.mean()-0.01)*100:+.3f}% "
          f"day_net@0.25%={(dd.day_gross.mean()-0.0025)*100:+.3f}% day_net@1%={(dd.day_gross.mean()-0.01)*100:+.3f}%")
    return dd

print("\n=== A rank deciles over entry days (sort cnt asc, tie=date asc; D10=most crowded) ===")
order=day.sort_values(["cnt","t"]).reset_index(drop=True)
order["decile"]=np.minimum((np.arange(nd)*10)//nd,9)+1
day=day.merge(order[["t","decile"]],on="t",how="left")
for k in range(1,11):
    stats(f"D{k}", day.decile.values==k)
stats("D10_top_decile_rank", day.decile.values==10)
stats("D1-D9_rest_rank", day.decile.values<=9)
stats("D9-D10_top_quintile_rank", day.decile.values>=9)
stats("D1-D8_rest_rank", day.decile.values<=8)
stats("ALL", np.ones(nd,bool))

print("\n=== B threshold bins (cnt value, ties kept together) ===")
p90=np.percentile(day.cnt,90)
stats(f"cnt>={p90:.0f}_p90thr", day.cnt.values>=p90)
stats(f"cnt<{p90:.0f}_rest", day.cnt.values<p90)
for thr in (5,10,15,20,30):
    stats(f"cnt>={thr}", day.cnt.values>=thr)
    stats(f"cnt<{thr}", day.cnt.values<thr)

print("\n=== C top decile (rank D10) vs rest by era ===")
for lab,a,b in (("2018-20",2018,2020),("2021-23",2021,2023),("2024-26",2024,2026),("2024only",2024,2024),("ex2024",0,0)):
    if lab=="ex2024": m=(day.year.values!=2024)
    else: m=(day.year.values>=a)&(day.year.values<=b)
    stats(f"{lab}_D10", m&(day.decile.values==10))
    stats(f"{lab}_D1-D9", m&(day.decile.values<=9))

print("\n=== D crowded days detail ===")
top=day.sort_values("cnt",ascending=False).head(15)
for _,r in top.iterrows():
    print(f"TOPDAY {days[int(r.t)]} cnt={int(r.cnt)} day_net={r.day_net*100:+.2f}% bench={r.bench*100:+.2f}% excess={r.day_excess*100:+.2f}pp decile=D{int(r.decile)}")
d10=day[day.decile==10]
print(f"D10_YEARS "+" ".join(f"{y}:{int((d10.year==y).sum())}d/{int(d10.loc[d10.year==y,'cnt'].sum())}ev" for y in range(2018,2027)))
print(f"D10_SHARE_2024 days={(d10.year==2024).mean()*100:.1f}% events={d10.loc[d10.year==2024,'cnt'].sum()/d10.cnt.sum()*100:.1f}%")
# correlation cnt vs day outcomes (descriptive)
for col in ("day_net","bench","day_excess"):
    m=np.isfinite(day[col])
    print(f"CORR cnt_vs_{col} pearson={np.corrcoef(day.cnt[m],day[col][m])[0,1]:+.3f} spearman={pd.Series(day.cnt[m].values).corr(pd.Series(day[col][m].values),method='spearman'):+.3f} n_days={int(m.sum())}")
print("TRIALS 1 frozen rule; descriptive decile/threshold bins x (event/day-equal/bench/excess) + era split of D10 vs rest; 0 new parameter sets, 0 filters derived (cnt thresholds are descriptive quantiles, not a proposed gate)")
print("NOTE candidate count is known ex-ante at entry (signal s=t-1) but decile cutoffs here are full-sample quantiles (in-sample descriptive, not a live rule); rank deciles split tied cnt values by date order, threshold bins keep ties together and exceed 10% of days; overlapping 10d events, not a portfolio (no terminal/drawdown); bench gross no cost, candidate net incl 0.5% and deferrable exit, excess mixes cost+deferral+selection; crowded days concentrated in 2024 (see D10_YEARS), era confound not removed; extra slippage unverified; 2018 warmup-truncated, 2026 partial; survivorship/delisted unverified. Paper only, no candidate, no filter.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
