#!/usr/bin/env python3
"""W4 frozen orig (same as 379/396): t-1 limit-up(>=9.5%), t-2 no limit-up,
main-board, PIT non-ST at t-1, prev close>=3, rp60(t-1)<=0.5, entry t open in
[0.96,0.97]*prevclose, exit en+1 close (T+1 executable), exit deferred past
no-price/limit-down days, 10k CNY 100-share lots, sequential single position
(free=exit+1), same-day multi-candidate random pick 1. Paper only.
EW bench: daily equal-weight close-to-close of main-board PIT-nonST prevclose>=3
valid names (close-price bookkeeping, not itself T+1-executable; proxy only).
Weekly: ISO weeks over entry window; W4 weekly log-return attributed to entry
week; EW weekly = sum of daily log returns in that week; cash weeks W4=0.
Excess t per draw = mean(wk_excess)/(sd/sqrt(n_weeks)), all weeks incl cash."""
import os, hashlib, math, time
from datetime import date
import numpy as np, pandas as pd
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
NSIM=int(os.environ.get("NSIM","5000"))
COSTS=np.array([0.0025,0.005,0.01]); CLAB=["0.25%","0.5%","1%"]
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
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} delisted_kept=panel_as_given")
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
s0=di["2021-01-04"]; e0=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0-1]} exit_to {days[e0]} PIT signal t-1/t-2, isST t-1, rp60 to t-1")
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
        op=O[t,cand]/Cf[t-1,cand]
        keep=cand[(op>=0.96)&(op<=0.97)]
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
print(f"SIGNALS by_year={ {y:sum(len(SIG[t]) for t in SIG if yrs[t]==y) for y in range(2021,2027)} } "
      f"days_by_year={ {y:sum(1 for t in SIG if yrs[t]==y) for y in range(2021,2027)} } "
      f"no_valid_exit={sum(int((~v[3]).sum()) for v in PREP.values())}")
# EW bench
elig=np.zeros_like(valid); elig[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig.sum(axis=1); ew_r=np.where(cnt>0,np.where(elig,R,0).sum(axis=1)/np.maximum(cnt,1),0.0); ew_r[0]=0
ew_idx=np.cumprod(1+ew_r)
# weeks over s0..e0
wk_key={}; wk_first={}
for t in range(s0,e0+1):
    y,m,dd=map(int,days[t].split("-")); k=date(y,m,dd).isocalendar()[:2]
    wk_key[t]=k; wk_first.setdefault(k,t)
weeks=sorted(set(wk_key.values()))
wk_idx={k:i for i,k in enumerate(weeks)}; NW=len(weeks)
wk_year=np.array([yrs[wk_first[k]] for k in weeks])
ew_wk=np.zeros(NW)
for t in range(s0,e0+1): ew_wk[wk_idx[wk_key[t]]]+=math.log1p(ew_r[t])
def ew_stats(a,b):
    eq=np.cumprod(1+ew_r[a:b+1]); return float(eq[-1]),float((eq/np.maximum.accumulate(eq)-1).min())
print(f"WEEKS n={NW} {weeks[0]}..{weeks[-1]} by_year={ {y:int((wk_year==y).sum()) for y in range(2021,2027)} }")
print(f"BENCH_EW full terminal={ew_stats(s0,e0)[0]:.4f} mdd={ew_stats(s0,e0)[1]:.4f} window={days[s0]}..{days[e0]}")
for y in range(2021,2027):
    a=min(i for i in range(T) if yrs[i]==y and i>=s0); b=max(i for i in range(e0+1) if yrs[i]==y)
    print(f"BENCH_EW_YEAR {y} terminal={ew_stats(a,b)[0]:.4f} mdd={ew_stats(a,b)[1]:.4f}")
for lab,ys in (("2021-23",[2021,2022,2023]),("2024-26",[2024,2025,2026])):
    a=min(i for i in range(T) if yrs[i]==ys[0] and i>=s0); b=max(i for i in range(e0+1) if yrs[i]==ys[-1])
    print(f"BENCH_EW_SEG {lab} terminal={ew_stats(a,b)[0]:.4f} mdd={ew_stats(a,b)[1]:.4f}")
def simulate(day_items,seed,n):
    """day_items: list of (en, idx, prep_tuple). Returns term/mdd/ntr/wk(n,NW,3)/filled_wk."""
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
    return [(t,SIG[t],PREP[t]) for t in sorted(SIG)
            if (yset is None or yrs[t] in yset) and (day_filter is None or day_filter(t))]
def q3(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
def tstats(diff):
    """diff: (n_draws, n_weeks) -> per-draw t array"""
    m=diff.mean(1); sd=diff.std(1,ddof=1)
    return m/(sd/math.sqrt(diff.shape[1]))
def report_arm(name,o):
    print(f"ARM {name} ntr_med={np.median(o['ntr']):.0f} ntr_p10={np.percentile(o['ntr'],10):.0f} ntr_p90={np.percentile(o['ntr'],90):.0f} "
          f"filled_weeks_med={np.median(o['filled_wk']):.0f}/{NW} "
          +" ".join(f"fin{CLAB[i]} {q3(o['term'][:,i])} share>1={np.mean(o['term'][:,i]>1):.3f}" for i in range(3))
          +f" MDDmed05={np.median(o['mdd'][:,1]):.4f} MDDp10_05={np.percentile(o['mdd'][:,1],10):.4f}")
def weekly_report(name,o,masks):
    """masks: dict label->bool over weeks. Excess vs EW at each cost; detail at 0.5%."""
    for lab,mask in masks.items():
        ew=ew_wk[mask]; parts=[]
        for i in range(3):
            diff=o['wk'][:,mask,i]-ew[None,:]; ts=tstats(diff)
            parts.append(f"cost{CLAB[i]}:excess_wk_mean_med={np.median(diff.mean(1)):+.5f} t_med={np.median(ts):+.2f} "
                         f"t_p10={np.percentile(ts,10):+.2f} t_p90={np.percentile(ts,90):+.2f} share_t>2={np.mean(ts>2):.3f}")
        w4=o['wk'][:,mask,1]
        print(f"WEEKLY {name} {lab} weeks={int(mask.sum())} ew_wk_mean={ew.mean():+.5f} ew_term={math.exp(ew.sum()):.4f} "
              f"w4_wk_mean_med={np.median(w4.mean(1)):+.5f} w4_term_from_wk_med={np.median(np.exp(w4.sum(1))):.4f} "+" ".join(parts))
def period_masks():
    m={"FULL":np.ones(NW,bool),
       "2021-23":np.isin(wk_year,[2021,2022,2023]),"2024-26":np.isin(wk_year,[2024,2025,2026])}
    for y in range(2021,2027): m[str(y)]=wk_year==y
    return m
def random_control(seed,n):
    """Same signal days, random eligible main-board PIT-nonST prevclose>=3 valid-open
    stock, buy open sell en+1 close deferred, same occupancy/lots/costs."""
    pool={}
    for t in sorted(SIG):
        pool[t]=np.where(main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(O[t])&(O[t]>0))[0].astype(int)
    rp=prep(pool)
    print(f"RANDOM_POOL days={len(pool)} pool_med={int(np.median([len(v) for v in pool.values()]))} "
          f"pool_min={min(len(v) for v in pool.values())} no_valid_exit={sum(int((~v[3]).sum()) for v in rp.values())}")
    return simulate([(t,pool[t],rp[t]) for t in sorted(pool)],seed,n)
def event_rows(day_filter=None):
    rows=[]
    for en in sorted(SIG):
        if day_filter is not None and not day_filter(en): continue
        x,r,f,ok=PREP[en]
        for k in range(len(SIG[en])):
            if ok[k]: rows.append((en,int(SIG[en][k]),int(x[k]),float(r[k]),float(f[k])))
    return rows
def event_report(name,rows):
    r=np.array([z[3] for z in rows]) if rows else np.array([])
    if len(r)==0: print(f"EVENT {name} n=0"); return r
    print(f"EVENT {name} n={len(r)} mean_gross={r.mean():+.4f} median={np.median(r):+.4f} win={np.mean(r>0):.3f} "
          f"t_gross={r.mean()/(r.std(ddof=1)/math.sqrt(len(r))):+.2f} mean_net05={r.mean()-0.005:+.4f} "
          f"t_net05={(r.mean()-0.005)/(r.std(ddof=1)/math.sqrt(len(r))):+.2f} sd={r.std(ddof=1):.4f}")
    return r

# ===== 398: W4 regime split by EW-proxy index vs MA20, gate stability =====
# regime at entry t: ew_idx[t-1] vs mean(ew_idx[t-20:t]) (20 levels ending t-1, PIT)
ma20=np.full(T,np.nan)
cs=np.concatenate([[0],np.cumsum(ew_idx)])
for t in range(T):
    if t-1>=19: ma20[t]= (cs[t]-cs[t-20])/20.0  # mean of ew_idx[t-20..t-1]
above=np.zeros(T,bool); below=np.zeros(T,bool)
for t in range(T):
    if np.isfinite(ma20[t]): above[t]=ew_idx[t-1]>ma20[t]; below[t]=~above[t]
print(f"MANIFEST398 nsim={NSIM} trials=1 frozen MA20 gate (threshold/lookback not searched) x2 gated arms + ungated; seeds shared-draw sim=398001 random=398002")
print("REGIME_DEF ew_idx=cumprod(1+ew_r) from panel start; at entry t compare ew_idx[t-1] vs MA20=mean(ew_idx[t-20..t-1]); above=>trade in ABOVE arm only")
sig_days=sorted(SIG)
print(f"REGIME_SIGNAL_DAYS above={sum(1 for t in sig_days if above[t])} below={sum(1 for t in sig_days if below[t])} "
      f"signals_above={sum(len(SIG[t]) for t in sig_days if above[t])} signals_below={sum(len(SIG[t]) for t in sig_days if below[t])}")
for y in range(2021,2027):
    print(f"REGIME_YEAR {y} sig_above={sum(len(SIG[t]) for t in sig_days if yrs[t]==y and above[t])} "
          f"sig_below={sum(len(SIG[t]) for t in sig_days if yrs[t]==y and below[t])} "
          f"days_above={sum(1 for t in sig_days if yrs[t]==y and above[t])} days_below={sum(1 for t in sig_days if yrs[t]==y and below[t])} "
          f"entry_window_days_above_share={np.mean([above[t] for t in range(s0,e0) if yrs[t]==y]):.3f}")
# event layer split + Welch diff
from scipy import stats
def welch(a,b):
    if len(a)<2 or len(b)<2: return float('nan'),float('nan')
    tt=stats.ttest_ind(a,b,equal_var=False); return float(tt.statistic),float(tt.pvalue)
ra=event_report("ABOVE_ALL",event_rows(lambda t: above[t]))
rb=event_report("BELOW_ALL",event_rows(lambda t: below[t]))
event_report("UNGATED_ALL",event_rows())
t_w,p_w=welch(ra,rb); print(f"EVENT_DIFF_ABOVE_MINUS_BELOW mean_diff={ra.mean()-rb.mean():+.4f} welch_t={t_w:+.2f} p={p_w:.4f} n_above={len(ra)} n_below={len(rb)}")
for lab,ys in [("2021-23",[2021,2022,2023]),("2024-26",[2024,2025,2026])]+[(str(y),[y]) for y in range(2021,2027)]:
    a=event_report(f"ABOVE_{lab}",event_rows(lambda t,ys=ys: above[t] and yrs[t] in ys))
    b=event_report(f"BELOW_{lab}",event_rows(lambda t,ys=ys: below[t] and yrs[t] in ys))
    if len(a)>=2 and len(b)>=2:
        tw,pw=welch(a,b); print(f"EVENT_DIFF {lab} mean_diff={a.mean()-b.mean():+.4f} welch_t={tw:+.2f} p={pw:.4f}")
# shared-draw sequential sim: same candidate pick j per day for 3 arms
def simulate3(seed,n):
    rng=np.random.default_rng(seed)
    arms={k:dict(free=np.full(n,s0,dtype=int),logterm=np.zeros((n,3)),eq=np.ones((n,3)),
                 peak=np.ones((n,3)),mdd=np.zeros((n,3)),ntr=np.zeros(n,dtype=int),
                 wk=np.zeros((n,NW,3)),filled=np.zeros((n,NW),dtype=bool)) for k in ("UNGATED","ABOVE","BELOW")}
    for en in sig_days:
        idx=SIG[en]; x,r,f,ok=PREP[en]; j=rng.integers(len(idx),size=n)
        for k,gate in (("UNGATED",True),("ABOVE",bool(above[en])),("BELOW",bool(below[en]))):
            if not gate: continue
            A=arms[k]; active=(en>=A['free'])&ok[j]
            if not active.any(): continue
            A['free']=np.where(active,x[j]+1,A['free']); rec=active&(f[j]>0)
            if rec.any():
                fac=np.where(rec[:,None],1+f[j][:,None]*(r[j][:,None]-COSTS[None,:]),1.0)
                A['logterm']+=np.log(fac); A['eq']*=fac; A['peak']=np.maximum(A['peak'],A['eq'])
                A['mdd']=np.minimum(A['mdd'],A['eq']/A['peak']-1); A['ntr']+=rec
                wi=wk_idx[wk_key[en]]; A['wk'][:,wi,:]+=np.log(fac); A['filled'][rec,wi]=True
    return {k:dict(term=np.exp(A['logterm']),mdd=A['mdd'],ntr=A['ntr'],wk=A['wk'],
                   filled_wk=A['filled'].sum(axis=1)) for k,A in arms.items()}
res=simulate3(398001,NSIM); masks=period_masks()
for k in ("UNGATED","ABOVE","BELOW"):
    report_arm(k,res[k]); weekly_report(k,res[k],masks)
# paired gated vs ungated (shared picks)
for k in ("ABOVE","BELOW"):
    for lab in ("FULL","2021-23","2024-26"):
        mask=masks[lab]; diff=res[k]['wk'][:,mask,1]-res['UNGATED']['wk'][:,mask,1]; ts=tstats(diff)
        print(f"PAIRED {k}_MINUS_UNGATED {lab} weeks={int(mask.sum())} wk_mean_diff_med={np.median(diff.mean(1)):+.5f} "
              f"t_med={np.median(ts):+.2f} t_p10={np.percentile(ts,10):+.2f} t_p90={np.percentile(ts,90):+.2f}")
    print(f"PAIRED_TERMINAL05 {k} med={np.median(res[k]['term'][:,1]):.4f} ungated_med={np.median(res['UNGATED']['term'][:,1]):.4f} "
          f"share_draws_gated_gt_ungated={np.mean(res[k]['term'][:,1]>res['UNGATED']['term'][:,1]):.3f} "
          f"mdd_med_gated={np.median(res[k]['mdd'][:,1]):.4f} mdd_med_ungated={np.median(res['UNGATED']['mdd'][:,1]):.4f}")
# per-year standalone gated vs ungated (stability count)
wins={"ABOVE":0,"BELOW":0}; years_done=0
for y in range(2021,2027):
    sub={t:SIG[t] for t in sig_days if yrs[t]==y}
    # reuse simulate with day_filter via items()
    ou=simulate(items({y}),398100+y,NSIM)
    oa=simulate(items({y},lambda t: above[t]),398100+y,NSIM)
    ob=simulate(items({y},lambda t: below[t]),398100+y,NSIM)
    years_done+=1
    for k,oo in (("ABOVE",oa),("BELOW",ob)):
        if np.median(oo['term'][:,1])>np.median(ou['term'][:,1]): wins[k]+=1
    print(f"YEAR_ARM {y} ungated_med05={np.median(ou['term'][:,1]):.4f}(ntr={np.median(ou['ntr']):.0f}) "
          f"above_med05={np.median(oa['term'][:,1]):.4f}(ntr={np.median(oa['ntr']):.0f}) "
          f"below_med05={np.median(ob['term'][:,1]):.4f}(ntr={np.median(ob['ntr']):.0f})")
for lab,ys in (("2021-23",[2021,2022,2023]),("2024-26",[2024,2025,2026])):
    ou=simulate(items(set(ys)),398200+ys[0],NSIM)
    oa=simulate(items(set(ys),lambda t: above[t]),398200+ys[0],NSIM)
    ob=simulate(items(set(ys),lambda t: below[t]),398200+ys[0],NSIM)
    print(f"SEG_ARM {lab} ungated_med05={np.median(ou['term'][:,1]):.4f}(ntr={np.median(ou['ntr']):.0f}) "
          f"above_med05={np.median(oa['term'][:,1]):.4f}(ntr={np.median(oa['ntr']):.0f}) "
          f"below_med05={np.median(ob['term'][:,1]):.4f}(ntr={np.median(ob['ntr']):.0f})")
print(f"STABILITY gated_year_wins_vs_ungated ABOVE={wins['ABOVE']}/{years_done} BELOW={wins['BELOW']}/{years_done} (per-year standalone median05, same seed per year)")
# random control (ungated-matched) + diff t
rnd=random_control(398002,NSIM); report_arm("RANDOM_MATCHED",rnd)
weekly_report("RANDOM",rnd,{"FULL":masks["FULL"],"2021-23":masks["2021-23"],"2024-26":masks["2024-26"]})
for k in ("UNGATED","ABOVE","BELOW"):
    diff=res[k]['wk'][:,masks["FULL"],1]-rnd['wk'][:,masks["FULL"],1]; ts=tstats(diff)
    print(f"DIFF_{k}_MINUS_RANDOM FULL wk_mean_diff_med={np.median(diff.mean(1)):+.5f} t_med={np.median(ts):+.2f} "
          f"t_p10={np.percentile(ts,10):+.2f} t_p90={np.percentile(ts,90):+.2f} share_t>2={np.mean(ts>2):.3f}")
print("ROLLING_FIXED_PARAM MA20 gate fixed, no refit; per-year standalone arms (YEAR_ARM) + weekly by year are rolling segments; not pristine OOS (gate idea post-dates W4 selection)")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE MA20 on EW proxy index (close-to-close, survivorship/PIT as EW def); regime known at t-1 close, entry t open PIT-ok; auction fill/slippage 未核实; same-day candidates not independent; 2026 partial. Paper only.")
