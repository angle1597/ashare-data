#!/usr/bin/env python3
"""4550 62 signal execution-delay decay: delay 0 (frozen) / +1d / +2d.
Frozen 62 rule as 4541/4539: mainboard incl delisted in panel, PIT isST<0.5,
price>=3, nhist>=120, bad60=0, cold r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2
on signal day t-1, burst signal-day cand>20 no entry, base entry t close.
Delay d: SAME signal-day candidate set, entry shifts to t+d close, exit entry+10
close (hold length fixed 10d, dnS defer), entry-day recheck traded & elig
(price/isST/etc) & not sealed limit-up; 8 slots random, 30 seeds, costs
0.25/0.5/1% round-trip. Bench PIT mainboard EW gross. formal_pass=0.
Run: python3 run.py > output.txt"""
import pathlib, datetime, warnings
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
W = pathlib.Path.home() / "workspace"
print("ITEM 4550 topic=62_signal_delay_1d_2d_decay date=2026-12-15 trials_new=2 formal_pass=0")
print("DESIGN delays=0,1,2 signal_frozen=1 hold_fixed_10d_from_actual_entry=1 entry_recheck_elig_sealed=1")

d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
print(f"FUNNEL npz T={T} N={N} {days[0]}..{days[-1]} isST_true_last={int((ISST[-1]>=0.5).sum())}")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"FUNNEL mainboard_syms={int(main.sum())} nonmain_syms={int((~main).sum())} (panel incl delisted, PIT isST)")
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
print(f"FUNNEL bench_elig_per_day_mean={cnt_b[s:e+1].mean():.1f}")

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

# signal candidate sets keyed by BASE entry t (signal t-1), burst on signal day
sig={}; burst_days=0; signal_days=0
for t in range(s,e):
    signal_days+=1
    if int(mask[t-1].sum())>20: burst_days+=1; continue
    ii=np.where(mask[t-1])[0]
    if len(ii): sig[t]=ii
print(f"FUNNEL signal_days={signal_days} burst_skip_days={burst_days} cand_days={len(sig)} cand_total_signal={sum(len(v) for v in sig.values())}")

# per-delay candidate funnel + candidate-level fwd10 (all cands, no slot, no dn defer)
cv_by_delay={}
for delay in (0,1,2):
    cv={}; pre=sealed=inelig=0; fwd=[]; fwd_ex=[]; missed=[]
    for t,ii in sig.items():
        en=t+delay
        if en>=e: continue
        pre+=len(ii)
        ok=np.array([i for i in ii if traded[en,i] and elig[en,i]],dtype=int)
        inelig+=len(ii)-len(ok)
        sealed+=int(luS[en,ok].sum()) if len(ok) else 0
        ok2=np.array([i for i in ok if not luS[en,i]],dtype=int)
        if len(ok2): cv[en]=ok2
        if en+10<=e and len(ok2):
            g=P[en+10,ok2]/P[en,ok2]; fwd.extend(g.tolist())
            bench10=np.prod(1+r_b[en+1:en+11]); fwd_ex.extend((g-bench10).tolist())
        if delay>0 and len(ok2):
            missed.extend((P[en,ok2]/P[t,ok2]).tolist())
    cv_by_delay[delay]=cv
    fwd=np.array(fwd); fwd_ex=np.array(fwd_ex)
    ms=f" missed_ret_mean={np.mean(missed)-1:+.5f} missed_med={np.median(missed)-1:+.5f}" if missed else " missed_ret_mean=na"
    print(f"CANDFUNNEL delay={delay} cand_pre={pre} inelig_or_notraded_at_entry={inelig} sealed_lu_excluded={sealed} "
          f"sealed_frac_of_pre={sealed/max(pre,1):.4f} cand_days={len(cv)} cand_total={sum(len(v) for v in cv.values())}{ms}")
    print(f"CANDFWD10 delay={delay} n={len(fwd)} gross_mean={fwd.mean()-1:+.5f} gross_med={np.median(fwd)-1:+.5f} "
          f"win={(fwd>1).mean():.4f} excess_vs_bench10_mean={fwd_ex.mean():+.5f} net05_mean={fwd.mean()-1-0.005:+.5f}")

def run62(seed,cost,cv):
    K=8; rng=np.random.default_rng(seed)
    cap=np.full(K,0.125); hold_i=np.full(K,-1); ent_f=np.ones(K); exd=np.zeros(K,int)
    eq=np.zeros(L_); leg_list=[]; open_leg=[None]*K
    for t in range(s,e+1):
        for j in range(K):
            if hold_i[j]>=0 and t>=exd[j] and ((traded[t,hold_i[j]] and not dnS[t,hold_i[j]]) or t==e):
                gross=float(P[t,hold_i[j]]/ent_f[j]); cap[j]*=float(gross-cost)
                lg=open_leg[j]; lg['exit_t']=t; lg['gross']=gross; leg_list.append(lg)
                open_leg[j]=None; hold_i[j]=-1
        if t<e and t in cv:
            free=[j for j in range(K) if hold_i[j]<0]
            held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold_i[j]=int(i); exd[j]=t+10; ent_f[j]=P[t,i]
                    open_leg[j]=dict(seed=seed,stock=int(i),entry_t=t)
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/ent_f[j]
        eq[t-s]=v.sum()
    for j in range(K):
        if open_leg[j] is not None:
            lg=open_leg[j]; lg['exit_t']=e+1; lg['gross']=float(P[e,hold_i[j]]/ent_f[j]); leg_list.append(lg)
    return eq,leg_list

def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
wk_endk=[]; seen={}
for k,t in enumerate(range(s,e+1)):
    key=datetime.date.fromisoformat(days[t]).isocalendar()[:2]
    if key not in seen: seen[key]=len(wk_endk); wk_endk.append(k)
    else: wk_endk[seen[key]]=k
wk_endk=np.array(wk_endk)
bench_nav=np.cumprod(1+r_b[s:e+1]); bwk=np.diff(np.log(bench_nav[wk_endk]))
print(f"BENCH gross_term={bench_nav[-1]:.4f} seg1={bench_nav[t23-s]:.4f} seg2={bench_nav[-1]/bench_nav[t23-s]:.4f} "
      f"dd={np.min(bench_nav/np.maximum.accumulate(bench_nav)-1):.4f} week_t={tstat(bwk):.3f} weeks={len(bwk)}")

base_term05=None; base_legs05=None
for delay in (0,1,2):
    cv=cv_by_delay[delay]
    for cost in (0.0025,0.005,0.01):
        rr=[run62(sd,cost,cv) for sd in range(30)]
        eqs=np.array([q[0] for q in rr]); med=np.median(eqs,axis=0)
        wk=np.diff(np.log(med[wk_endk]))
        legs_all=[lg for q in rr for lg in q[1]]
        closed=[lg for lg in legs_all if lg['exit_t']<=e]
        gross=np.array([lg['gross'] for lg in closed]); net=gross-cost
        hl=np.array([lg['exit_t']-lg['entry_t'] for lg in closed])
        ratio=f" term_ratio_vs_delay0_samecost={med[-1]/base_term05[cost]:.4f}" if delay>0 else ""
        print(f"DELAY delay={delay} cost={cost:.4f} term_med={med[-1]:.4f} term_p10={np.percentile(eqs[:,-1],10):.4f} "
              f"term_p90={np.percentile(eqs[:,-1],90):.4f} dd_med={np.min(med/np.maximum.accumulate(med)-1):.4f} "
              f"seg1={med[t23-s]:.4f} seg2={med[-1]/med[t23-s]:.4f} legs_per_seed_med={np.median([len(q[1]) for q in rr]):.1f} "
              f"closed_pooled={len(closed)} leg_net_mean={net.mean()-1:+.5f} leg_win={(net>1).mean():.4f} "
              f"deferred_frac={(hl>10).mean():.4f} week_t={tstat(wk):.3f} excess_week_t={tstat(wk-bwk):.3f}{ratio}")
        if delay==0 and cost==0.0025: base_term05={}
        if delay==0: base_term05[cost]=med[-1]
        if cost==0.005:
            # paired-seed terminal ratio vs delay0
            terms=eqs[:,-1]
            if delay==0: base_terms05=terms.copy()
            else:
                prr=terms/base_terms05
                print(f"PAIRED05 delay={delay} seed_term_ratio_med={np.median(prr):.4f} p10={np.percentile(prr,10):.4f} "
                      f"p90={np.percentile(prr,90):.4f} frac_seeds_worse={(prr<1).mean():.4f}")
            for yr in range(2021,2027):
                sel=[lg for lg in closed if days[lg['entry_t']][:4]==str(yr)]
                if sel:
                    g=np.array([lg['gross'] for lg in sel])-0.005
                    print(f"YEARLEG delay={delay} {yr} n_per_seed={len(sel)/30:.1f} net05_mean={g.mean()-1:+.5f} win={(g>1).mean():.4f}")
            ent_lu=sum(1 for lg in legs_all if luS[lg['entry_t'],lg['stock']])
            print(f"ENTRY_SEALED delay={delay} n={ent_lu} of {len(legs_all)}")
print("NOTE delay shifts entry+exit together (hold 10d fixed); slot occupancy path differs across delays, "
      "so portfolio decay mixes signal decay + occupancy; CANDFWD10 isolates candidate-level signal decay. "
      "In-sample burst variant, no true OOS, slippage unverified, paper 0/30.")
print("formal_pass=0")
