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

# ===== 397: W4 vs EW weekly excess t, by year, 0.5% cost =====
print(f"MANIFEST397 nsim={NSIM} trials=1 frozen W4 rule (no param search this item) +1 EW bench +1 matched random control; seeds w4=397001 random=397002")
print("NOTE W4 rule itself was selected in earlier items (selection history not counted here); this item only measures weekly excess of the frozen rule.")
o=simulate(items(),397001,NSIM); report_arm("W4_FULL",o)
masks=period_masks(); weekly_report("W4",o,masks)
# per-year / segment independent-start sequential (terminal within period)
for lab,ys in [("2021-23",[2021,2022,2023]),("2024-26",[2024,2025,2026])]+[(str(y),[y]) for y in range(2021,2027)]:
    oo=simulate(items(set(ys)),397100+ys[0],NSIM)
    print(f"PERIOD_ARM W4 {lab} ntr_med={np.median(oo['ntr']):.0f} "
          +" ".join(f"fin{CLAB[i]} {q3(oo['term'][:,i])}" for i in range(3))
          +f" MDDmed05={np.median(oo['mdd'][:,1]):.4f}")
# event layer by year/segment
event_report("W4_ALL",event_rows())
for lab,ys in [("2021-23",[2021,2022,2023]),("2024-26",[2024,2025,2026])]+[(str(y),[y]) for y in range(2021,2027)]:
    event_report(f"W4_{lab}",event_rows(lambda t,ys=ys: yrs[t] in ys))
# random control
rnd=random_control(397002,NSIM); report_arm("RANDOM_MATCHED",rnd)
weekly_report("RANDOM",rnd,{"FULL":masks["FULL"],"2021-23":masks["2021-23"],"2024-26":masks["2024-26"]})
# paired-by-draw-index diff (independent draws; diff t is indicative)
for lab in ("FULL","2021-23","2024-26"):
    mask=masks[lab]
    diff=o['wk'][:,mask,1]-rnd['wk'][:,mask,1]; ts=tstats(diff)
    print(f"DIFF_W4_MINUS_RANDOM {lab} weeks={int(mask.sum())} wk_mean_diff_med={np.median(diff.mean(1)):+.5f} "
          f"t_med={np.median(ts):+.2f} t_p10={np.percentile(ts,10):+.2f} t_p90={np.percentile(ts,90):+.2f} share_t>2={np.mean(ts>2):.3f}")
print(f"W4_VS_RANDOM_TERMINAL05 w4_med={np.median(o['term'][:,1]):.4f} random_med={np.median(rnd['term'][:,1]):.4f} "
      f"w4_med_percentile_in_random={np.mean(rnd['term'][:,1]<np.median(o['term'][:,1])):.3f} "
      f"share_draws_w4_gt_random={np.mean(o['term'][:,1]>rnd['term'][:,1]):.3f}")
# rolling fixed-param segmentation: each test year standalone (no refit)
print("ROLLING_FIXED_PARAM no refit; per-year standalone arms above (PERIOD_ARM) + weekly excess by year (WEEKLY) are the rolling segments; 2024/25/26 are post-selection years, not pristine OOS")
# concentration: best/worst weeks of median draw, share of log terminal from top5 trades approx via event pool
rows=event_rows(); rows_sorted=sorted(rows,key=lambda z:-z[3])
for tag,sel in (("BEST5_EVENT",rows_sorted[:5]),("WORST5_EVENT",rows_sorted[-5:])):
    for en,i,x,r,f in sel: print(f"{tag} entry={days[en]} sym={syms[i]} gross={r:+.4f} exit={days[x]}")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE auction fill at 96-97% open / slippage beyond cost 未核实; same-day candidates not independent; EW close-to-close proxy not tradable as-is; 2026 partial (to 2026-11-30); weekly t treats weeks iid, overlapping holding across week boundary attributed to entry week. Paper only.")
