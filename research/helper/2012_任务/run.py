#!/usr/bin/env python3
"""2012 signal decay: W4 signal (limit-up day s: LU>=9.5%, no LU s-1,
rp60[s]<=0.5, main board, PIT non-ST at s, close[s]>=3).
Arms: entry e=s+d, d in 1/2/3/5; (a) unconditional open buy,
(b) low-open band O[e]/C[e-1] in [0.96,0.97] (d=1 band = standard W4).
Sell close e+1 (defer missing/limit-down close). Single stock sequential,
10000 yuan, 100-share lot, random same-day pick, free=exit+1, cost 0.5%.
Same signal set for all arms (s+1>=2021-01-04, s+5<=last entry 2026-11-30).
Entry tradability: finite open, non-ST at e-1, prev close>=3, open gap<9.5%
(sealed limit-up open unfillable, counted). Segments by signal year."""
import os, hashlib, math, time
import numpy as np, pandas as pd
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
NSIM=5000; COST=0.005
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print(f"MANIFEST nsim={NSIM} cost=0.5% trials=8 arms (4 delays x 2 entry modes, decay diagnostic, no selection) seed_base=2012000")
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
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy()
L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
s_lo=di["2021-01-04"]-1
e_last=max(i for i,x in enumerate(days) if x<="2026-11-30")
s_hi=e_last-5
print(f"SIGNAL_WINDOW s {days[s_lo]}..{days[s_hi]} entry_last={days[e_last]}")
# signal pool per s
pool={}
stages=dict.fromkeys(["lu","no_lu_prev","main_valid_nonST_price3","rp60_le05"],0)
for s in range(s_lo,s_hi+1):
    a=LU[s]; stages["lu"]+=int(a.sum())
    a=a&~LU[s-1]; stages["no_lu_prev"]+=int(a.sum())
    a=a&main&valid[s]&~ISST[s]&(Cf[s]>=3); stages["main_valid_nonST_price3"]+=int(a.sum())
    a=a&np.isfinite(rp60[s])&(rp60[s]<=0.5); stages["rp60_le05"]+=int(a.sum())
    idx=np.where(a)[0]
    if len(idx): pool[s]=idx.astype(int)
print("FUNNEL "+" ".join(f"{k}={v}" for k,v in stages.items())+f" signal_days={len(pool)} signals={sum(len(v) for v in pool.values())}")
for y in range(2021,2027):
    print(f"SIGNALS_YEAR {y} n={sum(len(v) for s,v in pool.items() if yrs[s]==y)} days={sum(1 for s in pool if yrs[s]==y)}")

def build(delay,band):
    """cand by entry day e; also signal year per entry day (e-delay)."""
    cand={}; dropped=dict.fromkeys(["no_open_or_st_price","sealed_lu_open","band_miss","no_exit"],0)
    for s,idx in pool.items():
        e=s+delay
        keep=[]
        for i in idx:
            if not (np.isfinite(O[e,i]) and O[e,i]>0 and not ISST[e-1,i] and Cf[e-1,i]>=3):
                dropped["no_open_or_st_price"]+=1; continue
            gap=O[e,i]/Cf[e-1,i]
            if gap>=1.095: dropped["sealed_lu_open"]+=1; continue
            if band and not (0.96<=gap<=0.97): dropped["band_miss"]+=1; continue
            keep.append(i)
        if keep: cand[e]=np.array(keep,dtype=int)
    # prep exits
    prep={}
    for e,idx in cand.items():
        x=np.full(len(idx),e+1,dtype=int)
        for _ in range(T):
            xc=np.minimum(x,T-1)
            bad=(x<T)&(~np.isfinite(C[xc,idx])|(valid[xc,idx]&(R[xc,idx]<=-0.095)))
            if not bad.any(): break
            x=np.where(bad,x+1,x)
        ok=(x<T)&np.isfinite(C[np.minimum(x,T-1),idx])&(x>e)
        xc=np.minimum(x,T-1)
        r=np.where(ok,C[xc,idx]/O[e,idx]-1,0.0); p=O[e,idx]
        sh=(10000.0//(p*100))*100; f=np.where(sh>0,sh*p/10000.0,0.0)
        ok=ok&(f>0); dropped["no_exit"]+=int((~ok).sum())
        prep[e]=(x,r,f,ok)
    return cand,prep,dropped

def simulate(cand,prep,seed,entry_days):
    rng=np.random.default_rng(seed); n=NSIM
    free=np.full(n,entry_days[0] if entry_days else 0,dtype=int)
    logterm=np.zeros(n); eq=np.ones(n); peak=np.ones(n); mdd=np.zeros(n); ntr=np.zeros(n,dtype=int)
    for e in entry_days:
        idx=cand.get(e,[])
        if len(idx)==0: continue
        x,r,f,ok=prep[e]; j=rng.integers(len(idx),size=n)
        active=(e>=free)&ok[j]
        if not active.any(): continue
        free=np.where(active,x[j]+1,free)
        fac=np.where(active,1+f[j]*(r[j]-COST),1.0)
        logterm+=np.log(fac); eq*=fac; peak=np.maximum(peak,eq)
        mdd=np.minimum(mdd,eq/peak-1); ntr+=active
    return np.exp(logterm),mdd,ntr

def q(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"

for delay in (1,2,3,5):
    for band in (False,True):
        lab=f"d{delay}_{'band' if band else 'uncond'}"
        cand,prep,dropped=build(delay,band)
        ed=sorted(cand)
        nsig=sum(len(v) for v in cand.values())
        # event layer
        evr=[]; evy=[]
        for e in ed:
            x,r,f,ok=prep[e]
            evr.extend(r[ok].tolist()); evy.extend([yrs[e-delay]]*int(ok.sum()))
        evr=np.array(evr); evy=np.array(evy)
        term,mdd,ntr=simulate(cand,prep,2012000+delay*10+int(band),ed)
        print(f"ARM {lab} cand={nsig} cand_days={len(ed)} dropped={dropped}")
        print(f"ARM {lab} EVENT n={len(evr)} gross_mean={evr.mean():+.4f} net05_mean={evr.mean()-COST:+.4f} med={np.median(evr):+.4f} win={np.mean(evr>0):.3f}")
        print(f"ARM {lab} FIN {q(term)} share>1={np.mean(term>1):.3f} MDDmed={np.median(mdd):.4f} ntr_med={np.median(ntr):.0f} ntr_p10={np.percentile(ntr,10):.0f} ntr_p90={np.percentile(ntr,90):.0f}")
        for slab,yset in (("2021-23",{2021,2022,2023}),("2024-26",{2024,2025,2026})):
            sed=[e for e in ed if yrs[e-delay] in yset]
            st,sm,sn=simulate(cand,prep,2012100+delay*10+int(band)+(0 if slab=="2021-23" else 1),sed)
            print(f"ARM {lab} SEG {slab} cand={sum(len(cand[e]) for e in sed)} FIN {q(st)} MDDmed={np.median(sm):.4f} ntr_med={np.median(sn):.0f}")
        for y in range(2021,2027):
            yed=[e for e in ed if yrs[e-delay]==y]
            if not yed:
                print(f"ARM {lab} YEAR {y} cand=0"); continue
            yt,ym,yn=simulate(cand,prep,2012200+delay*10+int(band)+y,yed)
            yv=evr[evy==y]
            print(f"ARM {lab} YEAR {y} cand={sum(len(cand[e]) for e in yed)} FIN {q(yt)} ntr_med={np.median(yn):.0f} event_n={len(yv)} event_net05_mean={yv.mean()-COST:+.4f}")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE W4 rule chosen on full sample, decay arms not OOS; auction fill/slippage beyond 0.5% 未核实; overlapping signals across arms same pool; paper only, no orders.")
