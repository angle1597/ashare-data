#!/usr/bin/env python3
"""4547 62 holding-period sensitivity 5/10/20d vs PIT mainboard EW bench.
Frozen 62 rule as 4539/4541 engine; ONLY exit offset varies (t+5/t+10/t+20),
frozen hold stays 10d - sensitivity judgement only, no change. Trials_new=3.
Mainboard incl panel delisted, PIT isST<0.5, price>=3, nhist>=120, bad60=0,
cold r20 pct>0.6/amt20 pct<=0.2/off60 pct<=0.2, burst cand>20 skip,
signal t-1 close, entry t close (T+1 vs signal), sealed lu no entry,
exit close, dn-sealed/not-traded defer, 8 slots random, 30 seeds.
Costs 0.25/0.5/1% round-trip per leg. formal_pass=0.
Run: python3 run.py > output.txt"""
import pathlib, datetime, warnings
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
W = pathlib.Path.home() / "workspace"
print("ITEM 4547 topic=62_hold_5_10_20_sensitivity date=2026-12-15 trials_new=3 formal_pass=0")
# ---- frozen engine panel ----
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

# bench PIT EW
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
# latest npz signal days (paper would-be, not booked)
for t in range(T-6,T):
    print(f"LATEST_SIGNAL signal_day={days[t]} cand={int(mask[t].sum())} elig={int(elig[t].sum())} burst_gt20={bool(mask[t].sum()>20)}")

def run62(seed,cost,hold):
    K=8; rng=np.random.default_rng(seed)
    cap=np.full(K,0.125); hold_i=np.full(K,-1); ent_f=np.ones(K); exd=np.zeros(K,int)
    eq=np.zeros(L_); leg_list=[]; open_leg=[None]*K
    for t in range(s,e+1):
        for j in range(K):
            if hold_i[j]>=0 and t>=exd[j] and ((traded[t,hold_i[j]] and not dnS[t,hold_i[j]]) or t==e):
                gross=float(P[t,hold_i[j]]/ent_f[j]); cap[j]*=float(gross-cost)
                lg=open_leg[j]; lg['exit_t']=t; lg['gross']=gross; lg['net']=gross-cost
                leg_list.append(lg); open_leg[j]=None; hold_i[j]=-1
        if t<e and t in cv:
            free=[j for j in range(K) if hold_i[j]<0]
            held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold_i[j]=int(i); exd[j]=t+hold; ent_f[j]=P[t,i]
                    open_leg[j]=dict(seed=seed,slot=j,stock=int(i),sym=syms[int(i)],entry_t=t)
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/ent_f[j]
        eq[t-s]=v.sum()
    for j in range(K):
        if open_leg[j] is not None:
            lg=open_leg[j]; lg['exit_t']=e+1; lg['gross']=float(P[e,hold_i[j]]/ent_f[j]); lg['net']=lg['gross']-cost
            leg_list.append(lg)
    return eq,leg_list

def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
# weekly keys
wk_endk=[]; seen={}
for k,t in enumerate(range(s,e+1)):
    key=datetime.date.fromisoformat(days[t]).isocalendar()[:2]
    if key not in seen: seen[key]=len(wk_endk); wk_endk.append(k)
    else: wk_endk[seen[key]]=k
wk_endk=np.array(wk_endk)
bench_nav=np.cumprod(1+r_b[s:e+1])
print(f"BENCH gross_term={bench_nav[-1]:.4f} seg1={bench_nav[t23-s]:.4f} seg2={bench_nav[-1]/bench_nav[t23-s]:.4f} "
      f"dd={np.min(bench_nav/np.maximum.accumulate(bench_nav)-1):.4f} week_t={tstat(np.diff(np.log(bench_nav[wk_endk]))):.3f} weeks={len(wk_endk)-1}")


# ---- sensitivity: hold in 5/10/20, costs 0.25/0.5/1% ----
for hold in (5,10,20):
    for cost in (0.0025,0.005,0.01):
        rr=[run62(sd,cost,hold) for sd in range(30)]
        eqs=np.array([q[0] for q in rr]); med=np.median(eqs,axis=0)
        legs=[len(q[1]) for q in rr]
        wk=np.diff(np.log(med[wk_endk])); bwk=np.diff(np.log(bench_nav[wk_endk]))
        print(f"HOLD hold={hold} cost={cost:.4f} term_med={med[-1]:.4f} term_p10={np.percentile(eqs[:,-1],10):.4f} term_p90={np.percentile(eqs[:,-1],90):.4f} "
              f"dd_med={np.min(med/np.maximum.accumulate(med)-1):.4f} seg1={med[t23-s]:.4f} seg2={med[-1]/med[t23-s]:.4f} "
              f"legs_med={np.median(legs):.1f} week_t={tstat(wk):.3f} excess_week_t_vs_bench_gross={tstat(wk-bwk):.3f} weeks={len(wk)}")
        if cost==0.005:
            pooled=[lg for q in rr for lg in q[1]]
            closed=[lg for lg in pooled if lg['exit_t']<=e]; open_end=[lg for lg in pooled if lg['exit_t']>e]
            hl=np.array([lg['exit_t']-lg['entry_t'] for lg in closed])
            gross=np.array([lg['gross'] for lg in closed])
            print(f"LEGS hold={hold} pooled={len(pooled)} closed={len(closed)} open_at_end={len(open_end)} holdlen_mean={hl.mean():.3f} "
                  f"eq_hold_frac={(hl==hold).mean():.4f} deferred_frac={(hl>hold).mean():.4f} max_hold={hl.max()} "
                  f"entry_sealed={sum(1 for lg in pooled if luS[lg['entry_t'],lg['stock']])}")
            for c2 in (0.0025,0.005,0.01):
                net=gross-c2
                print(f"LEGRET hold={hold} cost={c2:.4f} n={len(net)} mean={net.mean()-1:+.4f} med={np.median(net)-1:+.4f} win={(net>1).mean():.4f} "
                      f"p10={np.percentile(net,10)-1:+.4f} p90={np.percentile(net,90)-1:+.4f}")
            for yr in range(2021,2027):
                sel=[lg for lg in closed if days[lg['entry_t']][:4]==str(yr)]
                if sel:
                    g=np.array([lg['gross'] for lg in sel])-0.005
                    print(f"YEARLEG hold={hold} {yr} n_per_seed={len(sel)/30:.1f} net05_mean={g.mean()-1:+.4f} win={(g>1).mean():.4f}")
print("NOTE sensitivity only: frozen hold remains 10d regardless of ranking; in-sample, no true OOS, paper 0/30, slippage unverified; bench is gross EW (no turnover cost) so excess optimistic; entries near window end force-closed at end (open_at_end), effect larger for 20d")
print("formal_pass=0")
