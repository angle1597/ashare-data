#!/usr/bin/env python3
"""430: W4 holiday/month-end/Friday effect. Signal day = entry day t.
Groups (pre-defined, 5 cells): pre-holiday last day (cal gap to next trading
day >3), post-holiday first day (cal gap from prev trading day >3; normal
weekend=3, so >3 proxies long holiday, labelled proxy), month-end last 3
trading days, month-start first 3 trading days (symmetric def, assumption),
Friday entry. Event means + Welch vs complement, Bonferroni x5.
Exclusion: drop all signals on group days, re-simulate terminal (same seed).
W4 def as 359/376/392/417. Paper only. allow_pickle=False."""
import os, hashlib, math, time
from datetime import date
import numpy as np, pandas as pd
from scipy import stats
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
NSIM=int(os.environ.get("NSIM","5000")); COSTS=np.array([0.0025,0.005,0.01]); CLAB=["0.25%","0.5%","1%"]
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print(f"MANIFEST nsim={NSIM} trials=1 main rule + 5 calendar cells (no selection) seeds main=430001 randB=430003 load=allow_pickle=False")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape; di={x:i for i,x in enumerate(days)}
yrs=np.array([int(x[:4]) for x in days]); mos=np.array([int(x[5:7]) for x in days])
dobj=[date(*map(int,x.split("-"))) for x in days]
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
# calendar group flags per trading day index t (full panel calendar)
gap_prev=np.full(T,0); gap_next=np.full(T,0)
for t in range(1,T): gap_prev[t]=(dobj[t]-dobj[t-1]).days
for t in range(T-1): gap_next[t]=(dobj[t+1]-dobj[t]).days
# position within month (trading days, full panel)
pos_in_month=np.zeros(T,dtype=int); rev_in_month=np.zeros(T,dtype=int)
from collections import defaultdict
bym=defaultdict(list)
for t in range(T): bym[(yrs[t],mos[t])].append(t)
for k,ts in bym.items():
    for i,t in enumerate(ts): pos_in_month[t]=i; rev_in_month[t]=len(ts)-1-i
GROUPS={
 "pre_holiday_last": np.array([gap_next[t]>3 for t in range(T)]),
 "post_holiday_first": np.array([gap_prev[t]>3 for t in range(T)]),
 "month_end_last3": rev_in_month<=2,
 "month_start_first3": pos_in_month<=2,
 "friday": np.array([dobj[t].weekday()==4 for t in range(T)]),
}
for k,g in GROUPS.items():
    print(f"CALENDAR {k} days_in_window={int(g[s0:e0].sum())}/{e0-s0} share={g[s0:e0].mean():.3f}")
# list post-holiday dates in window for audit
print("POST_HOLIDAY_DATES "+" ".join(f"{days[t]}(gap{gap_prev[t]})" for t in range(s0,e0) if gap_prev[t]>3))
print("PRE_HOLIDAY_DATES "+" ".join(f"{days[t]}(gap{gap_next[t]})" for t in range(s0,e0) if gap_next[t]>3))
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
PREP={"baseline":prep(sig),"B":prep(poolB)}
for lab in PREP:
    tot=sum(len(v[0]) for v in PREP[lab].values()); inv=sum(int((~v[3]).sum()) for v in PREP[lab].values()); f0=sum(int((v[2]<=0).sum()) for v in PREP[lab].values())
    print(f"PREP {lab}: cand_entries={tot} no_valid_exit={inv} lot_f0={f0}")
wk_key={t:date(*map(int,days[t].split("-"))).isocalendar()[:2] for t in range(s0,e0+1)}
weeks=sorted(set(wk_key.values())); wk_idx={k:i for i,k in enumerate(weeks)}
ew_wk=np.zeros(len(weeks))
for t in range(s0,e0+1): ew_wk[wk_idx[wk_key[t]]]+=math.log1p(ew_r[t])
ew_term=float(np.prod(1+ew_r[s0:e0+1])); ew_eq=np.cumprod(1+ew_r[s0:e0+1]); ew_mdd=float((ew_eq/np.maximum.accumulate(ew_eq)-1).min())
print(f"BENCH EW terminal={ew_term:.4f} mdd={ew_mdd:.4f} weeks={len(weeks)}")
ev=[]
for en,idx in sig.items():
    x,r,f,ok=PREP["baseline"][en]
    for k,i in enumerate(idx):
        if ok[k]: ev.append(dict(t=en,sym=syms[i],r=float(r[k])))
ev.sort(key=lambda e:(e["t"],e["sym"]))
def simulate(cand,prep_,seed,entry_days,n=NSIM,weekly=False):
    rng=np.random.default_rng(seed); free=np.full(n,s0,dtype=int)
    logterm=np.zeros((n,3)); eq=np.ones((n,3)); peak=np.ones((n,3)); mdd=np.zeros((n,3)); ntr=np.zeros(n,dtype=int)
    wk=np.zeros((n,len(weeks))) if weekly else None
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
    return dict(term=np.exp(logterm),mdd=mdd,ntr=ntr,wk=wk)
def q3(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
all_days=sorted(sig)
res=simulate(sig,PREP["baseline"],430001,all_days,weekly=True)
resB=simulate(poolB,PREP["B"],430003,all_days)
print(f"ARM baseline ntr med={np.median(res['ntr']):.0f} p10={np.percentile(res['ntr'],10):.0f} p90={np.percentile(res['ntr'],90):.0f}")
for ci in range(3):
    print(f"ARM baseline cost={CLAB[ci]} FIN {q3(res['term'][:,ci])} share>1={np.mean(res['term'][:,ci]>1):.4f} MDDmed={np.median(res['mdd'][:,ci]):.4f}")
print(f"ARM B ntr med={np.median(resB['ntr']):.0f}")
for ci in range(3):
    print(f"ARM B cost={CLAB[ci]} FIN {q3(resB['term'][:,ci])} MDDmed={np.median(resB['mdd'][:,ci]):.4f}")
b=np.median(res['term'][:,1]); print(f"RANDOM B cost=0.5% W4med={b:.4f} pctile={100*np.mean(resB['term'][:,1]<b):.2f} n_ge={int((resB['term'][:,1]>=b).sum())}/{NSIM}")
for lab,yset in (("2021-23",{2021,2022,2023}),("2024-26",{2024,2025,2026})):
    ed=[t for t in all_days if yrs[t] in yset]
    o=simulate(sig,PREP["baseline"],430050+len(ed),ed)
    print(f"SEGMENT {lab} independent signals={sum(len(sig[t]) for t in ed)} days={len(ed)} ntr_med={np.median(o['ntr']):.0f} "+" ".join(f"fin{CLAB[ci]} {q3(o['term'][:,ci])}" for ci in range(3))+f" MDDmed05={np.median(o['mdd'][:,1]):.4f} share>1_05={np.mean(o['term'][:,1]>1):.3f}")
diff=res['wk']-ew_wk[None,:]; ts=diff.mean(1)/(diff.std(1,ddof=1)/math.sqrt(len(weeks)))
mi=int(np.argsort(res['term'][:,1])[NSIM//2]); tt,pp=stats.ttest_1samp(diff[mi],0)
print(f"WEEKLY baseline vs EW weeks={len(weeks)} per-draw t med={np.median(ts):.2f} p10={np.percentile(ts,10):.2f} p90={np.percentile(ts,90):.2f} median_draw t={tt:.2f} p={pp:.4f}")
def evstat(v):
    v=np.asarray(v,float); n=len(v)
    if n==0: return "n=0"
    m=v.mean(); sd=v.std(ddof=1) if n>1 else 0.0; se=sd/math.sqrt(n) if n>1 else float('nan')
    crit=stats.t.ppf(0.975,n-1) if n>1 else float('nan')
    return f"n={n} mean={m:+.4f} net05={m-0.005:+.4f} med={np.median(v):+.4f} win={np.mean(v>0):.3f} sd={sd:.4f} CI95=[{m-crit*se:+.4f},{m+crit*se:+.4f}]"
print(f"EVENT_ALL {evstat([e['r'] for e in ev])} signal_days={len(sig)}")
for y in range(2021,2027):
    print(f"EVENT_YEAR {y} {evstat([e['r'] for e in ev if yrs[e['t']]==y])}")
# ---- 5 calendar cells: event layer + Welch vs complement + Bonferroni x5
print("BONFERRONI cells=5 alpha_per_cell=0.0100 (family 0.05)")
for name,g in GROUPS.items():
    vin=[e['r'] for e in ev if g[e['t']]]; vout=[e['r'] for e in ev if not g[e['t']]]
    din=len(set(e['t'] for e in ev if g[e['t']])); dout=len(set(e['t'] for e in ev if not g[e['t']]))
    if len(vin)>1 and len(vout)>1:
        tw,pw=stats.ttest_ind(vin,vout,equal_var=False)
    else: tw,pw=float('nan'),float('nan')
    print(f"CELL {name} in_days={din} out_days={dout}")
    print(f"CELL {name} IN  {evstat(vin)}")
    print(f"CELL {name} OUT {evstat(vout)}")
    print(f"CELL {name} DIFF mean_in-mean_out={np.mean(vin)-np.mean(vout):+.4f} welch_t={tw:.2f} p={pw:.4f} p_bonf5={min(1,5*pw):.4f} sig_bonf={pw<0.01}")
    # by period split for the cell (descriptive)
    for lab,cond in (("2021-23",lambda y:y<=2023),("2024-26",lambda y:y>=2024)):
        print(f"CELL {name} {lab} IN {evstat([e['r'] for e in ev if g[e['t']] and cond(yrs[e['t']])])}")
# overlaps
names=list(GROUPS)
for i in range(len(names)):
    for j in range(i+1,len(names)):
        ov=[e for e in ev if GROUPS[names[i]][e['t']] and GROUPS[names[j]][e['t']]]
        if ov: print(f"OVERLAP {names[i]} & {names[j]} events={len(ov)} days={len(set(e['t'] for e in ov))}")
# ---- exclusion terminals (same seed 430001; note rng stream shifts when days dropped)
for name,g in GROUPS.items():
    ed=[t for t in all_days if not g[t]]
    o=simulate(sig,PREP["baseline"],430001,ed)
    print(f"EXCLUDE {name} dropped_signal_days={len(all_days)-len(ed)} dropped_signals={sum(len(sig[t]) for t in all_days if g[t])} kept_days={len(ed)} ntr_med={np.median(o['ntr']):.0f} "+" ".join(f"fin{CLAB[ci]} {q3(o['term'][:,ci])}" for ci in range(3))+f" MDDmed05={np.median(o['mdd'][:,1]):.4f} share>1_05={np.mean(o['term'][:,1]>1):.3f} delta_med05_vs_base={np.median(o['term'][:,1])-b:+.4f} ratio_med05={np.median(o['term'][:,1])/b:.4f}")
# also exclude union of all 5 (descriptive, extra cell not in Bonferroni family)
union=np.zeros(T,dtype=bool)
for g in GROUPS.values(): union|=g
ed=[t for t in all_days if not union[t]]
o=simulate(sig,PREP["baseline"],430001,ed)
print(f"EXCLUDE union_all5 dropped_signal_days={len(all_days)-len(ed)} dropped_signals={sum(len(sig[t]) for t in all_days if union[t])} kept_days={len(ed)} ntr_med={np.median(o['ntr']):.0f} "+" ".join(f"fin{CLAB[ci]} {q3(o['term'][:,ci])}" for ci in range(3))+f" MDDmed05={np.median(o['mdd'][:,1]):.4f} delta_med05_vs_base={np.median(o['term'][:,1])-b:+.4f} ratio_med05={np.median(o['term'][:,1])/b:.4f}")
print(f"EVENT union IN {evstat([e['r'] for e in ev if union[e['t']]])}")
print(f"EVENT union OUT {evstat([e['r'] for e in ev if not union[e['t']]])}")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE holiday=calendar-gap>3 proxy (normal weekend=3; single-day holiday adjacent to weekend also >3, long holiday same flag; official holiday calendar 未核实); month_start=first3 symmetric assumption; signal day=entry t (limit-up day is t-1, group of t-1 not tested); cells overlap, Welch ignores same-day clustering; exclusion rng stream shifts (same seed, fewer draws) so delta includes抽选噪声; rule full-sample chosen, no true OOS; auction fill/slippage 未核实. Paper only.")
