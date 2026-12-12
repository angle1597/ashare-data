"""639 random-benchmark Monte Carlo: cold pool (626 machine) terminal percentile vs 1000 same-condition random draws. Panel/elig/mask/gate/exit construction verbatim from 626 (619/625 caliber); appended section is 639. Paper only."""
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

# ---- 639 appended: Monte Carlo random benchmark, 1000 same-condition draws ----
# Pre-fixed BEFORE running: machine = 626 verbatim (daily new buys <=2, size 5% NAV,
#   single pooled cash, gate above[s], entry t close, exit +10d close deferred past
#   sealed limit-down/suspension <=60d/panel end, cost flat round-trip at exit).
# Cold actual: 1000 seeds 0..999, rng.choice among same-day gate-open cold candidates
#   excluding held (626 procedure; first 200 must reproduce 626 median 1.4197 @0.5%).
# Random benchmark: 1000 draws, fixed seeds 10000..10999, PAIRED to cold seed i:
#   same entry days and exactly the same number of buys each day as paired cold run
#   (after its held-exclusion), same size/cash/exit/costs; only stock identity random,
#   drawn uniformly without replacement (rejection on held/duplicate) from the 626
#   random pool main&traded&~isST&price>=3&~sealed-limit-up. This matched-k design
#   differs from 626 random control (bought 2 on every gate day, 2345 trades vs cold
#   1576): 639 isolates selection, holding trade count/timing/exposure fixed.
# Headline: percentile of cold terminal median (and p10/p90, seed0) inside the 1000
#   random terminals @0.5%; MC p = (1+#random>=cold_median)/1001. Also 0.25%/1%.
# NAV marks updated incrementally by Rc (P=cumprod(1+Rc), same marks as 626 up to fp).
ev_n=sum(int(cand_cold[t].sum()) for t in range(1,T-1) if gate_open_entry[t])
ev_g=np.concatenate([P[exit_idx[t,np.where(cand_cold[t])[0]],np.where(cand_cold[t])[0]]/P[t,np.where(cand_cold[t])[0]]-1.0
                     for t in range(1,T-1) if gate_open_entry[t] and cand_cold[t].any()])
print(f"REPRO639 gate_open_cold_events={ev_n} net_mean@0.5%={(ev_g.mean()-0.005)*100:+.3f}% net_med={(np.median(ev_g)-0.005)*100:+.3f}% win={(ev_g-0.005>0).mean()*100:.1f}% (626 ref n=7923 mean+0.104% med-0.230% win48.6%)")
assert ev_n==7923 and abs((ev_g.mean()-0.005)*100-0.104)<0.0005
cand_list=[np.where(cand_cold[t])[0] if gate_open_entry[t] else np.array([],dtype=int) for t in range(T)]
rand_pool=main&traded&(~ISST)&(Cf>=3)&(~luS)
rand_list=[np.where(rand_pool[t])[0] if gate_open_entry[t] else np.array([],dtype=int) for t in range(T)]
k_day=np.array([min(2,len(cand_list[t])) if t<T-1 else 0 for t in range(T)])
print(f"FUNNEL639 panel_days={T} gate_open_entry_days={int(gate_open_entry[1:T-1].sum())} "
      f"days_with_candidates={sum(1 for t in range(1,T-1) if len(cand_list[t]))} "
      f"matched_buys_per_draw_cap_sum={int(k_day.sum())} rand_pool_per_gate_day_median={int(np.median([len(rand_list[t]) for t in range(T) if gate_open_entry[t]]))}")

COSTS=np.array([0.0025,0.005,0.01]); N_DAY=2; POS_FRAC=0.05
def simulate(mode, seed, k_seq=None):
    rng=np.random.default_rng(seed)
    cash=np.ones(3); pos=[]  # [sym,ext,basis(3),mark(3)]
    pos_mark=np.zeros(3); nav=np.ones((3,T)); trades=0; buys_day=np.zeros(T,dtype=int)
    for t in range(T):
        if pos and t>0:
            rt=Rc[t]
            for p in pos:
                r=rt[p[0]]
                if r!=0.0:
                    d=p[3]*r; p[3]=p[3]+d; pos_mark=pos_mark+d
        if pos:
            keep=[]
            for p in pos:
                if p[1]==t:
                    cash=cash+p[3]-p[2]*COSTS; pos_mark=pos_mark-p[3]
                else: keep.append(p)
            pos=keep
        kk=k_day[t] if mode=="cold" else int(k_seq[t])
        if t<T-1 and kk>0:
            held={p[0] for p in pos}; picks=[]
            if mode=="cold":
                avail=np.array([s for s in cand_list[t] if s not in held],dtype=int)
                if len(avail):
                    picks=list(rng.choice(avail,size=min(N_DAY,len(avail)),replace=False))
            else:
                pool=rand_list[t]; seen=set()
                while len(picks)<kk:
                    s=int(pool[rng.integers(len(pool))])
                    if s in held or s in seen: continue
                    seen.add(s); picks.append(s)
            for s in picks:
                size=np.minimum(POS_FRAC*(cash+pos_mark),cash); size=np.where(size>1e-12,size,0.0)
                if size.max()>0:
                    cash=cash-size; pos.append([int(s),int(exit_idx[t,s]),size,size.copy()])
                    pos_mark=pos_mark+size; trades+=1; buys_day[t]+=1
        nav[:,t]=cash+pos_mark
    return nav,trades,buys_day

def maxdd(x):
    peak=np.maximum.accumulate(x); return float(np.min(x/peak-1.0))
def seg_stats(nav,a,b):
    i0=next(i for i,x in enumerate(days) if x>=a); i1=max(i for i,x in enumerate(days) if x<=b)
    base=nav[i0-1] if i0>0 else 1.0
    x=np.concatenate([[base],nav[i0:i1+1]])/base
    return float(x[-1]),maxdd(x)
seen={}
for i,x in enumerate(days): seen[f"{_dt.date.fromisoformat(x).isocalendar()[0]}-{_dt.date.fromisoformat(x).isocalendar()[1]:02d}"]=i
wk_last=np.array(sorted(seen.values()))
def weekly_r(nav):
    w=nav[wk_last]; return w[1:]/w[:-1]-1.0
def tstat(r): return float(r.mean()/(r.std(ddof=1)/np.sqrt(len(r))))
def qs(x,q=(.10,.50,.90)): return np.quantile(x,q)

NC,NR=1000,1000
cnav=np.zeros((NC,3,T)); ctr=np.zeros(NC); kseqs=[]
for sd in range(NC):
    cnav[sd],ctr[sd],bd=simulate("cold",sd); kseqs.append(bd)
    if sd%200==199: print(f"PROGRESS cold {sd+1}/{NC} elapsed={time.time()-t0:.0f}s",flush=True)
print(f"REPRO639 first200_cold_median@0.5%={np.median(cnav[:200,1,-1]):.4f} (626 ref 1.4197)")
rnav=np.zeros((NR,3,T)); rtr=np.zeros(NR)
for i in range(NR):
    rnav[i],rtr[i],_=simulate("rand",10000+i,kseqs[i])
    if i%200==199: print(f"PROGRESS rand {i+1}/{NR} elapsed={time.time()-t0:.0f}s",flush=True)
print(f"PAIR639 trade_count_identical_pairs={int((ctr==rtr).sum())}/1000 max_abs_diff={int(np.abs(ctr-rtr).max())} rand_fewer_pairs={int((rtr<ctr).sum())} (cash<=0 blocks a buy in random arm; cash constraint is part of machine)")
print(f"TRADES639 cold_median={np.median(ctr):.0f} p10={qs(ctr)[0]:.0f} p90={qs(ctr)[2]:.0f} "
      f"rand1000_median={np.median(rtr):.0f} p10={qs(rtr)[0]:.0f} p90={qs(rtr)[2]:.0f} see PAIR639")

for ci,c in enumerate(COSTS):
    ct=cnav[:,ci,-1]; rt_=rnav[:,ci,-1]
    cdd=np.array([maxdd(cnav[s,ci]) for s in range(NC)])
    rdd=np.array([maxdd(rnav[s,ci]) for s in range(NR)])
    s1=np.array([seg_stats(cnav[s,ci],"2021-01-01","2023-12-31")[0] for s in range(NC)])
    s2=np.array([seg_stats(cnav[s,ci],"2024-01-01","2026-12-31")[0] for s in range(NC)])
    rs1=np.array([seg_stats(rnav[s,ci],"2021-01-01","2023-12-31")[0] for s in range(NR)])
    rs2=np.array([seg_stats(rnav[s,ci],"2024-01-01","2026-12-31")[0] for s in range(NR)])
    wt=np.array([tstat(weekly_r(cnav[s,ci])) for s in range(NC)])
    rwt=np.array([tstat(weekly_r(rnav[s,ci])) for s in range(NR)])
    print(f"COLD639 cost={c*100:.2f}% seeds={NC} terminal p10={qs(ct)[0]:.4f} median={qs(ct)[1]:.4f} p90={qs(ct)[2]:.4f} "
          f"maxDD_median={np.median(cdd)*100:.1f}% seg2021-23_median={np.median(s1):.4f} seg2024-26_median={np.median(s2):.4f} "
          f"weekly_t_median={np.median(wt):+.3f} weeks={len(wk_last)-1} seed0_terminal={ct[0]:.4f}")
    print(f"RAND639 cost={c*100:.2f}% draws={NR} seeds=10000..10999 terminal p1={qs(rt_,(.01,))[0]:.4f} p5={qs(rt_,(.05,))[0]:.4f} "
          f"p10={qs(rt_)[0]:.4f} p25={qs(rt_,(.25,))[0]:.4f} median={qs(rt_)[1]:.4f} p75={qs(rt_,(.75,))[0]:.4f} "
          f"p90={qs(rt_)[2]:.4f} p95={qs(rt_,(.95,))[0]:.4f} p99={qs(rt_,(.99,))[0]:.4f} min={rt_.min():.4f} max={rt_.max():.4f} "
          f"maxDD_median={np.median(rdd)*100:.1f}% seg2021-23_median={np.median(rs1):.4f} seg2024-26_median={np.median(rs2):.4f} "
          f"weekly_t_median={np.median(rwt):+.3f} frac_terminal_ge1={(rt_>=1).mean()*100:.1f}%")
    for label,val in (("cold_median",qs(ct)[1]),("cold_p10",qs(ct)[0]),("cold_p90",qs(ct)[2]),("cold_seed0",ct[0])):
        pctile=(rt_<val).mean()*100; nge=int((rt_>=val).sum())
        print(f"POSITION639 cost={c*100:.2f}% {label}={val:.4f} percentile_in_rand1000={pctile:.1f} "
              f"rand_ge_count={nge}/1000 mc_p={(1+nge)/1001:.4f}")
    print(f"OVERLAP639 cost={c*100:.2f}% frac_cold_seeds_above_rand_median={(ct>qs(rt_)[1]).mean()*100:.1f}% "
          f"frac_cold_seeds_above_rand_p90={(ct>qs(rt_)[2]).mean()*100:.1f}% frac_rand_above_cold_median={(rt_>qs(ct)[1]).mean()*100:.1f}%")

for y in range(2018,2027):
    cy=np.array([seg_stats(cnav[s,1],f"{y}-01-01",f"{y}-12-31")[0] for s in range(NC)])
    ry=np.array([seg_stats(rnav[s,1],f"{y}-01-01",f"{y}-12-31")[0] for s in range(NR)])
    print(f"YEAR639 {y} cost=0.50% cold_term_median={np.median(cy):.4f} rand_term_median={np.median(ry):.4f} "
          f"cold_median_percentile_in_rand={(ry<np.median(cy)).mean()*100:.1f}")
# paired weekly diff t: cold seed s vs random seed 10000+s, 1000 pairs, 0.5%
diffs=np.array([tstat(weekly_r(cnav[s,1])-weekly_r(rnav[s,1])) for s in range(NC)])
print(f"DIFF639 cost=0.50% paired_weekly_diff_t_vs_rand_median={np.median(diffs):+.3f} p10={qs(diffs)[0]:+.3f} p90={qs(diffs)[2]:+.3f} pairs={NC}")
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ew=lvl/lvl[0]
print(f"CONTROL639 mainboard_equal_weight terminal={ew[-1]:.4f} maxDD={maxdd(ew)*100:.1f}% weekly_t={tstat(weekly_r(ew)):+.3f} (no cost, fully invested, 626 caliber)")
ewdiff=np.array([tstat(weekly_r(cnav[s,1])-weekly_r(ew)) for s in range(NC)])
print(f"DIFF639 cost=0.50% weekly_diff_vs_EW_t_median={np.median(ewdiff):+.3f} p10={qs(ewdiff)[0]:+.3f} p90={qs(ewdiff)[2]:+.3f}")
print("\nTRIALS 1 frozen cold rule x 1 machine (626: Nday=2/5%NAV) x cold 1000 seeds x 3 costs + paired same-day-same-count random 1000 fixed seeds x 3 costs (same picks per draw); 0 new filters, 0 parameter scan, percentile is descriptive not a new selection rule")
print("NOTE percentile answers only 'cold selection vs random identity at same timing/count/exposure/cost'; it does not fix rule-discovery multiple testing (~15000 trials, HONEST_SUMMARY), cash drag/gate timing are held fixed in both arms, random pool excludes cold-mask conditions by design; weekly t overlapping-hold NAV, no HAC correction; extra slippage/impact and survivorship/delisted unverified. Paper only.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
