#!/usr/bin/env python3
"""4558 62 performance in market down-weeks vs up-weeks.
Frozen 62 rule identical to 4541/4539 engine (cold: elig mainboard/PIT isST<0.5
incl. delisted in panel/price>=3/nhist>=120/bad60=0, r20 pct>0.6, amt20 pct<=0.2,
off60 pct<=0.2; burst: signal-day cand>20 no entry; signal t-1 close, entry t
close, exit t+10 close, dnS defer, sealed luS no entry, 8 slots random among
candidates, 30 seeds). Bench: PIT mainboard EW gross (4541 definition).
Regime: sign of PIT mainboard EW bench weekly log return same week
(up>0, down<0; contemporaneous/descriptive, NOT a tradable timing signal).
Stats per seed (median/p10/p90, 30 seeds) + median-curve; weekly log returns,
segments 2021-23 / 2024-26 split at 2023-12-29; costs 0.25/0.5/1% at exit.
Descriptive/audit only, trials_new=0, formal_pass=0.
Run: python3 run.py > output.txt"""
import pathlib, datetime, warnings
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
W = pathlib.Path.home() / "workspace"
print("ITEM 4558 topic=62_downweek_vs_upweek date=2026-12-15 trials_new=0 formal_pass=0")

d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
print(f"FUNNEL npz T={T} N={N} {days[0]}..{days[-1]} isST_shape={ISST.shape} isST_true_last={int((ISST[-1]>=0.5).sum())}")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"FUNNEL mainboard_syms={int(main.sum())} nonmain_syms={int((~main).sum())} (panel incl delisted, point-in-time isST)")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
nhist=np.cumsum(traded,0); P=np.cumprod(1+Rc,axis=0)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan)
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1
s=days.index(next(x for x in days if x>='2021-01-04')); e=max(i for i,x in enumerate(days) if x<='2026-11-30')
t23=max(i for i,x in enumerate(days) if x<='2023-12-31'); L_=e-s+1
print(f"WINDOW hist {days[s]}..{days[e]} days={L_} seg_split={days[t23]}")

valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=(main[None,:]&valid[:-1]&(ISST[:-1]<0.5)&(Cf[:-1]>=3)&valid[1:])
cnt_b=elig_b.sum(1)
r_b=np.where(cnt_b>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt_b,1),0.0)
print(f"FUNNEL bench_elig_stockdays={int(elig_b[s:e+1].sum())} per_day_mean={cnt_b[s:e+1].mean():.1f}")

elig=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        ii=np.where(elig[t])[0]
        if len(ii)<300: continue
        o=np.argsort(np.argsort(x[t,ii])); Pp[t,ii]=(o+0.5)/len(ii)
    return Pp
pr,pa,po=pct(r20),pct(amt20),pct(off60)
mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
print(f"FUNNEL elig_stockdays_hist={int(elig[s:e].sum())} cand_stockdays_hist={int(mask[s:e].sum())}")
cv={}; burst_days=0; sealed_excl=0; cand_pre_seal=0; signal_days=0
for t in range(s,e):
    signal_days+=1
    if int(mask[t-1].sum())>20: burst_days+=1; continue
    pre=np.where(mask[t-1]&traded[t]&elig[t])[0]
    cand_pre_seal+=len(pre); sealed_excl+=int(luS[t,pre].sum()) if len(pre) else 0
    ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
    if len(ii): cv[t]=ii
print(f"FUNNEL signal_days={signal_days} burst_skip_days={burst_days} cand_days={len(cv)} "
      f"cand_total={sum(len(v) for v in cv.values())} cand_pre_seal={cand_pre_seal} sealed_lu_excluded={sealed_excl} "
      f"sealed_frac={sealed_excl/max(cand_pre_seal,1):.4f}")

def run62(seed,cost):
    K=8; rng=np.random.default_rng(seed)
    cap=np.full(K,0.125); hold_i=np.full(K,-1); ent_f=np.ones(K); exd=np.zeros(K,int)
    eq=np.zeros(L_); nlegs=0
    for t in range(s,e+1):
        for j in range(K):
            if hold_i[j]>=0 and t>=exd[j] and ((traded[t,hold_i[j]] and not dnS[t,hold_i[j]]) or t==e):
                cap[j]*=float(P[t,hold_i[j]]/ent_f[j]-cost); hold_i[j]=-1; nlegs+=1
        if t<e and t in cv:
            free=[j for j in range(K) if hold_i[j]<0]
            held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold_i[j]=int(i); exd[j]=t+10; ent_f[j]=P[t,i]
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/ent_f[j]
        eq[t-s]=v.sum()
    return eq,nlegs

def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
def stats_pair(y,x):
    """y=strategy log ret, x=bench log ret (same length). Returns dict."""
    y=np.asarray(y,float); x=np.asarray(x,float); ex=y-x
    vx=np.var(x,ddof=1)
    beta=float(np.cov(y,x,ddof=1)[0,1]/vx) if vx>0 else float('nan')
    return dict(n=len(y), corr=float(np.corrcoef(y,x)[0,1]), beta=beta,
                alpha=float(y.mean()-beta*x.mean()),
                y_mean=float(y.mean()), x_mean=float(x.mean()), ex_mean=float(ex.mean()),
                ex_sd=float(ex.std(ddof=1)), ex_t=tstat(ex), y_t=tstat(y), x_t=tstat(x),
                y_sd=float(y.std(ddof=1)), x_sd=float(x.std(ddof=1)),
                ex_win=float((ex>0).mean()))

# weekly endpoints (ISO week, last trading day), as 4541
wk_endk=[]; seen={}
for k,t in enumerate(range(s,e+1)):
    key=datetime.date.fromisoformat(days[t]).isocalendar()[:2]
    if key not in seen: seen[key]=len(wk_endk); wk_endk.append(k)
    else: wk_endk[seen[key]]=k
wk_endk=np.array(wk_endk)
wk_end_dates=np.array([days[s+k] for k in wk_endk])
# weekly return i ends at wk_endk[i+1]; seg1 if that end date <= seg_split
seg1_wk=np.array([wk_end_dates[i+1]<=days[t23] for i in range(len(wk_endk)-1)])
bench_nav=np.cumprod(1+r_b[s:e+1])
bwk=np.diff(np.log(bench_nav[wk_endk]))
bday=np.diff(np.log(bench_nav))
seg1_day=np.array([days[s+k+1]<=days[t23] for k in range(L_-1)])
print(f"WEEKS total={len(bwk)} seg1={int(seg1_wk.sum())} seg2={int((~seg1_wk).sum())} "
      f"seg1_last_wk_end={wk_end_dates[1:][seg1_wk][-1]} seg2_first_wk_end={wk_end_dates[1:][~seg1_wk][0]}")
print(f"DAYS_RET total={len(bday)} seg1={int(seg1_day.sum())} seg2={int((~seg1_day).sum())}")
for nm,m in (("full",np.ones(len(bwk),bool)),("seg1_2021-23",seg1_wk),("seg2_2024-26",~seg1_wk)):
    print(f"BENCH_WK seg={nm} weeks={int(m.sum())} mean_wk={bwk[m].mean():+.5f} sd_wk={bwk[m].std(ddof=1):.5f} "
          f"week_t={tstat(bwk[m]):.3f} cum_log={bwk[m].sum():+.4f} term_factor={np.exp(bwk[m].sum()):.4f}")
print(f"BENCH gross_term={bench_nav[-1]:.4f} seg1={bench_nav[t23-s]:.4f} seg2={bench_nav[-1]/bench_nav[t23-s]:.4f} "
      f"dd={np.min(bench_nav/np.maximum.accumulate(bench_nav)-1):.4f}")


# regime split by bench weekly log-return sign (same week, contemporaneous)
up=bwk>0; down=bwk<0; zero=bwk==0
wk_end_ret_dates=wk_end_dates[1:]
print(f"REGIME_DEF bench=PIT_mainboard_EW_gross weekly_log_ret sign same_week up={int(up.sum())} down={int(down.sum())} zero={int(zero.sum())} total={len(bwk)}")
for nm,mseg in (("full",np.ones(len(bwk),bool)),("seg1_2021-23",seg1_wk),("seg2_2024-26",~seg1_wk)):
    for rg,mr in (("up",up),("down",down)):
        m=mseg&mr
        print(f"BENCH_REGIME seg={nm} regime={rg} weeks={int(m.sum())} share={m.sum()/mseg.sum():.4f} "
              f"bench_mean_wk={bwk[m].mean():+.5f} bench_sd_wk={bwk[m].std(ddof=1):.5f} bench_t={tstat(bwk[m]):.3f} "
              f"bench_cum_factor={np.exp(bwk[m].sum()):.4f} bench_worst_wk={bwk[m].min():+.5f} bench_best_wk={bwk[m].max():+.5f}")
for yr in range(2021,2027):
    my=np.array([d[:4]==str(yr) for d in wk_end_ret_dates])
    if my.sum():
        print(f"YEAR_COUNT year={yr} weeks={int(my.sum())} up={int((my&up).sum())} down={int((my&down).sum())} "
              f"bench_mean_up={bwk[my&up].mean() if (my&up).any() else float('nan'):+.5f} "
              f"bench_mean_down={bwk[my&down].mean() if (my&down).any() else float('nan'):+.5f}")

def agg(per,key):
    a=np.array([p[key] for p in per],float)
    return f"{np.median(a):+.4f}[p10 {np.percentile(a,10):+.4f},p90 {np.percentile(a,90):+.4f}]"
def regime_stats(y,x):
    ex=y-x
    return dict(y_mean=float(y.mean()),y_t=tstat(y),y_sd=float(y.std(ddof=1)),
                ex_mean=float(ex.mean()),ex_t=tstat(ex),ex_sd=float(ex.std(ddof=1)),
                y_win=float((y>0).mean()),ex_win=float((ex>0).mean()),
                cum=float(np.exp(y.sum())),ex_cum=float(np.exp(ex.sum())),
                capture=float(y.mean()/x.mean()) if x.mean()!=0 else float('nan'),
                y_worst=float(y.min()),y_best=float(y.max()))

for cost in (0.0025,0.005,0.01):
    rr=[run62(sd,cost) for sd in range(30)]
    eqs=np.array([q[0] for q in rr]); legs=[q[1] for q in rr]
    med=np.median(eqs,axis=0)
    dd_seed=np.array([np.min(eq/np.maximum.accumulate(eq)-1) for eq in eqs])
    print(f"COST cost={cost:.4f} term_med={med[-1]:.4f} term_p10={np.percentile(eqs[:,-1],10):.4f} "
          f"term_p90={np.percentile(eqs[:,-1],90):.4f} dd_medcurve={np.min(med/np.maximum.accumulate(med)-1):.4f} "
          f"dd_seedmed={np.median(dd_seed):.4f} legs_closed_med={np.median(legs):.1f}")
    swk=np.array([np.diff(np.log(eq[wk_endk])) for eq in eqs])
    mwk=np.diff(np.log(med[wk_endk]))
    for nm,mseg in (("full",np.ones(len(bwk),bool)),("seg1_2021-23",seg1_wk),("seg2_2024-26",~seg1_wk)):
        for rg,mr in (("all",np.ones(len(bwk),bool)),("up",up),("down",down)):
            m=mseg&mr
            per=[regime_stats(swk[i,m],bwk[m]) for i in range(30)]
            mc=regime_stats(mwk[m],bwk[m])
            print(f"REGIME cost={cost:.4f} seg={nm} regime={rg} weeks={int(m.sum())} "
                  f"bench_mean_wk={bwk[m].mean():+.5f} bench_t={tstat(bwk[m]):.3f} bench_cum={np.exp(bwk[m].sum()):.4f} "
                  f"strat_mean_wk_seedmed={agg(per,'y_mean')} strat_t_seedmed={agg(per,'y_t')} "
                  f"strat_sd_wk_seedmed={agg(per,'y_sd')} strat_win_seedmed={agg(per,'y_win')} "
                  f"strat_cum_seedmed={agg(per,'cum')} capture_seedmed={agg(per,'capture')} "
                  f"ex_mean_wk_seedmed={agg(per,'ex_mean')} ex_t_seedmed={agg(per,'ex_t')} "
                  f"ex_win_seedmed={agg(per,'ex_win')} ex_cum_seedmed={agg(per,'ex_cum')}")
            print(f"REGIME_MEDCURVE cost={cost:.4f} seg={nm} regime={rg} weeks={int(m.sum())} "
                  f"strat_mean_wk={mc['y_mean']:+.5f} strat_t={mc['y_t']:.3f} strat_sd_wk={mc['y_sd']:.5f} "
                  f"strat_win={mc['y_win']:.4f} strat_cum={mc['cum']:.4f} capture={mc['capture']:.4f} "
                  f"ex_mean_wk={mc['ex_mean']:+.5f} ex_t={mc['ex_t']:.3f} ex_win={mc['ex_win']:.4f} "
                  f"ex_cum={mc['ex_cum']:.4f} strat_worst_wk={mc['y_worst']:+.5f} strat_best_wk={mc['y_best']:+.5f}")
        # down-minus-up difference per seed (descriptive; regimes are disjoint week sets)
        du=[]; de=[]
        for i in range(30):
            du.append(swk[i,mseg&down].mean()-swk[i,mseg&up].mean())
            de.append((swk[i,mseg&down]-bwk[mseg&down]).mean()-(swk[i,mseg&up]-bwk[mseg&up]).mean())
        print(f"DIFF_DOWN_MINUS_UP cost={cost:.4f} seg={nm} strat_mean_diff_seedmed={np.median(du):+.5f}"
              f"[p10 {np.percentile(du,10):+.5f},p90 {np.percentile(du,90):+.5f}] "
              f"ex_mean_diff_seedmed={np.median(de):+.5f}[p10 {np.percentile(de,10):+.5f},p90 {np.percentile(de,90):+.5f}] "
              f"bench_mean_diff={bwk[mseg&down].mean()-bwk[mseg&up].mean():+.5f}")
    if cost==0.005:
        for yr in range(2021,2027):
            my=np.array([d[:4]==str(yr) for d in wk_end_ret_dates])
            if not my.any(): continue
            for rg,mr in (("up",up),("down",down)):
                m=my&mr
                if m.sum()<2: continue
                per=[regime_stats(swk[i,m],bwk[m]) for i in range(30)]
                print(f"YEAR cost={cost:.4f} year={yr} regime={rg} weeks={int(m.sum())} "
                      f"bench_mean_wk={bwk[m].mean():+.5f} strat_mean_wk_seedmed={agg(per,'y_mean')} "
                      f"ex_mean_wk_seedmed={agg(per,'ex_mean')} ex_t_seedmed={agg(per,'ex_t')} capture_seedmed={agg(per,'capture')}")

print("NOTE regime is contemporaneous bench-sign split (same week), descriptive only, not ex-ante timing; "
      "bench is gross EW (no bench turnover cost) so excess vs gross bench is optimistic in direction, magnitude unverified; "
      "conditional cum = exp(sum of log returns over regime weeks only), not a tradable sub-period NAV; "
      "per-seed stats primary, median-curve smooths seed noise; cost lump at exit; in-sample, no true OOS, paper 0/30, "
      "slippage unverified; audit item, no new rule, no split-half, not a passing-candidate claim")
print("formal_pass=0")
