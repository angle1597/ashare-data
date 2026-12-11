#!/usr/bin/env python3
"""379: W4 rolling OOS, train 3y -> test 1y, yearly summary.
W4 base (359/376 def): t-1 limit-up(>=9.5%), t-2 no limit-up, main board,
PIT non-ST at t-1, prev close>=3, entry t open in band x prev close,
exit close en+lag (defer missing/limit-down), single stock, 10000 yuan,
100-share lot, sequential free=exit+1, random pick among same-day candidates.

GRID FROZEN BEFORE THIS RUN (printed first, not chosen on full sample here):
  open band 3: [0.95,0.96) / [0.96,0.97](original) / (0.97,0.98]
  rp60 max 3: 0.3 / 0.5(original) / 0.7
  exit lag 2: en+1(original) / en+2
  = 18 combos. Selection per fold: ONLY prior 3 calendar years, maximise
  train median terminal at 0.5% cost, eligibility train filled-median>=20,
  tie-break closer to original combo. Test = next calendar year, independent
  restart; also concatenated 2024-2026 sequential run with per-year selected
  params, vs fixed original params same years.
Panel starts 2020-09-28 (not 2018): rp60 needs 60d, entry window from
2021-01-04 as 359/376, so first fold train 2021-23 -> test 2024. Only 3 folds
(2024,2025,2026partial). Honesty: grid dimensions were informed by prior
full-sample variant work (376), so this tests parameter stability, it is NOT
pristine discovery-OOS. Paper only."""
import os, hashlib, math, time, itertools
from datetime import date
import numpy as np, pandas as pd
from scipy import stats
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
NSIM_SEL=int(os.environ.get("NSIM_SEL","2000")); NSIM=int(os.environ.get("NSIM","5000"))
COSTS=np.array([0.0025,0.005,0.01]); CLAB=["0.25%","0.5%","1%"]
BANDS=[(0.95,0.96,True,False,"0.95-0.96"),(0.96,0.97,True,True,"0.96-0.97orig"),(0.97,0.98,False,True,"0.97-0.98")]
RPS=[0.3,0.5,0.7]; LAGS=[1,2]
COMBOS=[(bi,rp,lag) for bi in range(3) for rp in RPS for lag in LAGS]
ORIG=(1,0.5,1)
def lab(c): return f"band{BANDS[c[0]][4]}|rp{c[1]}|en+{c[2]}"
print("GRID_FROZEN band3=[0.95,0.96)/[0.96,0.97]orig/(0.97,0.98] rp60=[0.3,0.5orig,0.7] lag=[en+1orig,en+2] combos=18")
print("SELECTION_FROZEN per fold train=prior3y only, max train median terminal@0.5%, elig filled_med>=20, tie=closer to orig; test=next year")
print(f"MANIFEST nsim_sel={NSIM_SEL} nsim_test={NSIM} trials=18 combos x3 folds=54 selection evals + fixed-orig comparator; seeds sel=379000+fold*100+combo_idx test=379500+yr concat=379600 randB=379700")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("NOTE task path data/bs_aligned_v2.npz does not exist; actual ~/workspace/18w-work/bs_aligned_v2.npz as 359/376")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape; di={x:i for i,x in enumerate(days)}
yrs=np.array([int(x[:4]) for x in days])
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} start_not_2018=True delisted_kept=panel_as_given(no-price/limit-down exit deferred, no valid exit dropped)")
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
s0=di["2021-01-04"]; e0=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0-1]} (t<2026-11-30) first_fold=train2021-23->test2024 (2020 panel too short for earlier 3y train)")
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy(); L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
stages=dict.fromkeys(["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band_orig"],0)
def build(combo,funnel=False):
    bi,rp_max,lag=combo; lo,hi,lo_inc,hi_inc,_=BANDS[bi]; sig={}
    for t in range(max(2,s0),e0):
        a=LU[t-1]
        if funnel: stages["lu_prev"]+=int(a.sum())
        a=a&~LU[t-2]
        if funnel: stages["no_lu_prev2"]+=int(a.sum())
        a=a&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)
        if funnel: stages["main_valid_nonST_price3"]+=int(a.sum())
        a=a&np.isfinite(rp60[t-1])&(rp60[t-1]<=rp_max)
        if funnel: stages["rp60_le05"]+=int(a.sum())
        cand=np.where(a)[0]
        if len(cand):
            op=O[t,cand]/Cf[t-1,cand]
            keep=cand[((op>=lo) if lo_inc else (op>lo))&((op<=hi) if hi_inc else (op<hi))]
            if funnel: stages["open_band_orig"]+=int(len(keep))
            if len(keep): sig[t]=keep.astype(int)
    return sig
def prep(cand_by_day,exit_lag):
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
SIG={}; PREP={}
for c in COMBOS:
    SIG[c]=build(c,funnel=(c==ORIG)); PREP[c]=prep(SIG[c],c[2])
print("FUNNEL_ORIG "+" ".join(f"{k}={v}" for k,v in stages.items())+f" signal_days={len(SIG[ORIG])}")
for c in COMBOS:
    per={y:sum(len(SIG[c][t]) for t in SIG[c] if yrs[t]==y) for y in range(2021,2027)}
    tot=sum(len(v[0]) for v in PREP[c].values()); inv=sum(int((~v[3]).sum()) for v in PREP[c].values())
    print(f"COMBO {lab(c)} signals={sum(per.values())} by_year={per} days={len(SIG[c])} no_valid_exit={inv}")
# EW bench + weeks (OOS window 2024..e0)
elig=np.zeros_like(valid); elig[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig.sum(axis=1); ew_r=np.where(cnt>0,np.where(elig,R,0).sum(axis=1)/np.maximum(cnt,1),0.0); ew_r[0]=0
oos0=min(i for i in range(T) if yrs[i]==2024)
wk_key={}
for t in range(oos0,e0+1):
    y,m,dd=map(int,days[t].split("-")); wk_key[t]=date(y,m,dd).isocalendar()[:2]
weeks=sorted(set(wk_key.values())); wk_idx={k:i for i,k in enumerate(weeks)}
ew_wk=np.zeros(len(weeks))
for t in range(oos0,e0+1): ew_wk[wk_idx[wk_key[t]]]+=math.log1p(ew_r[t])
def ew_stats(a,b):
    term=float(np.prod(1+ew_r[a:b+1])); eq=np.cumprod(1+ew_r[a:b+1])
    return term,float((eq/np.maximum.accumulate(eq)-1).min())
ew_term,ew_mdd=ew_stats(oos0,e0)
print(f"BENCH_EW_OOS2024-26 terminal={ew_term:.4f} mdd={ew_mdd:.4f} weeks={len(weeks)} window={days[oos0]}..{days[e0]}")
for y in (2024,2025,2026):
    a=min(i for i in range(T) if yrs[i]==y); b=max(i for i in range(e0+1) if yrs[i]==y)
    print(f"BENCH_EW_YEAR {y} terminal={ew_stats(a,b)[0]:.4f}")
# random B pool on original signal days (376 def), OOS use
poolB={}
for t in sorted(SIG[ORIG]):
    bp=np.where(main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(O[t]))[0]
    gap=O[t,bp]/Cf[t-1,bp]-1; band=bp[(gap>=-0.04)&(gap<=-0.03)]
    sset=set(SIG[ORIG][t].tolist()); poolB[t]=np.array([i for i in band if i not in sset],dtype=int)
PREPB=prep(poolB,1)
def simulate(day_items,seed,n,weekly=False):
    """day_items: sorted list of (en, cand_idx_array, prep_tuple)."""
    rng=np.random.default_rng(seed)
    free=np.full(n,day_items[0][0] if day_items else s0,dtype=int)
    logterm=np.zeros((n,3)); eq=np.ones((n,3)); peak=np.ones((n,3)); mdd=np.zeros((n,3)); ntr=np.zeros(n,dtype=int)
    wk=np.zeros((n,len(weeks))) if weekly else None
    filled_wk=np.zeros((n,len(weeks)),dtype=bool) if weekly else None
    for en,idx,pr in day_items:
        if len(idx)==0: continue
        x,r,f,ok=pr; j=rng.integers(len(idx),size=n)
        active=(en>=free)&ok[j]
        if not active.any(): continue
        free=np.where(active,x[j]+1,free); rec=active&(f[j]>0)
        if rec.any():
            fac=np.where(rec[:,None],1+f[j][:,None]*(r[j][:,None]-COSTS[None,:]),1.0)
            logterm+=np.log(fac); eq*=fac; peak=np.maximum(peak,eq); mdd=np.minimum(mdd,eq/peak-1); ntr+=rec
            if weekly and en in wk_key:
                wk[:,wk_idx[wk_key[en]]]+=np.log(fac[:,1]); filled_wk[rec,wk_idx[wk_key[en]]]=True
    return dict(term=np.exp(logterm),mdd=mdd,ntr=ntr,wk=wk,filled_wk=filled_wk.sum(axis=1) if weekly else None)
def items(combo,yset):
    return [(t,SIG[combo][t],PREP[combo][t]) for t in sorted(SIG[combo]) if yrs[t] in yset]
def q3(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
def dist_to_orig(c): return abs(c[0]-1)+abs(RPS.index(c[1])-1)+abs(c[2]-1)
FOLDS=[({2021,2022,2023},2024),({2022,2023,2024},2025),({2023,2024,2025},2026)]
selected={}
for fi,(train_y,test_y) in enumerate(FOLDS):
    rows=[]
    for ci,c in enumerate(COMBOS):
        o=simulate(items(c,train_y),379000+fi*100+ci,NSIM_SEL)
        rows.append((c,float(np.median(o['term'][:,1])),float(np.median(o['ntr'])),
                     float(np.percentile(o['term'][:,1],10)),float(np.median(o['mdd'][:,1]))))
    elig_rows=[r for r in rows if r[2]>=20]
    ranked=sorted(elig_rows,key=lambda r:(-r[1],dist_to_orig(r[0])))
    sel=ranked[0][0]; selected[test_y]=sel
    orig_row=[r for r in rows if r[0]==ORIG][0]
    orig_rank=1+sum(1 for r in elig_rows if r[1]>orig_row[1])
    print(f"FOLD test={test_y} train={sorted(train_y)} SELECTED {lab(sel)} train_med05={ranked[0][1]:.4f} train_p10={ranked[0][3]:.4f} train_ntr_med={ranked[0][2]:.0f} train_MDDmed={ranked[0][4]:.4f}")
    print(f"FOLD test={test_y} RUNNERUP {lab(ranked[1][0])} train_med05={ranked[1][1]:.4f} ntr_med={ranked[1][2]:.0f} | ORIG {lab(ORIG)} train_med05={orig_row[1]:.4f} ntr_med={orig_row[2]:.0f} rank_among_elig={orig_rank}/{len(elig_rows)} inelig={len(rows)-len(elig_rows)}")
    for r in sorted(rows,key=lambda r:-r[1]):
        print(f"  TRAINRANK test={test_y} {lab(r[0])} med05={r[1]:.4f} p10={r[3]:.4f} ntr_med={r[2]:.0f} MDDmed={r[4]:.4f}{' INELIG' if r[2]<20 else ''}")
    # test year independent restart: selected vs original
    for tag,c in (("SELECTED",sel),("ORIG",ORIG)):
        o=simulate(items(c,{test_y}),379500+test_y,NSIM)  # same seed: identical when selected==orig
        ns=sum(len(SIG[c][t]) for t in SIG[c] if yrs[t]==test_y)
        print(f"TEST {test_y}{'partial' if test_y==2026 else ''} {tag} {lab(c)} signals={ns} ntr_med={np.median(o['ntr']):.0f} p10={np.percentile(o['ntr'],10):.0f} p90={np.percentile(o['ntr'],90):.0f} "
              +" ".join(f"fin{CLAB[i]} {q3(o['term'][:,i])}" for i in range(3))
              +f" MDDmed05={np.median(o['mdd'][:,1]):.4f} share>1_05={np.mean(o['term'][:,1]>1):.3f}")
print(f"SELECTED_BY_YEAR { {y:lab(c) for y,c in selected.items()} } distinct={len(set(selected.values()))}/3 orig_selected={sum(1 for c in selected.values() if c==ORIG)}/3")
# concatenated OOS sequential with per-year selected params vs fixed orig vs randomB
concat_items=[]
for y in (2024,2025,2026): concat_items+=items(selected[y],{y})
concat_items=sorted(concat_items,key=lambda z:z[0])
arms={"OOS_SELECTED":(concat_items,379600),"OOS_ORIG":(items(ORIG,{2024,2025,2026}),379601),
      "RANDOM_B":([(t,poolB[t],PREPB[t]) for t in sorted(poolB) if yrs[t]>=2024],379700)}
res={}
for tag,(it,seed) in arms.items():
    o=simulate(it,seed,NSIM,weekly=True); res[tag]=o
    print(f"CONCAT {tag} ntr_med={np.median(o['ntr']):.0f} p10={np.percentile(o['ntr'],10):.0f} p90={np.percentile(o['ntr'],90):.0f} filled_weeks_med={np.median(o['filled_wk']):.0f}/{len(weeks)} "
          +" ".join(f"fin{CLAB[i]} {q3(o['term'][:,i])} share>1={np.mean(o['term'][:,i]>1):.3f}" for i in range(3))
          +f" MDDmed05={np.median(o['mdd'][:,1]):.4f} MDDp10_05={np.percentile(o['mdd'][:,1],10):.4f}")
# two-segment within OOS: 2024-25 vs 2026 (selected params per year, independent restart)
for labseg,yset in (("2024-25",{2024,2025}),("2026partial",{2026})):
    it=[]
    for y in sorted(yset): it+=items(selected[y],{y})
    o=simulate(sorted(it,key=lambda z:z[0]),379650+len(yset),NSIM)
    oo=simulate(items(ORIG,yset),379660+len(yset),NSIM)
    print(f"SEGMENT_OOS {labseg} SELECTED ntr_med={np.median(o['ntr']):.0f} fin05 {q3(o['term'][:,1])} MDDmed05={np.median(o['mdd'][:,1]):.4f} | ORIG ntr_med={np.median(oo['ntr']):.0f} fin05 {q3(oo['term'][:,1])} MDDmed05={np.median(oo['mdd'][:,1]):.4f}")
# weekly t vs EW and vs random B (median draws)
for tag in arms:
    diff=res[tag]['wk']-ew_wk[None,:]; ts=diff.mean(1)/(diff.std(1,ddof=1)/math.sqrt(len(weeks)))
    mi=int(np.argsort(res[tag]['term'][:,1])[NSIM//2]); tt,pp=stats.ttest_1samp(diff[mi],0)
    print(f"WEEKLY {tag} vs EW weeks={len(weeks)} per-draw t med={np.median(ts):.2f} p10={np.percentile(ts,10):.2f} p90={np.percentile(ts,90):.2f} median_draw t={tt:.2f} p={pp:.4f}")
for tag in ("OOS_SELECTED","OOS_ORIG"):
    bi=int(np.argsort(res[tag]['term'][:,1])[NSIM//2]); ri=int(np.argsort(res['RANDOM_B']['term'][:,1])[NSIM//2])
    dd_=res[tag]['wk'][bi]-res['RANDOM_B']['wk'][ri]; tt,pp=stats.ttest_1samp(dd_,0)
    b=np.median(res[tag]['term'][:,1])
    print(f"WEEKLY {tag}med_minus_RANDOM_Bmed t={tt:.2f} p={pp:.4f} | RANDOM_B fin05med={np.median(res['RANDOM_B']['term'][:,1]):.4f} {tag}med_pctile={100*np.mean(res['RANDOM_B']['term'][:,1]<b):.2f}")
# event layer: selected-combo test signals pooled + per year; best/worst 10
ev=[]
for y in (2024,2025,2026):
    c=selected[y]
    for en in sorted(SIG[c]):
        if yrs[en]!=y: continue
        x,r,f,ok=PREP[c][en]
        for k,i in enumerate(SIG[c][en]):
            if ok[k]: ev.append((days[en],syms[i],float(r[k]),days[x[k]],lab(c)))
evr=np.array([e[2] for e in ev])
print(f"EVENT_OOS_SELECTED n={len(ev)} mean={evr.mean():+.4f} median={np.median(evr):+.4f} win={np.mean(evr>0):.3f} t={evr.mean()/(evr.std(ddof=1)/math.sqrt(len(evr))):.2f} net05_mean={evr.mean()-0.005:+.4f}")
for y in (2024,2025,2026):
    v=np.array([e[2] for e in ev if e[0].startswith(str(y))])
    print(f"EVENT_OOS_YEAR {y} n={len(v)} mean={v.mean():+.4f} median={np.median(v):+.4f} win={np.mean(v>0):.3f}")
for tag,sel in (("BEST10",sorted(ev,key=lambda e:-e[2])[:10]),("WORST10",sorted(ev,key=lambda e:e[2])[:10])):
    for e in sel: print(f"{tag} entry={e[0]} sym={e[1]} gross={e[2]:+.4f} exit={e[3]} combo={e[4]}")
# stability diagnostic: how often each dimension value selected; orig train rank already printed
print(f"STABILITY band_sel={[selected[y][0] for y in (2024,2025,2026)]} rp_sel={[selected[y][1] for y in (2024,2025,2026)]} lag_sel={[selected[y][2] for y in (2024,2025,2026)]}")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE only 3 folds, 2026 partial; grid dims informed by prior full-sample variants -> parameter-stability test, not pristine OOS; auction fill/slippage 未核实; same-day candidates not independent; selection criterion rewards compounding/more trades. Paper only.")
