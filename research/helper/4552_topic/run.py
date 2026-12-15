#!/usr/bin/env python3
"""4552 random-stock baseline for 62: 10000 permutations, same sample count.

62 frozen rule (per 4541 report, PAT-pulled 2026-12-15): mainboard, PIT isST<0.5
(panel incl delisted), price>=3, nhist>=120, bad60=0, cold r20 pct>0.6 /
amt20 pct<=0.2 / off60 pct<=0.2, burst day (signal-day cand>20) no entry,
signal t-1 close, entry t close, exit t+10 close (dn-sealed defer), sealed
limit-up no entry, 8 slots random among candidates, 30 seeds.

Permutation null (same sample count): keep each 62 seed's exact entry schedule
(entry dates, slot assignment, leg count; permutation i uses schedule i%30 so
schedule variation matches the 30-seed 62), replace every picked stock with a
uniform random draw (with replacement; pool ~2800 vs 8 slots, duplicate/held
exclusion of the engine not replicated) from that entry day's eligible pool
(mainboard/PIT isST<0.5/price>=3/nhist>=120/bad60=0/traded/not sealed limit-up,
i.e. same universe filters minus cold criteria). Exit t+10 close, dn-sealed /
not-traded defer to next tradable non-dn-sealed close (forced at window end),
round-trip cost deducted per leg. 10000 permutations, fixed seed 45520001.
Percentile = share of random terminals below the 62 30-seed median terminal
(also per-seed percentile median). Timing/burst conditioning is retained in
the null: this tests stock selection given 62 entry timing, not timing itself.
formal_pass=0. Run: python3 run.py > output.txt"""
import pathlib, datetime, warnings, time
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
W = pathlib.Path.home() / "workspace"
t0 = time.time()
NPERM = 10000
PERM_SEED = 45520001
print(f"ITEM 4552 topic=62_random_permutation_baseline date=2026-12-15 trials_new=0 formal_pass=0 nperm={NPERM} perm_seed={PERM_SEED}")

d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
print(f"FUNNEL npz T={T} N={N} {days[0]}..{days[-1]} isST_true_last={int((ISST[-1]>=0.5).sum())}")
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

# bench PIT EW (control)
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=(main[None,:]&valid[:-1]&(ISST[:-1]<0.5)&(Cf[:-1]>=3)&valid[1:])
cnt_b=elig_b.sum(1)
r_b=np.where(cnt_b>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt_b,1),0.0)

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
cv={}; burst_days=0; sealed_excl=0; cand_pre_seal=0
for t in range(s,e):
    if int(mask[t-1].sum())>20: burst_days+=1; continue
    pre=np.where(mask[t-1]&traded[t]&elig[t])[0]
    cand_pre_seal+=len(pre); sealed_excl+=int(luS[t,pre].sum()) if len(pre) else 0
    ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
    if len(ii): cv[t]=ii
print(f"FUNNEL elig_stockdays_hist={int(elig[s:e].sum())} cand_stockdays_hist={int(mask[s:e].sum())} "
      f"burst_skip_days={burst_days} cand_days={len(cv)} cand_total={sum(len(v) for v in cv.values())} "
      f"cand_pre_seal={cand_pre_seal} sealed_lu_excluded={sealed_excl}")

# random pool per entry day: elig & traded & not sealed limit-up (no cold filter)
pool={t: np.where(elig[t]&traded[t]&~luS[t])[0] for t in range(s,e)}
pool_sizes=np.array([len(pool[t]) for t in range(s,e)])
print(f"FUNNEL random_pool_per_day mean={pool_sizes.mean():.1f} min={pool_sizes.min()} max={pool_sizes.max()} "
      f"zero_pool_days={int((pool_sizes==0).sum())}")

def run62(seed,cost):
    K=8; rng=np.random.default_rng(seed)
    cap=np.full(K,0.125); hold_i=np.full(K,-1); ent_f=np.ones(K); exd=np.zeros(K,int)
    eq=np.zeros(L_); legs=[]; open_leg=[None]*K
    for t in range(s,e+1):
        for j in range(K):
            if hold_i[j]>=0 and t>=exd[j] and ((traded[t,hold_i[j]] and not dnS[t,hold_i[j]]) or t==e):
                gross=float(P[t,hold_i[j]]/ent_f[j]); cap[j]*=float(gross-cost)
                lg=open_leg[j]; lg['exit_t']=t; lg['gross']=gross; legs.append(lg)
                open_leg[j]=None; hold_i[j]=-1
        if t<e and t in cv:
            free=[j for j in range(K) if hold_i[j]<0]
            held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold_i[j]=int(i); exd[j]=t+10; ent_f[j]=P[t,i]
                    open_leg[j]=dict(slot=j,stock=int(i),entry_t=t)
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/ent_f[j]
        eq[t-s]=v.sum()
    for j in range(K):
        if open_leg[j] is not None:
            lg=open_leg[j]; lg['exit_t']=e+1; lg['gross']=float(P[e,hold_i[j]]/ent_f[j]); legs.append(lg)
    return eq,legs

def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
wk_endk=[]; seen={}
for k,t in enumerate(range(s,e+1)):
    key=datetime.date.fromisoformat(days[t]).isocalendar()[:2]
    if key not in seen: seen[key]=len(wk_endk); wk_endk.append(k)
    else: wk_endk[seen[key]]=k
wk_endk=np.array(wk_endk)
bench_nav=np.cumprod(1+r_b[s:e+1])
print(f"BENCH gross_term={bench_nav[-1]:.4f} seg1={bench_nav[t23-s]:.4f} seg2={bench_nav[-1]/bench_nav[t23-s]:.4f} "
      f"dd={np.min(bench_nav/np.maximum.accumulate(bench_nav)-1):.4f} week_t={tstat(np.diff(np.log(bench_nav[wk_endk]))):.3f} weeks={len(wk_endk)-1}")

# 62 reference: 30 seeds, schedules + terminals per cost (gross legs reused)
ref=[run62(sd,0.005) for sd in range(30)]
schedules=[q[1] for q in ref]
leg_counts=[len(x) for x in schedules]
entry_days=sorted({lg['entry_t'] for legs in schedules for lg in legs})
ep=np.array([len(pool[t]) for t in entry_days])
print(f"FUNNEL pool_at_entry_days n={len(entry_days)} mean={ep.mean():.1f} min={ep.min()} max={ep.max()}")
print(f"FUNNEL ref62 legs_per_seed min={min(leg_counts)} med={np.median(leg_counts):.1f} max={max(leg_counts)} total={sum(leg_counts)}")
def term_from_legs(legs,cost):
    tot=0.0
    for j in range(8):
        g=np.array([lg['gross'] for lg in legs if lg['slot']==j])
        tot+=0.125*np.prod(g-cost)
    return tot
ref_term={}
for cost in (0.0025,0.005,0.01):
    terms=np.array([term_from_legs(schedules[i],cost) for i in range(30)])
    ref_term[cost]=terms
    eqs=np.array([q[0] for q in ref]) if cost==0.005 else None
    extra=""
    if cost==0.005:
        med=np.median(eqs,axis=0)
        extra=(f" dd_medcurve={np.min(med/np.maximum.accumulate(med)-1):.4f} seg1_medcurve={med[t23-s]:.4f} "
               f"seg2_medcurve={med[-1]/med[t23-s]:.4f} week_t_medcurve={tstat(np.diff(np.log(med[wk_endk]))):.3f}")
    print(f"REF62 cost={cost:.4f} term_med={np.median(terms):.4f} term_p10={np.percentile(terms,10):.4f} "
          f"term_p90={np.percentile(terms,90):.4f} term_min={terms.min():.4f} term_max={terms.max():.4f}{extra}")

# gross/exit lookup for arbitrary (entry_t, stock): exit t+10 deferred past dnS/not-traded, forced at e
# precompute deferred exit index EX[t,i] only for t in [s,e)
EX=np.tile(np.arange(T)[:,None],(1,N)).astype(np.int32)
for t in range(e-1,s-1,-1):
    nxt=np.minimum(t+10,e)
    # if exit day blocked, defer one day beyond planned: use EX of t+1 shifted logic via scan
    blocked=~(traded[nxt]&~dnS[nxt])
    # deferral target: first tradable non-dn day >= nxt; precompute NEXT_OK below instead
    EX[t]=nxt
# NEXT_OK[t,i] = first day >=t tradable & not dn-sealed (capped e)
NEXT_OK=np.tile(np.arange(T)[:,None],(1,N)).astype(np.int32)
ok=traded&~dnS
for t in range(T-2,-1,-1):
    NEXT_OK[t]=np.where(ok[t],t,NEXT_OK[t+1])
NEXT_OK=np.minimum(NEXT_OK,e)
def gross_exit(entry_t_arr, stock_arr):
    planned=np.minimum(entry_t_arr+10,e)
    ex=NEXT_OK[planned,stock_arr]
    ex=np.where(entry_t_arr+10>e,e,ex)  # legs open at window end marked at e (as ref)
    g=P[ex,stock_arr]/P[entry_t_arr,stock_arr]
    return g,ex

rng=np.random.default_rng(PERM_SEED)
costs=(0.0025,0.005,0.01)
rand_term={c: np.empty(NPERM) for c in costs}
rand_seg1=np.empty(NPERM); rand_seg2=np.empty(NPERM)  # 0.5% tier
rand_legs=np.empty(NPERM,int); defer_legs=0; total_rand_legs=0; overlap_legs=0
# group permutations by schedule (i%30)
for sched_idx in range(30):
    perm_ids=np.arange(sched_idx,NPERM,30)
    legs=sorted(schedules[sched_idx],key=lambda lg:(lg['slot'],lg['entry_t']))
    entry=np.array([lg['entry_t'] for lg in legs]); slot=np.array([lg['slot'] for lg in legs])
    bounds=np.searchsorted(slot,np.arange(9))  # slot segment starts
    # pool concat per leg
    starts=np.empty(len(legs),int); lens=np.empty(len(legs),int); concat=[]
    pos=0
    for k,t in enumerate(entry):
        p=pool[int(t)]; starts[k]=pos; lens[k]=len(p); concat.append(p); pos+=len(p)
    concat=np.concatenate(concat)
    m=len(perm_ids)
    draws=(rng.random((m,len(legs)))*lens[None,:]).astype(int)
    stocks=concat[starts[None,:]+draws]                     # (m, legs)
    entry_m=np.broadcast_to(entry[None,:],(m,len(legs)))
    gross,ex=gross_exit(entry_m,stocks)
    defer_legs+=int((ex>np.minimum(entry_m+10,e)).sum()); total_rand_legs+=gross.size
    # overlap: deferred exit beyond next entry in same slot
    nxt_entry=np.full(len(legs),10**9)
    for k in range(len(legs)-1):
        if slot[k+1]==slot[k]: nxt_entry[k]=entry[k+1]
    overlap_legs+=int((ex>nxt_entry[None,:]).sum())
    rand_legs[perm_ids]=len(legs)
    for c in costs:
        lognet=np.log(np.maximum(gross-c,1e-12))
        slot_log=np.add.reduceat(lognet,bounds[:-1],axis=1)  # (m,8); empty slot impossible (all slots used)
        rand_term[c][perm_ids]=np.exp(slot_log).mean(axis=1)
    # segments at 0.5%: NAV at t23 (exited legs compounded net, open leg MTM gross, future legs 1)
    g05=gross-0.005
    mtm=P[t23,stocks]/P[entry_m,stocks]
    contrib=np.where(ex<=t23,g05,np.where(entry_m<=t23,mtm,1.0))
    slot_log1=np.add.reduceat(np.log(np.maximum(contrib,1e-12)),bounds[:-1],axis=1)
    nav1=np.exp(slot_log1).mean(axis=1)
    rand_seg1[perm_ids]=nav1
    rand_seg2[perm_ids]=rand_term[0.005][perm_ids]/nav1
print(f"FUNNEL rand legs_per_perm min={rand_legs.min()} med={np.median(rand_legs):.1f} max={rand_legs.max()} "
      f"total_rand_legs={total_rand_legs} deferred_exit_frac={defer_legs/total_rand_legs:.4f} overlap_frac={overlap_legs/total_rand_legs:.5f}")

for c in costs:
    rt=rand_term[c]; ref_med=np.median(ref_term[c])
    pctile=float((rt<ref_med).mean()*100)
    per_seed_pct=np.array([(rt<ref_term[c][i]).mean()*100 for i in range(30)])
    print(f"PERM cost={c:.4f} nperm={NPERM} rand_term_med={np.median(rt):.4f} rand_p5={np.percentile(rt,5):.4f} "
          f"rand_p10={np.percentile(rt,10):.4f} rand_p25={np.percentile(rt,25):.4f} rand_p75={np.percentile(rt,75):.4f} "
          f"rand_p90={np.percentile(rt,90):.4f} rand_p95={np.percentile(rt,95):.4f} rand_p99={np.percentile(rt,99):.4f} "
          f"rand_min={rt.min():.4f} rand_max={rt.max():.4f} rand_mean={rt.mean():.4f} frac_rand_gt1={(rt>1).mean():.4f}")
    print(f"PERCENTILE cost={c:.4f} ref62_med={ref_med:.4f} percentile_of_ref62_med={pctile:.2f} "
          f"p_one_sided={(1+(rt>=ref_med).sum())/(NPERM+1):.5f} per_seed_percentile_med={np.median(per_seed_pct):.2f} "
          f"per_seed_percentile_min={per_seed_pct.min():.2f} per_seed_percentile_max={per_seed_pct.max():.2f} "
          f"bench_gross_percentile={(rt<bench_nav[-1]).mean()*100:.2f}")
print(f"PERM_SEG cost=0.0050 seg1_rand_med={np.median(rand_seg1):.4f} seg1_rand_p10={np.percentile(rand_seg1,10):.4f} "
      f"seg1_rand_p90={np.percentile(rand_seg1,90):.4f} seg2_rand_med={np.median(rand_seg2):.4f} "
      f"seg2_rand_p10={np.percentile(rand_seg2,10):.4f} seg2_rand_p90={np.percentile(rand_seg2,90):.4f}")

# yearly leg-level: ref62 vs random expected (pool mean gross per entry day, leg-weighted)
for yr in range(2021,2027):
    ref_g=[lg['gross'] for legs in schedules for lg in legs if lg['exit_t']<=e and days[lg['entry_t']][:4]==str(yr)]
    pool_means=[]
    for legs in schedules:
        for lg in legs:
            if lg['exit_t']<=e and days[lg['entry_t']][:4]==str(yr):
                t=lg['entry_t']; p=pool[t]
                g,_=gross_exit(np.full(len(p),t),p)
                pool_means.append(g.mean())
    if ref_g:
        print(f"YEARLEG {yr} n_pooled={len(ref_g)} ref62_net05_mean={np.mean(ref_g)-0.005-1:+.4f} "
              f"rand_pool_net05_mean_expected={np.mean(pool_means)-0.005-1:+.4f}")

print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE null retains 62 entry timing/burst conditioning and leg count; tests stock selection given timing, not timing rule. "
      "Draws with replacement from eligible pool (held/duplicate exclusion not replicated). Weekly t reported for ref62 median curve and bench; "
      "per-permutation weekly t not computed (terminal distribution is the deliverable). In-sample, no true OOS, slippage unverified.")
print("formal_pass=0")
