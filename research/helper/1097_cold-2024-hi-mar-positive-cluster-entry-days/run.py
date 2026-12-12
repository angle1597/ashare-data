#!/usr/bin/env python3
"""1097 cold 2024 hi Mar positive cluster by entry day (1092 contrast).
Definition verbatim 1082/1075: gate-on day t (above[t-1]), candidates
maskA[t-1]&traded[t]&~luS[t], 2024 within-year tercile of candidate count
by day (p67), hi = cnt>p67, candidate fwd10 net = P[t+10]/P[t]-1-0.005,
pooled candidates (each candidate equal weight). This item splits 2024 hi Mar
candidates by entry day: candidate count,
day fwd10 net mean/median/win rate and concentration; reconciles to
1087 2024 hi n=1451 and Mar n=675 mean=+0.0415 (11 hi days), plus Apr/May 1092 contrast, via asserts. Descriptive only, trials=1,
zero new params, no filter. Frozen legs via helper981, panel helper942
ext, window 2021-01-04..2026-12-11 (12-09..11 isST placeholder
unverified). Paper only, no orders."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec=importlib.util.spec_from_file_location("h981",os.path.expanduser('~/workspace/helper981/run.py'))
h=importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel,run_cold,run_w4,run_panic,w4_events=h.Panel,h.run_cold,h.run_w4,h.run_panic,h.w4_events
combine,summarize,weekly_log,mdd,stats=h.combine,h.summarize,h.weekly_log,h.mdd,h.stats
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()
def summ(name,r):
    r=np.asarray(r,float); r=r[np.isfinite(r)]
    if len(r)==0: print(f"{name} n=0"); return None
    print(f"{name} n={len(r)} win={np.mean(r>0):.4f} mean_net={r.mean():+.4f} med_net={np.median(r):+.4f} p10={np.percentile(r,10):+.4f} p90={np.percentile(r,90):+.4f}")
    return float(r.mean())
def main():
    ext=os.path.expanduser('~/workspace/helper942')
    p=Panel(f"{ext}/cache_full5_v3_ext.npz",f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a=p.di["2021-01-04"]; b=p.di["2026-12-11"]; dates=p.days[a:b+1]; ret_dates=dates[1:]
    ret_yrs=np.array([int(x[:4]) for x in ret_dates])
    by=w4_events(p,a,b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days={int((p.nDN[a:b]>=50).sum())}")
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]); ew_w=weekly_log(ew,dates)
    print(f"EW term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    store={}
    for cost in [0.0025,0.005,0.01]:
        legs={}; trs={}
        for leg in ("cold","w4","panic"):
            seeds=range(30) if leg in ("cold","w4") else [0]; eqs=[]; tt=[]
            for sd in seeds:
                if leg=="cold": eq,tr=run_cold(p,a,b,cost,sd)
                elif leg=="w4": eq,tr=run_w4(p,a,b,cost,sd,by)
                else: eq,tr,_=run_panic(p,a,b,cost,sd)
                eqs.append(eq); tt.append(tr)
            legs[leg]=np.array(eqs); trs[leg]=tt
            tm,t10,t90=stats(legs[leg][:,-1])
            print(f"LEG1097 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(tt[0])}")
        eqs_net=[]; turns=[]
        for sd in range(30):
            lr=np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq,tn,_=combine(lr,dates,"eq",cost); eqs_net.append(eq); turns+=tn
        eqs_net=np.array(eqs_net); store[cost]=(legs,eqs_net,trs)
        print(f"COMBO1097 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} n_rebal={len(turns)//30}")
        if cost==0.005:
            summarize("eq3net cost=0.500%",eqs_net,dates,ret_yrs,ew_w)
            for leg in ("cold","w4","panic"): summarize(f"{leg} cost=0.500%",legs[leg],dates,ret_yrs,ew_w)
    legs,combo,trs=store[0.005]
    assert abs(float(np.median(legs['cold'][:,-1]))-1.9978)<5e-5
    assert abs(float(np.median(combo[:,-1]))-2.6656)<5e-5
    assert abs(float(np.median(legs['w4'][:,-1]))-3.4146)<5e-5
    assert abs(float(legs['panic'][0,-1])-2.2082)<5e-5
    print(f"ASSERT1097 cold={np.median(legs['cold'][:,-1]):.4f} w4={np.median(legs['w4'][:,-1]):.4f} panic={legs['panic'][0,-1]:.4f} combo={np.median(combo[:,-1]):.4f} match1087")
    # random control: cold mechanics, elig pool instead of maskA (run_cold rand=True), 30 seeds, 0.5%
    reqs=np.array([run_cold(p,a,b,0.005,sd,rand=True)[0] for sd in range(30)])
    summarize("randcold cost=0.500%",reqs,dates,ret_yrs,ew_w)
    diffs=[]
    for sd in range(30):
        lw=weekly_log(legs['cold'][sd],dates); rw=weekly_log(reqs[sd],dates)
        df=pd.concat([lw,rw],axis=1,join='inner').dropna(); d=(df.iloc[:,0]-df.iloc[:,1]).values
        diffs.append(d.mean()/(d.std(ddof=1)/np.sqrt(len(d))))
    print(f"RAND1097 cold_rand_term_med={np.median(reqs[:,-1]):.4f} p10={np.percentile(reqs[:,-1],10):.4f} p90={np.percentile(reqs[:,-1],90):.4f} cold_vs_rand_weekly_diff_t_med={np.median(diffs):.2f} ew_term={ew[-1]:.4f}")
    # 1097 cut: 2024 hi Mar positive cluster by entry day, 1087/1082 definition verbatim; Apr/May 1092 contrast below
    rows=[]
    for t in range(a,b-9):
        d=dates[t-a]
        if not d.startswith("2024"): continue
        if not bool(p.above[t-1]): continue
        cand=np.where(p.maskA[t-1]&p.traded[t]&~p.luS[t])[0]
        if len(cand)==0: continue
        rows.append((d,len(cand),p.P[t+10,cand]/p.P[t,cand]-1-0.005))
    cnts=np.array([r[1] for r in rows]); q1,q2=np.percentile(cnts,[33.333,66.667])
    print(f"CAND1097 yr2024 gate_days={len(rows)} cnt_p33={q1:.2f} cnt_p67={q2:.2f} cnt_med={np.median(cnts):.2f} cnt_max={cnts.max()}")
    hi=[r for r in rows if r[1]>q2]
    hi_all=np.concatenate([r[2] for r in hi]); hi_mean=float(hi_all.mean())
    assert len(hi)==36 and len(hi_all)==1451 and abs(hi_mean-(-0.0313))<5e-5
    print(f"ASSERT1097 yr2024hi days={len(hi)} n={len(hi_all)} mean_net={hi_mean:+.4f} match1087")
    expected={"2024-03":(675,0.0415,11)}
    for mm,(exp_n,exp_mean,exp_days) in expected.items():
        hi_m=[r for r in hi if r[0].startswith(mm)]
        rr=np.concatenate([r[2] for r in hi_m]); N=len(rr); mmean=float(rr.mean())
        assert len(hi_m)==exp_days and N==exp_n and abs(mmean-exp_mean)<5e-5,(mm,len(hi_m),N,mmean)
        print(f"RECON1097 {mm} hi_days={len(hi_m)} n={N} mean_net={mmean:+.4f} med_net={np.median(rr):+.4f} win={np.mean(rr>0):.4f} match1087_month")
        day_stats=[]
        for d,n,arr in hi_m:
            dm=float(arr.mean()); day_stats.append((d,n,dm))
            print(f"DAY1097 {d} n={n} share={n/N:.4f} mean_net={dm:+.4f} med_net={np.median(arr):+.4f} win={np.mean(arr>0):.4f} contrib={n*dm/N:+.4f} sum_net={n*dm:+.4f}")
        # reconciliation day->month
        assert sum(x[1] for x in day_stats)==N
        wmean=sum(x[1]*x[2] for x in day_stats)/N
        assert abs(wmean-mmean)<1e-12
        print(f"RECON1097 {mm} sum_day_n={sum(x[1] for x in day_stats)} weighted_mean={wmean:+.4f} diff={wmean-mmean:+.2e}")
        neg=[x for x in day_stats if x[2]<0]; pos=[x for x in day_stats if x[2]>=0]
        dmeans=np.array([x[2] for x in day_stats])
        neg_sum=sum(x[1]*x[2] for x in neg); pos_sum=sum(x[1]*x[2] for x in pos); tot_sum=sum(x[1]*x[2] for x in day_stats)
        # concentration: top days by n, and by positive contribution magnitude
        by_n=sorted(day_stats,key=lambda x:-x[1]); by_pos=sorted(pos,key=lambda x:-x[1]*x[2])
        print(f"SUMMARY1097 {mm} days={len(day_stats)} neg_days={len(neg)} pos_days={len(pos)} neg_n={sum(x[1] for x in neg)} pos_n={sum(x[1] for x in pos)} day_mean_min={dmeans.min():+.4f} day_mean_max={dmeans.max():+.4f} day_mean_med={np.median(dmeans):+.4f} day_mean_unweighted={dmeans.mean():+.4f} pooled_mean={mmean:+.4f} neg_sum={neg_sum:+.4f} pos_sum={pos_sum:+.4f} tot_sum={tot_sum:+.4f}")
        for k in (1,2,3):
            topn=by_n[:k]; nn=sum(x[1] for x in topn)
            print(f"CONC1097 {mm} top{k}_by_n=" + ",".join(x[0] for x in topn) + f" n={nn} share={nn/N:.4f} wmean={sum(x[1]*x[2] for x in topn)/nn:+.4f} rest_n={N-nn} rest_wmean={(tot_sum-sum(x[1]*x[2] for x in topn))/(N-nn):+.4f}")
            if len(by_pos)>=k:
                topg=by_pos[:k]; gn=sum(x[1] for x in topg); gsum=sum(x[1]*x[2] for x in topg)
                print(f"POSCONC1097 {mm} top{k}_poscontrib=" + ",".join(x[0] for x in topg) + f" n={gn} share_n={gn/N:.4f} sum_net={gsum:+.4f} share_pos_sum={gsum/pos_sum:.4f} share_tot_sum={gsum/tot_sum:.4f} rest_n={N-gn} rest_wmean={(tot_sum-gsum)/(N-gn):+.4f}")
        # leave-one-out range
        loo=[]
        for d,n,dm in day_stats:
            loo.append((d,(tot_sum-n*dm)/(N-n)))
        print(f"LOO1097 {mm} " + " ".join(f"drop_{d}={v:+.4f}" for d,v in loo) + f" loo_min={min(v for _,v in loo):+.4f} loo_max={max(v for _,v in loo):+.4f}")
    # 1092 contrast: Apr/May negative clusters, same definition, summary only
    for mm,exp_n,exp_mean,exp_days in [("2024-04",397,-0.1353,5),("2024-05",135,-0.1122,5)]:
        hi_m=[r for r in hi if r[0].startswith(mm)]
        rr=np.concatenate([r[2] for r in hi_m]); N=len(rr); mmean=float(rr.mean())
        assert len(hi_m)==exp_days and N==exp_n and abs(mmean-exp_mean)<5e-5,(mm,len(hi_m),N,mmean)
        ds=[(d,n,float(arr.mean())) for d,n,arr in hi_m]
        negd=[x for x in ds if x[2]<0]; top1=max(ds,key=lambda x:x[1])
        print(f"CONTRAST1097 {mm} hi_days={len(hi_m)} n={N} mean_net={mmean:+.4f} neg_days={len(negd)}/{len(ds)} day_mean_min={min(x[2] for x in ds):+.4f} day_mean_max={max(x[2] for x in ds):+.4f} top1_by_n={top1[0]} top1_share={top1[1]/N:.4f} match1092")
    print("TRIALS1097 trials=1 descriptive 2024 hi Mar entry-day decomposition with Apr/May contrast, 0 new params, 1087 definition frozen, pseudo-OOS selection bias unchanged, not a pass claim, no filter")
    print("NOTE1097 2026 to 2026-12-11 incomplete (P2 legs only); 12-09..11 isST placeholder/amount missing unverified; pooled-candidate weighting lets high-count days dominate; entry cohorts overlap in fwd10 windows and same stocks may repeat across days, not independent; only 11 hi days in Mar, day means noisy; dividend/slippage/delisted-crash unverified; cause of Mar positive cluster unverified. Paper only, no orders.")
    print("DONE1097")
if __name__=='__main__': main()
