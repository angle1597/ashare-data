#!/usr/bin/env python3
"""1102 cold 2024 Mar hi vs non-hi candidates (1097 contrast).
Definition verbatim 1087/1092/1097: gate-on day t (above[t-1]), candidates
maskA[t-1]&traded[t]&~luS[t], 2024 within-year tercile of candidate count
by day (p67=7.33), hi = cnt>p67, non-hi = gate day with 0<cnt<=p67
(zero-candidate gate days carry no candidates, excluded as in 1097),
candidate fwd10 net = P[t+10]/P[t]-1-0.005, pooled candidates.
This item compares 2024-03 hi (11d/675) vs non-hi candidates: pooled and
day-unweighted fwd10 net mean/median/win, entry-day calendar overlap
(same-day overlap is 0 by construction; report interleaving within the hi
date span, trading-day distance to nearest hi day, fwd10 window overlap)
and stock-identity overlap between the two groups. Reconciles to 1097
Mar hi 11d/675/+0.0415 and 2024 hi 36d/1451/-0.0313 via asserts.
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
        print(f"GRP1102 {name} days=0 n=0"); return None
    rr=np.concatenate([r[3] for r in rows]); dmeans=np.array([r[3].mean() for r in rows])
    print(f"GRP1102 {name} days={len(rows)} n={len(rr)} mean_net={rr.mean():+.4f} med_net={np.median(rr):+.4f} win={np.mean(rr>0):.4f} p10={np.percentile(rr,10):+.4f} p90={np.percentile(rr,90):+.4f} sum_net={rr.sum():+.4f} day_mean_unweighted={dmeans.mean():+.4f} day_mean_med={np.median(dmeans):+.4f} pos_days={int((dmeans>=0).sum())}/{len(rows)} uniq_stocks={len(np.unique(np.concatenate([r[2] for r in rows])))}")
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
            print(f"LEG1102 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(tt[0])}")
        eqs_net=[]; turns=[]
        for sd in range(30):
            lr=np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq,tn,_=combine(lr,dates,"eq",cost); eqs_net.append(eq); turns+=tn
        eqs_net=np.array(eqs_net); store[cost]=(legs,eqs_net,trs)
        print(f"COMBO1102 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} n_rebal={len(turns)//30}")
        if cost==0.005:
            summarize("eq3net cost=0.500%",eqs_net,dates,ret_yrs,ew_w)
            for leg in ("cold","w4","panic"): summarize(f"{leg} cost=0.500%",legs[leg],dates,ret_yrs,ew_w)
    legs,combo,trs=store[0.005]
    assert abs(float(np.median(legs['cold'][:,-1]))-1.9978)<5e-5
    assert abs(float(np.median(combo[:,-1]))-2.6656)<5e-5
    assert abs(float(np.median(legs['w4'][:,-1]))-3.4146)<5e-5
    assert abs(float(legs['panic'][0,-1])-2.2082)<5e-5
    print(f"ASSERT1102 cold={np.median(legs['cold'][:,-1]):.4f} w4={np.median(legs['w4'][:,-1]):.4f} panic={legs['panic'][0,-1]:.4f} combo={np.median(combo[:,-1]):.4f} match1097")
    reqs=np.array([run_cold(p,a,b,0.005,sd,rand=True)[0] for sd in range(30)])
    summarize("randcold cost=0.500%",reqs,dates,ret_yrs,ew_w)
    diffs=[]
    for sd in range(30):
        lw=weekly_log(legs['cold'][sd],dates); rw=weekly_log(reqs[sd],dates)
        df=pd.concat([lw,rw],axis=1,join='inner').dropna(); d=(df.iloc[:,0]-df.iloc[:,1]).values
        diffs.append(d.mean()/(d.std(ddof=1)/np.sqrt(len(d))))
    print(f"RAND1102 cold_rand_term_med={np.median(reqs[:,-1]):.4f} p10={np.percentile(reqs[:,-1],10):.4f} p90={np.percentile(reqs[:,-1],90):.4f} cold_vs_rand_weekly_diff_t_med={np.median(diffs):.2f} ew_term={ew[-1]:.4f}")
    # 1102 cut: 2024-03 gate days, hi vs non-hi candidates, 1097 definition verbatim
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
    print(f"CAND1102 yr2024 gate_days_with_cand={len(rows)} cnt_p33={q1:.2f} cnt_p67={q2:.2f} cnt_med={np.median(cnts):.2f} cnt_max={cnts.max()} mar_gate_days={gate_mar} mar_gate_zero_cand_days={gate_zero_mar}")
    hi24=[r for r in rows if len(r[2])>q2]; non24=[r for r in rows if len(r[2])<=q2]
    hi24_all=np.concatenate([r[3] for r in hi24])
    assert len(hi24)==36 and len(hi24_all)==1451 and abs(float(hi24_all.mean())-(-0.0313))<5e-5
    print(f"ASSERT1102 yr2024hi days={len(hi24)} n={len(hi24_all)} mean_net={hi24_all.mean():+.4f} match1097")
    mar=[r for r in rows if r[0].startswith("2024-03")]
    hi=[r for r in mar if len(r[2])>q2]; non=[r for r in mar if len(r[2])<=q2]
    hi_all=np.concatenate([r[3] for r in hi])
    assert len(hi)==11 and len(hi_all)==675 and abs(float(hi_all.mean())-0.0415)<5e-5
    assert abs(float(np.median(hi_all))-0.0165)<5e-5 and abs(float(np.mean(hi_all>0))-0.6696)<5e-5
    print(f"ASSERT1102 2024-03 hi_days={len(hi)} n={len(hi_all)} mean_net={hi_all.mean():+.4f} med_net={np.median(hi_all):+.4f} win={np.mean(hi_all>0):.4f} match1097")
    assert len(hi)+len(non)==len(mar)
    print(f"RECON1102 mar_gate_days_with_cand={len(mar)} hi_days={len(hi)} nonhi_days={len(non)} hi_n={len(hi_all)} nonhi_n={sum(len(r[2]) for r in non)}")
    grp("2024-03_all_gate",mar)
    grp("2024-03_hi",hi)
    non_all=grp("2024-03_nonhi",non)
    # existing tercile sub-split of non-hi only (p33 from same 2024 distribution, no new param)
    grp("2024-03_nonhi_mid_p33lt_cnt_le_p67",[r for r in non if len(r[2])>q1])
    grp("2024-03_nonhi_low_cnt_le_p33",[r for r in non if len(r[2])<=q1])
    grp("2024_all_hi_context",hi24)
    grp("2024_all_nonhi_context",non24)
    print(f"DIFF1102 mar_hi_minus_nonhi_pooled_mean={hi_all.mean()-non_all.mean():+.4f} hi_minus_nonhi_med={np.median(hi_all)-np.median(non_all):+.4f} hi_minus_nonhi_win={np.mean(hi_all>0)-np.mean(non_all>0):+.4f} hi_share_mar_n={len(hi_all)/(len(hi_all)+len(non_all)):.4f} hi_share_mar_sum_net={hi_all.sum()/(hi_all.sum()+non_all.sum()):.4f}")
    # entry-day listing for all March gate days with candidates, chronological
    hi_dates={r[0] for r in hi}; hi_ts=np.array([r[1] for r in hi])
    for d,t,cand,arr in mar:
        lab="hi" if d in hi_dates else "nonhi"
        print(f"DAY1102 {d} {lab} n={len(cand)} mean_net={arr.mean():+.4f} med_net={np.median(arr):+.4f} win={np.mean(arr>0):.4f} sum_net={arr.sum():+.4f}")
    # calendar / window overlap
    same_day=len(hi_dates & {r[0] for r in non})
    lo,hi_d=min(hi_dates),max(hi_dates)
    inside=[r for r in non if lo<=r[0]<=hi_d]; before=[r for r in non if r[0]<lo]; after=[r for r in non if r[0]>hi_d]
    print(f"OVERLAP1102 same_entry_day_overlap={same_day} (0 by construction: one cnt per day) hi_span={lo}..{hi_d} nonhi_inside_span_days={len(inside)} nonhi_before_days={len(before)} nonhi_after_days={len(after)}")
    grp("2024-03_nonhi_inside_hi_span",inside)
    grp("2024-03_nonhi_before_hi_span",before)
    grp("2024-03_nonhi_after_hi_span",after)
    dists=[]; win_pairs=0; win_days=0
    for d,t,cand,arr in non:
        dd=int(np.min(np.abs(hi_ts-t))); dists.append(dd)
        ov=int(np.sum(np.abs(hi_ts-t)<=10)); win_pairs+=ov
        if ov>0: win_days+=1
    if dists:
        print(f"OVERLAP1102 nonhi_dist_to_nearest_hi_trading_days min={min(dists)} med={np.median(dists):.1f} max={max(dists)} nonhi_days_fwd10_window_overlapping_any_hi={win_days}/{len(non)} overlapping_day_pairs={win_pairs} of {len(non)*len(hi)}")
    # stock-identity overlap
    hi_stocks=np.unique(np.concatenate([r[2] for r in hi])); non_stocks=np.unique(np.concatenate([r[2] for r in non]))
    inter=np.intersect1d(hi_stocks,non_stocks); union=np.union1d(hi_stocks,non_stocks)
    hi_appear=sum(len(r[2]) for r in hi); non_appear=sum(len(r[2]) for r in non)
    print(f"STOCK1102 hi_uniq={len(hi_stocks)} hi_appearances={hi_appear} repeats_per_stock={hi_appear/len(hi_stocks):.4f} nonhi_uniq={len(non_stocks)} nonhi_appearances={non_appear} repeats_per_stock={non_appear/len(non_stocks):.4f} intersection_uniq={len(inter)} jaccard={len(inter)/len(union):.4f} inter_share_of_hi_uniq={len(inter)/len(hi_stocks):.4f} inter_share_of_nonhi_uniq={len(inter)/len(non_stocks):.4f}")
    print("TRIALS1102 trials=1 descriptive 2024-03 hi vs non-hi candidate contrast, 0 new params, 1097 definition frozen, pseudo-OOS selection bias unchanged, not a pass claim, no filter")
    print("NOTE1102 2026 to 2026-12-11 incomplete (P2 legs only); 12-09..11 isST placeholder/amount missing unverified; hi defined by within-2024 tercile (in-sample, not a live signal); non-hi March n is small by construction (cnt<=7/day) so its pooled mean is noisy; entry cohorts overlap in fwd10 windows and same stocks may repeat across days/groups, not independent, significance unverified; non-gate March days carry no candidates by definition and are out of scope; dividend/slippage/delisted-crash unverified; cause of Mar positive cluster unverified. Paper only, no orders.")
    print("DONE1102")
if __name__=='__main__': main()
