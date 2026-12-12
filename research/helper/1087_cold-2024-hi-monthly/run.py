#!/usr/bin/env python3
"""1087 cold 2024 hi-tier monthly weight decomposition (1082 follow-up).
Definition verbatim 1082/1075: gate-on day t (above[t-1]), candidates
maskA[t-1]&traded[t]&~luS[t], 2024 within-year tercile of candidate count
by day (p67), hi = cnt>p67, candidate fwd10 net = P[t+10]/P[t]-1-0.005,
pooled candidates (each candidate equal weight). This item splits 2024 hi
candidates by entry month: candidate count, gate days (all and hi),
single-day max count, fwd10 net mean/median/win rate; reconciles to
1082 2024 hi n=1451 mean=-0.0313 via asserts. Descriptive only, trials=1,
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
            print(f"LEG1087 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(tt[0])}")
        eqs_net=[]; turns=[]
        for sd in range(30):
            lr=np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq,tn,_=combine(lr,dates,"eq",cost); eqs_net.append(eq); turns+=tn
        eqs_net=np.array(eqs_net); store[cost]=(legs,eqs_net,trs)
        print(f"COMBO1087 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} n_rebal={len(turns)//30}")
        if cost==0.005:
            summarize("eq3net cost=0.500%",eqs_net,dates,ret_yrs,ew_w)
            for leg in ("cold","w4","panic"): summarize(f"{leg} cost=0.500%",legs[leg],dates,ret_yrs,ew_w)
    legs,combo,trs=store[0.005]
    assert abs(float(np.median(legs['cold'][:,-1]))-1.9978)<5e-5
    assert abs(float(np.median(combo[:,-1]))-2.6656)<5e-5
    assert abs(float(np.median(legs['w4'][:,-1]))-3.4146)<5e-5
    assert abs(float(legs['panic'][0,-1])-2.2082)<5e-5
    print(f"ASSERT1087 cold={np.median(legs['cold'][:,-1]):.4f} w4={np.median(legs['w4'][:,-1]):.4f} panic={legs['panic'][0,-1]:.4f} combo={np.median(combo[:,-1]):.4f} match1062/1075")
    # random control: cold mechanics, elig pool instead of maskA (run_cold rand=True), 30 seeds, 0.5%
    reqs=np.array([run_cold(p,a,b,0.005,sd,rand=True)[0] for sd in range(30)])
    summarize("randcold cost=0.500%",reqs,dates,ret_yrs,ew_w)
    diffs=[]
    for sd in range(30):
        lw=weekly_log(legs['cold'][sd],dates); rw=weekly_log(reqs[sd],dates)
        df=pd.concat([lw,rw],axis=1,join='inner').dropna(); d=(df.iloc[:,0]-df.iloc[:,1]).values
        diffs.append(d.mean()/(d.std(ddof=1)/np.sqrt(len(d))))
    print(f"RAND1087 cold_rand_term_med={np.median(reqs[:,-1]):.4f} p10={np.percentile(reqs[:,-1],10):.4f} p90={np.percentile(reqs[:,-1],90):.4f} cold_vs_rand_weekly_diff_t_med={np.median(diffs):.2f} ew_term={ew[-1]:.4f}")
    # 1087 cut: 2024 hi-tier monthly decomposition, 1082 definition verbatim
    rows=[]  # (date_str, cand_count, fwd10 net array) for 2024 gate days only
    for t in range(a,b-9):
        d=dates[t-a]
        if not d.startswith("2024"): continue
        if not bool(p.above[t-1]): continue
        cand=np.where(p.maskA[t-1]&p.traded[t]&~p.luS[t])[0]
        if len(cand)==0: continue
        rows.append((d,len(cand),p.P[t+10,cand]/p.P[t,cand]-1-0.005))
    cnts=np.array([r[1] for r in rows]); q1,q2=np.percentile(cnts,[33.333,66.667])
    print(f"CAND1087 yr2024 gate_days={len(rows)} cnt_p33={q1:.2f} cnt_p67={q2:.2f} cnt_med={np.median(cnts):.2f} cnt_max={cnts.max()}")
    hi=[r for r in rows if r[1]>q2]
    hi_all=np.concatenate([r[2] for r in hi])
    hi_mean=summ(f"CAND1087 yr2024 hi days={len(hi)}",hi_all)
    assert len(hi_all)==1451, len(hi_all)
    assert abs(hi_mean-(-0.0313))<5e-5, hi_mean
    print(f"ASSERT1087 yr2024hi n={len(hi_all)} mean_net={hi_mean:+.4f} match1082")
    monthly=[]
    for m in range(1,13):
        mm=f"2024-{m:02d}"
        gate_m=[r for r in rows if r[0].startswith(mm)]
        hi_m=[r for r in hi if r[0].startswith(mm)]
        if hi_m:
            rr=np.concatenate([r[2] for r in hi_m])
            mean=float(rr.mean()); med=float(np.median(rr)); win=float(np.mean(rr>0))
            n=len(rr); day_max=max(r[1] for r in hi_m)
        else:
            rr=np.array([]); mean=med=win=float('nan'); n=0; day_max=0
        monthly.append((mm,len(gate_m),len(hi_m),n,day_max,mean,med,win))
        if n:
            print(f"MONTH1087 {mm} gate_days={len(gate_m)} hi_days={len(hi_m)} n={n} share={n/len(hi_all):.4f} day_max={day_max} win={win:.4f} mean_net={mean:+.4f} med_net={med:+.4f} contrib={n*mean/len(hi_all):+.4f}")
        else:
            print(f"MONTH1087 {mm} gate_days={len(gate_m)} hi_days=0 n=0 share=0.0000 day_max=0 win=nan mean_net=nan med_net=nan contrib=+0.0000")
    tot_n=sum(x[3] for x in monthly)
    wmean=sum(x[3]*x[5] for x in monthly if x[3])/tot_n
    assert tot_n==1451 and abs(wmean-hi_mean)<1e-12, (tot_n,wmean,hi_mean)
    print(f"RECON1087 sum_monthly_n={tot_n} weighted_mean={wmean:+.4f} yr2024hi_mean={hi_mean:+.4f} diff={wmean-hi_mean:+.2e}")
    neg=[x for x in monthly if x[3] and x[5]<0]; pos=[x for x in monthly if x[3] and x[5]>=0]
    nonempty=[x for x in monthly if x[3]]
    top=max(nonempty,key=lambda x:x[3]); worst=min(nonempty,key=lambda x:x[5]); best=max(nonempty,key=lambda x:x[5])
    print(f"SUMMARY1087 months_with_hi={len(nonempty)}/12 neg_months={len(neg)} pos_months={len(pos)} neg_n={sum(x[3] for x in neg)} pos_n={sum(x[3] for x in pos)} top_month={top[0]} top_n={top[3]} top_share={top[3]/tot_n:.4f} top_mean={top[5]:+.4f} worst_month={worst[0]} worst_mean={worst[5]:+.4f} worst_n={worst[3]} best_month={best[0]} best_mean={best[5]:+.4f} best_n={best[3]}")
    # concentration: top-2 months by n
    srt=sorted(nonempty,key=lambda x:-x[3])
    for k in (1,2,3):
        sub=srt[:k]; nn=sum(x[3] for x in sub)
        print(f"CONC1087 top{k}_months=" + ",".join(x[0] for x in sub) + f" n={nn} share={nn/tot_n:.4f} wmean={sum(x[3]*x[5] for x in sub)/nn:+.4f} rest_n={tot_n-nn} rest_wmean={(sum(x[3]*x[5] for x in nonempty)-sum(x[3]*x[5] for x in sub))/(tot_n-nn):+.4f}" if tot_n>nn else "")
    print("TRIALS1087 trials=1 descriptive 2024 hi monthly decomposition, 0 new params, 1082 definition frozen, pseudo-OOS selection bias unchanged, not a pass claim, no filter")
    print("NOTE1087 2026 to 2026-12-11 incomplete (P2 legs only); 12-09..11 isST placeholder/amount missing unverified; pooled-candidate weighting lets high-count days/months dominate; monthly entry cohorts overlap in fwd10 windows, not independent; small-n months noisy; dividend/slippage/delisted-crash unverified. Paper only, no orders.")
    print("DONE1087")
if __name__=='__main__': main()
