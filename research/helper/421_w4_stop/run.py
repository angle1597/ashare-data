#!/usr/bin/env python3
"""421: W4 exit-rule comparison A en+1 close vs B en+1 open vs C stop-3%.
C: T+1 constraint, earliest en+1: if en+1 open <= buy*0.97 sell at that open,
else sell en+1 close. No intraday/minute version (未核实, not done).
W4 frozen (396 ORIG): t-1 limit-up (valid & R>=9.5%), no LU t-2, main board,
valid t-1, PIT non-ST t-1, close t-1>=3, rp60(t-1)<=0.5, entry t open with
open/prevclose in [0.96,0.97]. Hold N = exit at close of en+N (N=1 is the
original T+1 earliest exit; same-day exit is NOT allowed), deferred while
exit day has no price or is sealed limit-down (valid & R<=-9.5%).
Single-stock sequential, 1万, 100-share lot fill fraction (396 calibre),
common random numbers: candidate index pre-drawn per signal day x sim, shared
across N (paired). Costs 0.25/0.5/1% round-trip on filled fraction.
Entry window 2021-01-04..2026-11-30 (396 comparability); panel to 2026-12-08
only serves deferred exits. Trials: 3 arms x 3 costs, no search; exit rule chosen
after seeing W4 -> comparison, not pristine OOS. Paper only."""
import os, hashlib, math, time
from datetime import date
import numpy as np, pandas as pd
from scipy import stats
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
NSIM=int(os.environ.get("NSIM","5000")); HOLDS=["A_close","B_open","C_stop3"]
COSTS=np.array([0.0025,0.005,0.01]); CLAB=["0.25%","0.5%","1%"]
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz",f"{W}/turn_aligned_v2.npz"):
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
print(f"WINDOW entry {days[s0]}..{days[e0-1]} data_cutoff={days[-1]}")
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy(); L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
stages=dict.fromkeys(["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band_096_097"],0)
sig={}
for t in range(max(2,s0),e0):
    a=LU[t-1]; stages["lu_prev"]+=int(a.sum())
    a=a&~LU[t-2]; stages["no_lu_prev2"]+=int(a.sum())
    a=a&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3); stages["main_valid_nonST_price3"]+=int(a.sum())
    a=a&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5); stages["rp60_le05"]+=int(a.sum())
    cand=np.where(a)[0]
    if len(cand):
        op=O[t,cand]/Cf[t-1,cand]
        keep=cand[(op>=0.96)&(op<=0.97)]; stages["open_band_096_097"]+=int(len(keep))
        if len(keep): sig[t]=keep.astype(int)
print("FUNNEL "+" ".join(f"{k}={v}" for k,v in stages.items())+f" signal_days={len(sig)} signals={sum(len(v) for v in sig.values())}")
def prep(arm):
    # sellable(day,idx): finite close and not sealed limit-down proxy (valid & R<=-9.5%), same proxy as 399
    out={}
    for en,idx in sig.items():
        buy=O[en,idx]
        # decision day d0 = first day >=en+1 with finite open&close (suspension/no-price deferral)
        d0=np.full(len(idx),en+1,dtype=int)
        for _ in range(T):
            xc=np.minimum(d0,T-1)
            bad=(d0<T)&(~np.isfinite(O[xc,idx])|~np.isfinite(C[xc,idx]))
            if not bad.any(): break
            d0=np.where(bad,d0+1,d0)
        dc=np.minimum(d0,T-1)
        trig=(arm=="C_stop3")&(d0<T)&np.isfinite(O[dc,idx])&(O[dc,idx]<=buy*0.97)
        use_open=(arm=="B_open")|trig
        x=d0.copy()
        for _ in range(T):
            xc=np.minimum(x,T-1)
            bad=(x<T)&(~np.isfinite(C[xc,idx])|(valid[xc,idx]&(R[xc,idx]<=-0.095)))
            if not bad.any(): break
            x=np.where(bad,x+1,x)
        ok=(x<T)&np.isfinite(C[np.minimum(x,T-1),idx])&(x>en); xc=np.minimum(x,T-1)
        sell_px=np.where(use_open,O[xc,idx],C[xc,idx])
        ok=ok&np.isfinite(sell_px)&(sell_px>0)
        r=np.where(ok,sell_px/buy-1,0.0); p=buy
        sh=np.where(np.isfinite(p)&(p>0),(10000.0//(np.where(p>0,p,np.nan)*100))*100,0)
        f=np.where(sh>0,sh*p/10000.0,0.0); out[en]=(x,r,f,ok,trig,use_open)
    return out
PREP={h:prep(h) for h in HOLDS}
for h in HOLDS:
    inv=sum(int((~v[3]).sum()) for v in PREP[h].values())
    defer=sum(int((v[0]-(en+1))[v[3]].sum()) for en,v in PREP[h].items())
    ntrig=sum(int(v[4].sum()) for v in PREP[h].values())
    print(f"ARM {h} no_valid_exit={inv} defer_days_total={defer} stop_triggers={ntrig} signals_by_year="+
          str({y:sum(len(sig[t]) for t in sig if yrs[t]==y) for y in range(2021,2027)}))
# common random numbers
rng=np.random.default_rng(399000)
DRAW={t:rng.integers(len(sig[t]),size=NSIM) for t in sorted(sig)}
# EW bench
elig=np.zeros_like(valid); elig[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig.sum(axis=1); ew_r=np.where(cnt>0,np.where(elig,R,0).sum(axis=1)/np.maximum(cnt,1),0.0); ew_r[0]=0
def ew_stats(a,b):
    eq=np.cumprod(1+ew_r[a:b+1]); return float(eq[-1]),float((eq/np.maximum.accumulate(eq)-1).min())
print(f"BENCH_EW full terminal={ew_stats(s0,e0)[0]:.4f} mdd={ew_stats(s0,e0)[1]:.4f} window={days[s0]}..{days[e0]}")
for y in range(2021,2027):
    a=min(i for i in range(T) if yrs[i]==y and i>=s0); b=max(i for i in range(e0+1) if yrs[i]==y)
    print(f"BENCH_EW_YEAR {y} terminal={ew_stats(a,b)[0]:.4f}")
for lab,a,b in (("2021-23",s0,max(i for i in range(T) if days[i]<="2023-12-29")),
                ("2024-26",min(i for i in range(T) if yrs[i]==2024),e0)):
    print(f"BENCH_EW_SEG {lab} terminal={ew_stats(a,b)[0]:.4f} mdd={ew_stats(a,b)[1]:.4f}")
# weeks over full window
wk_key={t:date(*map(int,days[t].split("-"))).isocalendar()[:2] for t in range(s0,T)}
weeks=sorted(set(wk_key.values())); wk_idx={k:i for i,k in enumerate(weeks)}
ew_wk=np.zeros(len(weeks))
for t in range(s0,e0+1): ew_wk[wk_idx[wk_key[t]]]+=math.log1p(ew_r[t])
AR=np.arange(NSIM)
WIDX={h:{en:np.array([wk_idx[wk_key[min(int(v),T-1)]] for v in PREP[h][en][0]]) for en in sig} for h in HOLDS}
def simulate(hold,day_list,weekly=False):
    free=np.full(NSIM,day_list[0] if day_list else s0,dtype=int)
    eq=np.ones((NSIM,3)); peak=np.ones((NSIM,3)); mdd=np.zeros((NSIM,3)); ntr=np.zeros(NSIM,dtype=int)
    wk=np.zeros((NSIM,len(weeks))) if weekly else None
    for en in day_list:
        if en not in sig: continue
        x,r,f,ok,trig,use_open=PREP[hold][en]; j=DRAW[en]
        active=(en>=free)&ok[j]
        if not active.any(): continue
        free=np.where(active,x[j]+1,free); rec=active&(f[j]>0)
        if rec.any():
            fac=np.where(rec[:,None],1+f[j][:,None]*(r[j][:,None]-COSTS[None,:]),1.0)
            eq*=fac; peak=np.maximum(peak,eq); mdd=np.minimum(mdd,eq/peak-1); ntr+=rec
            if weekly:
                widx=WIDX[hold][en][j]
                np.add.at(wk,(AR,widx),np.where(rec,np.log(fac[:,1]),0.0))
    return dict(term=eq,mdd=mdd,ntr=ntr,wk=wk)
def q3(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
all_days=[t for t in range(s0,e0)]
res={}
for h in HOLDS:
    o=simulate(h,[t for t in all_days if t in sig],weekly=True); res[h]=o
    diff=o['wk']-ew_wk[None,:]; ts=diff.mean(1)/(diff.std(1,ddof=1)/math.sqrt(len(weeks)))
    print(f"FULL {h} ntr_med={np.median(o['ntr']):.0f} ntr_p10={np.percentile(o['ntr'],10):.0f} ntr_p90={np.percentile(o['ntr'],90):.0f} "
          +" ".join(f"fin{CLAB[i]} {q3(o['term'][:,i])} share>1={np.mean(o['term'][:,i]>1):.3f}" for i in range(3))
          +f" MDDmed05={np.median(o['mdd'][:,1]):.4f} MDDp10_05={np.percentile(o['mdd'][:,1],10):.4f} weekly_t_vs_EW_med={np.median(ts):.2f} weeks={len(weeks)}")
# paired hold vs hold1 (same draws): terminal log diff across sims + weekly mean-curve diff t
for h in HOLDS[1:]:
    ld=np.log(res[h]['term'][:,1])-np.log(res['A_close']['term'][:,1])
    wd=res[h]['wk'].mean(0)-res['A_close']['wk'].mean(0)
    tstat,pv=stats.ttest_1samp(wd,0)
    print(f"PAIRED {h}_vs_A_close @0.5% logterm_diff med={np.median(ld):+.4f} p10={np.percentile(ld,10):+.4f} p90={np.percentile(ld,90):+.4f} "
          f"share_better={np.mean(ld>0):.3f} weekly_meandiff={wd.mean():+.5f} weekly_t={tstat:.2f} p={pv:.4f}")
for lab,a,b in (("2021-23",s0,max(i for i in range(T) if days[i]<="2023-12-29")),
                ("2024-26",min(i for i in range(T) if yrs[i]==2024),e0)):
    for h in HOLDS:
        o=simulate(h,[t for t in range(a,b) if t in sig])
        print(f"SEGMENT {lab} {h} ntr_med={np.median(o['ntr']):.0f} "
              +" ".join(f"fin{CLAB[i]} {q3(o['term'][:,i])}" for i in range(3))+f" MDDmed05={np.median(o['mdd'][:,1]):.4f}")
for y in range(2021,2027):
    dl=[t for t in range(s0,e0) if yrs[t]==y and t in sig]
    for h in HOLDS:
        o=simulate(h,dl)
        print(f"YEAR {y} {h} ntr_med={np.median(o['ntr']):.0f} fin0.5% {q3(o['term'][:,1])} fin1% med={np.median(o['term'][:,2]):.4f}")
for a_lab,b_lab in (("2021-01-04","2022-12-30"),("2022-01-04","2023-12-29"),("2023-01-03","2024-12-31"),
                    ("2024-01-02","2025-12-31"),("2025-01-02","2026-11-30")):
    a=di[next(x for x in days if x>=a_lab)]; b=max(i for i,x in enumerate(days) if x<=b_lab)
    for h in HOLDS:
        o=simulate(h,[t for t in range(a,b) if t in sig])
        print(f"ROLL2Y {days[a]}..{days[b]} {h} ntr_med={np.median(o['ntr']):.0f} fin0.5% {q3(o['term'][:,1])} MDDmed05={np.median(o['mdd'][:,1]):.4f}")
# event layer, all signals
for h in HOLDS:
    ev=[]; evy={y:[] for y in range(2021,2027)}
    for en in sorted(sig):
        x,r,f,ok,trig,use_open=PREP[h][en]; ev.extend(r[ok].tolist()); evy[int(yrs[en])].extend(r[ok].tolist())
    ev=np.array(ev); net=ev-0.005
    print(f"EVENT {h} n={len(ev)} mean_gross={ev.mean():+.4f} median_gross={np.median(ev):+.4f} win_gross={np.mean(ev>0):.3f} "
          f"net05_mean={net.mean():+.4f} t_net05={net.mean()/(net.std(ddof=1)/math.sqrt(len(net))):.2f} "
          f"p10={np.percentile(ev,10):+.4f} p90={np.percentile(ev,90):+.4f} "
          +" ".join(f"{y}:mean={np.mean(evy[y]):+.4f}(n={len(evy[y])})" for y in evy))
print(f"TRIALS 3 arms x 3 costs = 9 cells + segments/years/rolling (same 3 arms, no refit/search); NSIM={NSIM} paired common draws seed=399000")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE exit-rule choice after seeing W4 original -> comparison not pristine OOS; occupancy free=exit_day+1 for all arms (B open-sale same-day re-entry not allowed, conservative); C intraday/minute trigger 未核实 not done; auction open fill at 0.96-0.97 band slippage/queue 未核实; "
      "same-day candidates correlated, event t optimistic; exit deferral only no-price/sealed-LD proxy; 2026 partial to 2026-11-30 entry. Paper only.")
