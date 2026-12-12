#!/usr/bin/env python3
"""1082 cold candidate-count high-tier yearly sign review (1075 follow-up).
Definition verbatim 1075: gate-on day t (above[t-1]), candidates
maskA[t-1]&traded[t]&~luS[t], within-year tercile of candidate count by day
(p33/p67 of that year's gate days), candidate fwd10 net = P[t+10]/P[t]-1-0.005,
pooled candidates (each candidate equal weight, high-count days weigh more).
1075 'all' row recomputed terciles on pooled years; reproduced here only as
assert anchor (lo +0.0194 / hi -0.0020), yearly rows use within-year cuts.
Descriptive only, trials=1, zero new params, no filter. Frozen legs via
helper981, panel helper942 ext, window 2021-01-04..2026-12-11
(12-09..11 isST placeholder unverified). Paper only, no orders."""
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
            print(f"LEG1082 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(tt[0])}")
        eqs_net=[]; turns=[]
        for sd in range(30):
            lr=np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq,tn,_=combine(lr,dates,"eq",cost); eqs_net.append(eq); turns+=tn
        eqs_net=np.array(eqs_net); store[cost]=(legs,eqs_net,trs)
        print(f"COMBO1082 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} n_rebal={len(turns)//30}")
        if cost==0.005:
            summarize("eq3net cost=0.500%",eqs_net,dates,ret_yrs,ew_w)
            for leg in ("cold","w4","panic"): summarize(f"{leg} cost=0.500%",legs[leg],dates,ret_yrs,ew_w)
    legs,combo,trs=store[0.005]
    assert abs(float(np.median(legs['cold'][:,-1]))-1.9978)<5e-5
    assert abs(float(np.median(combo[:,-1]))-2.6656)<5e-5
    assert abs(float(np.median(legs['w4'][:,-1]))-3.4146)<5e-5
    assert abs(float(legs['panic'][0,-1])-2.2082)<5e-5
    print(f"ASSERT1082 cold={np.median(legs['cold'][:,-1]):.4f} w4={np.median(legs['w4'][:,-1]):.4f} panic={legs['panic'][0,-1]:.4f} combo={np.median(combo[:,-1]):.4f} match1062/1075")
    # random control: cold mechanics, elig pool instead of maskA (run_cold rand=True), 30 seeds, 0.5%
    reqs=np.array([run_cold(p,a,b,0.005,sd,rand=True)[0] for sd in range(30)])
    summarize("randcold cost=0.500%",reqs,dates,ret_yrs,ew_w)
    diffs=[]
    for sd in range(30):
        lw=weekly_log(legs['cold'][sd],dates); rw=weekly_log(reqs[sd],dates)
        df=pd.concat([lw,rw],axis=1,join='inner').dropna(); d=(df.iloc[:,0]-df.iloc[:,1]).values
        diffs.append(d.mean()/(d.std(ddof=1)/np.sqrt(len(d))))
    print(f"RAND1082 cold_rand_term_med={np.median(reqs[:,-1]):.4f} p10={np.percentile(reqs[:,-1],10):.4f} p90={np.percentile(reqs[:,-1],90):.4f} cold_vs_rand_weekly_diff_t_med={np.median(diffs):.2f} ew_term={ew[-1]:.4f}")
    # 1082 cut: 1075 definition verbatim
    rows=[]  # (year, cand_count, fwd10 net array)
    for t in range(a,b-9):
        if not bool(p.above[t-1]): continue
        cand=np.where(p.maskA[t-1]&p.traded[t]&~p.luS[t])[0]
        if len(cand)==0: continue
        rows.append((int(dates[t-a][:4]),len(cand),p.P[t+10,cand]/p.P[t,cand]-1-0.005))
    yearly={}
    for y in range(2021,2027):
        sub=[r for r in rows if r[0]==y]
        cnts=np.array([r[1] for r in sub]); q1,q2=np.percentile(cnts,[33.333,66.667])
        print(f"CAND1082 yr{y} gate_days={len(sub)} cnt_p33={q1:.2f} cnt_p67={q2:.2f} cnt_med={np.median(cnts):.2f} cnt_max={cnts.max()}")
        yearly[y]={}
        for lab,cond in [("lo",lambda c:c<=q1),("mid",lambda c:q1<c<=q2),("hi",lambda c:c>q2)]:
            rr=[r[2] for r in sub if cond(r[1])]; ndays=len(rr)
            yearly[y][lab]=summ(f"CAND1082 yr{y} {lab} days={ndays}",np.concatenate(rr) if rr else np.array([]))
        print(f"CAND1082 yr{y} hi_minus_lo={yearly[y]['hi']-yearly[y]['lo']:+.4f} hi_sign={'+' if yearly[y]['hi']>0 else '-'}")
    # segments + pooled with within-year labels
    def pooled(years):
        out={}
        for lab in ("lo","mid","hi"):
            rr=[]
            for y in years:
                sub=[r for r in rows if r[0]==y]
                cnts=np.array([r[1] for r in sub]); q1,q2=np.percentile(cnts,[33.333,66.667])
                cond={"lo":lambda c:c<=q1,"mid":lambda c:q1<c<=q2,"hi":lambda c:c>q2}[lab]
                rr+=[r[2] for r in sub if cond(r[1])]
            out[lab]=summ(f"CAND1082 seg{years[0]}-{years[-1]} {lab} (within-year labels)",np.concatenate(rr))
        print(f"CAND1082 seg{years[0]}-{years[-1]} hi_minus_lo={out['hi']-out['lo']:+.4f}")
        return out
    pooled([2021,2022,2023]); pooled([2024,2025,2026]); pooled(list(range(2021,2027)))
    # 1075 'all' anchor: terciles recomputed on pooled years
    cnts=np.array([r[1] for r in rows]); q1,q2=np.percentile(cnts,[33.333,66.667])
    print(f"CAND1082 all1075style gate_days={len(rows)} cnt_p33={q1:.2f} cnt_p67={q2:.2f} cnt_med={np.median(cnts):.2f}")
    anchor={}
    for lab,cond in [("lo",lambda c:c<=q1),("mid",lambda c:q1<c<=q2),("hi",lambda c:c>q2)]:
        rr=[r[2] for r in rows if cond(r[1])]
        anchor[lab]=summ(f"CAND1082 all1075style {lab} days={len(rr)}",np.concatenate(rr))
    assert abs(anchor['lo']-0.0194)<5e-5 and abs(anchor['hi']-(-0.0020))<5e-5, anchor
    print(f"ASSERT1082 1075anchor lo={anchor['lo']:+.4f} hi={anchor['hi']:+.4f} match1075")
    hi_years=[yearly[y]['hi'] for y in range(2021,2027)]
    print(f"SIGN1082 hi_mean_by_year="+" ".join(f"{y}:{yearly[y]['hi']:+.4f}" for y in range(2021,2027))
          +f" hi_negative_years={sum(1 for v in hi_years if v<0)}/6 lo_mean_by_year="+" ".join(f"{y}:{yearly[y]['lo']:+.4f}" for y in range(2021,2027))
          +f" hi2025={yearly[2025]['hi']:+.4f} hi2026={yearly[2026]['hi']:+.4f} hi2026_minus_2025={yearly[2026]['hi']-yearly[2025]['hi']:+.4f}"
          +f" lo2025={yearly[2025]['lo']:+.4f} lo2026={yearly[2026]['lo']:+.4f}")
    print("TRIALS1082 trials=1 descriptive yearly sign review, 0 new params, 1075 definition frozen, pseudo-OOS selection bias unchanged, not a pass claim, no filter")
    print("NOTE1082 2026 to 2026-12-11 incomplete; entries after 2026-11-27 lack full fwd10 in window (loop t<b-9 truncates); 12-09..11 isST placeholder/amount missing unverified; pooled-candidate weighting lets high-count days dominate hi tier; overlapping fwd10 windows not independent; dividend/slippage/delisted-crash unverified. Paper only, no orders.")
    print("DONE1082")
if __name__=='__main__': main()
