"""593 cold event same-day clustering correction, descriptive only. Event construction verbatim from 588 (582/551/577/579, zero new params): 9y panel elig/mask, gate above[s], s=t-1, buy t close (skip sealed limit-up/suspended), sell +10d close (defer sealed limit-down/suspended up to 60d/panel end), gate-open events only, net=gross-0.5% (cost sensitivity 0.25/1% by shifting gross). Compare event-weighted vs entry-day-equal-weighted (mean within entry day, then mean over days); weekly-t: event version = ISO-week mean of events; day version = ISO-week mean of day-means; t across weeks. Also entry-day cluster-robust SE/t for event mean, one-way ICC/design-effect/effective-n by entry day, day-mean autocorrelation lags1/5/10 (overlap diagnostic). Eras 2018-20/2021-23/2024-26 + full + 2021-26 + yearly. Paper only, no filter derived."""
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

def tstat(x):
    x=np.asarray(x,float)
    if len(x)<3: return np.nan
    sd=x.std(ddof=1)
    return x.mean()/(sd/np.sqrt(len(x))) if sd>0 else np.nan

def audit(lab, sel):
    net=ev_net[sel]; gross=ev_gross[sel]; tt=ev_t[sel]; wk=wk_key[sel]; n=len(net)
    df=pd.DataFrame({"t":tt,"wk":wk,"net":net,"gross":gross})
    day=df.groupby("t").agg(day_net=("net","mean"),day_gross=("gross","mean"),cnt=("net","size"),
                            wk=("wk","first")).reset_index()
    nd=len(day); cnt=day["cnt"].values
    # event-weighted weekly
    wev=df.groupby("wk")["net"].mean()
    # day-equal weekly: week mean of day means
    wday=day.groupby("wk")["day_net"].mean()
    assert (wev.index==wday.index).all()
    diff_w=wday.values-wev.values
    # cluster-robust SE for event mean, cluster=entry day: Var=(G/(G-1))*sum_g S_g^2 / n^2, S_g=sum_i(x_i-mean)
    df["resid"]=net-net.mean()
    Sg=df.groupby("t")["resid"].sum().values
    var_cl=(nd/(nd-1))*np.sum(Sg**2)/n**2 if nd>1 else np.nan
    se_cl=np.sqrt(var_cl); t_cl=net.mean()/se_cl if se_cl>0 else np.nan
    se_naive=net.std(ddof=1)/np.sqrt(n); t_naive=net.mean()/se_naive
    # week-cluster robust
    Sw=df.groupby("wk")["resid"].sum().values; nw=len(Sw)
    var_w=(nw/(nw-1))*np.sum(Sw**2)/n**2 if nw>1 else np.nan
    t_wcl=net.mean()/np.sqrt(var_w) if var_w>0 else np.nan
    # one-way ICC by entry day
    gm=net.mean(); ssb=np.sum(cnt*(day["day_net"].values-gm)**2)
    ssw=np.sum((net-df.groupby("t")["net"].transform("mean").values)**2)
    msb=ssb/(nd-1) if nd>1 else np.nan; msw=ssw/(n-nd) if n>nd else np.nan
    k0=(n-np.sum(cnt.astype(float)**2)/n)/(nd-1) if nd>1 else np.nan
    icc=(msb-msw)/(msb+(k0-1)*msw) if np.isfinite(msb+msw) and (msb+(k0-1)*msw)!=0 else np.nan
    mbar=n/nd; deff=1+(mbar-1)*icc; neff=n/deff if deff>0 else np.nan
    # day-mean autocorrelation (in entry-day sequence order; gaps ignored, diagnostic)
    dm=day.sort_values("t")["day_net"].values
    ac={}
    for lag in (1,5,10):
        ac[lag]=np.corrcoef(dm[:-lag],dm[lag:])[0,1] if len(dm)>lag+2 else np.nan
    print(f"CLUSTER {lab} n_events={n} entry_days={nd} weeks={nw} events_per_day mean={mbar:.2f} med={np.median(cnt):.0f} "
          f"p90={np.percentile(cnt,90):.0f} max={cnt.max()} days_cnt1={int((cnt==1).sum())}({(cnt==1).mean()*100:.1f}%) "
          f"days_cnt>=5={int((cnt>=5).sum())}({(cnt>=5).mean()*100:.1f}%) days_cnt>=10={int((cnt>=10).sum())}({(cnt>=10).mean()*100:.1f}%) "
          f"top10days_share_events={np.sort(cnt)[-10:].sum()/n*100:.1f}%")
    print(f"EVENTW {lab} net_mean={net.mean()*100:+.3f}% net_med={np.median(net)*100:+.3f}% win={(net>0).mean()*100:.1f}% "
          f"std={net.std(ddof=1)*100:.2f}% naive_t={t_naive:+.3f} week_mean={wev.mean()*100:+.3f}% week_t={tstat(wev.values):+.3f} weeks={nw}")
    print(f"DAYEQ {lab} day_net_mean={day['day_net'].mean()*100:+.3f}% day_net_med={day['day_net'].median()*100:+.3f}% "
          f"day_win={(day['day_net']>0).mean()*100:.1f}% day_std={day['day_net'].std(ddof=1)*100:.2f}% day_t={tstat(day['day_net'].values):+.3f} "
          f"week_of_daymeans_mean={wday.mean()*100:+.3f}% week_t={tstat(wday.values):+.3f} weeks={len(wday)}")
    print(f"DIFF {lab} dayeq_minus_event_mean_pp={(day['day_net'].mean()-net.mean())*100:+.3f} "
          f"paired_week_diff_mean_pp={diff_w.mean()*100:+.3f} paired_week_diff_t={tstat(diff_w):+.3f}")
    print(f"COST {lab} event_mean@0.25%={(gross.mean()-0.0025)*100:+.3f}% @0.5%={net.mean()*100:+.3f}% @1%={(gross.mean()-0.01)*100:+.3f}% | "
          f"dayeq_mean@0.25%={(day['day_gross'].mean()-0.0025)*100:+.3f}% @0.5%={day['day_net'].mean()*100:+.3f}% @1%={(day['day_gross'].mean()-0.01)*100:+.3f}%")
    print(f"ROBUST {lab} cluster_day_se={se_cl*100:.3f}% cluster_day_t={t_cl:+.3f} cluster_week_t={t_wcl:+.3f} naive_se={se_naive*100:.3f}% "
          f"ICC_day={icc:.4f} DEFF={deff:.3f} n_eff_icc={neff:.0f} daymean_autocorr lag1={ac[1]:+.3f} lag5={ac[5]:+.3f} lag10={ac[10]:+.3f} "
          f"nonoverlap_10d_windows~entry_days/10={nd/10:.0f}")

ERAS=(("2018-26","2018-01-02","2026-12-31"),("2018-20","2018-01-02","2020-12-31"),
      ("2021-23","2021-01-01","2023-12-31"),("2024-26","2024-01-01","2026-12-31"),
      ("2021-26","2021-01-01","2026-12-31"))
print("\n=== cluster weighting: full+3eras+2021-26 ===")
for lab,a,b in ERAS:
    s0,e0=seg_bounds(a,b)
    audit(lab,(ev_t>=s0)&(ev_t<=e0))
print("\n=== yearly ===")
for y in range(2018,2027):
    sel=years==y
    if sel.sum(): audit(str(y),sel)
# heaviest entry days full period
dfall=pd.DataFrame({"t":ev_t,"net":ev_net})
dayall=dfall.groupby("t").agg(m=("net","mean"),cnt=("net","size")).sort_values("cnt",ascending=False)
print("\nTOPDAYS "+" , ".join(f"{days[int(t)]}:cnt={int(r.cnt)},daymean={r.m*100:+.2f}%" for t,r in dayall.head(10).iterrows()))
print("TRIALS 1 frozen rule; descriptive event-vs-day weighting x (full+3 eras+2021-26+9 years); 0 new parameter sets, 0 filters derived")
print("NOTE pooled overlapping 10d events, not a portfolio (no terminal value/drawdown); day-equal removes same-day count weighting but NOT 10d overlap across entry days nor cross-stock same-window correlation; cluster-robust SE by entry day (and by ISO week) computed for event mean only, weekly-t/day-t are plain t on aggregated means (autocorrelation not adjusted); ICC/DEFF is one-way random-effects diagnostic, n_eff is an upper-bound style estimate, not independent trades; net=gross-flat cost, extra slippage unverified; 2018 warmup-truncated, 2026 partial; survivorship/delisted unverified. Paper only, no candidate.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
