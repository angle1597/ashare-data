#!/usr/bin/env python3
"""4553 sealed limit-up unbuyable share by year and execution impact, 62 candidate/slot scope.
Frozen 62 rule as 4541/4539: mainboard incl delisted in panel, PIT isST<0.5, price>=3,
nhist>=120, bad60=0, r20 pct>0.6 / amt20 pct<=0.2 / off60 pct<=0.2 cold,
signal-day cand>20 burst no entry, signal t-1 close, entry t close, exit t+10 close,
dnS exit defer, 8 slots random, 30 seeds. Sealed proxy luS: traded & R>=9.5% & close>=high*0.999
(daily OHLC proxy; true queue/seal book unavailable).
Variants (same seeds, costs 0.25/0.5/1% round-trip deducted at exit):
 base_replace : sealed candidates excluded, slot filled from non-sealed (executable, 4541)
 naive_ignore : sealed allowed and bought at t close (NON-executable diagnostic only)
 drop_noreplace: pick from pre-seal pool; sealed pick dropped, slot cash, retry next day
 delay5       : pick from pre-seal pool; sealed pick pending, enter first later day
                (<=t+5) traded & not luS & isST<0.5, exit entry+10; else dropped, cash idle
Audit only, trials_new=0, formal_pass=0. Run: python3 run.py > output.txt"""
import pathlib, datetime, warnings
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
W = pathlib.Path.home() / "workspace"
print("ITEM 4553 topic=sealed_lu_unbuyable_by_year_execution_impact_62 date=2026-12-15 trials_new=0 formal_pass=0")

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
print("SEAL_PROXY luS=traded&R>=0.095&close>=high*0.999 dnS=traded&R<=-0.095&close<=low*1.001 true_queue_unavailable=1")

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

cv={}; cv_pre={}; burst_days=0; sealed_excl=0; cand_pre_seal=0; signal_days=0
burst_pre=0; burst_sealed=0
# candidate records: (entry_t, stock, sealed)
cand_rec=[]
for t in range(s,e):
    signal_days+=1
    pre=np.where(mask[t-1]&traded[t]&elig[t])[0]
    if int(mask[t-1].sum())>20:
        burst_days+=1; burst_pre+=len(pre); burst_sealed+=int(luS[t,pre].sum()) if len(pre) else 0
        continue
    cand_pre_seal+=len(pre); sealed_excl+=int(luS[t,pre].sum()) if len(pre) else 0
    for i in pre: cand_rec.append((t,int(i),bool(luS[t,i])))
    ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
    if len(pre): cv_pre[t]=pre
    if len(ii): cv[t]=ii
print(f"FUNNEL signal_days={signal_days} burst_skip_days={burst_days} cand_days={len(cv)} cand_days_pre={len(cv_pre)} "
      f"cand_total_nonsealed={sum(len(v) for v in cv.values())} cand_pre_seal={cand_pre_seal} sealed_lu_excluded={sealed_excl} "
      f"sealed_frac={sealed_excl/max(cand_pre_seal,1):.4f}")
print(f"FUNNEL burst_day_cand_pre={burst_pre} burst_day_sealed={burst_sealed} burst_sealed_frac={burst_sealed/max(burst_pre,1):.4f} (excluded from slot scope)")

def exit_t_of(entry_t,i):
    x=entry_t+10
    while x<e and not (traded[x,i] and not dnS[x,i]): x+=1
    return min(x,e)
def cand_gross(entry_t,i):
    x=exit_t_of(entry_t,i); return float(P[x,i]/P[entry_t,i]), x-entry_t

# ---- yearly candidate-level sealed share + forward gross (candidate EW, not slot) ----
print("YEARCAND year entry_days cand_pre sealed sealed_frac nonsealed sealed_fwd_gross_mean sealed_fwd_win nonsealed_fwd_gross_mean nonsealed_fwd_win sealed_minus_nonsealed_pp sealed_nextday_still_sealed_frac sealed_delay_to_unsealed_med")
for yr in range(2021,2027):
    rec=[r for r in cand_rec if days[r[0]][:4]==str(yr)]
    if not rec: continue
    se=[r for r in rec if r[2]]; ns=[r for r in rec if not r[2]]
    sg=np.array([cand_gross(t,i)[0] for t,i,_ in se]) if se else np.array([])
    ng=np.array([cand_gross(t,i)[0] for t,i,_ in ns]) if ns else np.array([])
    still=[]; delays=[]
    for t,i,_ in se:
        if t+1<=e: still.append(bool(luS[t+1,i]))
        dd=None
        for x in range(t+1,min(t+6,e+1)):
            if traded[x,i] and not luS[x,i] and ISST[x,i]<0.5: dd=x-t; break
        delays.append(dd if dd is not None else 99)
    print(f"YEARCAND {yr} cand_pre={len(rec)} sealed={len(se)} sealed_frac={len(se)/len(rec):.4f} nonsealed={len(ns)} "
          f"sealed_fwd_mean={sg.mean()-1:+.4f} sealed_win={(sg>1).mean():.4f} nonsealed_fwd_mean={ng.mean()-1:+.4f} nonsealed_win={(ng>1).mean():.4f} "
          f"diff_pp={(sg.mean()-ng.mean())*100:+.2f} nextday_still_sealed_frac={np.mean(still) if still else float('nan'):.4f} "
          f"delay_med={np.median(delays) if delays else float('nan'):.1f} delay_gt5_or_none_frac={np.mean([x>5 for x in delays]) if delays else float('nan'):.4f}")
# overall candidate
se=[r for r in cand_rec if r[2]]; ns=[r for r in cand_rec if not r[2]]
sg=np.array([cand_gross(t,i)[0] for t,i,_ in se]); ng=np.array([cand_gross(t,i)[0] for t,i,_ in ns])
print(f"ALLCAND cand_pre={len(cand_rec)} sealed={len(se)} sealed_frac={len(se)/len(cand_rec):.4f} "
      f"sealed_fwd_mean={sg.mean()-1:+.4f} sealed_win={(sg>1).mean():.4f} nonsealed_fwd_mean={ng.mean()-1:+.4f} nonsealed_win={(ng>1).mean():.4f} diff_pp={(sg.mean()-ng.mean())*100:+.2f}")
# segments candidate
for lab,lo,hi in (("seg1_2021-23",s,t23),("seg2_2024-26",t23+1,e)):
    rec=[r for r in cand_rec if lo<=r[0]<=hi]; se2=[r for r in rec if r[2]]
    print(f"SEGCAND {lab} cand_pre={len(rec)} sealed={len(se2)} sealed_frac={len(se2)/max(len(rec),1):.4f}")
# sealed volume proxy check
if se:
    vols=np.array([V[t,i] for t,i,_ in se],float); amts=np.array([Cf[t,i]*V[t,i] for t,i,_ in se],float)
    print(f"SEALED_VOL n={len(se)} vol_med={np.median(vols):.0f} amt_med={np.median(amts):.0f} zero_vol_frac={(vols<=0).mean():.4f} (proxy only; queue unknown)")

def run_variant(seed,cost,variant):
    K=8; rng=np.random.default_rng(seed)
    cap=np.full(K,0.125); hold_i=np.full(K,-1); ent_f=np.ones(K); exd=np.zeros(K,int)
    pend_i=np.full(K,-1); pend_deadline=np.zeros(K,int); pend_since=np.zeros(K,int)
    eq=np.zeros(L_); legs=0; sealed_picks=0; dropped=0; delayed_entries=0; delay_days=[]
    entry_sealed_filled=0
    pool = cv if variant=="base_replace" else cv_pre
    for t in range(s,e+1):
        # exits (T+1 inherent: exit>=entry+10; dnS defer)
        for j in range(K):
            if hold_i[j]>=0 and t>=exd[j] and ((traded[t,hold_i[j]] and not dnS[t,hold_i[j]]) or t==e):
                cap[j]*=float(P[t,hold_i[j]]/ent_f[j]-cost); legs+=1; hold_i[j]=-1
        # pending delayed entries
        if variant=="delay5":
            for j in range(K):
                if pend_i[j]>=0:
                    i=pend_i[j]
                    if t>pend_since[j] and t<=pend_deadline[j] and traded[t,i] and not luS[t,i] and ISST[t,i]<0.5:
                        hold_i[j]=i; exd[j]=t+10; ent_f[j]=P[t,i]; pend_i[j]=-1
                        delayed_entries+=1; delay_days.append(t-pend_since[j])
                    elif t>=pend_deadline[j]:
                        pend_i[j]=-1; dropped+=1
        if t<e and t in pool:
            free=[j for j in range(K) if hold_i[j]<0 and pend_i[j]<0]
            held=set(h for h in hold_i if h>=0)|set(h for h in pend_i if h>=0)
            cl=[i for i in pool[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    i=int(i); is_sealed=bool(luS[t,i])
                    if is_sealed: sealed_picks+=1
                    if variant=="drop_noreplace" and is_sealed:
                        dropped+=1; continue
                    if variant=="delay5" and is_sealed:
                        pend_i[j]=i; pend_since[j]=t; pend_deadline[j]=min(t+5,e); continue
                    hold_i[j]=i; exd[j]=t+10; ent_f[j]=P[t,i]
                    if is_sealed: entry_sealed_filled+=1
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/ent_f[j]
        eq[t-s]=v.sum()
    # open/pending at end: mark holding at e (no extra leg count beyond closed+open), pending cash
    open_end=int((hold_i>=0).sum()); pend_end=int((pend_i>=0).sum())
    return eq, dict(legs_closed=legs,open_end=open_end,pend_end=pend_end,sealed_picks=sealed_picks,
                    dropped=dropped,delayed_entries=delayed_entries,
                    delay_mean=float(np.mean(delay_days)) if delay_days else 0.0,
                    entry_sealed_filled=entry_sealed_filled)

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

base_term={}
for variant in ("base_replace","naive_ignore","drop_noreplace","delay5"):
    for cost in (0.0025,0.005,0.01):
        rr=[run_variant(sd,cost,variant) for sd in range(30)]
        eqs=np.array([q[0] for q in rr]); med=np.median(eqs,axis=0)
        if variant=="base_replace": base_term[cost]=med[-1]
        wk=np.diff(np.log(med[wk_endk]))
        st={k:np.mean([q[1][k] for q in rr]) for k in rr[0][1]}
        print(f"VARIANT {variant} cost={cost:.4f} term_med={med[-1]:.4f} term_p10={np.percentile(eqs[:,-1],10):.4f} term_p90={np.percentile(eqs[:,-1],90):.4f} "
              f"vs_base_ratio={med[-1]/base_term[cost]:.4f} vs_base_diff={med[-1]-base_term[cost]:+.4f} "
              f"dd_med={np.min(med/np.maximum.accumulate(med)-1):.4f} seg1={med[t23-s]:.4f} seg2={med[-1]/med[t23-s]:.4f} "
              f"week_t={tstat(wk):.3f} excess_week_t_vs_bench_gross={tstat(wk-bwk):.3f} weeks={len(wk)} "
              f"legs_closed_per_seed={st['legs_closed']:.1f} open_end={st['open_end']:.2f} pend_end={st['pend_end']:.2f} "
              f"sealed_picks_per_seed={st['sealed_picks']:.2f} dropped_per_seed={st['dropped']:.2f} "
              f"delayed_entries_per_seed={st['delayed_entries']:.2f} delay_mean_days={st['delay_mean']:.3f} "
              f"entry_sealed_filled_per_seed={st['entry_sealed_filled']:.2f}")

print("NOTE base_replace is executable 4541 scope; naive_ignore buys sealed at close = non-executable diagnostic, "
      "its gap vs base is not attainable either way; drop/delay keep cash idle; "
      "sealed share is OHLC proxy, true queue fill unverified; in-sample 62, paper 0/30, slippage unverified")
print("formal_pass=0")
