#!/usr/bin/env python3
"""417: W4 near-end decay attribution: 2026 monthly vs main-board EW,
limit-up count, open-band volume; structural break vs noise.
W4 (359/376/392 def): t-1 limit-up(>=9.5%), t-2 no LU, rp60<=0.5, main board,
PIT non-ST at t-1, prev close>=3, entry t open in [0.96,0.97]x prev close,
exit close en+1 (defer missing/limit-down), 10000 yuan, 100-share lot,
sequential free=exit+1, random pick among same-day candidates.
Increment vs 392 (monthly+EW/amount regime): (i) t-1 main-board limit-up
count (PIT) monthly/period/tercile-Oaxaca; (ii) open-band volume: candidate
t-1 volume ratio V[t-1]/median V[t-21..t-2] (PIT) and entry-day V[t]/median
V[t-20..t-1] (full-day, NOT known at open -> diagnostic only, labelled);
(iii) noise tests: rolling 85-consecutive-event windows fully inside
2021-25 (placebo distribution for a 2026-sized block), cluster bootstrap by
signal day, Welch; half-year event means. No rule selection. Paper only."""
import os, hashlib, math, time
from datetime import date
import numpy as np, pandas as pd
from scipy import stats
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
NSIM=int(os.environ.get("NSIM","5000")); COSTS=np.array([0.0025,0.005,0.01]); CLAB=["0.25%","0.5%","1%"]
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print(f"MANIFEST nsim={NSIM} trials=1 main rule + 3 attribution dims (LUcount/volPIT/volDiag, no selection) seeds main=417001 randB=417003 boot=417010 load=allow_pickle=False")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); AMT=bs["amt"].astype(float); T,N=C.shape; di={x:i for i,x in enumerate(days)}
yrs=np.array([int(x[:4]) for x in days]); mos=np.array([int(x[5:7]) for x in days])
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
s0=di["2021-01-04"]; e0=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0-1]} trading_days={e0-s0}")
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy(); L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
elig=np.zeros_like(valid); elig[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig.sum(axis=1); ew_r=np.where(cnt>0,np.where(elig,R,0).sum(axis=1)/np.maximum(cnt,1),0.0); ew_r[0]=0
lu_cnt_main=(LU&main[None,:]).sum(axis=1)          # per day, main board
lu_cnt_all=LU.sum(axis=1)
# volume medians: trailing20 ending t-2 (for t-1 ratio) and ending t-1 (for entry ratio)
Vmed=pd.DataFrame(V).rolling(20,min_periods=10).median().to_numpy()
stages=dict.fromkeys(["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band_9697"],0)
sig={}; pool_cnt={}   # rp60 pool size per day (band population denominator)
for t in range(max(2,s0),e0):
    a=LU[t-1]; stages["lu_prev"]+=int(a.sum())
    a=a&~LU[t-2]; stages["no_lu_prev2"]+=int(a.sum())
    a=a&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3); stages["main_valid_nonST_price3"]+=int(a.sum())
    a=a&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5); stages["rp60_le05"]+=int(a.sum())
    cand=np.where(a)[0]; pool_cnt[t]=len(cand)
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
PREP={"baseline":prep(sig),"B":prep(poolB)}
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
# event layer with attribution tags
ev=[]  # dict rows
for en,idx in sig.items():
    x,r,f,ok=PREP["baseline"][en]
    for k,i in enumerate(idx):
        if not ok[k]: continue
        with np.errstate(invalid="ignore",divide="ignore"):
            vol_pit=V[en-1,i]/Vmed[en-2,i] if en>=2 else np.nan      # t-1 vol vs prior20 (excl t-1)
            vol_diag=V[en,i]/Vmed[en-1,i]                            # entry full-day vol (NOT PIT)
        ev.append(dict(t=en,sym=syms[i],r=float(r[k]),x=int(x[k]),
                       lu_prev=int(lu_cnt_main[en-1]),lu_prev_all=int(lu_cnt_all[en-1]),
                       vol_pit=float(vol_pit),vol_diag=float(vol_diag),
                       gap=float(O[en,i]/Cf[en-1,i]-1),rp=float(rp60[en-1,i]),
                       ew_prev=float(ew_r[en-1])))
ev.sort(key=lambda e:(e["t"],e["sym"]))
def simulate(cand,prep_,seed,entry_days,n=NSIM,weekly=False,monthly26=False):
    rng=np.random.default_rng(seed); free=np.full(n,s0,dtype=int)
    logterm=np.zeros((n,3)); eq=np.ones((n,3)); peak=np.ones((n,3)); mdd=np.zeros((n,3)); ntr=np.zeros(n,dtype=int)
    wk=np.zeros((n,len(weeks))) if weekly else None
    mo_log=np.zeros((n,12)) if monthly26 else None; mo_n=np.zeros((n,12),dtype=int) if monthly26 else None
    yr_log=np.zeros((n,6)) if monthly26 else None; yr_n=np.zeros((n,6),dtype=int) if monthly26 else None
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
            if monthly26:
                yr_log[rec,yrs[en]-2021]+=np.log(fac[rec,1]); yr_n[rec,yrs[en]-2021]+=1
                if yrs[en]==2026: mo_log[rec,mos[en]-1]+=np.log(fac[rec,1]); mo_n[rec,mos[en]-1]+=1
    return dict(term=np.exp(logterm),mdd=mdd,ntr=ntr,wk=wk,mo_log=mo_log,mo_n=mo_n,yr_log=yr_log,yr_n=yr_n)
def q3(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
all_days=sorted(sig)
res=simulate(sig,PREP["baseline"],417001,all_days,weekly=True,monthly26=True)
resB=simulate(poolB,PREP["B"],417003,all_days,weekly=True)
for lab,o in (("baseline",res),("B",resB)):
    print(f"ARM {lab} ntr med={np.median(o['ntr']):.0f} p10={np.percentile(o['ntr'],10):.0f} p90={np.percentile(o['ntr'],90):.0f}")
    for ci in range(3):
        print(f"ARM {lab} cost={CLAB[ci]} FIN {q3(o['term'][:,ci])} share>1={np.mean(o['term'][:,ci]>1):.4f} MDDmed={np.median(o['mdd'][:,ci]):.4f}")
print(f"ANCHOR 392: fin05_med=3.6699 signals2026=85 filled2026_med=44 factor2026_cont_med=0.9206 event2026_mean=+0.0009; this_run fin05_med={np.median(res['term'][:,1]):.4f} signals2026={sum(len(sig[t]) for t in sig if yrs[t]==2026)} filled2026_med={np.median(res['yr_n'][:,5]):.0f} factor2026_cont_med={np.median(np.exp(res['yr_log'][:,5])):.4f}")
for lab,yset in (("2021-23",{2021,2022,2023}),("2024-26",{2024,2025,2026}),("2021-25",{2021,2022,2023,2024,2025}),("2026",{2026})):
    ed=[t for t in all_days if yrs[t] in yset]
    o=simulate(sig,PREP["baseline"],417050+len(ed),ed)
    print(f"SEGMENT {lab} independent signals={sum(len(sig[t]) for t in ed)} days={len(ed)} ntr_med={np.median(o['ntr']):.0f} "+" ".join(f"fin{CLAB[ci]} {q3(o['term'][:,ci])}" for ci in range(3))+f" MDDmed05={np.median(o['mdd'][:,1]):.4f} share>1_05={np.mean(o['term'][:,1]>1):.3f}")
diff=res['wk']-ew_wk[None,:]; ts=diff.mean(1)/(diff.std(1,ddof=1)/math.sqrt(len(weeks)))
mi=int(np.argsort(res['term'][:,1])[NSIM//2]); tt,pp=stats.ttest_1samp(diff[mi],0)
print(f"WEEKLY baseline vs EW weeks={len(weeks)} per-draw t med={np.median(ts):.2f} p10={np.percentile(ts,10):.2f} p90={np.percentile(ts,90):.2f} median_draw t={tt:.2f} p={pp:.4f}")
b=np.median(res['term'][:,1]); print(f"RANDOM B cost=0.5% W4med={b:.4f} pctile={100*np.mean(resB['term'][:,1]<b):.2f} n_ge={int((resB['term'][:,1]>=b).sum())}/{NSIM}")
def evstat(v):
    v=np.asarray(v,float); n=len(v)
    if n==0: return "n=0"
    m=v.mean(); sd=v.std(ddof=1) if n>1 else 0.0; se=sd/math.sqrt(n) if n>1 else float('nan')
    crit=stats.t.ppf(0.975,n-1) if n>1 else float('nan')
    return f"n={n} mean={m:+.4f} net05={m-0.005:+.4f} med={np.median(v):+.4f} win={np.mean(v>0):.3f} sd={sd:.4f} CI95=[{m-crit*se:+.4f},{m+crit*se:+.4f}]"
print(f"EVENT_ALL {evstat([e['r'] for e in ev])}")
for y in range(2021,2027):
    v=[e['r'] for e in ev if yrs[e['t']]==y]; print(f"EVENT_YEAR {y} {evstat(v)}")
for lab,cond in (("2021-25",lambda e:yrs[e['t']]<2026),("2026",lambda e:yrs[e['t']]==2026),
                 ("2025H2",lambda e:yrs[e['t']]==2025 and mos[e['t']]>=7),
                 ("2026H1",lambda e:yrs[e['t']]==2026 and mos[e['t']]<=6),
                 ("2026-06..08",lambda e:yrs[e['t']]==2026 and 6<=mos[e['t']]<=8),
                 ("2026-09..11",lambda e:yrs[e['t']]==2026 and mos[e['t']]>=9)):
    print(f"EVENT_PERIOD {lab} {evstat([e['r'] for e in ev if cond(e)])}")
# ---- 2026 monthly with EW / LU count / open-band volume
for m in range(1,13):
    ed=[t for t in all_days if yrs[t]==2026 and mos[t]==m]
    sel=[e for e in ev if yrs[e['t']]==2026 and mos[e['t']]==m]
    mdays=[t for t in range(s0,e0) if yrs[t]==2026 and mos[t]==m]
    ew_m=float(np.prod(1+ew_r[mdays])-1) if mdays else float('nan')
    lu_all=float(np.mean(lu_cnt_main[[t-1 for t in mdays]])) if mdays else float('nan')
    lu_sig=float(np.mean([lu_cnt_main[t-1] for t in ed])) if ed else float('nan')
    fac=np.exp(res['mo_log'][:,m-1])
    vp=np.nanmedian([e['vol_pit'] for e in sel]) if sel else float('nan')
    vd=np.nanmedian([e['vol_diag'] for e in sel]) if sel else float('nan')
    pool_med=float(np.median([pool_cnt[t] for t in mdays])) if mdays else float('nan')
    print(f"MONTHLY2026 2026-{m:02d} signals={len(sel)} signal_days={len(ed)} filled_med={np.median(res['mo_n'][:,m-1]):.0f} factor {q3(fac)} event[{evstat([e['r'] for e in sel])}] ew_month={ew_m:+.4f} lu_prev_mean_alldays={lu_all:.1f} lu_prev_mean_sigdays={lu_sig:.1f} vol_pit_med={vp:.2f} vol_diag_med={vd:.2f} rp60pool_med_perday={pool_med:.0f}")
# ---- period environment distributions (signal days vs all days)
for lab,cond in (("2021-25",lambda y:y<2026),("2026",lambda y:y==2026)):
    td=[t for t in range(s0,e0) if cond(yrs[t])]; sd_=[t for t in all_days if cond(yrs[t])]
    sel=[e for e in ev if cond(yrs[e['t']])]
    print(f"ENV {lab} alldays={len(td)} sigdays={len(sd_)} sig_per_100d={100*len(sel)/len(td):.1f} ew_cum={float(np.prod(1+ew_r[td])-1):+.4f} "
          f"lu_prev_mean_all={np.mean(lu_cnt_main[[t-1 for t in td]]):.1f} lu_prev_med_all={np.median(lu_cnt_main[[t-1 for t in td]]):.0f} "
          f"lu_prev_mean_sig={np.mean([e['lu_prev'] for e in sel]):.1f} lu_prev_med_sig={np.median([e['lu_prev'] for e in sel]):.0f} "
          f"vol_pit_med={np.nanmedian([e['vol_pit'] for e in sel]):.2f} vol_diag_med={np.nanmedian([e['vol_diag'] for e in sel]):.2f} "
          f"gap_med={np.median([e['gap'] for e in sel]):+.4f} rp60_med={np.median([e['rp'] for e in sel]):.3f} "
          f"rp60pool_med_perday={np.median([pool_cnt[t] for t in td]):.0f}")
# ---- tercile buckets defined on 2021-25 events + Oaxaca, per dim
def oaxaca_dim(key,lab):
    base=np.array([e[key] for e in ev if yrs[e['t']]<2026],float)
    base=base[np.isfinite(base)]; q1,q2=np.percentile(base,[100/3,200/3])
    def bk(v): return 0 if v<=q1 else (1 if v<=q2 else 2)
    print(f"DIM {lab} tercile_cuts_from_2021-25=[{q1:.3f},{q2:.3f}]")
    rows={}
    for per,cond in ((0,lambda y:y<2026),(1,lambda y:y==2026)):
        sel=[e for e in ev if cond(yrs[e['t']]) and np.isfinite(e[key])]; tot=len(sel)
        for k in range(3):
            v=[e['r'] for e in sel if bk(e[key])==k]
            rows[(per,k)]=(len(v)/tot if tot else 0, np.mean(v) if v else 0.0)
            print(f"DIM {lab} period={'2021-25' if per==0 else '2026'} bucket={k} share={rows[(per,k)][0]:.3f} {evstat(v)}")
    comp=sum((rows[(1,k)][0]-rows[(0,k)][0])*rows[(0,k)][1] for k in range(3))
    within=sum(rows[(1,k)][0]*(rows[(1,k)][1]-rows[(0,k)][1]) for k in range(3))
    print(f"OAXACA {lab} composition={comp:+.4f} within={within:+.4f} total={comp+within:+.4f}")
oaxaca_dim("lu_prev","lu_prev_main")
oaxaca_dim("vol_pit","vol_pit_t-1")
oaxaca_dim("vol_diag","vol_diag_entryday_NOT_PIT")
oaxaca_dim("ew_prev","ew_prev")
# correlations event-level (descriptive)
for key in ("lu_prev","vol_pit","vol_diag","ew_prev","gap","rp"):
    for lab,cond in (("2021-25",lambda y:y<2026),("2026",lambda y:y==2026),("all",lambda y:True)):
        sel=[e for e in ev if cond(yrs[e['t']]) and np.isfinite(e[key])]
        if len(sel)>3:
            rho,pv=stats.spearmanr([e[key] for e in sel],[e['r'] for e in sel])
            print(f"CORR spearman {key} vs gross {lab} n={len(sel)} rho={rho:+.3f} p={pv:.4f}")
# ---- noise tests
v0=np.array([e['r'] for e in ev if yrs[e['t']]<2026]); v1=np.array([e['r'] for e in ev if yrs[e['t']]==2026])
tt,pp=stats.ttest_ind(v1,v0,equal_var=False)
print(f"WELCH mean2026-mean2125={v1.mean()-v0.mean():+.4f} t={tt:.2f} p={pp:.4f} n2125={len(v0)} n2026={len(v1)}")
# placebo: rolling windows of 85 consecutive events fully inside 2021-25
ev_sorted=ev; means85=[]
for i in range(len(ev_sorted)-85+1):
    win=ev_sorted[i:i+85]
    if yrs[win[-1]['t']]<2026: means85.append(np.mean([e['r'] for e in win]))
means85=np.array(means85)
print(f"PLACEBO roll85_in_2021-25 n_windows={len(means85)} mean_of_means={means85.mean():+.4f} p5={np.percentile(means85,5):+.4f} p10={np.percentile(means85,10):+.4f} med={np.median(means85):+.4f} min={means85.min():+.4f} share_le_2026mean({v1.mean():+.4f})={np.mean(means85<=v1.mean()):.3f} share_le_0={np.mean(means85<=0):.3f}")
for K in (44,56):
    mk=[]
    for i in range(len(ev_sorted)-K+1):
        win=ev_sorted[i:i+K]
        if yrs[win[-1]['t']]<2026: mk.append(np.mean([e['r'] for e in win]))
    mk=np.array(mk)
    print(f"PLACEBO roll{K}_in_2021-25 n_windows={len(mk)} p5={np.percentile(mk,5):+.4f} med={np.median(mk):+.4f} share_le_2026mean={np.mean(mk<=v1.mean()):.3f}")
# cluster bootstrap by signal day for diff
rng=np.random.default_rng(417010); NB=2000
days_by_per={per:sorted(set(e['t'] for e in ev if (yrs[e['t']]==2026)==bool(per))) for per in range(2)}
ev_by_day={t:[e['r'] for e in ev if e['t']==t] for t in set(e['t'] for e in ev)}
diffs=[]
for _ in range(NB):
    ms=[]
    for per in range(2):
        pick=rng.choice(days_by_per[per],size=len(days_by_per[per]),replace=True)
        ms.append(np.mean([v for t in pick for v in ev_by_day[t]]))
    diffs.append(ms[1]-ms[0])
a=np.array(diffs)
print(f"BOOT_CLUSTERDAY diff_mean2026-2125 med={np.median(a):+.4f} CI95=[{np.percentile(a,2.5):+.4f},{np.percentile(a,97.5):+.4f}] share>0={np.mean(a>0):.3f} nboot={NB}")
# signal-density check: events per rolling 60 trading days at 2026 signal days vs history
sig_day_set=all_days
def density(t): return sum(len(sig[s]) for s in sig_day_set if t-60<s<=t)
for lab,cond in (("2021-25",lambda y:y<2026),("2026",lambda y:y==2026)):
    ds=[density(t) for t in sig_day_set if cond(yrs[t])]
    print(f"DENSITY trailing60d_signals_at_sigday {lab} med={np.median(ds):.0f} p90={np.percentile(ds,90):.0f} max={max(ds)}")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE rule chosen on full sample -> 2026 split NOT true OOS; EW proxy (no index in panel); lu count=main-board panel only (ChiNext/STAR/BSE 未核实); vol_diag uses entry full-day volume, NOT known at 09:25 open, diagnostic only; auction fill/slippage 未核实; same-day candidates clustered (boot used). Paper only.")
