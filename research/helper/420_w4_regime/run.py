#!/usr/bin/env python3
"""420 W4 regime terciles. W4 frozen (398): t-1 LU>=9.5%, t-2 no LU, main-board,
PIT non-ST t-1, prevclose>=3, rp60(t-1)<=0.5, entry t open in [0.96,0.97]*prevclose,
exit en+1 close (T+1), deferred past no-price/limit-down, 10k lots, sequential.
No local CSI300 series found -> EW main-board proxy index (labelled proxy/unverified
vs CSI300). Regime at entry t from data to t-1: ret20=ew_idx[t-1]/ew_idx[t-21]-1;
vol20=std(ew_r[t-20..t-1],ddof=1). Primary terciles: thresholds over all entry-window
days (DESCRIPTIVE in-sample stratification, not a tradable gate). Robustness:
expanding PIT terciles (prior entry-window days only, >=250 obs) event layer.
Arms: UNGATED + ret terciles R1/R2/R3 + vol terciles V1/V2/V3, shared candidate
draw per day (paired). Cross 3x3 event layer only. Paper only."""
import os, hashlib, math, time
from datetime import date
import numpy as np, pandas as pd
from scipy import stats
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
NSIM=int(os.environ.get("NSIM","5000"))
COSTS=np.array([0.0025,0.005,0.01]); CLAB=["0.25%","0.5%","1%"]
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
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
s0=di["2021-01-04"]; e0=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0-1]} exit_to {days[e0]}")
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy(); L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
stages=dict.fromkeys(["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band_96_97"],0)
SIG={}
for t in range(max(2,s0),e0):
    a=LU[t-1]; stages["lu_prev"]+=int(a.sum())
    a=a&~LU[t-2]; stages["no_lu_prev2"]+=int(a.sum())
    a=a&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3); stages["main_valid_nonST_price3"]+=int(a.sum())
    a=a&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5); stages["rp60_le05"]+=int(a.sum())
    cand=np.where(a)[0]
    if len(cand):
        op=O[t,cand]/Cf[t-1,cand]; keep=cand[(op>=0.96)&(op<=0.97)]
        stages["open_band_96_97"]+=int(len(keep))
        if len(keep): SIG[t]=keep.astype(int)
print("FUNNEL "+" ".join(f"{k}={v}" for k,v in stages.items())+f" signal_days={len(SIG)} signals={sum(len(v) for v in SIG.values())}")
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
PREP=prep(SIG)
print(f"SIGNALS by_year={ {y:sum(len(SIG[t]) for t in SIG if yrs[t]==y) for y in range(2021,2027)} } no_valid_exit={sum(int((~v[3]).sum()) for v in PREP.values())}")
elig=np.zeros_like(valid); elig[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig.sum(axis=1); ew_r=np.where(cnt>0,np.where(elig,R,0).sum(axis=1)/np.maximum(cnt,1),0.0); ew_r[0]=0
ew_idx=np.cumprod(1+ew_r)
print("PROXY_NOTE no CSI300 series in local clone/panel; EW main-board PIT-nonST prevclose>=3 equal-weight close-to-close proxy; equivalence to CSI300 未核实")
# regime vars at entry t (data to t-1)
ret20=np.full(T,np.nan); vol20=np.full(T,np.nan)
for t in range(21,T):
    ret20[t]=ew_idx[t-1]/ew_idx[t-21]-1
    vol20[t]=np.std(ew_r[t-20:t],ddof=1)
entry_days=list(range(s0,e0))
rq=np.quantile(ret20[entry_days],[1/3,2/3]); vq=np.quantile(vol20[entry_days],[1/3,2/3])
print(f"TERCILE_THRESHOLDS descriptive_insample_over_entry_days n={len(entry_days)} ret20_q33={rq[0]:+.4f} q67={rq[1]:+.4f} vol20_q33={vq[0]:.4f} q67={vq[1]:.4f}")
print(f"REGIME_DIST entry_days ret20 mean={np.nanmean(ret20[entry_days]):+.4f} min={np.nanmin(ret20[entry_days]):+.4f} max={np.nanmax(ret20[entry_days]):+.4f} vol20 mean={np.nanmean(vol20[entry_days]):.4f} min={np.nanmin(vol20[entry_days]):.4f} max={np.nanmax(vol20[entry_days]):.4f} corr_ret_vol_entrydays={np.corrcoef(ret20[entry_days],vol20[entry_days])[0,1]:+.3f}")
def terc(x,q): return 0 if x<=q[0] else (1 if x<=q[1] else 2)
Rlab=["R1_low","R2_mid","R3_high"]; Vlab=["V1_low","V2_mid","V3_high"]
rcell={t:terc(ret20[t],rq) for t in SIG}; vcell={t:terc(vol20[t],vq) for t in SIG}
for i,lab in enumerate(Rlab):
    print(f"CELL_DAYS {lab} signals={sum(len(SIG[t]) for t in SIG if rcell[t]==i)} days={sum(1 for t in SIG if rcell[t]==i)} entry_days_share={np.mean([terc(ret20[t],rq)==i for t in entry_days]):.3f}")
for i,lab in enumerate(Vlab):
    print(f"CELL_DAYS {lab} signals={sum(len(SIG[t]) for t in SIG if vcell[t]==i)} days={sum(1 for t in SIG if vcell[t]==i)} entry_days_share={np.mean([terc(vol20[t],vq)==i for t in entry_days]):.3f}")
for i in range(3):
    print("CROSS_DAYS "+" ".join(f"{Rlab[i]}x{Vlab[j]}:sig={sum(len(SIG[t]) for t in SIG if rcell[t]==i and vcell[t]==j)},days={sum(1 for t in SIG if rcell[t]==i and vcell[t]==j)}" for j in range(3)))
# weeks
wk_key={}; wk_first={}
for t in range(s0,e0+1):
    y,m,dd=map(int,days[t].split("-")); k=date(y,m,dd).isocalendar()[:2]
    wk_key[t]=k; wk_first.setdefault(k,t)
weeks=sorted(set(wk_key.values())); wk_idx={k:i for i,k in enumerate(weeks)}; NW=len(weeks)
wk_year=np.array([yrs[wk_first[k]] for k in weeks]); ew_wk=np.zeros(NW)
for t in range(s0,e0+1): ew_wk[wk_idx[wk_key[t]]]+=math.log1p(ew_r[t])
def ew_stats(a,b):
    eq=np.cumprod(1+ew_r[a:b+1]); return float(eq[-1]),float((eq/np.maximum.accumulate(eq)-1).min())
print(f"WEEKS n={NW} BENCH_EW full terminal={ew_stats(s0,e0)[0]:.4f} mdd={ew_stats(s0,e0)[1]:.4f}")
def simulate(day_items,seed,n):
    rng=np.random.default_rng(seed)
    free=np.full(n,day_items[0][0] if day_items else s0,dtype=int)
    logterm=np.zeros((n,3)); eq=np.ones((n,3)); peak=np.ones((n,3)); mdd=np.zeros((n,3)); ntr=np.zeros(n,dtype=int)
    wk=np.zeros((n,NW,3)); filled=np.zeros((n,NW),dtype=bool)
    for en,idx,pr in day_items:
        if len(idx)==0: continue
        x,r,f,ok=pr; j=rng.integers(len(idx),size=n)
        active=(en>=free)&ok[j]
        if not active.any(): continue
        free=np.where(active,x[j]+1,free); rec=active&(f[j]>0)
        if rec.any():
            fac=np.where(rec[:,None],1+f[j][:,None]*(r[j][:,None]-COSTS[None,:]),1.0)
            logterm+=np.log(fac); eq*=fac; peak=np.maximum(peak,eq); mdd=np.minimum(mdd,eq/peak-1); ntr+=rec
            wi=wk_idx[wk_key[en]]; wk[:,wi,:]+=np.log(fac); filled[rec,wi]=True
    return dict(term=np.exp(logterm),mdd=mdd,ntr=ntr,wk=wk,filled_wk=filled.sum(axis=1))
def items(yset=None,day_filter=None):
    return [(t,SIG[t],PREP[t]) for t in sorted(SIG) if (yset is None or yrs[t] in yset) and (day_filter is None or day_filter(t))]
def q3(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
def tstats(diff):
    m=diff.mean(1); sd=diff.std(1,ddof=1); return m/(sd/math.sqrt(diff.shape[1]))
def report_arm(name,o):
    print(f"ARM {name} ntr_med={np.median(o['ntr']):.0f} filled_weeks_med={np.median(o['filled_wk']):.0f}/{NW} "
          +" ".join(f"fin{CLAB[i]} {q3(o['term'][:,i])}" for i in range(3))
          +f" MDDmed05={np.median(o['mdd'][:,1]):.4f}")
def weekly_report(name,o,masks):
    for lab,mask in masks.items():
        ew=ew_wk[mask]; parts=[]
        for i in range(3):
            diff=o['wk'][:,mask,i]-ew[None,:]; ts=tstats(diff)
            parts.append(f"cost{CLAB[i]}:excess_wk_med={np.median(diff.mean(1)):+.5f} t_med={np.median(ts):+.2f} share_t>2={np.mean(ts>2):.3f}")
        print(f"WEEKLY {name} {lab} weeks={int(mask.sum())} "+" ".join(parts))
def period_masks():
    m={"FULL":np.ones(NW,bool),"2021-23":np.isin(wk_year,[2021,2022,2023]),"2024-26":np.isin(wk_year,[2024,2025,2026])}
    for y in range(2021,2027): m[str(y)]=wk_year==y
    return m
def event_rows(day_filter=None):
    rows=[]
    for en in sorted(SIG):
        if day_filter is not None and not day_filter(en): continue
        x,r,f,ok=PREP[en]
        for k in range(len(SIG[en])):
            if ok[k]: rows.append((en,float(r[k])))
    return rows
def event_report(name,rows):
    r=np.array([z[1] for z in rows]) if rows else np.array([])
    if len(r)==0: print(f"EVENT {name} n=0"); return r
    if len(r)>=2:
        tt=(r.mean()-0.005)/(r.std(ddof=1)/math.sqrt(len(r))); p=2*stats.t.sf(abs(tt),len(r)-1)
    else: tt,p=float('nan'),float('nan')
    print(f"EVENT {name} n={len(r)} days={len(set(z[0] for z in rows))} mean_gross={r.mean():+.4f} median={np.median(r):+.4f} win={np.mean(r>0):.3f} "
          f"mean_net05={r.mean()-0.005:+.4f} t_net05={tt:+.2f} p_net05={p:.4f} sd={r.std(ddof=1) if len(r)>1 else float('nan'):.4f}")
    return r
print(f"MANIFEST420 nsim={NSIM} cells=6 primary (ret tercile x3 + vol tercile x3) + cross9 event-only; thresholds descriptive in-sample; seeds sim=420001 random=420002")
event_report("UNGATED_ALL",event_rows())
cell_r={}; cell_v={}
for i,lab in enumerate(Rlab): cell_r[lab]=event_report(lab,event_rows(lambda t,i=i: rcell[t]==i))
for i,lab in enumerate(Vlab): cell_v[lab]=event_report(lab,event_rows(lambda t,i=i: vcell[t]==i))
for lab,ys in [("2021-23",[2021,2022,2023]),("2024-26",[2024,2025,2026])]:
    for i,l2 in enumerate(Rlab): event_report(f"{l2}_{lab}",event_rows(lambda t,i=i,ys=ys: rcell[t]==i and yrs[t] in ys))
    for i,l2 in enumerate(Vlab): event_report(f"{l2}_{lab}",event_rows(lambda t,i=i,ys=ys: vcell[t]==i and yrs[t] in ys))
for y in range(2021,2027):
    event_report(f"UNGATED_{y}",event_rows(lambda t,y=y: yrs[t]==y))
# cross event
cross={}
for i in range(3):
    for j in range(3):
        cross[(i,j)]=event_report(f"CROSS_{Rlab[i]}x{Vlab[j]}",event_rows(lambda t,i=i,j=j: rcell[t]==i and vcell[t]==j))
# omnibus + pairwise + bonferroni
for nm,cells in (("RET",cell_r),("VOL",cell_v)):
    arrs=list(cells.values())
    F,pF=stats.f_oneway(*arrs); H,pH=stats.kruskal(*arrs)
    print(f"OMNIBUS {nm} ANOVA F={F:.3f} p={pF:.4f} Kruskal H={H:.3f} p={pH:.4f}")
    labs=list(cells)
    for a in range(3):
        for b in range(a+1,3):
            tt=stats.ttest_ind(cells[labs[a]],cells[labs[b]],equal_var=False)
            print(f"PAIRWISE {nm} {labs[a]}-{labs[b]} mean_diff={cells[labs[a]].mean()-cells[labs[b]].mean():+.4f} welch_t={tt.statistic:+.2f} p={tt.pvalue:.4f}")
print("BONFERRONI primary_family=6 cell event net05 mean tests alpha_bonf=0.0083; incl cross9 family=15 alpha_bonf=0.0033; pairwise6+omnibus4 extra exploratory")
# expanding PIT tercile robustness (event only)
def expanding_cells(var):
    out={}
    hist=[]
    for t in entry_days:
        if len(hist)>=250:
            q=np.quantile(hist,[1/3,2/3]); out[t]=terc(var[t],q)
        hist.append(var[t])
    return out
erc=expanding_cells(ret20); evc=expanding_cells(vol20)
print(f"EXPANDING assigned_signal_days ret={sum(1 for t in SIG if t in erc)}/{len(SIG)} vol={sum(1 for t in SIG if t in evc)}/{len(SIG)} (first 250 entry days unassigned)")
for i,lab in enumerate(Rlab): event_report(f"EXP_{lab}",event_rows(lambda t,i=i: erc.get(t)==i))
for i,lab in enumerate(Vlab): event_report(f"EXP_{lab}",event_rows(lambda t,i=i: evc.get(t)==i))
# shared-draw multi-arm sim
ARMS=["UNGATED"]+Rlab+Vlab
def gate_of(k,t):
    if k=="UNGATED": return True
    if k in Rlab: return rcell[t]==Rlab.index(k)
    return vcell[t]==Vlab.index(k)
def simulate_arms(seed,n):
    rng=np.random.default_rng(seed)
    arms={k:dict(free=np.full(n,s0,dtype=int),logterm=np.zeros((n,3)),eq=np.ones((n,3)),peak=np.ones((n,3)),
                 mdd=np.zeros((n,3)),ntr=np.zeros(n,dtype=int),wk=np.zeros((n,NW,3)),filled=np.zeros((n,NW),dtype=bool)) for k in ARMS}
    for en in sorted(SIG):
        idx=SIG[en]; x,r,f,ok=PREP[en]; j=rng.integers(len(idx),size=n)
        for k in ARMS:
            if not gate_of(k,en): continue
            A=arms[k]; active=(en>=A['free'])&ok[j]
            if not active.any(): continue
            A['free']=np.where(active,x[j]+1,A['free']); rec=active&(f[j]>0)
            if rec.any():
                fac=np.where(rec[:,None],1+f[j][:,None]*(r[j][:,None]-COSTS[None,:]),1.0)
                A['logterm']+=np.log(fac); A['eq']*=fac; A['peak']=np.maximum(A['peak'],A['eq'])
                A['mdd']=np.minimum(A['mdd'],A['eq']/A['peak']-1); A['ntr']+=rec
                wi=wk_idx[wk_key[en]]; A['wk'][:,wi,:]+=np.log(fac); A['filled'][rec,wi]=True
    return {k:dict(term=np.exp(A['logterm']),mdd=A['mdd'],ntr=A['ntr'],wk=A['wk'],filled_wk=A['filled'].sum(axis=1)) for k,A in arms.items()}
res=simulate_arms(420001,NSIM); masks=period_masks()
for k in ARMS:
    report_arm(k,res[k]); weekly_report(k,res[k],{m:masks[m] for m in ("FULL","2021-23","2024-26")})
for k in ARMS[1:]:
    diff=res[k]['wk'][:,masks["FULL"],1]-res['UNGATED']['wk'][:,masks["FULL"],1]; ts=tstats(diff)
    print(f"PAIRED {k}_MINUS_UNGATED FULL wk_mean_diff_med={np.median(diff.mean(1)):+.5f} t_med={np.median(ts):+.2f} "
          f"share_draws_cell_gt_ungated_term05={np.mean(res[k]['term'][:,1]>res['UNGATED']['term'][:,1]):.3f}")
# ungated per-year/seg standalone (P2)
for lab,ys in [("2021-23",[2021,2022,2023]),("2024-26",[2024,2025,2026])]+[(str(y),[y]) for y in range(2021,2027)]:
    o=simulate(items(set(ys)),420100+ys[0],NSIM)
    print(f"UNGATED_PERIOD {lab} med05={np.median(o['term'][:,1]):.4f} p10={np.percentile(o['term'][:,1],10):.4f} p90={np.percentile(o['term'][:,1],90):.4f} ntr_med={np.median(o['ntr']):.0f} mdd_med05={np.median(o['mdd'][:,1]):.4f}")
# random control
def random_control(seed,n):
    pool={}
    for t in sorted(SIG):
        pool[t]=np.where(main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(O[t])&(O[t]>0))[0].astype(int)
    rp=prep(pool)
    print(f"RANDOM_POOL days={len(pool)} pool_med={int(np.median([len(v) for v in pool.values()]))}")
    return simulate([(t,pool[t],rp[t]) for t in sorted(pool)],seed,n)
rnd=random_control(420002,NSIM); report_arm("RANDOM_MATCHED",rnd)
for k in ARMS:
    diff=res[k]['wk'][:,masks["FULL"],1]-rnd['wk'][:,masks["FULL"],1]; ts=tstats(diff)
    print(f"DIFF_{k}_MINUS_RANDOM FULL wk_mean_diff_med={np.median(diff.mean(1)):+.5f} t_med={np.median(ts):+.2f} share_t>2={np.mean(ts>2):.3f}")
print("ROLLING_FIXED_PARAM tercile thresholds descriptive in-sample (not OOS gate); expanding-PIT event layer above is PIT robustness; per-year/seg ungated standalone; regime idea post-dates W4 selection")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE EW proxy not CSI300 (未核实); auction fill/slippage 未核实; same-day candidates not independent; 2026 partial. Paper only.")
