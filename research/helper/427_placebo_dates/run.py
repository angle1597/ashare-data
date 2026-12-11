#!/usr/bin/env python3
"""427: W4 date placebo. Each of 247 original signals independently shifted
by delta ~ Uniform{-5,-4,-3,-2,-1,+1,+2,+3,+4,+5} trading days (0 excluded),
same stock, buy at shifted-day open, sell en+1 close (421 A-arm deferral:
no-price / sealed limit-down proxy R<=-9.5% deferred). 2000 reps, common
deltas across arms (paired). Three placebo definitions, NOT interchangeable:
 P0 none: no re-screen (only finite open>0, shifted day in entry window).
 P1 band: re-require open/prevclose in [0.96,0.97] on shifted day only.
 P2 full: re-require full W4 on shifted day (t'-1 LU, t'-2 no LU, main,
   valid/non-ST/price>=3 at t'-1, rp60(t'-1)<=0.5, band). Kept are then
   (near-)real W4 signals; sample collapses, terminal not comparable.
Primary metric: event mean gross (all kept signals). Secondary: single-stock
sequential terminal @0.5% cost, 1万 100-share lot fill, free=exit+1, random
pick among same-day kept (one draw/rep). Original reference: event mean and
421 terminal median (5000 sims) recomputed/anchored here. Deterministic
delta=-5/+5 event means also printed. Trials: 3 arms x 2000 reps + 2 fixed
deltas; no parameter search. Paper only."""
import os, hashlib, math, time
import numpy as np, pandas as pd
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
NREP=int(os.environ.get("NREP","2000")); COST=0.005
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape; di={x:i for i,x in enumerate(days)}
yrs=np.array([int(x[:4]) for x in days])
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
s0=di["2021-01-04"]; e0=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0-1]} data_cutoff={days[-1]}")
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy(); L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
# original W4 signals (421 funnel)
sig={}
stages=dict.fromkeys(["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band"],0)
for t in range(max(2,s0),e0):
    a=LU[t-1]; stages["lu_prev"]+=int(a.sum())
    a=a&~LU[t-2]; stages["no_lu_prev2"]+=int(a.sum())
    a=a&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3); stages["main_valid_nonST_price3"]+=int(a.sum())
    a=a&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5); stages["rp60_le05"]+=int(a.sum())
    cand=np.where(a)[0]
    if len(cand):
        op=O[t,cand]/Cf[t-1,cand]; keep=cand[(op>=0.96)&(op<=0.97)]
        stages["open_band"]+=int(len(keep))
        if len(keep): sig[t]=keep.astype(int)
print("FUNNEL "+" ".join(f"{k}={v}" for k,v in stages.items())+f" signal_days={len(sig)} signals={sum(len(v) for v in sig.values())}")
orig_t=np.array([t for t in sorted(sig) for _ in sig[t]],dtype=int)
orig_i=np.array([i for t in sorted(sig) for i in sig[t]],dtype=int)
NS=len(orig_t)
def trade(en,i):
    """421 A-arm: buy open en, sell close en+1 deferred no-price/sealed-LD. -> (exit,r,fill,ok)"""
    buy=O[en,i]
    if not (np.isfinite(buy) and buy>0): return en+1,0.0,0.0,False
    x=en+1
    while x<T and (not np.isfinite(O[x,i]) or not np.isfinite(C[x,i])): x+=1
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    if x>=T or not np.isfinite(C[x,i]) or C[x,i]<=0: return x,0.0,0.0,False
    sh=(10000.0//(buy*100))*100; f=sh*buy/10000.0 if sh>0 else 0.0
    return x,C[x,i]/buy-1,f,True
# precompute per signal x delta in -5..+5 (incl 0 = original)
DELTAS=list(range(-5,6))
pre={}  # delta -> dict arrays
for dl in DELTAS:
    en=orig_t+dl
    band=np.zeros(NS,bool); full=np.zeros(NS,bool); ok=np.zeros(NS,bool)
    rr=np.zeros(NS); ff=np.zeros(NS); xx=np.zeros(NS,int); lu_open=np.zeros(NS,bool)
    for k in range(NS):
        t,i=int(en[k]),int(orig_i[k])
        if t<s0 or t>=e0 or t<2: continue
        pc=Cf[t-1,i]; op=O[t,i]/pc if pc>0 else np.nan
        band[k]=np.isfinite(op) and 0.96<=op<=0.97
        lu_open[k]=np.isfinite(op) and op>=1.095
        full[k]=bool(band[k] and LU[t-1,i] and not LU[t-2,i] and main[i] and valid[t-1,i]
                     and not ISST[t-1,i] and Cf[t-1,i]>=3 and np.isfinite(rp60[t-1,i]) and rp60[t-1,i]<=0.5)
        x,r,f,o=trade(t,i); xx[k],rr[k],ff[k],ok[k]=x,r,f,o
    pre[dl]=dict(en=en,band=band,full=full,ok=ok,r=rr,f=ff,x=xx,lu_open=lu_open)
o0=pre[0]; orig_r=o0["r"][o0["ok"]]
print(f"ORIGINAL n={int(o0['ok'].sum())}/{NS} event_mean_gross={orig_r.mean():+.4f} median={np.median(orig_r):+.4f} "
      f"win={np.mean(orig_r>0):.3f} net05_mean={orig_r.mean()-COST:+.4f} anchor_terminal_med05_421=3.6525")
for dl in DELTAS:
    p=pre[dl]
    print(f"DELTA_TABLE {dl:+d} P0kept={int(p['ok'].sum())} P1kept={int((p['ok']&p['band']).sum())} P2kept={int((p['ok']&p['full']).sum())} "
          f"P0mean={p['r'][p['ok']].mean():+.4f}")
for dl in (-5,5):
    p=pre[dl]
    for arm,mask in (("P0",p["ok"]),("P1",p["ok"]&p["band"]),("P2",p["ok"]&p["full"])):
        r=p["r"][mask]
        print(f"FIXED_DELTA {dl:+d} {arm} kept={len(r)} event_mean={r.mean():+.4f}" if len(r) else f"FIXED_DELTA {dl:+d} {arm} kept=0")
# 2000 reps, common deltas
rng=np.random.default_rng(427000)
choices=np.array([d for d in DELTAS if d!=0])
ARMS=["P0_none","P1_band","P2_full"]
res={a:dict(kept=np.zeros(NREP,int),evmean=np.full(NREP,np.nan),term=np.ones(NREP),ntr=np.zeros(NREP,int)) for a in ARMS}
lu_share=np.zeros(NREP)
for rep in range(NREP):
    dl=rng.choice(choices,size=NS)
    en=np.empty(NS,int); rr=np.empty(NS); ff=np.empty(NS); xx=np.empty(NS,int)
    ok=np.empty(NS,bool); band=np.empty(NS,bool); full=np.empty(NS,bool); luo=np.empty(NS,bool)
    for dval in choices:
        m=dl==dval; p=pre[int(dval)]
        en[m],rr[m],ff[m],xx[m]=p["en"][m],p["r"][m],p["f"][m],p["x"][m]
        ok[m],band[m],full[m],luo[m]=p["ok"][m],p["band"][m],p["full"][m],p["lu_open"][m]
    lu_share[rep]=luo[ok].mean() if ok.any() else np.nan
    order=np.argsort(en,kind="stable")
    for arm,mask in zip(ARMS,(ok,ok&band,ok&full)):
        idx=np.where(mask)[0]; res[arm]["kept"][rep]=len(idx)
        if len(idx): res[arm]["evmean"][rep]=rr[idx].mean()
        # sequential: group kept by entry day in order, random pick per day if free
        free=-1; eq=1.0; ntr=0; j=0
        ks=[k for k in order if mask[k]]
        while j<len(ks):
            day=en[ks[j]]; grp=[]
            while j<len(ks) and en[ks[j]]==day: grp.append(ks[j]); j+=1
            if day>=free and day>=s0:
                k=grp[rng.integers(len(grp))]
                if ff[k]>0:
                    eq*=1+ff[k]*(rr[k]-COST); ntr+=1
                free=int(xx[k])+1
        res[arm]["term"][rep]=eq; res[arm]["ntr"][rep]=ntr
print(f"P0_LU_OPEN_SHARE med={np.nanmedian(lu_share):.4f} (buy-at-open fill 未核实 for these)")
def summ(arm):
    d=res[arm]; ev=d["evmean"]; evv=ev[np.isfinite(ev)]; tm=d["term"]
    pct_ev=100*np.mean(evv<orig_r.mean()) if len(evv) else np.nan
    p_ev=(1+np.sum(evv>=orig_r.mean()))/(len(evv)+1) if len(evv) else np.nan
    pct_tm=100*np.mean(tm<3.6525); p_tm=(1+np.sum(tm>=3.6525))/(NREP+1)
    print(f"PLACEBO {arm} reps={NREP} kept_med={np.median(d['kept']):.0f} kept_p10={np.percentile(d['kept'],10):.0f} kept_p90={np.percentile(d['kept'],90):.0f} "
          f"reps_kept0={int(np.sum(d['kept']==0))} reps_kept_lt10={int(np.sum(d['kept']<10))} ntr_med={np.median(d['ntr']):.0f}")
    if len(evv):
        print(f"PLACEBO {arm} event_mean med={np.median(evv):+.4f} p5={np.percentile(evv,5):+.4f} p95={np.percentile(evv,95):+.4f} "
              f"share_ge_orig={np.mean(evv>=orig_r.mean()):.4f} orig_percentile={pct_ev:.1f} p_one_sided={p_ev:.4f} (n_reps_with_kept={len(evv)})")
    else:
        print(f"PLACEBO {arm} event_mean undefined: 0 kept in all {NREP} reps, percentile/p not defined")
    if d["kept"].max()==0:
        print(f"PLACEBO {arm} terminal05 undefined: 0 trades in all reps (terminal=1.0 by construction, percentile/p invalid, not reported)")
    else:
        print(f"PLACEBO {arm} terminal05 med={np.median(tm):.4f} p5={np.percentile(tm,5):.4f} p95={np.percentile(tm,95):.4f} "
              f"share_ge_3.6525={np.mean(tm>=3.6525):.4f} orig_med_percentile={pct_tm:.1f} p_one_sided={p_tm:.4f}")
for a in ARMS: summ(a)
# Sensitivity (disclosed extra trials): negative deltas -1/-2 buy into the known
# limit-up formation itself (DELTA_TABLE means +6.6%/+9.6%), contaminating P0.
# Re-run P0 with forward-only and far-negative deltas, 2000 reps each.
for lab,chs in (("P0_fwd_+1to+5",np.array([1,2,3,4,5])),("P0_pre_-5to-3",np.array([-5,-4,-3]))):
    rng2=np.random.default_rng(427001); evs=np.zeros(NREP); tms=np.ones(NREP); kps=np.zeros(NREP,int); nts=np.zeros(NREP,int)
    for rep in range(NREP):
        dl=rng2.choice(chs,size=NS)
        en=np.empty(NS,int); rr=np.empty(NS); ff=np.empty(NS); xx=np.empty(NS,int); ok=np.empty(NS,bool)
        for dval in chs:
            m=dl==dval; p=pre[int(dval)]
            en[m],rr[m],ff[m],xx[m],ok[m]=p["en"][m],p["r"][m],p["f"][m],p["x"][m],p["ok"][m]
        idx=np.where(ok)[0]; kps[rep]=len(idx); evs[rep]=rr[idx].mean()
        free=-1; eq=1.0; ntr=0; j=0; ks=[k for k in np.argsort(en,kind="stable") if ok[k]]
        while j<len(ks):
            day=en[ks[j]]; grp=[]
            while j<len(ks) and en[ks[j]]==day: grp.append(ks[j]); j+=1
            if day>=free and day>=s0:
                k=grp[rng2.integers(len(grp))]
                if ff[k]>0: eq*=1+ff[k]*(rr[k]-COST); ntr+=1
                free=int(xx[k])+1
        tms[rep]=eq; nts[rep]=ntr
    print(f"SENS {lab} reps={NREP} kept_med={np.median(kps):.0f} ntr_med={np.median(nts):.0f} "
          f"event_mean med={np.median(evs):+.4f} p5={np.percentile(evs,5):+.4f} p95={np.percentile(evs,95):+.4f} "
          f"orig_percentile={100*np.mean(evs<orig_r.mean()):.1f} p_one_sided={(1+np.sum(evs>=orig_r.mean()))/(NREP+1):.4f} "
          f"terminal05 med={np.median(tms):.4f} p5={np.percentile(tms,5):.4f} p95={np.percentile(tms,95):.4f} "
          f"orig_med_percentile={100*np.mean(tms<3.6525):.1f} p_term={(1+np.sum(tms>=3.6525))/(NREP+1):.4f}")
print(f"TRIALS 3 placebo arms x {NREP} reps (common deltas, seed=427000) + 2 fixed deltas x 3 arms + 2 sensitivity P0 arms x {NREP} (seed=427001); no parameter search; "
      f"original anchor 421 (5000 sims, seed=399000)")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE delta per-signal independent uniform excl 0; duplicates after shift kept (event weights, sequential random pick); "
      "P1/P2 kept/trade counts collapse vs original 247/~150 so terminal percentile confounded by trade count - event mean is primary; "
      "P2 kept are near-real W4 signals, conditional mean biased toward original by construction; P0 includes limit-up opens (fill 未核实) and "
      "no ST/price re-screen by design; auction fill/slippage 未核实; same-day correlation makes rep dispersion understated. Paper only.")
