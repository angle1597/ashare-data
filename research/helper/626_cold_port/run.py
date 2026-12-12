"""626 cold-pool true portfolio: daily new buys capped at pre-fixed N=2, single pooled cash account, T+1 via +10d exit, 3-cost terminal median/p10/p90. Construction verbatim from 619/625; see appended section. Paper only."""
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


# ---- 626 appended: cold-pool TRUE portfolio, daily-entry cap (distinct from 625) ----
# Construction above verbatim from 619/625 (panel/elig/mask/gate/cand_cold/exit_idx).
# Difference vs 625: 625 = concurrent slot cap (5/10/20 independent slots, unlimited
#   same-day refills up to free slots, slots compound separately, no pooled cash).
#   626 = ONE pooled cash account + daily NEW-buy cap. No concurrent-slot cap is imposed;
#   concurrency emerges from cap x holding period. Cash is a hard constraint.
# Pre-fixed BEFORE running (not scanned, not selected): N_DAY=2 new buys/day max.
#   Rationale fixed a priori: 625 funnel candidates/day median=5, so 2/day is a binding
#   selectivity cap; holding 10d => steady-state concurrency <=~20 (plus deferrals).
#   Position size = 1/(N_DAY*10)=5% of current NAV at entry (accounting identity for
#   full investment in steady state, not a fitted parameter). Only this one N is run.
# Rules: each day t exits settle at close first (exit_idx=entry+10, deferred past sealed
#   limit-down/suspension <=60d/panel end, 619 caliber), proceeds return to pooled cash;
#   then buy up to N_DAY from that day's gate-open cold candidates (signal s=t-1, gate
#   above[s], cand_cold[t]), random without replacement, excluding already-held symbols.
#   Size per cost = min(5%*NAV_ci, cash_ci); if cash_ci<=0 that cost buys nothing that
#   pick (funding constraint). Same picks across 3 costs; sizes/cash differ by cost.
#   T+1: entry t close, earliest exit t+10 close; freed cash may buy same close.
#   Cost flat round-trip at exit: proceeds=basis*(1+gross-cost), gross=P[exit]/P[entry]-1.
#   Daily NAV marks open positions gross. 200 seeds, median/p10/p90.
# Controls: main-board EW lvl (619) + random same-machine (daily cap 2, 5%, same gate,
#   pool=main&traded&~isST&price>=3&~sealed limit-up, 200 seeds, 0.5%).
ev_n=sum(int(cand_cold[t].sum()) for t in range(1,T-1) if gate_open_entry[t])
ev_g=np.concatenate([P[exit_idx[t,np.where(cand_cold[t])[0]],np.where(cand_cold[t])[0]]/P[t,np.where(cand_cold[t])[0]]-1.0
                     for t in range(1,T-1) if gate_open_entry[t] and cand_cold[t].any()])
print(f"REPRO626 gate_open_cold_events={ev_n} net_mean@0.5%={(ev_g.mean()-0.005)*100:+.3f}% net_med={(np.median(ev_g)-0.005)*100:+.3f}% win={(ev_g-0.005>0).mean()*100:.1f}% (619/625 ref n=7923 mean+0.104% med-0.230% win48.6%)")
assert ev_n==7923 and abs((ev_g.mean()-0.005)*100-0.104)<0.0005
cand_list=[np.where(cand_cold[t])[0] if gate_open_entry[t] else np.array([],dtype=int) for t in range(T)]
rand_pool=main&traded&(~ISST)&(Cf>=3)&(~luS)
rand_list=[np.where(rand_pool[t])[0] if gate_open_entry[t] else np.array([],dtype=int) for t in range(T)]
gate_days=int(gate_open_entry[1:T-1].sum()); cand_days=sum(1 for t in range(1,T-1) if len(cand_list[t]))
cand_counts=np.array([len(cand_list[t]) for t in range(1,T-1) if len(cand_list[t])])
print(f"FUNNEL626 panel_days={T} gate_open_entry_days={gate_days} days_with_candidates={cand_days} "
      f"candidates_per_such_day median={np.median(cand_counts):.0f} p10={np.quantile(cand_counts,.1):.0f} p90={np.quantile(cand_counts,.9):.0f} max={cand_counts.max()} "
      f"days_candidates_gt_Nday2={int((cand_counts>2).sum())}")

COSTS=(0.0025,0.005,0.01); SEEDS=200; N_DAY=2; POS_FRAC=1.0/(N_DAY*10)
def simulate(pools, seed):
    rng=np.random.default_rng(seed)
    cash=np.ones(len(COSTS)); pos=[]  # [sym,ent,ext,basis array]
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

navs=np.zeros((SEEDS,len(COSTS),T)); tr=np.zeros(SEEDS); avgpos=np.zeros(SEEDS); maxpos=np.zeros(SEEDS)
avgcash=np.zeros((SEEDS,len(COSTS))); capd=np.zeros(SEEDS); shortp=np.zeros(SEEDS); buyd=np.zeros(SEEDS)
for sd in range(SEEDS):
    nav,trades,npos,cashshare,capped,short,buy=simulate(cand_list,sd)
    navs[sd]=nav; tr[sd]=trades; avgpos[sd]=npos.mean(); maxpos[sd]=npos.max()
    avgcash[sd]=cashshare.mean(axis=1); capd[sd]=capped; shortp[sd]=short; buyd[sd]=buy
for ci,c in enumerate(COSTS):
    term=navs[:,ci,-1]; dd=np.array([maxdd(navs[s,ci]) for s in range(SEEDS)])
    s1=np.array([seg_stats(navs[s,ci],"2021-01-01","2023-12-31") for s in range(SEEDS)])
    s2=np.array([seg_stats(navs[s,ci],"2024-01-01","2026-12-31") for s in range(SEEDS)])
    wt=np.array([weekly_t(navs[s,ci])[0] for s in range(SEEDS)])
    print(f"PORT626 Nday={N_DAY} posfrac={POS_FRAC*100:.1f}% cost={c*100:.2f}% seeds={SEEDS} terminal p10={qs(term)[0]:.4f} median={qs(term)[1]:.4f} p90={qs(term)[2]:.4f} "
          f"maxDD p10={qs(dd)[0]*100:.1f}% median={qs(dd)[1]*100:.1f}% p90={qs(dd)[2]*100:.1f}% "
          f"seg2021-23_term_median={np.median(s1[:,0]):.4f} seg2021-23_DD_median={np.median(s1[:,1])*100:.1f}% "
          f"seg2024-26_term_median={np.median(s2[:,0]):.4f} seg2024-26_DD_median={np.median(s2[:,1])*100:.1f}% "
          f"weekly_t_median={np.median(wt):+.3f} weekly_t_p10={qs(wt)[0]:+.3f} weekly_t_p90={qs(wt)[2]:+.3f} weeks={len(wk_last)-1} "
          f"avg_cash_share_median={np.median(avgcash[:,ci])*100:.1f}%")
print(f"OCC626 trades_per_seed median={np.median(tr):.0f} p10={qs(tr)[0]:.0f} p90={qs(tr)[2]:.0f} buy_days_median={np.median(buyd):.0f} "
      f"avg_positions_median={np.median(avgpos):.2f} max_positions_median={np.median(maxpos):.0f} max_positions_p90={qs(maxpos)[2]:.0f} "
      f"capped_days_median={np.median(capd):.0f} cash_short_picks_median={np.median(shortp):.0f}")
for y in range(2018,2027):
    yy=np.array([seg_stats(navs[s,1],f"{y}-01-01",f"{y}-12-31") for s in range(SEEDS)])
    print(f"YEAR626 {y} cost=0.50% term_median={np.median(yy[:,0]):.4f} term_p10={qs(yy[:,0])[0]:.4f} term_p90={qs(yy[:,0])[2]:.4f} DD_median={np.median(yy[:,1])*100:.1f}%")

ew_term=float(lvl[-1]/lvl[0]); ew_dd=maxdd(lvl/lvl[0])
ew_s1=seg_stats(lvl/lvl[0],"2021-01-01","2023-12-31"); ew_s2=seg_stats(lvl/lvl[0],"2024-01-01","2026-12-31")
ew_wt,ew_wr=weekly_t(lvl/lvl[0])
print(f"CONTROL626 mainboard_equal_weight terminal={ew_term:.4f} maxDD={ew_dd*100:.1f}% seg2021-23={ew_s1[0]:.4f}/DD{ew_s1[1]*100:.1f}% "
      f"seg2024-26={ew_s2[0]:.4f}/DD{ew_s2[1]*100:.1f}% weekly_t={ew_wt:+.3f} (lvl from 619 mret, no cost, fully invested)")
rnavs=np.zeros((SEEDS,len(COSTS),T)); rtr=np.zeros(SEEDS)
for sd in range(SEEDS):
    nav,trades,_,_,_,_,_=simulate(rand_list,sd); rnavs[sd]=nav; rtr[sd]=trades
rterm=rnavs[:,1,-1]; rdd=np.array([maxdd(rnavs[s,1]) for s in range(SEEDS)])
print(f"CONTROL626 random_dailyCap2 cost=0.50% seeds={SEEDS} terminal p10={qs(rterm)[0]:.4f} median={qs(rterm)[1]:.4f} p90={qs(rterm)[2]:.4f} "
      f"maxDD_median={np.median(rdd)*100:.1f}% trades_median={np.median(rtr):.0f}")
for label,ref in (("EW",None),("random_dailyCap2",rnavs)):
    diffs=[]
    for s in range(SEEDS):
        _,wr=weekly_t(navs[s,1]); rr=ew_wr if ref is None else weekly_t(ref[s,1])[1]
        d=wr-rr; diffs.append(d.mean()/(d.std(ddof=1)/np.sqrt(len(d))))
    print(f"DIFF626 cost=0.50% weekly_diff_vs_{label}_t_median={np.median(diffs):+.3f} p10={qs(np.array(diffs))[0]:+.3f} p90={qs(np.array(diffs))[2]:+.3f}")
# 625 reference line for comparison only (numbers from 625 output.txt, not recomputed)
print("REF625 slot_N10 cost=0.50% terminal p10=1.5259 median=1.8363 p90=2.3328 maxDD_median=-29.5% trades_median=1207 cash_share_median=44.4% (625 output.txt; concurrent-slot cap, unlimited same-day refill)")
print("\nTRIALS 1 frozen cold rule x 1 pre-fixed daily cap Nday=2 (posfrac 5% accounting identity, no N scan, no selection) x 200 seeds x 3 costs (same picks per seed) + random same-machine control 200 seeds; 0 new filters")
print("NOTE single pooled cash account: cash idle when gate closed/candidates short, cash-short picks shrink to available cash; T+1 via +10d exit, sealed limit-down/suspension deferral; random draw among same-day candidates (seed dispersion=within-pool luck, not rule sampling error); cost flat round-trip at exit, extra slippage/impact unverified; survivorship/delisted unverified; weekly t overlapping-hold NAV, no HAC/multiple-testing correction. Paper only, no candidate unless evidence passes.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
