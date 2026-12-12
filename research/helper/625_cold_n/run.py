"""625 cold-pool equal-weight slot portfolios N=5/10/20: real NAV terminal/drawdown (not event pool). Construction verbatim from 619; see appended section for slot/cash/T+1/seed rules. Paper only."""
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

# ---- 625 appended: cold-pool equal-weight slot portfolios N=5/10/20 (real NAV, not event pool) ----
# Construction above verbatim from 619 (panel/elig/mask/gate/cand_cold/exit_idx).
# Portfolio rules (frozen, descriptive; N not selected):
#  - N independent slots, each starts at capital 1.0; portfolio NAV = mean of slot values
#    (equal weight at inception; slots compound independently, no rebalancing across slots).
#  - Each trading day t: first exits settle at close (exit_idx = entry+10, deferred past
#    sealed limit-down/suspension up to 60d/panel end, 619 caliber), then free slots fill
#    at the same close from that day's gate-open cold candidates (signal s=t-1, gate above[s],
#    cand_cold[t]: mask[s], traded, not sealed limit-up at t). Random draw without replacement
#    among candidates, excluding symbols already held in another slot; if candidates are fewer
#    than free slots (or gate closed / no candidates) the remaining slots stay in cash (0%).
#  - T+1: entry at t close, earliest exit t+10 close, so no same-day round trip; a slot freed
#    at today's close may buy a different stock at the same close.
#  - Cost: flat round-trip cost deducted at exit, proceeds = basis*(1+gross-cost),
#    gross = P[exit]/P[entry]-1 (619 net=gross-cost caliber); same picks for all 3 costs.
#    Daily NAV marks open positions gross (cost not accrued intra-hold).
#  - 200 seeds per N (seed=0..199), report median/p10/p90 across seeds. Positions still open
#    at panel end exit at final close via exit_idx cap.
# Controls: main-board equal-weight lvl (619 mret) and random-slot control (same slot machine,
# N=10, candidates = main&traded&~isST&price>=3&not sealed limit-up, same gate, 200 seeds, 0.5%).
ev_n=sum(int(cand_cold[t].sum()) for t in range(1,T-1) if gate_open_entry[t])
ev_g=np.concatenate([P[exit_idx[t,np.where(cand_cold[t])[0]],np.where(cand_cold[t])[0]]/P[t,np.where(cand_cold[t])[0]]-1.0
                     for t in range(1,T-1) if gate_open_entry[t] and cand_cold[t].any()])
print(f"REPRO625 gate_open_cold_events={ev_n} net_mean@0.5%={(ev_g.mean()-0.005)*100:+.3f}% net_med={(np.median(ev_g)-0.005)*100:+.3f}% win={(ev_g-0.005>0).mean()*100:.1f}% (619 ref n=7923 mean+0.104% med-0.230% win48.6%)")
assert ev_n==7923 and abs((ev_g.mean()-0.005)*100-0.104)<0.0005
cand_list=[np.where(cand_cold[t])[0] if gate_open_entry[t] else np.array([],dtype=int) for t in range(T)]
rand_pool=main&traded&(~ISST)&(Cf>=3)&(~luS)
rand_list=[np.where(rand_pool[t])[0] if gate_open_entry[t] else np.array([],dtype=int) for t in range(T)]
gate_days=int(gate_open_entry[1:T-1].sum()); cand_days=sum(1 for t in range(1,T-1) if len(cand_list[t]))
cand_counts=np.array([len(cand_list[t]) for t in range(1,T-1) if len(cand_list[t])])
print(f"FUNNEL625 panel_days={T} gate_open_entry_days={gate_days} days_with_candidates={cand_days} "
      f"candidates_per_such_day median={np.median(cand_counts):.0f} p10={np.quantile(cand_counts,.1):.0f} p90={np.quantile(cand_counts,.9):.0f} max={cand_counts.max()}")

COSTS=(0.0025,0.005,0.01); SEEDS=200
def simulate(nslot, pools, seed):
    rng=np.random.default_rng(seed)
    cash=np.ones((len(COSTS),nslot))          # per cost, per slot
    basis=np.zeros((len(COSTS),nslot)); sym=np.full(nslot,-1); ent=np.full(nslot,-1); ext=np.full(nslot,-1)
    nav=np.ones((len(COSTS),T)); trades=0; invested=np.zeros(T)
    for t in range(T):
        # exits at close
        for j in range(nslot):
            if sym[j]>=0 and ext[j]==t:
                gross=P[t,sym[j]]/P[ent[j],sym[j]]-1.0
                for ci,c in enumerate(COSTS): cash[ci,j]=basis[ci,j]*(1.0+gross-c)
                sym[j]=-1; basis[:,j]=0.0
        # entries at close (not on final day: no exit possible after)
        if t<T-1:
            free=np.where(sym<0)[0]; pool=pools[t]
            if len(free) and len(pool):
                held=set(sym[sym>=0].tolist())
                avail=np.array([s for s in pool if s not in held],dtype=int)
                if len(avail):
                    k=min(len(free),len(avail))
                    picks=rng.choice(avail,size=k,replace=False)
                    for j,s in zip(free[:k],picks):
                        sym[j]=s; ent[j]=t; ext[j]=exit_idx[t,s]
                        for ci in range(len(COSTS)): basis[ci,j]=cash[ci,j]; cash[ci,j]=0.0
                        trades+=1
        invested[t]=(sym>=0).mean()
        for ci in range(len(COSTS)):
            v=cash[ci].copy()
            for j in range(nslot):
                if sym[j]>=0: v[j]=basis[ci,j]*P[t,sym[j]]/P[ent[j],sym[j]]
            nav[ci,t]=v.mean()
    return nav,trades,invested

def maxdd(x):
    peak=np.maximum.accumulate(x); return float(np.min(x/peak-1.0))
def seg_slice(a,b):
    i0=next(i for i,x in enumerate(days) if x>=a); i1=max(i for i,x in enumerate(days) if x<=b)
    return i0,i1
def seg_stats(nav,a,b):
    i0,i1=seg_slice(a,b); base=nav[i0-1] if i0>0 else 1.0
    x=np.concatenate([[base],nav[i0:i1+1]])/base
    return float(x[-1]),maxdd(x)
wk_last=[]
seen={}
for i,x in enumerate(days): seen[f"{_dt.date.fromisoformat(x).isocalendar()[0]}-{_dt.date.fromisoformat(x).isocalendar()[1]:02d}"]=i
wk_last=np.array(sorted(seen.values()))
def weekly_t(nav):
    w=nav[wk_last]; r=w[1:]/w[:-1]-1.0
    return float(r.mean()/(r.std(ddof=1)/np.sqrt(len(r)))),r
def qs(x): return np.quantile(x,[.10,.50,.90])

results={}
for nslot in (5,10,20):
    navs=np.zeros((SEEDS,len(COSTS),T)); tr=np.zeros(SEEDS); inv=np.zeros(SEEDS)
    for sd in range(SEEDS):
        nav,trades,invested=simulate(nslot,cand_list,sd)
        navs[sd]=nav; tr[sd]=trades; inv[sd]=invested.mean()
    results[nslot]=navs
    for ci,c in enumerate(COSTS):
        term=navs[:,ci,-1]; dd=np.array([maxdd(navs[s,ci]) for s in range(SEEDS)])
        s1=np.array([seg_stats(navs[s,ci],"2021-01-01","2023-12-31") for s in range(SEEDS)])
        s2=np.array([seg_stats(navs[s,ci],"2024-01-01","2026-12-31") for s in range(SEEDS)])
        wt=np.array([weekly_t(navs[s,ci])[0] for s in range(SEEDS)])
        print(f"PORT625 N={nslot} cost={c*100:.2f}% seeds={SEEDS} terminal p10={qs(term)[0]:.4f} median={qs(term)[1]:.4f} p90={qs(term)[2]:.4f} "
              f"maxDD p10={qs(dd)[0]*100:.1f}% median={qs(dd)[1]*100:.1f}% p90={qs(dd)[2]*100:.1f}% "
              f"seg2021-23_term_median={np.median(s1[:,0]):.4f} seg2021-23_DD_median={np.median(s1[:,1])*100:.1f}% "
              f"seg2024-26_term_median={np.median(s2[:,0]):.4f} seg2024-26_DD_median={np.median(s2[:,1])*100:.1f}% "
              f"weekly_t_median={np.median(wt):+.3f} weekly_t_p10={qs(wt)[0]:+.3f} weekly_t_p90={qs(wt)[2]:+.3f} weeks={len(wk_last)-1}")
    print(f"OCC625 N={nslot} trades_per_seed median={np.median(tr):.0f} p10={qs(tr)[0]:.0f} p90={qs(tr)[2]:.0f} "
          f"avg_invested_slot_share_median={np.median(inv)*100:.1f}% cash_share_median={(1-np.median(inv))*100:.1f}%")
    for y in range(2018,2027):
        yy=np.array([seg_stats(navs[s,1],f"{y}-01-01",f"{y}-12-31") for s in range(SEEDS)])
        print(f"YEAR625 N={nslot} {y} cost=0.50% term_median={np.median(yy[:,0]):.4f} term_p10={qs(yy[:,0])[0]:.4f} term_p90={qs(yy[:,0])[2]:.4f} DD_median={np.median(yy[:,1])*100:.1f}%")

# controls
ew_term=float(lvl[-1]/lvl[0]); ew_dd=maxdd(lvl/lvl[0])
ew_s1=seg_stats(lvl/lvl[0],"2021-01-01","2023-12-31"); ew_s2=seg_stats(lvl/lvl[0],"2024-01-01","2026-12-31")
ew_wt,ew_wr=weekly_t(lvl/lvl[0])
print(f"CONTROL625 mainboard_equal_weight terminal={ew_term:.4f} maxDD={ew_dd*100:.1f}% seg2021-23={ew_s1[0]:.4f}/DD{ew_s1[1]*100:.1f}% "
      f"seg2024-26={ew_s2[0]:.4f}/DD{ew_s2[1]*100:.1f}% weekly_t={ew_wt:+.3f} (lvl from 619 mret, no cost, fully invested)")
rnavs=np.zeros((SEEDS,len(COSTS),T)); rtr=np.zeros(SEEDS)
for sd in range(SEEDS):
    nav,trades,_=simulate(10,rand_list,sd); rnavs[sd]=nav; rtr[sd]=trades
rterm=rnavs[:,1,-1]; rdd=np.array([maxdd(rnavs[s,1]) for s in range(SEEDS)])
print(f"CONTROL625 random_slot_N=10 cost=0.50% seeds={SEEDS} terminal p10={qs(rterm)[0]:.4f} median={qs(rterm)[1]:.4f} p90={qs(rterm)[2]:.4f} "
      f"maxDD_median={np.median(rdd)*100:.1f}% trades_median={np.median(rtr):.0f}")
for nslot in (5,10,20):
    diffs=[]; dterm=[]
    for s in range(SEEDS):
        _,wr=weekly_t(results[nslot][s,1]); d=wr-ew_wr
        diffs.append(d.mean()/(d.std(ddof=1)/np.sqrt(len(d))))
    print(f"DIFF625 N={nslot} cost=0.50% weekly_diff_vs_EW_t_median={np.median(diffs):+.3f} p10={qs(np.array(diffs))[0]:+.3f} p90={qs(np.array(diffs))[2]:+.3f}")
diffs=[]
for s in range(SEEDS):
    _,wr=weekly_t(results[10][s,1]); _,rr=weekly_t(rnavs[s,1]); d=wr-rr
    diffs.append(d.mean()/(d.std(ddof=1)/np.sqrt(len(d))))
print(f"DIFF625 N=10 cost=0.50% weekly_diff_vs_random_slot_t_median={np.median(diffs):+.3f} p10={qs(np.array(diffs))[0]:+.3f} p90={qs(np.array(diffs))[2]:+.3f} (paired by seed index, independent draws)")

print("\nTRIALS 1 frozen cold rule x 3 slot counts (5/10/20, all reported, none selected) x 200 seeds x 3 costs (same picks per seed across costs) + random-slot control 200 seeds; 0 new filters, no parameter scan, best-N not adopted as a rule")
print("NOTE slot NAV is a real portfolio (cash idle when gate closed/candidates short, T+1 via +10d exit, sealed limit-down/suspension deferral); equal weight only at inception, slots compound independently without cross-slot rebalancing; random draw among same-day candidates means seed dispersion is selection-within-pool luck, not sampling error of the rule; cost flat round-trip at exit, extra slippage/impact unverified; survivorship/delisted unverified; weekly t on overlapping-hold NAV, no HAC/multiple-testing correction. Paper only, no candidate.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
