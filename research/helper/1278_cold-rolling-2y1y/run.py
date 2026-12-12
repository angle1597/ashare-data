#!/usr/bin/env python3
"""1278 cold-pool v2 (62 maskA, no eps) rolling pseudo-OOS: 2y train / 1y test yearly.
Frozen zero-param rule: NO parameter is fit on train segment, so train/test split is
pseudo-OOS only (rule selected with full 2021-2026 sample known; true OOS unverified).
Folds: train2021-22->test2023, 2022-23->2024, 2023-24->2025, 2024-25->2026(partial to 12-11).
Continuous-path slicing of single 2021-01-04..2026-12-11 run (positions carry across year
boundary; NOT yearly restart as in 1116, NOT 12m/6m windows as in 1031). Factor=prod daily
simple rets dated in segment, 30 seeds, 0.5% main. Engine helper981, panel helper942 ext.
Descriptive only, trials=1. Offline. Paper only, no orders."""
import os, sys, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
sys.path.insert(0, os.path.expanduser('~/workspace/helper981'))
from run import Panel, run_cold, weekly_log, mdd, stats, COSTS

def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def run_cold_log(p,a,b,cost,seed):
    """run_cold copy + entry log; asserted identical eq/trades to engine."""
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; entcap=[0.0]*K
    eq=np.zeros(b-a+1); trades=[]; entries=[]
    for t in range(a,b+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((p.traded[t,i] and not p.dnS[t,i]) or t==b):
                r=p.P[t,i]/p.P[ent[j],i]-1; cap[j]*=(1+r-cost)
                trades.append((ent[j],t,i,float(r),float(entcap[j]))); hold[j]=-1
        if t<b and p.above[t-1]:
            cand=np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]
            free=[j for j in range(K) if hold[j]<0]; held={h for h in hold if h>=0}
            cl=[int(i) for i in cand if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                for j,i in zip(free,pick):
                    hold[j]=int(i); ent[j]=t; exd[j]=t+10; entcap[j]=cap[j]; entries.append(t)
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*p.P[t,hold[j]]/p.P[ent[j],hold[j]]
        eq[t-a]=v.sum()
    return eq,trades,entries

def main():
    ext=os.path.expanduser('~/workspace/helper942')
    p=Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST1278 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a=p.di["2021-01-04"]; b=p.di["2026-12-11"]; dates=p.days[a:b+1]; ret_dates=dates[1:]
    ret_yrs=np.array([int(x[:4]) for x in ret_dates]); ret_months=[x[:7] for x in ret_dates]
    print(f"WINDOW1278 {dates[0]}..{dates[-1]} ndays={b-a+1} nrets={len(ret_dates)} main={int(p.main.sum())}")
    print("CONV1278 cold-v2=62 maskA no-eps; gate EW>MA20 t-1; t close entry lag1; 8slot hold10 close; sealedLU excl/LD-susp defer; pool>free rng.choice; factor=prod daily rets in segment; folds train2021-22->2023,2022-23->2024,2023-24->2025,2024-25->2026partial; continuous-path slicing, no restart; frozen zero-param pseudo-OOS; trials=1 descriptive")
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]); ew_w=weekly_log(ew,dates)
    print(f"EW1278 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f}")
    def factors(eqs,keys):
        rets=eqs[:,1:]/eqs[:,:-1]-1; out={}
        for k in sorted(set(keys)):
            m=np.array([x==k for x in keys]); out[k]=np.prod(1+rets[:,m],axis=1)
        return out
    ew_m=factors(ew[None,:],ret_months); ew_y=factors(ew[None,:],[x[:4] for x in ret_dates])
    print("EWYEAR1278 "+" ".join(f"yr{y}={ew_y[str(y)][0]:.4f}" for y in range(2021,2027)))
    store={}
    for cost in COSTS:
        eqs=[]; ntr=[]; alltr=[]; allent=[]
        for sd in range(30):
            eq,tr=run_cold(p,a,b,cost,sd); eqs.append(eq); ntr.append(len(tr)); alltr.append(tr)
            if cost==0.005:
                eq2,tr2,ent2=run_cold_log(p,a,b,cost,sd)
                assert np.array_equal(eq,eq2) and tr==tr2
                allent.append(ent2)
        eqs=np.array(eqs); store[cost]=(eqs,alltr,allent)
        tm,t10,t90=stats(eqs[:,-1]); dm,d10,d90=stats([mdd(e) for e in eqs])
        rets=eqs[:,1:]/eqs[:,:-1]-1
        seg={nm:float(np.median([np.prod(1+rets[k,m]) for k in range(30)]))
             for nm,m in (("21-23",ret_yrs<=2023),("24-26",ret_yrs>=2024))}
        seg10={nm:float(np.percentile([np.prod(1+rets[k,m]) for k in range(30)],10))
             for nm,m in (("21-23",ret_yrs<=2023),("24-26",ret_yrs>=2024))}
        seg90={nm:float(np.percentile([np.prod(1+rets[k,m]) for k in range(30)],90))
             for nm,m in (("21-23",ret_yrs<=2023),("24-26",ret_yrs>=2024))}
        yrs=factors(eqs,[x[:4] for x in ret_dates])
        ts=[];te=[]
        for k in range(30):
            lw=weekly_log(eqs[k],dates)
            ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
            df=pd.concat([lw,ew_w],axis=1,join='inner').dropna(); diff=(df.iloc[:,0]-df.iloc[:,1]).values
            te.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
        med=np.median(eqs,axis=0); r=med[1:]/med[:-1]-1; roll={}
        for y0 in range(2021,2025):
            m=(ret_yrs>=y0)&(ret_yrs<=y0+1); roll[f"{y0}-{y0+1}"]=float(np.prod(1+r[m]))
        print(f"CURVE1278 cold cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} min={eqs[:,-1].min():.4f} max={eqs[:,-1].max():.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg['21-23']:.4f} seg21-23_p10={seg10['21-23']:.4f} seg21-23_p90={seg90['21-23']:.4f} "
              f"seg24-26={seg['24-26']:.4f} seg24-26_p10={seg10['24-26']:.4f} seg24-26_p90={seg90['24-26']:.4f} "
              +" ".join(f"yr{y}={np.median(yrs[str(y)]):.4f}" for y in range(2021,2027))
              +f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} ntr_med={np.median(ntr):.1f} ntr_seed0={ntr[0]} ntr_min={min(ntr)} ntr_max={max(ntr)} "
              +" ".join(f"roll{k}={v:.4f}" for k,v in roll.items()))
    eqs,alltr,allent=store[0.005]
    # anchor assert vs 1028/1132 original cold on extended panel (981 LEG959)
    tm=float(np.median(eqs[:,-1]))
    print(f"ANCHOR1278 term_med_0.5={tm:.4f} expected~1.9978 diff={tm-1.9978:+.4f} ntr_seed0={len(alltr[0])} expected~687 logcopy_assert=eq+trades identical 30/30 seeds")
    assert abs(tm-1.9978)<5e-5 and len(alltr[0])==687
    # random-elig control 0.5%
    reqs=[]; rntr=[]
    for sd in range(30):
        eq,tr=run_cold(p,a,b,0.005,sd,rand=True); reqs.append(eq); rntr.append(len(tr))
    reqs=np.array(reqs); rrets=reqs[:,1:]/reqs[:,:-1]-1
    rseg={nm:float(np.median([np.prod(1+rrets[k,m]) for k in range(30)])) for nm,m in (("21-23",ret_yrs<=2023),("24-26",ret_yrs>=2024))}
    ry=factors(reqs,[x[:4] for x in ret_dates]); rts=[];rte=[]
    for k in range(30):
        lw=weekly_log(reqs[k],dates); rts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
        df=pd.concat([lw,ew_w],axis=1,join='inner').dropna(); diff=(df.iloc[:,0]-df.iloc[:,1]).values
        rte.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
    print(f"RAND1278 elig-random cost=0.500% term_med={np.median(reqs[:,-1]):.4f} p10={np.percentile(reqs[:,-1],10):.4f} p90={np.percentile(reqs[:,-1],90):.4f} "
          f"mdd_med={stats([mdd(e) for e in reqs])[0]:.4f} seg21-23={rseg['21-23']:.4f} seg24-26={rseg['24-26']:.4f} yr2026={np.median(ry['2026']):.4f} "
          f"weekly_t_self_med={np.median(rts):.2f} vsEW_t_med={np.median(rte):.2f} ntr_med={np.median(rntr):.1f}")
    # 2y-train/1y-test folds, continuous-path slicing, 0.5%
    def seg_factor(eqs_, yrs_mask):
        r=eqs_[:,1:]/eqs_[:,:-1]-1
        return np.prod(1+r[:,yrs_mask],axis=1)
    def seg_weekly_t(eqs_, y0, y1):
        # sub-curve: base day = last date with ret-year < y0 (or dates[0]); weekly log t self/vsEW
        idx=[i for i,y in enumerate(ret_yrs) if y0<=y<=y1]
        lo=idx[0]; hi=idx[-1]+1  # eq indices lo..hi (eq idx = ret idx, base=lo)
        sub_dates=dates[lo:hi+1]
        ew_sub=weekly_log(ew[lo:hi+1],sub_dates)
        ts=[];te=[]
        for k in range(30):
            lw=weekly_log(eqs_[k,lo:hi+1],sub_dates)
            ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
            df=pd.concat([lw,ew_sub],axis=1,join='inner').dropna(); diff=(df.iloc[:,0]-df.iloc[:,1]).values
            te.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
        return float(np.median(ts)),float(np.median(te)),len(ew_sub)
    print("FOLD1278 cols: fold train test train_ndays test_ndays gate_open_test train_factor_med/p10/p90 train_ann_med test_factor_med/p10/p90 ew_train ew_test test_vs_ew_ratio_med decay_test_over_trainann_med weekly_t_self_med vsEW_t_med nweeks entries_test_med closed_test_med")
    test_factors={}
    for ty in (2023,2024,2025,2026):
        tr_mask=(ret_yrs>=ty-2)&(ret_yrs<=ty-1); te_mask=(ret_yrs==ty)
        trf=seg_factor(eqs,tr_mask); tef=seg_factor(eqs,te_mask); test_factors[ty]=tef
        ew_tr=float(np.prod(1+p.mret[a+1:b+1][tr_mask])); ew_te=float(np.prod(1+p.mret[a+1:b+1][te_mask]))
        t_self,t_ew,nw=seg_weekly_t(eqs,ty,ty)
        ent=np.array([sum(1 for t in allent[sd] if int(p.days[t][:4])==ty) for sd in range(30)],float)
        clo=np.array([sum(1 for tr in alltr[sd] if int(p.days[tr[1]][:4])==ty) for sd in range(30)],float)
        gate=sum(1 for t in range(a,b+1) if int(p.days[t][:4])==ty and t>a and p.above[t-1])
        trm,tr10,tr90=stats(trf); tem,te10,te90=stats(tef)
        print(f"FOLD1278 train={ty-2}-{ty-1} test={ty}{'partial_to_12-11' if ty==2026 else ''} train_ndays={int(tr_mask.sum())} test_ndays={int(te_mask.sum())} gate_open_test={gate} "
              f"train_factor_med={trm:.4f} train_p10={tr10:.4f} train_p90={tr90:.4f} train_ann_med={np.median(np.sqrt(trf)):.4f} "
              f"test_factor_med={tem:.4f} test_p10={te10:.4f} test_p90={te90:.4f} test_min={tef.min():.4f} test_max={tef.max():.4f} frac_seeds_test_gt1={float((tef>1).mean()):.3f} "
              f"ew_train={ew_tr:.4f} ew_test={ew_te:.4f} test_vs_ew_med={np.median(tef/ew_te):.4f} decay_test_over_trainann_med={np.median(tef/np.sqrt(trf)):.4f} "
              f"weekly_t_self_med={t_self:.2f} vsEW_t_med={t_ew:.2f} nweeks={nw} entries_test_med={np.median(ent):.1f} closed_test_med={np.median(clo):.1f}")
    # spliced test segments (per-seed product of test-year factors = continuous factor)
    for label,years in (("splice_test_2023-2025_full",[2023,2024,2025]),("splice_test_2023-2026_incl_partial",[2023,2024,2025,2026])):
        sp=np.prod(np.array([test_factors[y] for y in years]),axis=0)
        m=(ret_yrs>=years[0])&(ret_yrs<=years[-1])
        ew_sp=float(np.prod(1+p.mret[a+1:b+1][m]))
        t_self,t_ew,nw=seg_weekly_t(eqs,years[0],years[-1])
        sm,s10,s90=stats(sp)
        print(f"SPLICE1278 {label} ndays={int(m.sum())} factor_med={sm:.4f} p10={s10:.4f} p90={s90:.4f} min={sp.min():.4f} max={sp.max():.4f} ew={ew_sp:.4f} vs_ew_med={np.median(sp/ew_sp):.4f} "
              f"prod_of_test_medians={float(np.prod([np.median(test_factors[y]) for y in years])):.4f} weekly_t_self_med={t_self:.2f} vsEW_t_med={t_ew:.2f} nweeks={nw}")
    print("COMPARE1278 prior: 1031 12m-train/6m-test 10 windows pseudo-OOS 8/10 factor>1, 9/10 beat EW, max|t|=1.36; 1116 yearly-restart 2022-26 factors all>1 product=2.2007 vs EW 1.0961, yearly weekly t 0.01-0.78 except 2025 1.96. This item: continuous path (no restart, positions carry over year-end), test years 2023-2026 only; numbers not directly interchangeable with 1116 restart product.")
    print(f"OPEN1278 entries_total_med={np.median([len(e) for e in allent]):.1f} closed_total_med={np.median([len(t) for t in alltr]):.1f} unclosed_at_end_med={np.median([len(allent[sd])-len(alltr[sd]) for sd in range(30)]):.1f}")
    print("TRIALS1278 trials=1; descriptive 2y-train/1y-test rolling pseudo-OOS only; zero params fit on train (frozen rule), pseudo-OOS, true OOS unverified; rule selected on full sample, 0 new parameters, 0 search, no new filter; rule frozen 62 maskA, engine 981, panel 942 ext; hist ~15000 param-set selection bias not removed; cf 1031 (12m/6m windows) and 1116 (yearly restart)")
    print("NOTE1278 2026 test partial to 12-11; 2026-12-09..11 isST placeholder False/amount missing unverified; delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; train segment fits nothing (frozen rule) so pseudo-OOS only, selection used full sample, true OOS unverified; overlapping train segments not independent; medians not additive. Paper only, no orders.")
    print("DONE1278")

if __name__=="__main__":
    main()
