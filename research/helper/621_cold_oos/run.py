"""621 cold rolling yearly OOS (frozen rule yearly segments + pre-registered 27-combo expanding-window walk-forward, train>=2018-2020, test 2021-2026, selection=max train week-cluster t at 0.5% cost, tie=frozen combo first); engine copied from 619. Original 619: cold two-era ex-top5 pooled boundary (614 caliber), descriptive only; copied from 614 (608/603...). 608 cold top5-week concentration by year, descriptive only; copied from 603 (construction verbatim from 598/593/588), appended yearly top-k week sum-share section with 2025 reproduction asserts. Event construction verbatim from 588 (582/551/577/579, zero new params): 9y panel elig/mask, gate above[s], s=t-1, buy t close (skip sealed limit-up/suspended), sell +10d close (defer sealed limit-down/suspended up to 60d/panel end), gate-open events only, net=gross-0.5% (cost sensitivity 0.25/1% by shifting gross). Compare event-weighted vs entry-day-equal-weighted (mean within entry day, then mean over days); weekly-t: event version = ISO-week mean of events; day version = ISO-week mean of day-means; t across weeks. Also entry-day cluster-robust SE/t for event mean, one-way ICC/design-effect/effective-n by entry day, day-mean autocorrelation lags1/5/10 (overlap diagnostic). Eras 2018-20/2021-23/2024-26 + full + 2021-26 + yearly. Paper only, no filter derived."""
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
ev_t=[]; ev_gross=[]; ev_exit=[]
for t in range(1,T-1):
    if gate_open_entry[t] and len(ev_cold[t]):
        idx=np.where(cand_cold[t])[0]
        ev_t.extend([t]*len(ev_cold[t])); ev_gross.extend(ev_cold[t].tolist()); ev_exit.extend(exit_idx[t,idx].tolist())
ev_t=np.array(ev_t); ev_gross=np.array(ev_gross); ev_net=ev_gross-0.005; ev_exit=np.array(ev_exit)
ev_bench=lvl[ev_exit]/lvl[ev_t]-1.0
years=np.array([int(days[t][:4]) for t in ev_t])
wk_key=np.array([f"{_dt.date.fromisoformat(days[t]).isocalendar()[0]}-{_dt.date.fromisoformat(days[t]).isocalendar()[1]:02d}" for t in ev_t])

print(f"REPRO n={len(ev_net)} net_mean={ev_net.mean()*100:+.3f}% net_med={np.median(ev_net)*100:+.3f}% win={(ev_net>0).mean()*100:.1f}%  (593 ref n=7923 mean~+0.104% med~-0.230%)")

# ---- 603 analysis: decompose 2025 (598 week-cluster t=+3.191), descriptive only ----
dates=np.array([days[t] for t in ev_t])
df=pd.DataFrame({"t":ev_t,"date":dates,"year":years,"month":np.array([x[:7] for x in dates]),
                 "wk":wk_key,"net":ev_net,"gross":ev_gross,"exit_t":ev_exit,"bench":ev_bench})

# ---- 621: yearly segments of frozen rule (pseudo-OOS) + walk-forward grid ----
# PRE-REGISTERED before this run: grid pr_thr in {0.5,0.6,0.7} x po_thr in {0.1,0.2,0.3}
# x pa_thr in {0.1,0.2,0.3} = 27 combos (frozen = 0.6/0.2/0.2, listed first for ties).
# Expanding window: train 2018..Y-1 (min 2018-2020), test year Y=2021..2026.
# Selection: max train week-cluster t of event net mean @0.5% cost. No other criterion.
# Contamination note: grid centered on frozen thresholds that were themselves selected
# with full-sample knowledge in prior work, so walk-forward is OOS only w.r.t. the
# yearly choice among these 27, not w.r.t. rule/grid invention.
from scipy.stats import t as _student_t
print(f"\nREPRO621 n={len(df)} net_mean={df['net'].mean()*100:+.3f}% net_med={df['net'].median()*100:+.3f}% win={(df['net']>0).mean()*100:.1f}% (619/593 ref n=7923 mean~+0.104% med~-0.230%)")
assert len(df)==7923

def wk_t(net,wk):
    net=np.asarray(net,float); s=pd.Series(net).groupby(np.asarray(wk)).sum().values; G=len(s); n=len(net)
    if G<2 or n==0: return np.nan,np.nan,G
    m=net.mean(); resid_sum=s-pd.Series(net).groupby(np.asarray(wk)).size().values*m
    se=np.sqrt((G/(G-1))*np.sum(resid_sum**2)/n**2)
    return m/se,se,G

def seg_stats(sub):
    m,se,G=wk_t(sub["net"].values,sub["wk"].values)
    diff=sub["net"].values-sub["bench"].values
    dt,dse,_=wk_t(diff,sub["wk"].values)
    day=sub.groupby("t")["net"].mean(); dayg=sub.groupby("t")["gross"].mean()
    return dict(n=len(sub),days=sub["t"].nunique(),weeks=G,mean=sub["net"].mean(),se=se,t=m,
                tcrit=float(_student_t.ppf(0.975,G-1)) if G>1 else np.nan,
                med=sub["net"].median(),win=(sub["net"]>0).mean()*100,
                dayeq=day.mean(),bench=sub["bench"].mean(),diff=diff.mean(),diff_t=dt,
                mean25=sub["gross"].mean()-0.0025,mean100=sub["gross"].mean()-0.01,
                dayeq25=dayg.mean()-0.0025,dayeq100=dayg.mean()-0.01,
                t25=(sub["gross"].mean()-0.0025)/se,t100=(sub["gross"].mean()-0.01)/se)

def print_seg(lab,sub):
    s=seg_stats(sub)
    print(f"SEG621 {lab} events={s['n']} entry_days={s['days']} weeks={s['weeks']} "
          f"mean@0.25%={s['mean25']*100:+.3f}% mean@0.5%={s['mean']*100:+.3f}% mean@1%={s['mean100']*100:+.3f}% "
          f"week_t@0.25%={s['t25']:+.3f} week_t@0.5%={s['t']:+.3f} week_t@1%={s['t100']:+.3f} se={s['se']*100:.3f}% tcrit_Gm1={s['tcrit']:.3f} "
          f"median={s['med']*100:+.3f}% win={s['win']:.1f}% dayeq@0.25%={s['dayeq25']*100:+.3f}% dayeq@0.5%={s['dayeq']*100:+.3f}% dayeq@1%={s['dayeq100']*100:+.3f}% "
          f"bench10d_mean={s['bench']*100:+.3f}% diff_vs_bench={s['diff']*100:+.3f}pp diff_week_t={s['diff_t']:+.3f}")
    return s

print("\n=== 621A frozen rule by entry year (no per-year refit; yearly = pseudo-OOS segment) ===")
year_stats={}
for y in range(2018,2027):
    part=df[df["year"]==y]
    if len(part): year_stats[y]=print_seg(str(y),part)
for lab,sel in [("2018-20",df["year"]<=2020),("2021-23",(df["year"]>=2021)&(df["year"]<=2023)),
                ("2024-26",df["year"]>=2024),("2021-26",df["year"]>=2021),("all",np.ones(len(df),bool))]:
    print_seg(lab,df[np.asarray(sel)])
pos_years=[y for y,s in year_stats.items() if s['mean']>0]
sig_years=[y for y,s in year_stats.items() if s['t']>=1.96]
print(f"SUMMARY621A years={sorted(year_stats)} mean>0_years={pos_years} ({len(pos_years)}/9) week_t>=1.96_years={sig_years} ({len(sig_years)}/9) "
      f"year_t={[(y,round(s['t'],3)) for y,s in year_stats.items()]} year_mean%={[(y,round(s['mean']*100,3)) for y,s in year_stats.items()]}")

# single-stock sequential simulation: on an entry day pick 1 event uniformly, hold to
# its exit close, next entry strictly after exit day; 1000 seeds, fixed rng.
def simulate(day_events,seed0=621000,nseed=1000):
    # day_events: list of (entry_t, gross_array, exit_array) sorted by entry_t
    entry_ts=np.array([d[0] for d in day_events])
    terms={c:[] for c in (0.0025,0.005,0.01)}; dds=[]; ntr=[]
    for sd in range(nseed):
        rng=np.random.default_rng(seed0+sd); seq=[]; cursor=-1
        for et,g,ex in day_events:
            if et<=cursor: continue
            j=rng.integers(len(g)); seq.append(g[j]); cursor=int(ex[j])
        seq=np.array(seq); ntr.append(len(seq))
        for c in terms: terms[c].append(np.prod(1+seq-c) if len(seq) else 1.0)
        w=np.cumprod(1+seq-0.005); peak=np.maximum.accumulate(np.r_[1.0,w])
        dds.append(np.min(np.r_[1.0,w]/peak-1) if len(seq) else 0.0)
    out={}
    for c,v in terms.items():
        v=np.array(v); out[c]=(np.median(v),np.quantile(v,.1),np.quantile(v,.9))
    return out,np.median(dds),np.quantile(dds,.1),np.median(ntr)

def day_events_of(sub):
    return [(int(t),g["gross"].values,g["exit_t"].values) for t,g in sorted(sub.groupby("t"),key=lambda kv:kv[0])]

def print_sim(lab,sub):
    out,ddm,dd10,ntr=simulate(day_events_of(sub))
    print(f"SIM621 {lab} seeds=1000 trades_median={ntr:.0f} "
          f"term@0.25% med={out[0.0025][0]:.3f}x p10={out[0.0025][1]:.3f}x p90={out[0.0025][2]:.3f}x "
          f"term@0.5% med={out[0.005][0]:.3f}x p10={out[0.005][1]:.3f}x p90={out[0.005][2]:.3f}x "
          f"term@1% med={out[0.01][0]:.3f}x p10={out[0.01][1]:.3f}x p90={out[0.01][2]:.3f}x "
          f"maxdd@0.5%_median={ddm*100:.1f}% maxdd_p10={dd10*100:.1f}%")
    return out

print("\n=== 621B single-stock sequential terminal (frozen rule) ===")
for y in range(2018,2027):
    part=df[df["year"]==y]
    if len(part): print_sim(str(y),part)
for lab,sel in [("2018-20",df["year"]<=2020),("2021-23",(df["year"]>=2021)&(df["year"]<=2023)),
                ("2024-26",df["year"]>=2024),("2021-26",df["year"]>=2021),("all",np.ones(len(df),bool))]:
    print_sim(lab,df[np.asarray(sel)])

# ---- walk-forward grid ----
print("\n=== 621C walk-forward: 27 pre-registered combos, expanding train, test next year ===")
Gmat=P[exit_idx,np.arange(N)[None,:]]/P-1.0  # gross 10d (deferred exit) for every cell
combos=[(0.6,0.2,0.2)]+[(a,b,c) for a in (0.5,0.6,0.7) for b in (0.1,0.2,0.3) for c in (0.1,0.2,0.3) if (a,b,c)!=(0.6,0.2,0.2)]
assert len(combos)==27
combo_df={}
for ci,(a,b,c) in enumerate(combos):
    m=elig&(pr>a)&(po<=b)&(pa<=c)
    cand=np.zeros_like(m); cand[1:]=m[:-1]&traded[1:]&~luS[1:]
    cand&=gate_open_entry[:,None]
    tt,ii=np.where(cand)
    keep=tt<T-1; tt,ii=tt[keep],ii[keep]
    gross=Gmat[tt,ii]; ex=exit_idx[tt,ii]
    yrs=np.array([int(days[t][:4]) for t in tt])
    wks=np.array([f"{_dt.date.fromisoformat(days[t]).isocalendar()[0]}-{_dt.date.fromisoformat(days[t]).isocalendar()[1]:02d}" for t in tt])
    combo_df[ci]=pd.DataFrame({"t":tt,"year":yrs,"wk":wks,"gross":gross,"net":gross-0.005,
                               "exit_t":ex,"bench":lvl[ex]/lvl[tt]-1.0})
    if ci==0:
        assert len(combo_df[0])==len(df) and abs(combo_df[0]["net"].mean()-df["net"].mean())<1e-12
        print(f"ASSERT621 frozen combo reproduces events={len(df)} mean={df['net'].mean()*100:+.3f}%")

oos_parts=[]; wf_day_events=[]
for Y in range(2021,2027):
    scored=[]
    for ci in range(27):
        tr=combo_df[ci][combo_df[ci]["year"]<Y]
        t_,se_,G_=wk_t(tr["net"].values,tr["wk"].values)
        scored.append((ci,t_,tr["net"].mean(),len(tr),G_))
    ranked=sorted(scored,key=lambda z:-z[1])
    best=ranked[0]; frozen_rank=1+[z[0] for z in ranked].index(0)
    ci=best[0]; test=combo_df[ci][combo_df[ci]["year"]==Y]; ftest=combo_df[0][combo_df[0]["year"]==Y]
    s=seg_stats(test); fs=seg_stats(ftest)
    print(f"WF621 test={Y} train=2018-{Y-1} chosen_combo={combos[ci]} train_events={best[3]} train_weeks={best[4]} train_mean={best[2]*100:+.3f}% train_week_t={best[1]:+.3f} "
          f"frozen_train_rank={frozen_rank}/27 frozen_train_t={[z[1] for z in scored if z[0]==0][0]:+.3f} "
          f"| TEST chosen events={s['n']} days={s['days']} weeks={s['weeks']} mean@0.25%={s['mean25']*100:+.3f}% mean@0.5%={s['mean']*100:+.3f}% mean@1%={s['mean100']*100:+.3f}% week_t@0.5%={s['t']:+.3f} dayeq@0.5%={s['dayeq']*100:+.3f}% bench={s['bench']*100:+.3f}% diff={s['diff']*100:+.3f}pp diff_t={s['diff_t']:+.3f} "
          f"| TEST frozen events={fs['n']} mean@0.5%={fs['mean']*100:+.3f}% week_t@0.5%={fs['t']:+.3f} dayeq@0.5%={fs['dayeq']*100:+.3f}%")
    print_sim(f"WF_test_{Y}_chosen",test)
    oos_parts.append(test); wf_day_events.extend(day_events_of(test))
oos=pd.concat(oos_parts)
print_seg("WF_OOS_pooled_2021-26_chosen",oos)
print_seg("frozen_2021-26_same_years",df[df["year"]>=2021])
wf_day_events=sorted(wf_day_events,key=lambda d:d[0])
out,ddm,dd10,ntr=simulate(wf_day_events)
print(f"SIM621 WF_OOS_pooled_2021-26_chosen seeds=1000 trades_median={ntr:.0f} term@0.25% med={out[0.0025][0]:.3f}x p10={out[0.0025][1]:.3f}x p90={out[0.0025][2]:.3f}x term@0.5% med={out[0.005][0]:.3f}x p10={out[0.005][1]:.3f}x p90={out[0.005][2]:.3f}x term@1% med={out[0.01][0]:.3f}x p10={out[0.01][1]:.3f}x p90={out[0.01][2]:.3f}x maxdd@0.5%_median={ddm*100:.1f}% maxdd_p10={dd10*100:.1f}%")
# in-sample best combo over full sample, for contamination contrast only
full_scored=[]
for ci in range(27):
    t_,_,_=wk_t(combo_df[ci]["net"].values,combo_df[ci]["wk"].values)
    full_scored.append((ci,t_,combo_df[ci]["net"].mean(),len(combo_df[ci])))
fb=max(full_scored,key=lambda z:z[1])
print(f"CONTRAST621 full_sample_best_of_27 combo={combos[fb[0]]} events={fb[3]} mean={fb[2]*100:+.3f}% week_t={fb[1]:+.3f} (in-sample, NOT OOS) frozen_full_t={[z[1] for z in full_scored if z[0]==0][0]:+.3f} frozen_full_rank={1+[z[0] for z in sorted(full_scored,key=lambda z:-z[1])].index(0)}/27")

print("\nTRIALS 1 frozen rule yearly segments + 27 pre-registered combos x 6 walk-forward folds = 162 train evaluations (selection=max train week t) + 27 full-sample contrast evaluations; no other parameter sets, no year picking (all years 2018-2026 printed)")
print("NOTE frozen yearly segments are pseudo-OOS: thresholds were selected with full-sample knowledge in prior work; walk-forward is OOS only for the yearly choice among the 27 pre-registered combos, grid centered on frozen values (contamination stated, not hidden); 2026 is a partial year to panel end; week-cluster t = cluster-robust t for event-weighted mean (cluster=ISO week), |t|>=1.96/tcrit descriptive, no multiple-testing/HAC correction, 10d overlap across weeks remains; single-stock sim picks 1 event/entry day uniformly, next entry after exit, terminal at trade closes (intra-trade drawdown not marked); bench = main-board equal-weight 10d return over same entry-exit window, diff t week-clustered; net=gross-flat cost, extra slippage unverified; survivorship/delisted unverified. Paper only, no candidate unless numbers say otherwise.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
