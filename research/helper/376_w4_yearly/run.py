#!/usr/bin/env python3
"""376: W4 yearly terminal & signal counts; flag signal-scarce years.
W4 (359 def): t-1 limit-up(>=9.5%), t-2 no limit-up, rp60<=0.5, main board,
PIT non-ST at t-1, prev close>=3, entry t open in [0.96,0.97]x prev close,
exit close en+1 (defer missing/limit-down), single stock, 10000 yuan,
100-share lot, sequential free=exit+1. Random pick among same-day candidates.
Yearly two calibres: (A) independent restart per calendar year (entry days in
that year only, equity reset to 1); (B) continuous full-run year factor
(product of that year's trade factors within the full sequential run).
Scarcity criterion PREDEFINED before results: filled trades median <15/year
= scarce; 15-24 = thin; >=25 = normal. 2026 is partial (entry <2026-11-30).
Variants (>=5) are diagnostics, counted as trials. Paper only."""
import os, hashlib, math, time
from datetime import date
import numpy as np, pandas as pd
from scipy import stats
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
NSIM=int(os.environ.get("NSIM","5000")); NVAR=int(os.environ.get("NVAR","1000"))
COSTS=np.array([0.0025,0.005,0.01]); CLAB=["0.25%","0.5%","1%"]
print("CRITERION_PREDEFINED scarce: filled_median<15/yr; thin:15-24; normal:>=25 (2026 partial yr, same bar, flagged)")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print(f"MANIFEST nsim={NSIM} variant_nsim={NVAR} trials=1 main rule + 8 variants (diagnostic, no selection) seeds main=376001 randA=376002 randB=376003 yearly=376100+yr variant=376200+i")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape; di={x:i for i,x in enumerate(days)}
yrs=np.array([int(x[:4]) for x in days])
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} delisted_kept_in_panel=panel_as_given(退市后无价->顺延/无有效退出剔除,见PREP)")
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
s0=di["2021-01-04"]; e0=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0-1]} (t<2026-11-30 as 359) trading_days={e0-s0}")
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy(); L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
# funnel stages over entry window (candidate-days at t-1, then band)
stages=dict.fromkeys(["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band_9697"],0)
def build(rp_max=0.5,band=(0.96,0.97),no_prev2=True,exit_lag=1,funnel=False):
    sig={}
    for t in range(max(2,s0),e0):
        a=LU[t-1]
        if funnel: stages["lu_prev"]+=int(a.sum())
        if no_prev2: a=a&~LU[t-2]
        if funnel: stages["no_lu_prev2"]+=int(a.sum())
        a=a&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)
        if funnel: stages["main_valid_nonST_price3"]+=int(a.sum())
        if rp_max is not None: a=a&np.isfinite(rp60[t-1])&(rp60[t-1]<=rp_max)
        if funnel: stages["rp60_le05"]+=int(a.sum())
        cand=np.where(a)[0]
        if len(cand):
            op=O[t,cand]/Cf[t-1,cand]; keep=cand[(op>=band[0])&(op<=band[1])]
            if funnel: stages["open_band_9697"]+=int(len(keep))
            if len(keep): sig[t]=keep.astype(int)
    return sig
sig=build(funnel=True)
print("FUNNEL "+" ".join(f"{k}={v}" for k,v in stages.items())+f" signal_days={len(sig)}")
# random pools (359 A/B)
poolA={};poolB={}
for t in sorted(sig):
    bp=np.where(main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(O[t]))[0]
    gap=O[t,bp]/Cf[t-1,bp]-1
    poolA[t]=bp[(gap>-0.095)&(gap<0.095)]
    band=bp[(gap>=-0.04)&(gap<=-0.03)]; sset=set(sig[t].tolist())
    poolB[t]=np.array([i for i in band if i not in sset],dtype=int)
def prep(cand_by_day,exit_lag=1):
    out={}
    for en,idx in cand_by_day.items():
        idx=np.asarray(idx,dtype=int); x=np.full(len(idx),en+exit_lag,dtype=int)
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
PREP={"baseline":prep(sig),"A":prep(poolA),"B":prep(poolB)}; CAND={"baseline":sig,"A":poolA,"B":poolB}
for lab in PREP:
    tot=sum(len(v[0]) for v in PREP[lab].values()); inv=sum(int((~v[3]).sum()) for v in PREP[lab].values()); f0=sum(int((v[2]<=0).sum()) for v in PREP[lab].values())
    print(f"PREP {lab}: cand_entries={tot} no_valid_exit={inv} lot_f0={f0}")
# EW bench (359 def)
elig=np.zeros_like(valid); elig[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig.sum(axis=1); ew_r=np.where(cnt>0,np.where(elig,R,0).sum(axis=1)/np.maximum(cnt,1),0.0); ew_r[0]=0
wk_key={}
for t in range(s0,e0+1):
    y,m,dd=map(int,days[t].split("-")); wk_key[t]=date(y,m,dd).isocalendar()[:2]
weeks=sorted(set(wk_key.values())); wk_idx={k:i for i,k in enumerate(weeks)}
ew_wk=np.zeros(len(weeks))
for t in range(s0,e0+1): ew_wk[wk_idx[wk_key[t]]]+=math.log1p(ew_r[t])
ew_term=float(np.prod(1+ew_r[s0:e0+1])); ew_eq=np.cumprod(1+ew_r[s0:e0+1]); ew_mdd=float((ew_eq/np.maximum.accumulate(ew_eq)-1).min())
print(f"BENCH EW terminal={ew_term:.4f} mdd={ew_mdd:.4f} weeks={len(weeks)}")
def simulate(cand,prep_,seed,entry_days,n=NSIM,weekly=False,yearly=False):
    rng=np.random.default_rng(seed); free=np.full(n,s0,dtype=int)
    logterm=np.zeros((n,3)); eq=np.ones((n,3)); peak=np.ones((n,3)); mdd=np.zeros((n,3))
    ntr=np.zeros(n,dtype=int)
    wk=np.zeros((n,len(weeks))) if weekly else None
    yr_log=np.zeros((n,6)) if yearly else None; yr_ntr=np.zeros((n,6),dtype=int) if yearly else None
    yr_wk=np.zeros((n,6,len(weeks)),dtype=bool) if yearly else None
    for en in entry_days:
        idx=cand.get(en,[])
        if len(idx)==0: continue
        x,r,f,ok=prep_[en]; j=rng.integers(len(idx),size=n)
        active=(en>=free)&ok[j]
        if not active.any(): continue
        free=np.where(active,x[j]+1,free); rec=active&(f[j]>0)
        if rec.any():
            fac=np.where(rec[:,None],1+f[j][:,None]*(r[j][:,None]-COSTS[None,:]),1.0)
            logterm+=np.log(fac); eq*=fac; peak=np.maximum(peak,eq); mdd=np.minimum(mdd,eq/peak-1); ntr+=rec
            if weekly: wk[:,wk_idx[wk_key[en]]]+=np.log(fac[:,1])
            if yearly:
                yi=yrs[en]-2021; yr_log[:,yi]+=np.log(fac[:,1]); yr_ntr[:,yi]+=rec
                yr_wk[rec,yi,wk_idx[wk_key[en]]]=True
    return dict(term=np.exp(logterm),mdd=mdd,ntr=ntr,wk=wk,yr=np.exp(yr_log) if yearly else None,
                yr_ntr=yr_ntr,yr_wk=yr_wk.sum(axis=2) if yearly else None)
def q3(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
all_days=sorted(sig); res={}
for arm,seed in (("baseline",376001),("A",376002),("B",376003)):
    res[arm]=simulate(CAND[arm],PREP[arm],seed,all_days,weekly=True,yearly=True); o=res[arm]
    print(f"ARM {arm} ntr med={np.median(o['ntr']):.0f} p10={np.percentile(o['ntr'],10):.0f} p90={np.percentile(o['ntr'],90):.0f}")
    for ci in range(3):
        print(f"ARM {arm} cost={CLAB[ci]} FIN {q3(o['term'][:,ci])} share>1={np.mean(o['term'][:,ci]>1):.4f} share>2={np.mean(o['term'][:,ci]>2):.4f} MDDmed={np.median(o['mdd'][:,ci]):.4f} MDDp10={np.percentile(o['mdd'][:,ci],10):.4f}")
print(f"FILLED_WEEKS_TOTAL med={np.median(res['baseline']['yr_wk'].sum(axis=1)):.0f} signal_weeks_total={len(set(wk_key[t] for t in all_days))}")
print(f"ANCHOR task_median~3.66 / 359-280 cited 3.7182@0.5%; this_run_baseline_med05={np.median(res['baseline']['term'][:,1]):.4f} (seed/draws differ)")
for arm in ("A","B"):
    b=np.median(res['baseline']['term'][:,1]); rr=res[arm]['term'][:,1]
    print(f"RANDOM {arm} cost=0.5% W4med={b:.4f} pctile={100*np.mean(rr<b):.2f} n_ge={int((rr>=b).sum())}/{NSIM}")
# segments independent
for lab,yset in (("2021-23",{2021,2022,2023}),("2024-26",{2024,2025,2026})):
    ed=[t for t in all_days if yrs[t] in yset]
    o=simulate(sig,PREP['baseline'],376050+len(lab),ed)
    print(f"SEGMENT {lab} independent signal_days={len(ed)} signals={sum(len(sig[t]) for t in ed)} ntr_med={np.median(o['ntr']):.0f} "+" ".join(f"fin{CLAB[ci]} {q3(o['term'][:,ci])}" for ci in range(3))+f" MDDmed05={np.median(o['mdd'][:,1]):.4f}")
    for arm in ("A","B"):
        oo=simulate(CAND[arm],PREP[arm],376060+len(lab)+(0 if arm=='A' else 1),ed)
        print(f"SEGMENT {lab} random{arm} fin05 {q3(oo['term'][:,1])} W4med_pctile={100*np.mean(oo['term'][:,1]<np.median(o['term'][:,1])):.1f}")
# YEARLY core
print("YEARLY_HEADER year signals signal_days signal_weeks filled_med filled_p10 filled_p90 filled_weeks_med | INDEP_restart fin025/05/1 med(p10,p90) MDDmed05 share>1_05 | CONTINUOUS factor05 med(p10,p90) | verdict")
year_rows={}
for y in range(2021,2027):
    ed=[t for t in all_days if yrs[t]==y]; yi=y-2021
    ns=sum(len(sig[t]) for t in ed); sw=len(set(wk_key[t] for t in ed))
    indep=simulate(sig,PREP['baseline'],376100+y,ed)
    cont=res['baseline']['yr'][:,yi]; fn=res['baseline']['yr_ntr'][:,yi]; fw=res['baseline']['yr_wk'][:,yi]
    # note filled in continuous run; indep filled may differ slightly at year boundary
    verdict="SCARCE" if np.median(fn)<15 else ("THIN" if np.median(fn)<25 else "NORMAL")
    year_rows[y]=dict(ns=ns,sd=len(ed),sw=sw,fn=float(np.median(fn)),verdict=verdict,indep=indep,cont=cont)
    print(f"YEARLY {y}{' (partial,entry<2026-11-30)' if y==2026 else ''} signals={ns} signal_days={len(ed)} signal_weeks={sw} "
          f"filled_cont_med={np.median(fn):.0f} p10={np.percentile(fn,10):.0f} p90={np.percentile(fn,90):.0f} filled_weeks_med={np.median(fw):.0f} filled_indep_med={np.median(indep['ntr']):.0f} | "
          f"INDEP "+" ".join(f"fin{CLAB[ci]} {q3(indep['term'][:,ci])}" for ci in range(3))+
          f" MDDmed05={np.median(indep['mdd'][:,1]):.4f} share>1_05={np.mean(indep['term'][:,1]>1):.3f} | "
          f"CONT factor05 {q3(cont)} share>1={np.mean(cont>1):.3f} | verdict={verdict}")
    # yearly random B continuous percentile for context
    rb=res['B']['yr'][:,yi]
    print(f"YEARLY {y} randomB_cont_factor05 med={np.median(rb):.4f} W4contmed_pctile={100*np.mean(rb<np.median(cont)):.1f}")
scarce=[y for y,r in year_rows.items() if r['verdict']=='SCARCE']; thin=[y for y,r in year_rows.items() if r['verdict']=='THIN']
print(f"SCARCITY scarce_years={scarce} thin_years={thin} criterion=filled_cont_median<15")
# product check: continuous factors multiply to full terminal (per draw)
prod=np.prod(res['baseline']['yr'],axis=1)
print(f"CHECK prod_cont_year_factors_vs_full_term05 max_abs_log_diff={np.max(np.abs(np.log(prod)-np.log(res['baseline']['term'][:,1]))):.2e}")
# weekly t
for arm in ("baseline","A","B"):
    diff=res[arm]['wk']-ew_wk[None,:]; ts=diff.mean(1)/(diff.std(1,ddof=1)/math.sqrt(len(weeks)))
    mi=int(np.argsort(res[arm]['term'][:,1])[NSIM//2]); tt,pp=stats.ttest_1samp(diff[mi],0)
    print(f"WEEKLY {arm} vs EW weeks={len(weeks)} per-draw t med={np.median(ts):.2f} p10={np.percentile(ts,10):.2f} p90={np.percentile(ts,90):.2f} median_draw t={tt:.2f} p={pp:.4f} mean_diff={diff[mi].mean():.5f}")
for arm in ("A","B"):
    bi=int(np.argsort(res['baseline']['term'][:,1])[NSIM//2]); ri=int(np.argsort(res[arm]['term'][:,1])[NSIM//2])
    dd_=res['baseline']['wk'][bi]-res[arm]['wk'][ri]; tt,pp=stats.ttest_1samp(dd_,0)
    print(f"WEEKLY W4med_minus_random{arm}med t={tt:.2f} p={pp:.4f} mean_diff={dd_.mean():.5f}")
# event layer + best/worst 10
ev=[]
for en,idx in sig.items():
    x,r,f,ok=PREP['baseline'][en]
    for k,i in enumerate(idx):
        if ok[k]: ev.append((days[en],syms[i],float(r[k]),days[x[k]]))
evr=np.array([e[2] for e in ev])
print(f"EVENT n={len(ev)} mean={evr.mean():.4f} median={np.median(evr):.4f} win={np.mean(evr>0):.3f} t={evr.mean()/(evr.std(ddof=1)/math.sqrt(len(evr))):.2f} net05_mean={evr.mean()-0.005:.4f}")
for lab,sel in (("BEST10",sorted(ev,key=lambda e:-e[2])[:10]),("WORST10",sorted(ev,key=lambda e:e[2])[:10])):
    for e in sel: print(f"{lab} entry={e[0]} sym={e[1]} gross={e[2]:+.4f} net05={e[2]-0.005:+.4f} exit={e[3]}")
# per-year event stats
for y in range(2021,2027):
    v=np.array([e[2] for e in ev if e[0].startswith(str(y))])
    if len(v): print(f"EVENT_YEAR {y} n={len(v)} mean={v.mean():+.4f} median={np.median(v):+.4f} win={np.mean(v>0):.3f}")
# variants >=5
variants=[("rp60<=0.3",dict(rp_max=0.3)),("rp60<=0.7",dict(rp_max=0.7)),("no_rp60",dict(rp_max=None)),
 ("band0.95-0.97",dict(band=(0.95,0.97))),("band0.96-0.98",dict(band=(0.96,0.98))),
 ("allow_prev2_LU",dict(no_prev2=False)),("exit_en+2",dict(exit_lag=2)),("exit_en+3",dict(exit_lag=3))]
for vi,(lab,kw) in enumerate(variants):
    lag=kw.pop("exit_lag",1); vs=build(**kw); vp=prep(vs,exit_lag=lag)
    o=simulate(vs,vp,376200+vi,sorted(vs),n=NVAR)
    per_yr={y:sum(len(vs[t]) for t in vs if yrs[t]==y) for y in range(2021,2027)}
    print(f"VARIANT {lab} signals={sum(len(v) for v in vs.values())} days={len(vs)} signals_by_year={per_yr} ntr_med={np.median(o['ntr']):.0f} fin05 {q3(o['term'][:,1])} MDDmed05={np.median(o['mdd'][:,1]):.4f}")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE rule chosen on full sample -> yearly/segment splits are NOT true rolling OOS; auction fill/slippage 未核实; 2026 partial; overlapping candidates same day not independent. Paper only.")
