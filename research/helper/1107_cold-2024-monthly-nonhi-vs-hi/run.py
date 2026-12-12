#!/usr/bin/env python3
"""1107 cold 2024 monthly non-hi vs hi candidates (1102 contrast).
Definition verbatim 1087/1092/1097: gate-on day t (above[t-1]), candidates
maskA[t-1]&traded[t]&~luS[t], 2024 within-year tercile of candidate count
by day (p67=7.33), hi = cnt>p67, non-hi = gate day with 0<cnt<=p67
(zero-candidate gate days carry no candidates, excluded as in 1097),
candidate fwd10 net = P[t+10]/P[t]-1-0.005, pooled candidates.
This item splits 2024 by calendar month: non-hi vs hi candidates each
month (days/n/pooled fwd10 net mean/median/win, non-minus-hi diff where
both exist), to judge whether the full-year reversal (non-hi above hi,
opposite to 2024-03) is uniform across months or concentrated.
Reconciles to 1102: 2024 hi 36d/1451/-0.0313, 2024-03 hi 11d/675/+0.0415,
2024-03 non-hi 6d/12/-0.0042 via asserts.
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
def grp(name,rows):
    """rows: list of (date,t,cand_idx,arr). Print pooled + day-level stats."""
    if not rows:
        print(f"GRP1107 {name} days=0 n=0"); return None
    rr=np.concatenate([r[3] for r in rows]); dmeans=np.array([r[3].mean() for r in rows])
    print(f"GRP1107 {name} days={len(rows)} n={len(rr)} mean_net={rr.mean():+.4f} med_net={np.median(rr):+.4f} win={np.mean(rr>0):.4f} p10={np.percentile(rr,10):+.4f} p90={np.percentile(rr,90):+.4f} sum_net={rr.sum():+.4f} day_mean_unweighted={dmeans.mean():+.4f} day_mean_med={np.median(dmeans):+.4f} pos_days={int((dmeans>=0).sum())}/{len(rows)} uniq_stocks={len(np.unique(np.concatenate([r[2] for r in rows])))}")
    return rr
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
            print(f"LEG1107 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(tt[0])}")
        eqs_net=[]; turns=[]
        for sd in range(30):
            lr=np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq,tn,_=combine(lr,dates,"eq",cost); eqs_net.append(eq); turns+=tn
        eqs_net=np.array(eqs_net); store[cost]=(legs,eqs_net,trs)
        print(f"COMBO1107 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} n_rebal={len(turns)//30}")
        if cost==0.005:
            summarize("eq3net cost=0.500%",eqs_net,dates,ret_yrs,ew_w)
            for leg in ("cold","w4","panic"): summarize(f"{leg} cost=0.500%",legs[leg],dates,ret_yrs,ew_w)
    legs,combo,trs=store[0.005]
    assert abs(float(np.median(legs['cold'][:,-1]))-1.9978)<5e-5
    assert abs(float(np.median(combo[:,-1]))-2.6656)<5e-5
    assert abs(float(np.median(legs['w4'][:,-1]))-3.4146)<5e-5
    assert abs(float(legs['panic'][0,-1])-2.2082)<5e-5
    print(f"ASSERT1107 cold={np.median(legs['cold'][:,-1]):.4f} w4={np.median(legs['w4'][:,-1]):.4f} panic={legs['panic'][0,-1]:.4f} combo={np.median(combo[:,-1]):.4f} match1102")
    reqs=np.array([run_cold(p,a,b,0.005,sd,rand=True)[0] for sd in range(30)])
    summarize("randcold cost=0.500%",reqs,dates,ret_yrs,ew_w)
    diffs=[]
    for sd in range(30):
        lw=weekly_log(legs['cold'][sd],dates); rw=weekly_log(reqs[sd],dates)
        df=pd.concat([lw,rw],axis=1,join='inner').dropna(); d=(df.iloc[:,0]-df.iloc[:,1]).values
        diffs.append(d.mean()/(d.std(ddof=1)/np.sqrt(len(d))))
    print(f"RAND1107 cold_rand_term_med={np.median(reqs[:,-1]):.4f} p10={np.percentile(reqs[:,-1],10):.4f} p90={np.percentile(reqs[:,-1],90):.4f} cold_vs_rand_weekly_diff_t_med={np.median(diffs):.2f} ew_term={ew[-1]:.4f}")
    # 1107 cut: 2024-03 gate days, hi vs non-hi candidates, 1097 definition verbatim
    rows=[]; gate_zero_mar=0; gate_mar=0
    for t in range(a,b-9):
        d=dates[t-a]
        if not d.startswith("2024"): continue
        if not bool(p.above[t-1]): continue
        cand=np.where(p.maskA[t-1]&p.traded[t]&~p.luS[t])[0]
        if d.startswith("2024-03"):
            gate_mar+=1
            if len(cand)==0: gate_zero_mar+=1
        if len(cand)==0: continue
        rows.append((d,t,cand,p.P[t+10,cand]/p.P[t,cand]-1-0.005))
    cnts=np.array([len(r[2]) for r in rows]); q1,q2=np.percentile(cnts,[33.333,66.667])
    print(f"CAND1107 yr2024 gate_days_with_cand={len(rows)} cnt_p33={q1:.2f} cnt_p67={q2:.2f} cnt_med={np.median(cnts):.2f} cnt_max={cnts.max()} mar_gate_days={gate_mar} mar_gate_zero_cand_days={gate_zero_mar}")
    hi24=[r for r in rows if len(r[2])>q2]; non24=[r for r in rows if len(r[2])<=q2]
    hi24_all=np.concatenate([r[3] for r in hi24])
    assert len(hi24)==36 and len(hi24_all)==1451 and abs(float(hi24_all.mean())-(-0.0313))<5e-5
    print(f"ASSERT1107 yr2024hi days={len(hi24)} n={len(hi24_all)} mean_net={hi24_all.mean():+.4f} match1102")
    mar=[r for r in rows if r[0].startswith("2024-03")]
    hi_m=[r for r in mar if len(r[2])>q2]; non_m=[r for r in mar if len(r[2])<=q2]
    hi_m_all=np.concatenate([r[3] for r in hi_m]); non_m_all=np.concatenate([r[3] for r in non_m])
    assert len(hi_m)==11 and len(hi_m_all)==675 and abs(float(hi_m_all.mean())-0.0415)<5e-5
    assert len(non_m)==6 and len(non_m_all)==12 and abs(float(non_m_all.mean())-(-0.0042))<5e-5
    print(f"ASSERT1107 2024-03 hi_days={len(hi_m)} n={len(hi_m_all)} mean_net={hi_m_all.mean():+.4f} nonhi_days={len(non_m)} n={len(non_m_all)} mean_net={non_m_all.mean():+.4f} match1102")
    grp("2024_all_hi",hi24); non24_all=grp("2024_all_nonhi",non24)
    print(f"DIFF1107 yr2024_nonhi_minus_hi_pooled_mean={non24_all.mean()-hi24_all.mean():+.4f} med_diff={np.median(non24_all)-np.median(hi24_all):+.4f} win_diff={np.mean(non24_all>0)-np.mean(hi24_all>0):+.4f}")
    # monthly split, calendar month of entry day t
    def pooled(rs):
        return np.concatenate([r[3] for r in rs]) if rs else np.array([])
    diffs=[]; both=0; diff_pos=0; non_pos_months=0; hi_neg_months=0; months_non=0; months_hi=0
    for m in range(1,13):
        key=f"2024-{m:02d}"
        mr=[r for r in rows if r[0].startswith(key)]
        hm=[r for r in mr if len(r[2])>q2]; nm=[r for r in mr if len(r[2])<=q2]
        ha,nna=pooled(hm),pooled(nm)
        def fmt(rs,arr):
            if not rs: return "days=0 n=0 mean_net=NA med_net=NA win=NA sum_net=NA"
            return f"days={len(rs)} n={len(arr)} mean_net={arr.mean():+.4f} med_net={np.median(arr):+.4f} win={np.mean(arr>0):.4f} sum_net={arr.sum():+.4f}"
        if hm and nm:
            d=float(nna.mean()-ha.mean()); diffs.append((key,d,len(nna),len(ha)))
            both+=1; diff_pos+=int(d>0)
            diff_str=f"{d:+.4f}"
        else:
            diff_str="NA"
        if nm: months_non+=1; non_pos_months+=int(nna.mean()>0)
        if hm: months_hi+=1; hi_neg_months+=int(ha.mean()<0)
        print(f"MON1107 {key} gate_cand_days={len(mr)} NONHI {fmt(nm,nna)} HI {fmt(hm,ha)} diff_nonhi_minus_hi_mean={diff_str}")
    if diffs:
        dv=np.array([d for _,d,_,_ in diffs])
        print(f"UNIF1107 months_with_both={both} diff_pos_months={diff_pos}/{both} diff_mean_unweighted={dv.mean():+.4f} diff_med={np.median(dv):+.4f} diff_min={dv.min():+.4f} diff_max={dv.max():+.4f} months_with_nonhi={months_non} nonhi_mean_pos_months={non_pos_months}/{months_non} months_with_hi={months_hi} hi_mean_neg_months={hi_neg_months}/{months_hi}")
        for key,d,nn,nh in sorted(diffs,key=lambda x:x[1]):
            print(f"UNIF1107 rank {key} diff={d:+.4f} nonhi_n={nn} hi_n={nh}")
    # concentration: pooled excl each month is not run (would be search); only excl-Mar context (1102 month) and sum shares
    ex_hi=[r for r in hi24 if not r[0].startswith("2024-03")]; ex_non=[r for r in non24 if not r[0].startswith("2024-03")]
    grp("2024_excl03_hi_context",ex_hi); grp("2024_excl03_nonhi_context",ex_non)
    eha,ena=pooled(ex_hi),pooled(ex_non)
    print(f"DIFF1107 excl03_nonhi_minus_hi_pooled_mean={ena.mean()-eha.mean():+.4f}")
    # monthly sum shares of full-year pooled sum (concentration check)
    for lab,allrows,tot in (("nonhi",non24,non24_all),("hi",hi24,hi24_all)):
        parts=[]
        for m in range(1,13):
            key=f"2024-{m:02d}"; arr=pooled([r for r in allrows if r[0].startswith(key)])
            if len(arr): parts.append((key,float(arr.sum()),len(arr)))
        parts.sort(key=lambda x:abs(x[1]),reverse=True)
        print(f"CONC1107 {lab} yr_sum_net={tot.sum():+.4f} top_abs_months="+" ".join(f"{k}:sum={v:+.4f},n={n},share_of_yr_sum={v/tot.sum():+.4f}" for k,v,n in parts[:3]))
    print("TRIALS1107 trials=1 descriptive 2024 monthly non-hi vs hi candidate contrast, 0 new params, 1102 definition frozen, pseudo-OOS selection bias unchanged, not a pass claim, no filter")
    print("NOTE1107 2026 to 2026-12-11 incomplete (P2 legs only); 12-09..11 isST placeholder/amount missing unverified; hi defined by within-2024 tercile (in-sample, not a live signal); monthly non-hi n small by construction (cnt<=7/day) and some months may lack hi or non-hi, monthly means noisy; entry cohorts overlap in fwd10 windows across month boundaries and same stocks may repeat, not independent, significance unverified; zero-candidate gate days excluded as in 1102; dividend/slippage/delisted-crash unverified; cause unverified. Paper only, no orders.")
    print("DONE1107")
if __name__=='__main__': main()
