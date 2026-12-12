#!/usr/bin/env python3
"""1265 cold-pool (maskA, no eps) holding-period neighbourhood hold in {5,8,10,13,20},
10 = frozen anchor. Engine: copy of helper981 run_cold with exd=t+hold only change;
assert hold=10 seed0 eq verbatim vs original (all 3 costs). Panel 942 ext to
2026-12-11 (12-09..11 isST placeholder False, amount/turnover NaN, unverified).
30 paired seeds (same seed across holds/costs). Descriptive neighbourhood only:
platform/cliff reading, highest cell NOT selected, frozen hold NOT changed.
trials=5 cells. Paper only, offline, no orders."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
HOLDS = [5, 8, 10, 13, 20]; COSTS = [0.0025, 0.005, 0.01]; SEEDS = list(range(30))

def run_cold_hold(p, a, b, cost, seed, hold, rand=False):
    # verbatim copy of eng.run_cold except exd[j]=t+hold (was t+10)
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold_arr=[-1]*K; ent=[0]*K; exd=[0]*K; entcap=[0.0]*K
    eq=np.zeros(b-a+1); trades=[]
    for t in range(a,b+1):
        for j in range(K):
            i=hold_arr[j]
            if i>=0 and t>=exd[j] and ((p.traded[t,i] and not p.dnS[t,i]) or t==b):
                r=p.P[t,i]/p.P[ent[j],i]-1; cap[j]*=(1+r-cost)
                trades.append((ent[j],t,i,float(r),float(entcap[j]))); hold_arr[j]=-1
        if t<b and p.above[t-1]:
            base = p.elig[t-1] if rand else p.maskA[t-1]
            cand=np.where(base & p.traded[t] & ~p.luS[t])[0]
            free=[j for j in range(K) if hold_arr[j]<0]; held={h for h in hold_arr if h>=0}
            cl=[int(i) for i in cand if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                for j,i in zip(free,pick): hold_arr[j]=int(i); ent[j]=t; exd[j]=t+hold; entcap[j]=cap[j]
        v=cap.copy()
        for j in range(K):
            if hold_arr[j]>=0: v[j]=cap[j]*p.P[t,hold_arr[j]]/p.P[ent[j],hold_arr[j]]
        eq[t-a]=v.sum()
    return eq, trades

def mdd(eq):
    pk=np.maximum.accumulate(eq); return float((eq/pk-1).min())
def q(v):
    v=np.asarray(v,float)
    return float(np.median(v)),float(np.percentile(v,10)),float(np.percentile(v,90)),float(v.min()),float(v.max())
def weekly_log(eq, dates):
    s=pd.Series(np.log(np.maximum(eq,1e-12)),index=pd.to_datetime(dates))
    return s.resample('W-FRI').last().diff().dropna()
def period_factor(eqs, ret_yrs, mask):
    rets=eqs[:,1:]/eqs[:,:-1]-1
    return np.prod(1+rets[:,mask],axis=1)

def main():
    ext=os.path.expanduser('~/workspace/helper942')
    p=eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST1265 {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
    a=p.di["2021-01-04"]; b=p.di["2026-12-11"]; dates=p.days[a:b+1]
    ret_yrs=np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW1265 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} main={int(p.main.sum())} N={p.N}")
    print("CONV1265 cold v2=62 maskA (main3446 incl delisted,PIT isST excl,price>=3,listed>=120d,bad60==0,r20pct>0.6&off60pct<=0.2&amt20pct<=0.2), gate t-1 (EW>MA20), entry t close, 8 slots, sealed-LU excl/LD-suspension defer exit, rng.choice pick, NO eps filter; hold in {5,8,10,13,20} trading days to exit close (defer if LD/untraded), 10=frozen anchor; 30 paired seeds same seed across holds; costs roundtrip 0.25/0.5/1% deducted at exit; panel942ext to 2026-12-11, 12-09..11 isST placeholder/amount missing UNVERIFIED")
    # engine identity assert
    for cost in COSTS:
        eq0,tr0=eng.run_cold(p,a,b,cost,0)
        eq1,tr1=run_cold_hold(p,a,b,cost,0,10)
        assert np.array_equal(eq0,eq1) and tr0==tr1, cost
        print(f"ASSERT1265 hold10_seed0_eq_trades_verbatim cost={cost:.3%} PASS term={eq0[-1]:.4f} ntr={len(tr0)}")
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])])
    ew_w=weekly_log(ew,dates)
    print(f"EW1265 term={ew[-1]:.4f} mdd={mdd(ew):.4f} seg21-23={period_factor(ew[None,:],ret_yrs,ret_yrs<=2023)[0]:.4f} seg24-26={period_factor(ew[None,:],ret_yrs,ret_yrs>=2024)[0]:.4f} "
          +" ".join(f"yr{y}={period_factor(ew[None,:],ret_yrs,ret_yrs==y)[0]:.4f}" for y in range(2021,2027))
          +f" weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f} nweeks={len(ew_w)}")
    store={}  # (hold,cost)->eqs, ntrs
    for hold in HOLDS:
        for cost in COSTS:
            eqs=[]; ntrs=[]; gross=[]
            for sd in SEEDS:
                eq,tr=run_cold_hold(p,a,b,cost,sd,hold)
                eqs.append(eq); ntrs.append(len(tr)); gross += [x[3] for x in tr] if sd==0 else []
            eqs=np.array(eqs); store[(hold,cost)]=(eqs,ntrs)
            tm,t10,t90,tmin,tmax=q(eqs[:,-1])
            dm,d10,d90,_,_=q([mdd(e) for e in eqs])
            s1=q(period_factor(eqs,ret_yrs,ret_yrs<=2023)); s2=q(period_factor(eqs,ret_yrs,ret_yrs>=2024))
            yrs={y:q(period_factor(eqs,ret_yrs,ret_yrs==y)) for y in range(2021,2027)}
            ts=[];te=[]
            for k in range(30):
                lw=weekly_log(eqs[k],dates)
                ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
                df=pd.concat([lw,ew_w],axis=1,join='inner').dropna()
                diff=(df.iloc[:,0]-df.iloc[:,1]).values
                te.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
            roll=[]
            med=np.median(eqs,axis=0); r=med[1:]/med[:-1]-1
            for y0 in range(2021,2025):
                m=(ret_yrs>=y0)&(ret_yrs<=y0+1); roll.append(float(np.prod(1+r[m])))
            print(f"CELL1265 hold={hold} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} min={tmin:.4f} max={tmax:.4f} "
                  f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23_med={s1[0]:.4f} p10={s1[1]:.4f} p90={s1[2]:.4f} seg24-26_med={s2[0]:.4f} p10={s2[1]:.4f} p90={s2[2]:.4f} "
                  +" ".join(f"yr{y}={yrs[y][0]:.4f}" for y in range(2021,2027))
                  +f" weekly_t_self_med={np.median(ts):.2f} p10={np.percentile(ts,10):.2f} p90={np.percentile(ts,90):.2f} vsEW_t_med={np.median(te):.2f} p10={np.percentile(te,10):.2f} p90={np.percentile(te,90):.2f} "
                  f"ntr_med={np.median(ntrs):.1f} ntr_min={min(ntrs)} ntr_max={max(ntrs)} ntr_seed0={ntrs[0]} gross_seed0_mean={np.mean(gross):.4f} gross_seed0_med={np.median(gross):.4f} win_seed0={np.mean(np.array(gross)>cost):.4f} "
                  +" ".join(f"roll{y0}-{y0+1}={roll[y0-2021]:.4f}" for y0 in range(2021,2025)))
    # anchor check
    anchor=float(np.median(store[(10,0.005)][0][:,-1]))
    print(f"ANCHOR1265 hold10 cost=0.500% term_med={anchor:.4f} expected~1.9978 diff={anchor-1.9978:+.4f}")
    # paired diffs vs hold10
    for cost in COSTS:
        base=store[(10,cost)][0][:,-1]
        base_mdd=np.array([mdd(e) for e in store[(10,cost)][0]])
        for hold in HOLDS:
            if hold==10: continue
            eqs=store[(hold,cost)][0]; term=eqs[:,-1]
            d=term-base; ld=np.log(term)-np.log(base)
            dm=np.array([mdd(e) for e in eqs])-base_mdd
            s1d=period_factor(eqs,ret_yrs,ret_yrs<=2023)-period_factor(store[(10,cost)][0],ret_yrs,ret_yrs<=2023)
            s2d=period_factor(eqs,ret_yrs,ret_yrs>=2024)-period_factor(store[(10,cost)][0],ret_yrs,ret_yrs>=2024)
            print(f"PAIR1265 hold={hold}-10 cost={cost:.3%} dterm_med={np.median(d):+.4f} p10={np.percentile(d,10):+.4f} p90={np.percentile(d,90):+.4f} min={d.min():+.4f} max={d.max():+.4f} frac_pos={np.mean(d>0):.4f} npos={int((d>0).sum())}/30 "
                  f"dlog_med={np.median(ld):+.4f} p10={np.percentile(ld,10):+.4f} p90={np.percentile(ld,90):+.4f} dmdd_med={np.median(dm):+.4f} p10={np.percentile(dm,10):+.4f} p90={np.percentile(dm,90):+.4f} "
                  f"dseg21-23_med={np.median(s1d):+.4f} frac_pos={np.mean(s1d>0):.4f} dseg24-26_med={np.median(s2d):+.4f} frac_pos={np.mean(s2d>0):.4f}")
    # random-elig control at frozen hold10 (same gate/slots/hold, no maskA)
    for cost in COSTS:
        eqs=[];ntrs=[]
        for sd in SEEDS:
            eq,tr=run_cold_hold(p,a,b,cost,sd,10,rand=True); eqs.append(eq); ntrs.append(len(tr))
        eqs=np.array(eqs); tm,t10,t90,_,_=q(eqs[:,-1]); dm,_,_,_,_=q([mdd(e) for e in eqs])
        print(f"RAND1265 elig_hold10 cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} "
              f"seg21-23={q(period_factor(eqs,ret_yrs,ret_yrs<=2023))[0]:.4f} seg24-26={q(period_factor(eqs,ret_yrs,ret_yrs>=2024))[0]:.4f} "
              +" ".join(f"yr{y}={q(period_factor(eqs,ret_yrs,ret_yrs==y))[0]:.4f}" for y in range(2021,2027))
              +f" ntr_med={np.median(ntrs):.1f}")
    # neighbourhood shape summary at 0.5%
    meds={h:float(np.median(store[(h,0.005)][0][:,-1])) for h in HOLDS}
    best=max(meds,key=meds.get)
    print("SHAPE1265 cost=0.500% "+" ".join(f"hold{h}={meds[h]:.4f}" for h in HOLDS)
          +f" best_cell_hold={best} (NOT selected) range_med={max(meds.values())-min(meds.values()):.4f} ratio_max_min={max(meds.values())/min(meds.values()):.4f} "
          f"adj_ratios="+" ".join(f"{HOLDS[i]}->{HOLDS[i+1]}:{meds[HOLDS[i+1]]/meds[HOLDS[i]]:.4f}" for i in range(4)))
    print("TRIALS1265 trials=5 cells (hold 5/8/10/13/20, 10=frozen anchor counted); neighbourhood platform/cliff reading only, highest cell not selected, frozen hold10 not changed; multiple comparisons across 5 cells x 3 costs x segments/years NOT corrected; historical ~15000 param-set selection bias not eliminated")
    print("NOTE1265 same-sample descriptive; pseudo-OOS rolling only, true OOS unverified; 2026 to 12-11 incomplete, 12-09..11 placeholder unverified; delisted final-crash completeness, dividend adjustment, slippage beyond fixed cost unverified; shorter hold = more trades = cost drag scales with turnover (see ntr); seed pairing controls pick randomness only partially (different holds diverge in slot occupancy/picks after first exit). Paper only, no orders, no candidate.")
    print("DONE1265")

if __name__=="__main__":
    main()
