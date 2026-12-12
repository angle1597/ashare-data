#!/usr/bin/env python3
"""1270 cold-pool v2 (62 maskA) bear-segment standalone performance: 2015/2018/2022.
Frozen: main-board 3446, PIT isST excl, price>=3, listed>=120d (nhist in panel),
bad60==0; elig inner r20 pct>0.6 & off60 pct<=0.2 & amt20 pct<=0.2; gate EW>MA20
(t-1); t close entry lag1, 8 slots hold10 close sell, sealed-LU excl / LD-susp
defer, pool>free random pick. Engine helper981 Panel+run_cold verbatim import.
Panels: ext (2020-09-28..2026-12-11) for anchor 2021-01-04..2026-12-11 and
2021-26 segments; 9y (2018-01-02..2026-12-08, same 3446 syms, bs_aligned_9y
PIT isST) for 2018. 2015: no local panel (earliest local npz starts 2018-01-02;
89 note: baostock from 2018, 2015/16 unverified) -> reported missing, not faked.
2018 warmup: elig/maskA first 2018-07-02 (nhist>=120 counted from panel start),
so calendar-2018 cold curve is flat H1 by construction; tradable subsegment
2018-07-02..2018-12-28 reported separately. Segment definitions fixed here:
calendar 2018/2022/2023, task-suggested 2026-03 month, and EW peak->trough
episodes in 2021-26 with EW drawdown<=-15% (peak=running high, trough=min
before EW recovers to that peak or sample end; algorithm below, EW-only).
Primary factor = sliced continuous curve (carry-in positions included);
standalone-flat (flat at segment base close) as sensitivity. Descriptive only,
trials=1, no new filter/parameter. Offline local npz. Paper only, no orders."""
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

def seg_stats(p, eqs, alltr, allent, a_run, base, end, ew_full):
    """eqs rows aligned to panel idx a_run.. ; segment = (base,end] return dates."""
    fac=eqs[:,end-a_run]/eqs[:,base-a_run]
    sub=eqs[:,base-a_run:end-a_run+1]; sub=sub/sub[:,:1]
    mdds=np.array([mdd(e) for e in sub])
    gate=sum(1 for t in range(base+1,end+1) if p.above[t-1])
    ent=np.array([sum(1 for t in allent[sd] if base<t<=end) for sd in range(30)],float)
    clo=np.array([sum(1 for tr in alltr[sd] if base<tr[1]<=end) for sd in range(30)],float)
    ewf=ew_full[end]/ew_full[base]; ewsub=ew_full[base:end+1]/ew_full[base]
    return fac,mdds,gate,ent,clo,ewf,mdd(ewsub)

def main():
    # ---- data availability audit (local candidates only, offline) ----
    cand=["~/workspace/helper942/cache_full5_v3_ext.npz","~/workspace/18w-work/data/cache_full5_9y.npz",
          "~/workspace/18w-work/data/cache_full5_v2.npz","~/workspace/18w-work/data/cache_full5.npz",
          "~/workspace/18w-work/data/cache_full5_stfiltered.npz",
          "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"]
    for f in cand:
        fp=os.path.expanduser(f)
        if fp.endswith('.npz') and os.path.exists(fp):
            z=np.load(fp,allow_pickle=False); d=[str(x)[:10] for x in z["days"]]
            print(f"DATA1270 {f} days={d[0]}..{d[-1]} T={len(d)} N={len(z['syms'])}")
        else:
            print(f"DATA1270 {f} exists={os.path.exists(fp)} (range in filename; not a Panel npz)")
    print("DATA1270 2015: NO local panel covering 2015 found (earliest npz 2018-01-02); 2015 segment = MISSING/unverified, not estimated. 2018: 9y panel available with warmup truncation (see below).")
    ext=os.path.expanduser('~/workspace/helper942')
    p=Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    p9=Panel(os.path.expanduser('~/workspace/18w-work/data/cache_full5_9y.npz'),
             os.path.expanduser('~/workspace/18w-work/bs_aligned_9y.npz'))
    for f in p.files+p9.files: print(f"MANIFEST1270 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    print(f"PANELS1270 ext={p.days[0]}..{p.days[-1]} 9y={p9.days[0]}..{p9.days[-1]} syms_identical={p.syms==p9.syms} main_ext={int(p.main.sum())} main_9y={int(p9.main.sum())}")
    # overlap price consistency ext vs 9y on common days
    common=[d for d in p.days if d in p9.di]
    i1=[p.di[d] for d in common]; i2=[p9.di[d] for d in common]
    C1,C2=p.C[i1],p9.C[i2]; both=np.isfinite(C1)&np.isfinite(C2)
    ad=np.abs(C1[both]-C2[both])
    print(f"OVERLAP1270 common_days={common[0]}..{common[-1]} n={len(common)} close_both_finite={int(both.sum())} max_abs_diff={float(ad.max()):.6g} frac_diff_gt1e-6={float((ad>1e-6).mean()):.6f} isST_agree_frac={float((p.ISST[i1]==p9.ISST[i2]).mean()):.6f}")
    for nm,m in (("elig",p9.elig),("maskA",p9.maskA)):
        idx=np.where(m.any(axis=1))[0]
        print(f"WARMUP1270 9y {nm}_first={p9.days[idx[0]]} count_first_day={int(m[idx[0]].sum())}")
    a=p.di["2021-01-04"]; b=p.di["2026-12-11"]; dates=p.days[a:b+1]
    ret_dates=dates[1:]; ret_yrs=np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1270 anchor {dates[0]}..{dates[-1]} ndays={b-a+1} nrets={len(ret_dates)} main={int(p.main.sum())}")
    print("CONV1270 cold-v2=62 maskA no-eps; gate EW>MA20 t-1; t close entry lag1; 8slot hold10 close; sealedLU excl/LD-susp defer; pool>free rng.choice; segments: cal2018(9y,warmup-trunc)+2018-07-02..12-28 tradable, cal2022, cal2023, 2026-03, EW peak->trough episodes dd<=-15% in 2021-26 (EW-only algorithm); primary=sliced continuous curve, standalone-flat sensitivity; trials=1 descriptive")
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]); ew_w=weekly_log(ew,dates)
    ew_full_ext=np.cumprod(1+p.mret)  # panel-idx aligned, ratio use only
    print(f"EW1270 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f}")
    def factors(eqs,keys):
        rets=eqs[:,1:]/eqs[:,:-1]-1; out={}
        for k in sorted(set(keys)):
            m=np.array([x==k for x in keys]); out[k]=np.prod(1+rets[:,m],axis=1)
        return out
    ew_y=factors(ew[None,:],[x[:4] for x in ret_dates])
    print("EWYEAR1270 "+" ".join(f"yr{y}={ew_y[str(y)][0]:.4f}" for y in range(2021,2027)))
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
        seg={}; seg10={}; seg90={}
        for nm,m in (("21-23",ret_yrs<=2023),("24-26",ret_yrs>=2024)):
            v=np.array([np.prod(1+rets[k,m]) for k in range(30)])
            seg[nm],seg10[nm],seg90[nm]=stats(v)
        yrs=factors(eqs,[x[:4] for x in ret_dates]); ts=[];te=[]
        for k in range(30):
            lw=weekly_log(eqs[k],dates)
            ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
            df=pd.concat([lw,ew_w],axis=1,join='inner').dropna(); diff=(df.iloc[:,0]-df.iloc[:,1]).values
            te.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
        med=np.median(eqs,axis=0); r=med[1:]/med[:-1]-1; roll={}
        for y0 in range(2021,2025):
            m=(ret_yrs>=y0)&(ret_yrs<=y0+1); roll[f"{y0}-{y0+1}"]=float(np.prod(1+r[m]))
        print(f"CURVE1270 cold cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} min={eqs[:,-1].min():.4f} max={eqs[:,-1].max():.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg['21-23']:.4f} seg21-23_p10={seg10['21-23']:.4f} seg21-23_p90={seg90['21-23']:.4f} "
              f"seg24-26={seg['24-26']:.4f} seg24-26_p10={seg10['24-26']:.4f} seg24-26_p90={seg90['24-26']:.4f} "
              +" ".join(f"yr{y}={np.median(yrs[str(y)]):.4f}" for y in range(2021,2027))
              +f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} ntr_med={np.median(ntr):.1f} ntr_seed0={ntr[0]} ntr_min={min(ntr)} ntr_max={max(ntr)} "
              +" ".join(f"roll{k}={v:.4f}" for k,v in roll.items()))
    eqs,alltr,allent=store[0.005]
    tm=float(np.median(eqs[:,-1]))
    print(f"ANCHOR1270 term_med_0.5={tm:.4f} expected~1.9978 diff={tm-1.9978:+.4f} ntr_seed0={len(alltr[0])} expected~687 logcopy_assert=eq+trades identical 30/30 seeds (ext)")
    assert abs(tm-1.9978)<5e-5 and len(alltr[0])==687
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
    print(f"RAND1270 elig-random cost=0.500% term_med={np.median(reqs[:,-1]):.4f} p10={np.percentile(reqs[:,-1],10):.4f} p90={np.percentile(reqs[:,-1],90):.4f} "
          f"mdd_med={stats([mdd(e) for e in reqs])[0]:.4f} seg21-23={rseg['21-23']:.4f} seg24-26={rseg['24-26']:.4f} yr2026={np.median(ry['2026']):.4f} "
          f"weekly_t_self_med={np.median(rts):.2f} vsEW_t_med={np.median(rte):.2f} ntr_med={np.median(rntr):.1f}")
    # ---- 9y continuous run from panel start (2018 segment + yearly context) ----
    a9=0; b9=len(p9.days)-1
    ew9_full=np.cumprod(1+p9.mret)
    store9={}
    for cost in COSTS:
        eqs9=[]; tr9=[]; ent9=[]
        for sd in range(30):
            eq,tr=run_cold(p9,a9,b9,cost,sd); eqs9.append(eq); tr9.append(tr)
            if cost==0.005:
                eq2,tr2,e2=run_cold_log(p9,a9,b9,cost,sd)
                assert np.array_equal(eq,eq2) and tr==tr2
                ent9.append(e2)
        store9[cost]=(np.array(eqs9),tr9,ent9)
        e9=np.array(eqs9)
        print(f"CURVE9Y1270 cost={cost:.3%} {p9.days[0]}..{p9.days[-1]} term_med={np.median(e9[:,-1]):.4f} p10={np.percentile(e9[:,-1],10):.4f} p90={np.percentile(e9[:,-1],90):.4f} mdd_med={stats([mdd(e) for e in e9])[0]:.4f} ntr_med={np.median([len(t) for t in tr9]):.1f}")
    eqs9,alltr9,allent9=store9[0.005]
    print("LOGASSERT1270 9y logcopy eq+trades identical 30/30 seeds")
    for y in range(2018,2027):
        idx=[i for i,d in enumerate(p9.days) if d.startswith(str(y))]
        base=idx[0]-1 if idx[0]>0 else idx[0]; end=idx[-1]
        fac=eqs9[:,end]/eqs9[:,base]
        print(f"YEAR9Y1270 yr{y} base={p9.days[base]} end={p9.days[end]} cold_med={np.median(fac):.4f} p10={np.percentile(fac,10):.4f} p90={np.percentile(fac,90):.4f} ew={ew9_full[end]/ew9_full[base]:.4f} gate_open={sum(1 for t in range(base+1,end+1) if p9.above[t-1])}/{end-base} entries_med={np.median([sum(1 for t in allent9[sd] if base<t<=end) for sd in range(30)]):.1f} closed_med={np.median([sum(1 for tr in alltr9[sd] if base<tr[1]<=end) for sd in range(30)]):.1f}")
    # ---- segments ----
    print("SEG1270 cols: name panel base end ndays gate_open/gate_rate cold_med cold_p10 cold_p90 ew cold_over_ew_med entries_med closed_med cold_mdd_med cold_mdd_p10 cold_mdd_p90 ew_mdd cold_med_0.25% cold_med_1% standalone_med standalone_p10 standalone_p90 standalone_entries_med")
    segs=[]
    # 2018 calendar + tradable (9y)
    segs.append(("cal2018_warmuptrunc","9y",p9,p9.di["2018-01-02"],p9.di["2018-12-28"],a9,store9,ew9_full))
    segs.append(("2018-07-02..2018-12-28_tradable","9y",p9,p9.di["2018-07-02"],p9.di["2018-12-28"],a9,store9,ew9_full))
    # ext calendar 2022/2023, 2026-03
    def last_before(pnl,datestr): return max(i for i,d in enumerate(pnl.days) if d<datestr)
    def last_in(pnl,prefix): return max(i for i,d in enumerate(pnl.days) if d.startswith(prefix))
    segs.append(("cal2022","ext",p,last_before(p,"2022-01-01"),last_in(p,"2022"),a,store,ew_full_ext))
    segs.append(("cal2023","ext",p,last_before(p,"2023-01-01"),last_in(p,"2023"),a,store,ew_full_ext))
    segs.append(("2026-03","ext",p,last_before(p,"2026-03-01"),last_in(p,"2026-03"),a,store,ew_full_ext))
    # EW episodes dd<=-15% on ext anchor window (EW only)
    eps=[]; i=0
    while i<len(ew):
        peak=i; j=i+1; trough=i
        while j<len(ew) and ew[j]<ew[peak]:
            if ew[j]<ew[trough]: trough=j
            j+=1
        if ew[trough]/ew[peak]-1<=-0.15: eps.append((peak,trough,j if j<len(ew) else None))
        if j>=len(ew): break
        i=j
    for k,(pk,tr_,rec) in enumerate(eps,1):
        print(f"EPDEF1270 E{k} peak={dates[pk]} trough={dates[tr_]} ew_factor={ew[tr_]/ew[pk]:.4f} recovery={dates[rec] if rec is not None else 'END_unrecovered'}")
        segs.append((f"E{k}_peak2trough","ext",p,a+pk,a+tr_,a,store,ew_full_ext))
    for name,pnlname,pnl,base,end,a_run,st,ewf_full in segs:
        e05,tr05,en05=st[0.005]
        fac,mdds,gate,ent,clo,ewf,ewm=seg_stats(pnl,e05,tr05,en05,a_run,base,end,ewf_full)
        fm,f10,f90=stats(fac); dm,d10,d90=stats(mdds)
        fac25=st[0.0025][0][:,end-a_run]/st[0.0025][0][:,base-a_run]
        fac100=st[0.01][0][:,end-a_run]/st[0.01][0][:,base-a_run]
        # standalone-flat sensitivity 0.5%
        s_eqs=[]; s_ent=[]
        for sd in range(30):
            eq2,tr2,e2=run_cold_log(pnl,base,end,0.005,sd); s_eqs.append(eq2); s_ent.append(e2)
        s_fac=np.array([e[-1] for e in s_eqs]); sm,s10,s90=stats(s_fac)
        print(f"SEG1270 {name} panel={pnlname} base={pnl.days[base]} end={pnl.days[end]} ndays={end-base} gate_open={gate} gate_rate={gate/(end-base):.4f} "
              f"cold_med={fm:.4f} cold_p10={f10:.4f} cold_p90={f90:.4f} ew={ewf:.4f} cold_over_ew_med={fm/ewf:.4f} entries_med={np.median(ent):.1f} closed_med={np.median(clo):.1f} "
              f"cold_mdd_med={dm:.4f} cold_mdd_p10={d10:.4f} cold_mdd_p90={d90:.4f} ew_mdd={ewm:.4f} cold_med_cost0.25={np.median(fac25):.4f} cold_med_cost1={np.median(fac100):.4f} "
              f"standalone_med={sm:.4f} standalone_p10={s10:.4f} standalone_p90={s90:.4f} standalone_entries_med={np.median([len(e) for e in s_ent]):.1f}")
    print("SEG1270 cal2015 panel=NONE base=NA end=NA ndays=NA gate=NA cold=NA ew=NA note=2015_no_local_panel_unverified_not_estimated")
    print(f"OPEN1270 ext entries_total_med={np.median([len(e) for e in allent]):.1f} closed_total_med={np.median([len(t) for t in alltr]):.1f} unclosed_at_end_med={np.median([len(allent[sd])-len(alltr[sd]) for sd in range(30)]):.1f}")
    print("TRIALS1270 trials=1; descriptive bear-segment slicing only, 0 new parameters, 0 search, no new filter; segment defs fixed in script (calendar + EW dd<=-15% episodes + task-suggested 2026-03); rule frozen 62 maskA, engine 981, panels 942ext+9y; hist ~15000 param-set selection bias not removed")
    print("NOTE1270 2015 missing/unverified; 2018 H1 flat by warmup construction (nhist>=120 from 2018-01-02, elig/maskA first 2018-07-02) so cal2018 not comparable, use tradable subsegment; 9y universe=same 3446 syms as ext (fixed sym set, pre-2018 delisted names absent unverified, later IPOs enter when traded), PIT isST from bs_aligned_9y; 2026-12-09..11 isST placeholder/amount missing unverified (ext); delisted final-crash completeness, dividend adj, slippage beyond fixed cost unverified; sliced factors include carry-in positions, standalone-flat sensitivity shown; medians not additive. Paper only, no orders.")
    print("DONE1270")

if __name__=="__main__":
    main()
