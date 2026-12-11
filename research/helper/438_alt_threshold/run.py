#!/usr/bin/env python3
"""438: W4 limit-up threshold arms: 9.5% vs 9.9% vs exact board limit price.
W4 (359/376/392/417 def): t-1 limit-up, t-2 no LU, rp60<=0.5, main board,
PIT non-ST at t-1, prev close>=3, entry t open in [0.96,0.97]x prev close,
exit close en+1 (defer missing/limit-down R<=-9.5%, FIXED all arms to isolate
entry threshold), 10000 yuan, 100-share lot, sequential free=exit+1, random
pick among same-day candidates, 5000 draws, common seed across arms.
Arms differ ONLY in LU definition (applied to both t-1 trigger and t-2 exclusion):
 A95: R>=9.5%; A99: R>=9.9%;
 EXACT: close >= round_half_up(prev_filled_close*(1+rate),2), rate=5% if
   isST on that day else 10% (panel is main-board only; ST 5% separate).
   Caveat: reference price on ex-div/resumption days != prev close in panel,
   so EXACT is panel-approximate, not exchange-official (unverified vs 386).
Paper only."""
import os, hashlib, math, time
from datetime import date
import numpy as np, pandas as pd
from scipy import stats
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
NSIM=int(os.environ.get("NSIM","5000")); COSTS=np.array([0.0025,0.005,0.01]); CLAB=["0.25%","0.5%","1%"]
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print(f"MANIFEST nsim={NSIM} arms=3 (A95/A99/EXACT) cells=3arms x (full+2segments)=9 sim cells, costs 3 within same draws, weekly_t=3, seed=438001 common, load=allow_pickle=False")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape; di={x:i for i,x in enumerate(days)}
yrs=np.array([int(x[:4]) for x in days])
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25)
LU_EX=np.zeros_like(valid)
rate=np.where(ISST[1:],0.05,0.10)
lim=np.floor(Cf[:-1]*(1+rate)*100+0.5)/100.0
LU_EX[1:]=valid[1:]&np.isfinite(Cf[:-1])&(C[1:]>=lim-1e-9)
ARMS={"A95":valid&(R>=0.095),"A99":valid&(R>=0.099),"EXACT":LU_EX}
s0=di["2021-01-04"]; e0=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0-1]} trading_days={e0-s0}")
# confusion vs EXACT, main-board non-ST trigger days in window
m=np.zeros_like(valid); m[s0-1:e0-1]=main&valid[s0-1:e0-1]&~ISST[s0-1:e0-1]
for lab,LU in ARMS.items():
    tp=int((LU&LU_EX&m).sum()); fp=int((LU&~LU_EX&m).sum()); fn=int((~LU&LU_EX&m).sum()); tn=int((~LU&~LU_EX&m).sum())
    print(f"CONFUSION {lab} vs EXACT main_nonST tp={tp} fp={fp} fn={fn} tn={tn} fp_share_of_proxy={fp/max(tp+fp,1):.4f} fn_share_of_exact={fn/max(tp+fn,1):.4f}")
print(f"ST_NOTE exact_LU_ST_main={int((LU_EX&ISST&main[None,:]).sum())} A95_LU_ST_main={int((ARMS['A95']&ISST&main[None,:]).sum())} (ST excluded at t-1 anyway; ST rate matters only via t-2 exclusion)")
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy(); L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
elig=np.zeros_like(valid); elig[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig.sum(axis=1); ew_r=np.where(cnt>0,np.where(elig,R,0).sum(axis=1)/np.maximum(cnt,1),0.0); ew_r[0]=0
def build(LU):
    stages=dict.fromkeys(["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band_9697"],0); sig={}
    for t in range(max(2,s0),e0):
        a=LU[t-1]; stages["lu_prev"]+=int(a.sum())
        a=a&~LU[t-2]; stages["no_lu_prev2"]+=int(a.sum())
        a=a&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3); stages["main_valid_nonST_price3"]+=int(a.sum())
        a=a&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5); stages["rp60_le05"]+=int(a.sum())
        cand=np.where(a)[0]
        if len(cand):
            op=O[t,cand]/Cf[t-1,cand]; keep=cand[(op>=0.96)&(op<=0.97)]
            stages["open_band_9697"]+=int(len(keep))
            if len(keep): sig[t]=keep.astype(int)
    return sig,stages
def prep(sig):
    out={}
    for en,idx in sig.items():
        idx=np.asarray(idx,dtype=int); x=np.full(len(idx),en+1,dtype=int)
        for _ in range(T):
            xc=np.minimum(x,T-1)
            bad=(x<T)&(~np.isfinite(C[xc,idx])|(valid[xc,idx]&(R[xc,idx]<=-0.095)))
            if not bad.any(): break
            x=np.where(bad,x+1,x)
        ok=(x<T)&np.isfinite(C[np.minimum(x,T-1),idx])&(x>en); xc=np.minimum(x,T-1)
        r=np.where(ok,C[xc,idx]/O[en,idx]-1,0.0); p=O[en,idx]
        sh=np.where(np.isfinite(p)&(p>0),(10000.0//(np.where(p>0,p,np.nan)*100))*100,0)
        f=np.where(sh>0,sh*p/10000.0,0.0); out[en]=(x,r,f,ok)
    return out
wk_key={}
for t in range(s0,e0+1):
    y,mo,dd=map(int,days[t].split("-")); wk_key[t]=date(y,mo,dd).isocalendar()[:2]
weeks=sorted(set(wk_key.values())); wk_idx={k:i for i,k in enumerate(weeks)}
ew_wk=np.zeros(len(weeks))
for t in range(s0,e0+1): ew_wk[wk_idx[wk_key[t]]]+=math.log1p(ew_r[t])
ew_term=float(np.prod(1+ew_r[s0:e0+1])); ew_eq=np.cumprod(1+ew_r[s0:e0+1])
print(f"BENCH EW terminal={ew_term:.4f} mdd={float((ew_eq/np.maximum.accumulate(ew_eq)-1).min()):.4f} weeks={len(weeks)}")
def simulate(sig,prep_,entry_days,weekly=False):
    rng=np.random.default_rng(438001); n=NSIM; free=np.full(n,s0,dtype=int)
    logterm=np.zeros((n,3)); eq=np.ones((n,3)); peak=np.ones((n,3)); mdd=np.zeros((n,3)); ntr=np.zeros(n,dtype=int)
    wk=np.zeros((n,len(weeks))) if weekly else None
    for en in entry_days:
        idx=sig.get(en,[])
        if len(idx)==0: continue
        x,r,f,ok=prep_[en]; j=rng.integers(len(idx),size=n)
        active=(en>=free)&ok[j]
        if not active.any(): continue
        free=np.where(active,x[j]+1,free); rec=active&(f[j]>0)
        if rec.any():
            fac=np.where(rec[:,None],1+f[j][:,None]*(r[j][:,None]-COSTS[None,:]),1.0)
            logterm+=np.log(fac); eq*=fac; peak=np.maximum(peak,eq); mdd=np.minimum(mdd,eq/peak-1); ntr+=rec
            if weekly: wk[:,wk_idx[wk_key[en]]]+=np.log(fac[:,1])
    return dict(term=np.exp(logterm),mdd=mdd,ntr=ntr,wk=wk)
def q3(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
def evstat(v):
    v=np.asarray(v,float); n=len(v)
    if n==0: return "n=0"
    mm=v.mean(); sd=v.std(ddof=1) if n>1 else 0.0; se=sd/math.sqrt(n) if n>1 else float('nan')
    crit=stats.t.ppf(0.975,n-1) if n>1 else float('nan')
    return f"n={n} mean={mm:+.4f} net05={mm-0.005:+.4f} med={np.median(v):+.4f} win={np.mean(v>0):.3f} sd={sd:.4f} CI95=[{mm-crit*se:+.4f},{mm+crit*se:+.4f}]"
SIG={}; EV={}
for lab,LU in ARMS.items():
    sig,stages=build(LU); SIG[lab]=sig
    print(f"FUNNEL {lab} "+" ".join(f"{k}={v}" for k,v in stages.items())+f" signal_days={len(sig)}")
    pr=prep(sig); ev={}
    for en,idx in sig.items():
        x,r,f,ok=pr[en]
        for k,i in enumerate(idx):
            if ok[k]: ev[(en,int(i))]=float(r[k])
    EV[lab]=ev
    print(f"EVENT {lab} {evstat(list(ev.values()))}")
    for seg,yset in (("2021-23",{2021,2022,2023}),("2024-26",{2024,2025,2026})):
        print(f"EVENT {lab} {seg} {evstat([v for (t,i),v in ev.items() if yrs[t] in yset])}")
    res=simulate(sig,pr,sorted(sig),weekly=True)
    print(f"ARM {lab} ntr med={np.median(res['ntr']):.0f} p10={np.percentile(res['ntr'],10):.0f} p90={np.percentile(res['ntr'],90):.0f}")
    for ci in range(3):
        print(f"ARM {lab} cost={CLAB[ci]} FIN {q3(res['term'][:,ci])} share>1={np.mean(res['term'][:,ci]>1):.4f} MDDmed={np.median(res['mdd'][:,ci]):.4f}")
    diff=res['wk']-ew_wk[None,:]; ts=diff.mean(1)/(diff.std(1,ddof=1)/math.sqrt(len(weeks)))
    mi=int(np.argsort(res['term'][:,1])[NSIM//2]); tt,pp=stats.ttest_1samp(diff[mi],0)
    print(f"WEEKLY {lab} vs EW weeks={len(weeks)} per-draw t med={np.median(ts):.2f} p10={np.percentile(ts,10):.2f} p90={np.percentile(ts,90):.2f} median_draw t={tt:.2f} p={pp:.4f}")
    for seg,yset in (("2021-23",{2021,2022,2023}),("2024-26",{2024,2025,2026})):
        ed=[t for t in sorted(sig) if yrs[t] in yset]
        o=simulate(sig,pr,ed)
        print(f"SEGMENT {lab} {seg} independent signals={sum(len(sig[t]) for t in ed)} days={len(ed)} ntr_med={np.median(o['ntr']):.0f} "
              +" ".join(f"fin{CLAB[ci]} {q3(o['term'][:,ci])}" for ci in range(3))
              +f" MDDmed05={np.median(o['mdd'][:,1]):.4f} share>1_05={np.mean(o['term'][:,1]>1):.3f}")
# overlap / dropped-added event means (vs A95)
for lab in ("A99","EXACT"):
    a,b=set(EV["A95"]),set(EV[lab])
    print(f"OVERLAP A95&{lab}={len(a&b)} A95only={len(a-b)} {lab}only={len(b-a)}")
    print(f"OVERLAP_EVENT A95only_vs_{lab} {evstat([EV['A95'][k] for k in a-b])}")
    print(f"OVERLAP_EVENT {lab}only {evstat([EV[lab][k] for k in b-a])}")
    print(f"OVERLAP_EVENT common {evstat([EV['A95'][k] for k in a&b])}")
print("ANCHOR386 parent_given: A95 miss=0.04% false=2.89% truth_signals 247->228 fin 3.6614->2.9707 (definition/window unverified here; compare CONFUSION/FUNNEL above)")
print(f"DONE elapsed={time.time()-t0:.1f}s")
