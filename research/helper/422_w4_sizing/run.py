#!/usr/bin/env python3
"""422: W4 sizing fixed ticket vs full compounding vs half-Kelly (expanding PIT),
plus -25% drawdown brake variants and a full-sample Kelly DIAGNOSTIC (lookahead).
W4 frozen (396/421 A_close): t-1 limit-up (valid & R>=9.5%), no LU t-2, main board,
valid t-1, PIT non-ST t-1, close t-1>=3, rp60(t-1)<=0.5, entry t open with
open/prevclose in [0.96,0.97], exit en+1 close deferred while no price/sealed LD.
Arms (frozen pre-run, 7): fixed (1万 ticket additive, profit not reinvested),
full (f=lot fraction of equity, compounding), halfkelly_pit
(f*clip(0.5*mu_prior/var_prior,0,1), mu/var from own prior completed net trades
only, <20 trades mult=0.5), each of the three + brake25 (after a trade leaves
DD<=-25%, halve sizing until DD>-10%), diag_kelly_fullsample (full-sample
mu/var, lookahead, diagnostic only). Single-stock sequential, common random
numbers seed=399000 shared across arms/costs. Costs 0.25/0.5/1% on filled frac.
Entry 2021-01-04..2026-11-30. Paper only, no orders."""
import os, hashlib, math, time
from datetime import date
import numpy as np, pandas as pd
from scipy import stats
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
NSIM=int(os.environ.get("NSIM","5000")); 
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
PREP=prep("A_close")
inv=sum(int((~v[3]).sum()) for v in PREP.values())
defer=sum(int((v[0]-(en+1))[v[3]].sum()) for en,v in PREP.items())
print(f"EXIT A_close no_valid_exit={inv} defer_days_total={defer} signals_by_year="+
      str({y:sum(len(sig[t]) for t in sig if yrs[t]==y) for y in range(2021,2027)}))
# event layer + full-sample Kelly (DIAGNOSTIC ONLY, lookahead, not executable)
ev=np.array([r for en in sorted(sig) for r,ok in zip(PREP[en][1],PREP[en][3]) if ok])
for i,c in enumerate(COSTS):
    net=ev-c; print(f"EVENT cost{CLAB[i]} n={len(net)} mean_net={net.mean():+.4f} median_net={np.median(net):+.4f} "
                     f"win={np.mean(net>0):.3f} sd={net.std(ddof=1):.4f} kelly_fullsample={net.mean()/net.var(ddof=1):.4f} "
                     f"halfkelly_clip={min(max(0.5*net.mean()/net.var(ddof=1),0),1):.4f} DIAGNOSTIC_ONLY")
DIAG_MULT=np.array([min(max(0.5*(ev-c).mean()/(ev-c).var(ddof=1),0),1) for c in COSTS])
# common random numbers (same seed/draws as 421)
rng=np.random.default_rng(399000)
DRAW={t:rng.integers(len(sig[t]),size=NSIM) for t in sorted(sig)}
# EW bench
elig=np.zeros_like(valid); elig[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig.sum(axis=1); ew_r=np.where(cnt>0,np.where(elig,R,0).sum(axis=1)/np.maximum(cnt,1),0.0); ew_r[0]=0
def ew_stats(a,b):
    eq=np.cumprod(1+ew_r[a:b+1]); return float(eq[-1]),float((eq/np.maximum.accumulate(eq)-1).min())
print(f"BENCH_EW full terminal={ew_stats(s0,e0)[0]:.4f} mdd={ew_stats(s0,e0)[1]:.4f} window={days[s0]}..{days[e0]}")
for lab,a,b in (("2021-23",s0,max(i for i in range(T) if days[i]<="2023-12-29")),
                ("2024-26",min(i for i in range(T) if yrs[i]==2024),e0)):
    print(f"BENCH_EW_SEG {lab} terminal={ew_stats(a,b)[0]:.4f} mdd={ew_stats(a,b)[1]:.4f}")
wk_key={t:date(*map(int,days[t].split("-"))).isocalendar()[:2] for t in range(s0,T)}
weeks=sorted(set(wk_key.values())); wk_idx={k:i for i,k in enumerate(weeks)}
ew_wk=np.zeros(len(weeks))
for t in range(s0,e0+1): ew_wk[wk_idx[wk_key[t]]]+=math.log1p(ew_r[t])
AR=np.arange(NSIM)
WIDX={en:np.array([wk_idx[wk_key[min(int(v),T-1)]] for v in PREP[en][0]]) for en in sig}
ARMS=["fixed","full","halfkelly_pit","fixed_brake25","full_brake25","halfkelly_brake25","diag_kelly_fullsample"]
def simulate(arm,day_list,weekly=False):
    brake=arm.endswith("brake25"); base={"fixed_brake25":"fixed","full_brake25":"full","halfkelly_brake25":"halfkelly_pit"}.get(arm,arm)
    free=np.full(NSIM,day_list[0] if day_list else s0,dtype=int)
    eq=np.ones((NSIM,3)); peak=np.ones((NSIM,3)); mdd=np.zeros((NSIM,3)); ntr=np.zeros(NSIM,dtype=int)
    inbrake=np.zeros((NSIM,3),dtype=bool); ever25=np.zeros((NSIM,3),dtype=bool)
    first25=np.full((NSIM,3),-1,dtype=int); nbrake_tr=np.zeros((NSIM,3),dtype=int)
    mult_sum=np.zeros((NSIM,3)); kelly_mult_sum=np.zeros((NSIM,3))
    # expanding PIT Kelly stats per sim x cost: n, mean, M2 of prior net trade returns
    kn=np.zeros((NSIM,3)); kmean=np.zeros((NSIM,3)); kM2=np.zeros((NSIM,3))
    wk=np.zeros((NSIM,len(weeks))) if weekly else None
    for en in day_list:
        if en not in sig: continue
        x,r,f,ok,trig,use_open=PREP[en]; j=DRAW[en]
        active=(en>=free)&ok[j]&(f[j]>0)
        if not active.any(): continue
        free=np.where(active,x[j]+1,free)
        net=r[j][:,None]-COSTS[None,:]              # NSIM x 3
        if base=="halfkelly_pit":
            var=np.where(kn>1,kM2/np.maximum(kn-1,1),np.nan)
            km=np.where(kn<20,0.5,np.clip(0.5*kmean/np.where(var>0,var,np.nan),0,1))
            km=np.where(np.isfinite(km),km,0.0)
        elif base=="diag_kelly_fullsample":
            km=np.tile(DIAG_MULT,(NSIM,1))
        else:
            km=np.ones((NSIM,3))
        mult=km*(0.5 if brake else 1.0)**inbrake    # brake halves sizing while engaged
        frac=f[j][:,None]*mult                      # fraction of 1万 ticket / of equity
        old=eq.copy()
        if base=="fixed":
            eq=np.where(active[:,None],eq+frac*net,eq)          # additive, profit not reinvested
        else:
            eq=np.where(active[:,None],eq*(1+frac*net),eq)      # compounding on current equity
        peak=np.maximum(peak,eq); dd=eq/peak-1; mdd=np.minimum(mdd,dd)
        hit=active[:,None]&(dd<=-0.25)&~ever25
        first25=np.where(hit,ntr[:,None],first25); ever25|=active[:,None]&(dd<=-0.25)
        if brake:
            nbrake_tr+=active[:,None]&inbrake
            inbrake=np.where(active[:,None]&(~inbrake)&(dd<=-0.25),True,inbrake)
            inbrake=np.where(active[:,None]&inbrake&(dd>-0.10),False,inbrake)
        mult_sum+=np.where(active[:,None],frac,0.0); kelly_mult_sum+=np.where(active[:,None],km,0.0)
        # update PIT Kelly stats AFTER trade (only own completed trades)
        if base=="halfkelly_pit":
            kn_new=kn+active[:,None]
            delta=np.where(active[:,None],net-kmean,0.0)
            kmean=np.where(active[:,None],kmean+delta/np.maximum(kn_new,1),kmean)
            kM2=np.where(active[:,None],kM2+delta*(net-kmean),kM2); kn=kn_new
        ntr+=active
        if weekly:
            widx=WIDX[en][j]
            np.add.at(wk,(AR,widx),np.where(active,np.log(np.maximum(eq[:,1],1e-12)/np.maximum(old[:,1],1e-12)),0.0))
    return dict(term=eq,mdd=mdd,ntr=ntr,wk=wk,ever25=ever25,first25=first25,nbrake=nbrake_tr,
                avgfrac=mult_sum/np.maximum(ntr[:,None],1),avgkm=kelly_mult_sum/np.maximum(ntr[:,None],1))
def q3(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
all_days=[t for t in range(s0,e0) if t in sig]
res={}
for arm in ARMS:
    o=simulate(arm,all_days,weekly=True); res[arm]=o
    diff=o['wk']-ew_wk[None,:]; ts=diff.mean(1)/(diff.std(1,ddof=1)/math.sqrt(len(weeks)))
    print(f"FULL {arm} ntr_med={np.median(o['ntr']):.0f} "
          +" ".join(f"fin{CLAB[i]} {q3(o['term'][:,i])} MDDmed={np.median(o['mdd'][:,i]):.4f} MDDp10={np.percentile(o['mdd'][:,i],10):.4f} "
                    f"everDD25={np.mean(o['ever25'][:,i]):.3f} avgfrac={np.median(o['avgfrac'][:,i]):.4f}" for i in range(3))
          +f" weekly_t_vs_EW_med={np.median(ts):.2f} weeks={len(weeks)}")
    f25=o['first25'][:,1]; hit=f25>=0
    print(f"DD25 {arm} @0.5% ever={np.mean(o['ever25'][:,1]):.3f} first_trigger_trade_med={np.median(f25[hit]) if hit.any() else -1:.0f} "
          f"brake_trades_med={np.median(o['nbrake'][:,1]):.0f} brake_trades_p90={np.percentile(o['nbrake'][:,1],90):.0f} "
          f"avg_kelly_mult_med={np.median(o['avgkm'][:,1]):.4f} share_term_gt1_05={np.mean(o['term'][:,1]>1):.3f} share_term_gt2_05={np.mean(o['term'][:,1]>2):.3f}")
for arm in [a for a in ARMS if a!="full"]:
    ld=np.log(np.maximum(res[arm]['term'][:,1],1e-12))-np.log(np.maximum(res['full']['term'][:,1],1e-12))
    wd=res[arm]['wk'].mean(0)-res['full']['wk'].mean(0)
    tstat,pv=stats.ttest_1samp(wd,0)
    print(f"PAIRED {arm}_vs_full @0.5% logterm_diff med={np.median(ld):+.4f} p10={np.percentile(ld,10):+.4f} p90={np.percentile(ld,90):+.4f} "
          f"share_better={np.mean(ld>0):.3f} MDD_diff_med={np.median(res[arm]['mdd'][:,1]-res['full']['mdd'][:,1]):+.4f} "
          f"weekly_meandiff={wd.mean():+.5f} weekly_t={tstat:.2f} p={pv:.4f}")
for lab,a,b in (("2021-23",s0,max(i for i in range(T) if days[i]<="2023-12-29")),
                ("2024-26",min(i for i in range(T) if yrs[i]==2024),e0)):
    for arm in ARMS:
        o=simulate(arm,[t for t in range(a,b) if t in sig])
        print(f"SEGMENT {lab} {arm} ntr_med={np.median(o['ntr']):.0f} "
              +" ".join(f"fin{CLAB[i]} {q3(o['term'][:,i])}" for i in range(3))
              +f" MDDmed05={np.median(o['mdd'][:,1]):.4f} everDD25_05={np.mean(o['ever25'][:,1]):.3f}")
for y in range(2021,2027):
    dl=[t for t in all_days if yrs[t]==y]
    for arm in ARMS:
        o=simulate(arm,dl)
        print(f"YEAR {y} {arm} ntr_med={np.median(o['ntr']):.0f} fin0.5% {q3(o['term'][:,1])} fin1% med={np.median(o['term'][:,2]):.4f} "
              f"MDDmed05={np.median(o['mdd'][:,1]):.4f} everDD25_05={np.mean(o['ever25'][:,1]):.3f}")
for a_lab,b_lab in (("2021-01-04","2022-12-30"),("2022-01-04","2023-12-29"),("2023-01-03","2024-12-31"),
                    ("2024-01-02","2025-12-31"),("2025-01-02","2026-11-30")):
    a=di[next(x for x in days if x>=a_lab)]; b=max(i for i,x in enumerate(days) if x<=b_lab)
    for arm in ARMS:
        o=simulate(arm,[t for t in range(a,b) if t in sig])
        print(f"ROLL2Y {days[a]}..{days[b]} {arm} ntr_med={np.median(o['ntr']):.0f} fin0.5% {q3(o['term'][:,1])} "
              f"MDDmed05={np.median(o['mdd'][:,1]):.4f} everDD25_05={np.mean(o['ever25'][:,1]):.3f}")
print(f"TRIALS {len(ARMS)} arms x 3 costs = {len(ARMS)*3} cells + segments/years/rolling (same arms, kelly/brake state reset per window, no refit/search); NSIM={NSIM} paired common draws seed=399000")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE sizing rules chosen after seeing W4/414 -> comparison not pristine OOS; half-Kelly PIT uses only own prior completed trades (expanding, <20 trades mult=0.5, clip[0,1]); "
      "diag_kelly_fullsample uses full-sample mu/var = lookahead DIAGNOSTIC ONLY, not executable; brake25 engages only AFTER DD<=-25% already breached (halve until DD>-10%), so it cannot prevent first breach; "
      "fixed ticket additive (profit not reinvested, ticket not capped by equity); auction fill/slippage at 0.96-0.97 band 未核实; 2026 partial to 2026-11-30 entry. Paper only.")
