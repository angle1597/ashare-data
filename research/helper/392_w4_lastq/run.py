#!/usr/bin/env python3
"""392: W4 2026 single-year decay attribution: monthly + market-regime split.
W4 (359/376 def): t-1 limit-up(>=9.5%), t-2 no LU, rp60<=0.5, main board,
PIT non-ST at t-1, prev close>=3, entry t open in [0.96,0.97]x prev close,
exit close en+1 (defer missing/limit-down), single stock 10000 yuan,
100-share lot, sequential free=exit+1, random pick among same-day candidates.
Increment vs 376 (yearly): 2026 monthly signals/filled/event-mean/contribution;
regime split PIT at entry: (i) main-board equal-weight return on t-1 (proxy,
no index series in panel - stated), buckets <0 / 0..1% / >1%;
(ii) main-board total amount (bs amt) on t-1, percentile vs trailing 250
trading days strictly before t-1, terciles. 2021-25 vs 2026 same calibre.
Oaxaca-Blinder: mean diff = composition (share shift x base bucket mean)
+ within (2026 share x bucket mean change), per dimension and joint 3x3.
CIs: t-CI for event means; cluster bootstrap by signal day for period diff.
Diagnostics (counted, no selection): env alt definitions. Paper only."""
import os, hashlib, math, time
from datetime import date
import numpy as np, pandas as pd
from scipy import stats
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
NSIM=int(os.environ.get("NSIM","5000")); COSTS=np.array([0.0025,0.005,0.01]); CLAB=["0.25%","0.5%","1%"]
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print(f"MANIFEST nsim={NSIM} trials=1 main rule + 4 env-definition diagnostics (no selection) seeds main=392001 randB=392003 boot=392010")
print("ENV_PREDEFINED ew_prev(t-1 main EW ret) buckets <0/0-1%/>1%; amt_pctile(t-1 main total amt vs trailing250d excl current) terciles; both PIT known before t open. No index series in panel -> EW proxy, stated.")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); AMT=bs["amt"].astype(float); T,N=C.shape; di={x:i for i,x in enumerate(days)}
yrs=np.array([int(x[:4]) for x in days]); mos=np.array([int(x[5:7]) for x in days])
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} delisted_kept=panel_as_given")
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
s0=di["2021-01-04"]; e0=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0-1]} (t<2026-11-30 as 359/376) trading_days={e0-s0}")
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy(); L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
# EW bench / regime series (376 def)
elig=np.zeros_like(valid); elig[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig.sum(axis=1); ew_r=np.where(cnt>0,np.where(elig,R,0).sum(axis=1)/np.maximum(cnt,1),0.0); ew_r[0]=0
amt_tot=np.nansum(np.where(main[None,:]&np.isfinite(AMT),AMT,0.0),axis=1)
def amt_pctile(win):
    pct=np.full(T,np.nan)
    for t in range(T):
        lo=max(0,t-win); hist=amt_tot[lo:t]
        if len(hist)>=60: pct[t]=100.0*np.mean(hist<amt_tot[t])
    return pct
pct250=amt_pctile(250); pct120=amt_pctile(120)
ew20=np.full(T,np.nan)
for t in range(T):
    if t>=20: ew20[t]=np.prod(1+ew_r[t-19:t+1])-1
def ew_bucket(v): return 0 if v<0 else (1 if v<=0.01 else 2)
def pct_bucket(v): return 0 if v<100/3 else (1 if v<200/3 else 2)
stages=dict.fromkeys(["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band_9697"],0)
sig={}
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
print("FUNNEL "+" ".join(f"{k}={v}" for k,v in stages.items())+f" signal_days={len(sig)}")
poolB={}
for t in sorted(sig):
    bp=np.where(main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(O[t]))[0]
    gap=O[t,bp]/Cf[t-1,bp]-1; band=bp[(gap>=-0.04)&(gap<=-0.03)]; sset=set(sig[t].tolist())
    poolB[t]=np.array([i for i in band if i not in sset],dtype=int)
def prep(cand_by_day):
    out={}
    for en,idx in cand_by_day.items():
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
PREP={"baseline":prep(sig),"B":prep(poolB)}; CAND={"baseline":sig,"B":poolB}
for lab in PREP:
    tot=sum(len(v[0]) for v in PREP[lab].values()); inv=sum(int((~v[3]).sum()) for v in PREP[lab].values()); f0=sum(int((v[2]<=0).sum()) for v in PREP[lab].values())
    print(f"PREP {lab}: cand_entries={tot} no_valid_exit={inv} lot_f0={f0}")
wk_key={}
for t in range(s0,e0+1):
    y,m,dd=map(int,days[t].split("-")); wk_key[t]=date(y,m,dd).isocalendar()[:2]
weeks=sorted(set(wk_key.values())); wk_idx={k:i for i,k in enumerate(weeks)}
ew_wk=np.zeros(len(weeks))
for t in range(s0,e0+1): ew_wk[wk_idx[wk_key[t]]]+=math.log1p(ew_r[t])
ew_term=float(np.prod(1+ew_r[s0:e0+1])); ew_eq=np.cumprod(1+ew_r[s0:e0+1]); ew_mdd=float((ew_eq/np.maximum.accumulate(ew_eq)-1).min())
print(f"BENCH EW terminal={ew_term:.4f} mdd={ew_mdd:.4f} weeks={len(weeks)}")
# event layer with regime tags
ev=[]  # (t, sym, gross, exit_t)
for en,idx in sig.items():
    x,r,f,ok=PREP["baseline"][en]
    for k,i in enumerate(idx):
        if ok[k]: ev.append((en,syms[i],float(r[k]),int(x[k])))
def tags(t,mode="main"):
    if mode=="main": return ew_bucket(ew_r[t-1]), pct_bucket(pct250[t-1])
    if mode=="ew20": return (0 if ew20[t-1]<0 else 1), pct_bucket(pct250[t-1])
    if mode=="amt120": return ew_bucket(ew_r[t-1]), pct_bucket(pct120[t-1])
    if mode=="contemp": return ew_bucket(ew_r[t]), pct_bucket(pct250[t])  # non-PIT diagnostic
    if mode=="ew_hold": return ew_bucket(ew_r[t]+ew_r[t+1] if t+1<T else ew_r[t]), pct_bucket(pct250[t-1])
def simulate(cand,prep_,seed,entry_days,n=NSIM,weekly=False,buckets=False):
    rng=np.random.default_rng(seed); free=np.full(n,s0,dtype=int)
    logterm=np.zeros((n,3)); eq=np.ones((n,3)); peak=np.ones((n,3)); mdd=np.zeros((n,3)); ntr=np.zeros(n,dtype=int)
    wk=np.zeros((n,len(weeks))) if weekly else None
    # buckets: period(0=21-25,1=2026) x dim(0=ew,1=amt) x 3 ; monthly 2026 log/ntr
    bk_log=np.zeros((n,2,2,3)) if buckets else None; bk_n=np.zeros((n,2,2,3),dtype=int) if buckets else None
    mo_log=np.zeros((n,12)) if buckets else None; mo_n=np.zeros((n,12),dtype=int) if buckets else None
    yr_log=np.zeros((n,6)) if buckets else None; yr_n=np.zeros((n,6),dtype=int) if buckets else None
    for en in entry_days:
        idx=cand.get(en,[])
        if len(idx)==0: continue
        x,r,f,ok=prep_[en]; j=rng.integers(len(idx),size=n)
        active=(en>=free)&ok[j]
        if not active.any(): continue
        free=np.where(active,x[j]+1,free); rec=active&(f[j]>0)
        if rec.any():
            fac=np.where(rec[:,None],1+f[j][:,None]*(r[j][:,None]-COSTS[None,:]),1.0)
            lf=np.log(fac[:,1]); logterm+=np.log(fac); eq*=fac; peak=np.maximum(peak,eq); mdd=np.minimum(mdd,eq/peak-1); ntr+=rec
            if weekly: wk[:,wk_idx[wk_key[en]]]+=lf
            if buckets:
                per=1 if yrs[en]==2026 else 0; eb,pb=tags(en)
                bk_log[rec,per,0,eb]+=lf[rec]; bk_n[rec,per,0,eb]+=1
                bk_log[rec,per,1,pb]+=lf[rec]; bk_n[rec,per,1,pb]+=1
                yr_log[rec,yrs[en]-2021]+=lf[rec]; yr_n[rec,yrs[en]-2021]+=1
                if per==1: mo_log[rec,mos[en]-1]+=lf[rec]; mo_n[rec,mos[en]-1]+=1
    return dict(term=np.exp(logterm),mdd=mdd,ntr=ntr,wk=wk,bk_log=bk_log,bk_n=bk_n,mo_log=mo_log,mo_n=mo_n,yr_log=yr_log,yr_n=yr_n)
def q3(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
all_days=sorted(sig)
res=simulate(sig,PREP["baseline"],392001,all_days,weekly=True,buckets=True)
resB=simulate(poolB,PREP["B"],392003,all_days,weekly=True)
for lab,o in (("baseline",res),("B",resB)):
    print(f"ARM {lab} ntr med={np.median(o['ntr']):.0f} p10={np.percentile(o['ntr'],10):.0f} p90={np.percentile(o['ntr'],90):.0f}")
    for ci in range(3):
        print(f"ARM {lab} cost={CLAB[ci]} FIN {q3(o['term'][:,ci])} share>1={np.mean(o['term'][:,ci]>1):.4f} MDDmed={np.median(o['mdd'][:,ci]):.4f}")
print(f"ANCHOR 376: 2026 signals=85 filled_med=44 year_factor_med=0.9183; this_run signals2026={sum(len(sig[t]) for t in sig if yrs[t]==2026)} filled2026_med={np.median(res['yr_n'][:,5]):.0f} factor2026_med={np.median(np.exp(res['yr_log'][:,5])):.4f} (seed differs)")
for lab,yset in (("2021-23",{2021,2022,2023}),("2024-26",{2024,2025,2026}),("2021-25",{2021,2022,2023,2024,2025}),("2026",{2026})):
    ed=[t for t in all_days if yrs[t] in yset]
    o=simulate(sig,PREP["baseline"],392050+len(ed),ed)
    print(f"SEGMENT {lab} independent signals={sum(len(sig[t]) for t in ed)} days={len(ed)} ntr_med={np.median(o['ntr']):.0f} "+" ".join(f"fin{CLAB[ci]} {q3(o['term'][:,ci])}" for ci in range(3))+f" MDDmed05={np.median(o['mdd'][:,1]):.4f} share>1_05={np.mean(o['term'][:,1]>1):.3f}")
diff=res['wk']-ew_wk[None,:]; ts=diff.mean(1)/(diff.std(1,ddof=1)/math.sqrt(len(weeks)))
mi=int(np.argsort(res['term'][:,1])[NSIM//2]); tt,pp=stats.ttest_1samp(diff[mi],0)
print(f"WEEKLY baseline vs EW weeks={len(weeks)} per-draw t med={np.median(ts):.2f} p10={np.percentile(ts,10):.2f} p90={np.percentile(ts,90):.2f} median_draw t={tt:.2f} p={pp:.4f}")
b=np.median(res['term'][:,1]); print(f"RANDOM B cost=0.5% W4med={b:.4f} pctile={100*np.mean(resB['term'][:,1]<b):.2f} n_ge={int((resB['term'][:,1]>=b).sum())}/{NSIM}")
# ---- event stats helpers
def evstat(v):
    v=np.asarray(v,float); n=len(v)
    if n==0: return "n=0"
    m=v.mean(); sd=v.std(ddof=1) if n>1 else 0.0; se=sd/math.sqrt(n) if n>1 else float('nan')
    crit=stats.t.ppf(0.975,n-1) if n>1 else float('nan')
    return f"n={n} mean={m:+.4f} net05={m-0.005:+.4f} med={np.median(v):+.4f} win={np.mean(v>0):.3f} sd={sd:.4f} CI95=[{m-crit*se:+.4f},{m+crit*se:+.4f}]"
evr=np.array([e[2] for e in ev])
print(f"EVENT_ALL {evstat(evr)}")
for y in range(2021,2027):
    v=[e[2] for e in ev if yrs[e[0]]==y]; print(f"EVENT_YEAR {y} {evstat(v)} signals={len(v)}")
# ---- 2026 monthly
print("MONTHLY2026_HEADER month signals signal_days filled_med factor_med(p10,p90) log_contrib_med share_of_2026_log_med event_mean net05 win CI95 ew_month_ret amt_pctile_med_on_sigdays")
yr26_log_med=np.median(res['yr_log'][:,5])
for m in range(1,13):
    ed=[t for t in all_days if yrs[t]==2026 and mos[t]==m]
    v=np.array([e[2] for e in ev if yrs[e[0]]==2026 and mos[e[0]]==m])
    mdays=[t for t in range(s0,e0) if yrs[t]==2026 and mos[t]==m]
    ew_m=float(np.prod(1+ew_r[mdays])-1) if mdays else float('nan')
    fac=np.exp(res['mo_log'][:,m-1])
    share=np.median(res['mo_log'][:,m-1])/yr26_log_med if yr26_log_med!=0 else float('nan')
    pct_med=float(np.median([pct250[t-1] for t in ed])) if ed else float('nan')
    print(f"MONTHLY2026 2026-{m:02d} signals={len(v)} signal_days={len(ed)} filled_med={np.median(res['mo_n'][:,m-1]):.0f} factor {q3(fac)} log_med={np.median(res['mo_log'][:,m-1]):+.4f} share2026log={share:+.3f} event[{evstat(v)}] ew_month={ew_m:+.4f} amt_pctile_med={pct_med:.1f}")
# monthly 2021-25 pooled by calendar month for contrast (event only)
for m in range(1,13):
    v=[e[2] for e in ev if yrs[e[0]]<2026 and mos[e[0]]==m]
    print(f"MONTHLY_POOL2125 m={m:02d} {evstat(v)}")
# ---- regime split + Oaxaca
def regime(mode="main",nb=(3,3)):
    print(f"REGIME mode={mode}")
    out={}
    for dim in range(2):
        lab=["ew_prev","amt_pctile"][dim] if mode=="main" else f"dim{dim}"
        rows={}
        for per,cond in ((0,lambda y:y<2026),(1,lambda y:y==2026)):
            tot=sum(1 for e in ev if cond(yrs[e[0]]))
            for bk in range(nb[dim]):
                v=np.array([e[2] for e in ev if cond(yrs[e[0]]) and tags(e[0],mode)[dim]==bk])
                rows[(per,bk)]=(len(v),len(v)/tot if tot else 0,v.mean() if len(v) else np.nan)
                print(f"REGIME {mode} {lab} period={'2021-25' if per==0 else '2026'} bucket={bk} share={len(v)/tot if tot else 0:.3f} {evstat(v)}")
        # Oaxaca on gross means
        comp=sum((rows[(1,bk)][1]-rows[(0,bk)][1])*(rows[(0,bk)][2] if np.isfinite(rows[(0,bk)][2]) else 0) for bk in range(nb[dim]))
        within=sum(rows[(1,bk)][1]*((rows[(1,bk)][2] if np.isfinite(rows[(1,bk)][2]) else 0)-(rows[(0,bk)][2] if np.isfinite(rows[(0,bk)][2]) else 0)) for bk in range(nb[dim]))
        m0=np.mean([e[2] for e in ev if yrs[e[0]]<2026]); m1=np.mean([e[2] for e in ev if yrs[e[0]]==2026])
        print(f"OAXACA {mode} {lab} mean2125={m0:+.4f} mean2026={m1:+.4f} diff={m1-m0:+.4f} composition={comp:+.4f} within={within:+.4f} sum_check={comp+within:+.4f}")
        out[dim]=(comp,within,m1-m0)
    return out
regime("main")
# joint 3x3
print("JOINT 3x3 ew x amt")
for per,cond in ((0,lambda y:y<2026),(1,lambda y:y==2026)):
    tot=sum(1 for e in ev if cond(yrs[e[0]]))
    for eb in range(3):
        for pb in range(3):
            v=[e[2] for e in ev if cond(yrs[e[0]]) and tags(e[0])==(eb,pb)]
            print(f"JOINT period={'2021-25' if per==0 else '2026'} ew={eb} amt={pb} share={len(v)/tot:.3f} {evstat(v)}")
def oaxaca_joint():
    rows={}
    for per,cond in ((0,lambda y:y<2026),(1,lambda y:y==2026)):
        tot=sum(1 for e in ev if cond(yrs[e[0]]))
        for eb in range(3):
            for pb in range(3):
                v=np.array([e[2] for e in ev if cond(yrs[e[0]]) and tags(e[0])==(eb,pb)])
                rows[(per,eb,pb)]=(len(v)/tot, v.mean() if len(v) else 0.0)
    comp=sum((rows[(1,e,p)][0]-rows[(0,e,p)][0])*rows[(0,e,p)][1] for e in range(3) for p in range(3))
    within=sum(rows[(1,e,p)][0]*(rows[(1,e,p)][1]-rows[(0,e,p)][1]) for e in range(3) for p in range(3))
    print(f"OAXACA joint composition={comp:+.4f} within={within:+.4f} total={comp+within:+.4f}")
oaxaca_joint()
# filled-trade bucket contributions (sequential sim, 0.5%)
for dim,lab in enumerate(["ew_prev","amt_pctile"]):
    for per in range(2):
        for bk in range(3):
            print(f"FILLED_BUCKET {lab} period={'2021-25' if per==0 else '2026'} bucket={bk} filled_med={np.median(res['bk_n'][:,per,dim,bk]):.0f} log_med={np.median(res['bk_log'][:,per,dim,bk]):+.4f} factor_med={np.median(np.exp(res['bk_log'][:,per,dim,bk])):.4f}")
# regime context: distribution of env on all trading days vs signal days, by period
for per,cond in ((0,lambda y:y<2026),(1,lambda y:y==2026)):
    td=[t for t in range(s0,e0) if cond(yrs[t])]
    for dim,lab in enumerate(["ew_prev","amt_pctile"]):
        sh=[np.mean([tags(t)[dim]==bk for t in td]) for bk in range(3)]
        print(f"ENV_ALLDAYS period={'2021-25' if per==0 else '2026'} {lab} shares={[round(float(x),3) for x in sh]} ew_ret_cum={float(np.prod(1+ew_r[td])-1):+.4f} amt_pctile_med={float(np.median(pct250[[t-1 for t in td]])):.1f}")
# cluster bootstrap by signal day: diff of event means 2026 vs 2021-25, and within/composition for ew dim
rng=np.random.default_rng(392010); NB=2000
days_by_per={per:sorted(set(e[0] for e in ev if (yrs[e[0]]==2026)==bool(per))) for per in range(2)}
ev_by_day={t:[e[2] for e in ev if e[0]==t] for t in set(e[0] for e in ev)}
diffs=[]; comps=[]; withins=[]
for _ in range(NB):
    samp={}
    for per in range(2):
        pick=rng.choice(days_by_per[per],size=len(days_by_per[per]),replace=True)
        samp[per]=[(t,v) for t in pick for v in ev_by_day[t]]
    m0=np.mean([v for _,v in samp[0]]); m1=np.mean([v for _,v in samp[1]]); diffs.append(m1-m0)
    rows={}
    for per in range(2):
        tot=len(samp[per])
        for bk in range(3):
            v=[x for t,x in samp[per] if tags(t)[0]==bk]
            rows[(per,bk)]=(len(v)/tot, np.mean(v) if v else 0.0)
    comps.append(sum((rows[(1,b)][0]-rows[(0,b)][0])*rows[(0,b)][1] for b in range(3)))
    withins.append(sum(rows[(1,b)][0]*(rows[(1,b)][1]-rows[(0,b)][1]) for b in range(3)))
for lab,arr in (("diff_mean2026-2125",diffs),("ew_composition",comps),("ew_within",withins)):
    a=np.array(arr); print(f"BOOT_CLUSTERDAY {lab} med={np.median(a):+.4f} CI95=[{np.percentile(a,2.5):+.4f},{np.percentile(a,97.5):+.4f}] share>0={np.mean(a>0):.3f} nboot={NB}")
# Welch t for diff
v0=np.array([e[2] for e in ev if yrs[e[0]]<2026]); v1=np.array([e[2] for e in ev if yrs[e[0]]==2026])
tt,pp=stats.ttest_ind(v1,v0,equal_var=False)
print(f"WELCH mean2026-mean2125={v1.mean()-v0.mean():+.4f} t={tt:.2f} p={pp:.4f} n2125={len(v0)} n2026={len(v1)}")
# diagnostics: alt env definitions (Oaxaca only)
for mode,nb in (("ew20",(2,3)),("amt120",(3,3)),("contemp",(3,3)),("ew_hold",(3,3))):
    regime(mode,nb=nb)
# best/worst 2026
ev26=sorted([e for e in ev if yrs[e[0]]==2026],key=lambda e:-e[2])
for lab,sel in (("BEST10_2026",ev26[:10]),("WORST10_2026",ev26[-10:][::-1])):
    for e in sel: print(f"{lab} entry={days[e[0]]} sym={e[1]} gross={e[2]:+.4f} exit={days[e[3]]} ew_prev={ew_r[e[0]-1]:+.4f} amt_pctile={pct250[e[0]-1]:.1f}")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE rule chosen on full sample -> 2026 split NOT true OOS; EW is proxy (no index in panel); amt=main-board total from bs amt, not whole-market incl ChiNext/STAR (未核实 whole-market); auction fill/slippage 未核实; same-day candidates not independent (cluster boot used). Paper only.")
