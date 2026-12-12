#!/usr/bin/env python3
"""1277 cold-pool v2 (62 maskA, no eps) entry-weekday (Mon-Fri) differences.
Frozen: main-board 3446 incl delisted, PIT isST excl, price>=3, listed>=120d, bad60==0;
elig inner r20 pct>0.6 & off60 pct<=0.2 & amt20 pct<=0.2; gate main EW>MA20 (t-1);
t close entry (lag1), 8 slots hold10 close sell, sealed-LU excl / LD-suspension defer,
pool>free slots random pick. Engine: helper981 Panel+run_cold verbatim import.
Panel helper942 ext to 2026-12-11 (12-09..11 isST placeholder False, amount missing).
Window 2021-01-04..2026-12-11, 30 seeds, cost 0.5% main.
Grouping: entry day t weekday Mon..Fri; signal day t-1 weekday reported alongside.
Per-seed stats then 30-seed median/p10/p90 (pooled only as cross-check, seed-events
not independent). Gate-open rate / candidate thickness by weekday to separate
composition effects; yearly weekday stability. Post-hoc grouping, multiple
comparisons uncorrected, descriptive only, NO weekday filter. trials=1.
Offline, local npz only. Paper only, no orders."""
import os, sys, hashlib, warnings, datetime
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
sys.path.insert(0, os.path.expanduser('~/workspace/helper981'))
from run import Panel, run_cold, weekly_log, mdd, stats, COSTS

WD = ['Mon','Tue','Wed','Thu','Fri']
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()
def wd_of(datestr): return datetime.date.fromisoformat(datestr).weekday()  # Mon=0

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

def grp_stats(trades, keyfn, cost=0.005):
    """per-seed dict weekday -> stats for one seed's closed trades."""
    out={}
    tot_cap=sum(ec*(r-cost) for _,_,_,r,ec in trades)
    tot_eq=sum(r-cost for _,_,_,r,ec in trades)
    for w in range(5):
        sel=[tr for tr in trades if keyfn(tr)==w]
        if not sel:
            out[w]=dict(n=0,gmean=np.nan,gmed=np.nan,nmean=np.nan,nmed=np.nan,win=np.nan,t=np.nan,share=np.nan,eqshare=np.nan); continue
        g=np.array([r for _,_,_,r,ec in sel]); net=g-cost
        sd=net.std(ddof=1) if len(net)>1 else np.nan
        out[w]=dict(n=len(sel),gmean=g.mean(),gmed=np.median(g),nmean=net.mean(),nmed=np.median(net),
                    win=(net>0).mean(),t=net.mean()/(sd/np.sqrt(len(net))) if sd>0 else np.nan,
                    share=sum(ec*(r-cost) for _,_,_,r,ec in sel)/tot_cap if tot_cap!=0 else np.nan,
                    eqshare=net.sum()/tot_eq if tot_eq!=0 else np.nan)
    return out

def med_p(vals):
    v=np.array(vals,float); return np.nanmedian(v),np.nanpercentile(v,10),np.nanpercentile(v,90)

def main():
    ext=os.path.expanduser('~/workspace/helper942')
    p=Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST1277 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a=p.di["2021-01-04"]; b=p.di["2026-12-11"]; dates=p.days[a:b+1]; ret_dates=dates[1:]
    ret_yrs=np.array([int(x[:4]) for x in ret_dates])
    wd=np.array([wd_of(d) for d in p.days])  # weekday per panel day
    assert set(wd[a:b+1])<=set(range(5)), "weekend trading day found"
    print(f"WINDOW1277 {dates[0]}..{dates[-1]} ndays={b-a+1} nrets={len(ret_dates)} main={int(p.main.sum())}")
    print("CONV1277 cold-v2=62 maskA no-eps; gate EW>MA20 t-1; t close entry lag1; 8slot hold10 close; sealedLU excl/LD-susp defer; pool>free rng.choice; group=entry-day weekday Mon-Fri (signal t-1 weekday alongside); per-seed stats then 30-seed median/p10/p90; win=net>0 (gross>0.5%); per-trade t=net_mean/(sd/sqrt(n)) overlapping non-independent descriptive; share=sum entcap*(gross-0.5%)/total; post-hoc grouping multiple comparisons uncorrected, no weekday filter; trials=1 descriptive")
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]); ew_w=weekly_log(ew,dates)
    print(f"EW1277 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f}")
    def factors(eqs,keys):
        rets=eqs[:,1:]/eqs[:,:-1]-1; out={}
        for k in sorted(set(keys)):
            m=np.array([x==k for x in keys]); out[k]=np.prod(1+rets[:,m],axis=1)
        return out
    ew_y=factors(ew[None,:],[x[:4] for x in ret_dates])
    print("EWYEAR1277 "+" ".join(f"yr{y}={ew_y[str(y)][0]:.4f}" for y in range(2021,2027)))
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
            v=[np.prod(1+rets[k,m]) for k in range(30)]
            seg[nm]=float(np.median(v)); seg10[nm]=float(np.percentile(v,10)); seg90[nm]=float(np.percentile(v,90))
        yrs=factors(eqs,[x[:4] for x in ret_dates]); ts=[];te=[]
        for k in range(30):
            lw=weekly_log(eqs[k],dates)
            ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
            df=pd.concat([lw,ew_w],axis=1,join='inner').dropna(); diff=(df.iloc[:,0]-df.iloc[:,1]).values
            te.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
        med=np.median(eqs,axis=0); r=med[1:]/med[:-1]-1; roll={}
        for y0 in range(2021,2025):
            m=(ret_yrs>=y0)&(ret_yrs<=y0+1); roll[f"{y0}-{y0+1}"]=float(np.prod(1+r[m]))
        print(f"CURVE1277 cold cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} min={eqs[:,-1].min():.4f} max={eqs[:,-1].max():.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg['21-23']:.4f} seg21-23_p10={seg10['21-23']:.4f} seg21-23_p90={seg90['21-23']:.4f} "
              f"seg24-26={seg['24-26']:.4f} seg24-26_p10={seg10['24-26']:.4f} seg24-26_p90={seg90['24-26']:.4f} "
              +" ".join(f"yr{y}={np.median(yrs[str(y)]):.4f}" for y in range(2021,2027))
              +f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} ntr_med={np.median(ntr):.1f} ntr_seed0={ntr[0]} ntr_min={min(ntr)} ntr_max={max(ntr)} "
              +" ".join(f"roll{k}={v:.4f}" for k,v in roll.items()))
    eqs,alltr,allent=store[0.005]
    tm=float(np.median(eqs[:,-1]))
    print(f"ANCHOR1277 term_med_0.5={tm:.4f} expected~1.9978 diff={tm-1.9978:+.4f} ntr_med={np.median([len(t) for t in alltr]):.1f} ntr_seed0={len(alltr[0])} expected~687 entries_med={np.median([len(e) for e in allent]):.1f} unclosed_med={np.median([len(allent[s])-len(alltr[s]) for s in range(30)]):.1f} logcopy_assert=eq+trades identical 30/30 seeds")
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
    print(f"RAND1277 elig-random cost=0.500% term_med={np.median(reqs[:,-1]):.4f} p10={np.percentile(reqs[:,-1],10):.4f} p90={np.percentile(reqs[:,-1],90):.4f} "
          f"mdd_med={stats([mdd(e) for e in reqs])[0]:.4f} seg21-23={rseg['21-23']:.4f} seg24-26={rseg['24-26']:.4f} yr2026={np.median(ry['2026']):.4f} "
          f"weekly_t_self_med={np.median(rts):.2f} vsEW_t_med={np.median(rte):.2f} ntr_med={np.median(rntr):.1f}")

    # ---- weekday grouping: entry t and signal t-1 ----
    for label,keyfn in (("ENTRY",lambda tr: wd[tr[0]]),("SIGNAL",lambda tr: wd[tr[0]-1])):
        perseed=[grp_stats(alltr[s],keyfn) for s in range(30)]
        print(f"WD1277_{label} cols: weekday n_med n_p10 n_p90 entries_med gross_mean_med gross_mean_p10 gross_mean_p90 gross_med_med net_mean_med net_med_med win_med win_p10 win_p90 t_med t_p10 t_p90 share_med share_p10 share_p90 eqshare_med (per-seed then 30-seed median; entries incl unclosed, closed-trade stats)")
        for w in range(5):
            ent_med=np.median([sum(1 for t in allent[s] if (wd[t] if label=="ENTRY" else wd[t-1])==w) for s in range(30)])
            f=lambda k: med_p([perseed[s][w][k] for s in range(30)])
            n,n10,n90=f('n'); gm,gm10,gm90=f('gmean'); gmed,_,_=f('gmed'); nm_,_,_=f('nmean'); nmed,_,_=f('nmed')
            win,win10,win90=f('win'); t,t10,t90=f('t'); sh,sh10,sh90=f('share'); eqsh,_,_=f('eqshare')
            print(f"WD1277_{label} {WD[w]} n_med={n:.1f} n_p10={n10:.1f} n_p90={n90:.1f} entries_med={ent_med:.1f} "
                  f"gross_mean_med={gm:.4f} gross_mean_p10={gm10:.4f} gross_mean_p90={gm90:.4f} gross_med_med={gmed:.4f} "
                  f"net_mean_med={nm_:.4f} net_med_med={nmed:.4f} win_med={win:.4f} win_p10={win10:.4f} win_p90={win90:.4f} "
                  f"t_med={t:.2f} t_p10={t10:.2f} t_p90={t90:.2f} share_med={sh:.4f} share_p10={sh10:.4f} share_p90={sh90:.4f} eqshare_med={eqsh:.4f}")
        # pooled cross-check (seed-events, not independent)
        pooled=[tr for s in range(30) for tr in alltr[s]]
        pg=grp_stats(pooled,keyfn)
        print(f"WDPOOL1277_{label} pooled30seeds n_total={len(pooled)} "+" ".join(
            f"{WD[w]}:n={pg[w]['n']},gmean={pg[w]['gmean']:.4f},win={pg[w]['win']:.4f},share={pg[w]['share']:.4f}" for w in range(5))
            +" (seed-events clustered, not independent; cross-check only)")
        # each weekday vs rest + max-min spread, per seed
        for w in range(5):
            diffs=[]
            for s in range(30):
                sel=[r for tr in alltr[s] if keyfn(tr)==w for r in [tr[3]]]
                rest=[tr[3] for tr in alltr[s] if keyfn(tr)!=w]
                diffs.append(np.mean(sel)-np.mean(rest))
            d,d10,d90=med_p(diffs)
            print(f"WDVSREST1277_{label} {WD[w]} gross_mean_minus_rest_med={d:+.4f} p10={d10:+.4f} p90={d90:+.4f} seeds_pos={sum(1 for x in diffs if x>0)}/30")
        spreads=[max(perseed[s][w]['gmean'] for w in range(5))-min(perseed[s][w]['gmean'] for w in range(5)) for s in range(30)]
        best=[max(range(5),key=lambda w:perseed[s][w]['gmean']) for s in range(30)]
        worst=[min(range(5),key=lambda w:perseed[s][w]['gmean']) for s in range(30)]
        sp,sp10,sp90=med_p(spreads)
        print(f"WDSPREAD1277_{label} max_minus_min_gross_mean_med={sp:.4f} p10={sp10:.4f} p90={sp90:.4f} "
              f"best_counts="+" ".join(f"{WD[w]}:{best.count(w)}" for w in range(5))
              +" worst_counts="+" ".join(f"{WD[w]}:{worst.count(w)}" for w in range(5))+" (of 30 seeds; post-hoc, uncorrected)")

    # entry->signal weekday mapping (holiday effects)
    from collections import Counter
    mp=Counter((WD[wd[t]],WD[wd[t-1]]) for s in range(30) for t in allent[s])
    print("WDMAP1277 entry->signal pooled30seeds "+" ".join(f"{e}->{s}:{mp[(e,s)]}" for e in WD for s in WD if mp[(e,s)]>0))
    # exit weekday vs entry (hold10 trading days)
    ex=Counter((WD[wd[tr[0]]],WD[wd[tr[1]]]) for s in range(30) for tr in alltr[s])
    same=sum(v for (e,x),v in ex.items() if e==x); tot=sum(ex.values())
    print(f"WDEXIT1277 exit_same_weekday_as_entry pooled={same}/{tot} ({same/tot:.4f}) (hold10 trading days ~=2 weeks barring holidays/deferral)")

    # ---- gate-open rate / candidate thickness by weekday (composition) ----
    # entry-day view: t in (a, b) entry-eligible (t<b), gate=above[t-1], cand=maskA[t-1]&traded[t]&~luS[t]
    print("GATE1277_ENTRY cols: weekday entry_days gate_open gate_rate cand_maskA_mean_all cand_maskA_med_all cand_engine_mean_gatedays cand_engine_med_gatedays cand_engine_mean_all entries_per_gateday_med")
    for w in range(5):
        ts=[t for t in range(a+1,b) if wd[t]==w]
        gate=[t for t in ts if p.above[t-1]]
        cand_all=[int((p.maskA[t-1]&p.traded[t]&~p.luS[t]).sum()) for t in ts]
        cand_gate=[int((p.maskA[t-1]&p.traded[t]&~p.luS[t]).sum()) for t in gate]
        mask_all=[int(p.maskA[t-1].sum()) for t in ts]
        epg=np.median([sum(1 for t in allent[s] if wd[t]==w)/len(gate) if gate else np.nan for s in range(30)])
        print(f"GATE1277_ENTRY {WD[w]} entry_days={len(ts)} gate_open={len(gate)} gate_rate={len(gate)/len(ts):.4f} "
              f"cand_maskA_mean_all={np.mean(mask_all):.2f} cand_maskA_med_all={np.median(mask_all):.1f} "
              f"cand_engine_mean_gatedays={np.mean(cand_gate) if cand_gate else float('nan'):.2f} cand_engine_med_gatedays={np.median(cand_gate) if cand_gate else float('nan'):.1f} "
              f"cand_engine_mean_all={np.mean(cand_all):.2f} entries_per_gateday_med={epg:.4f}")
    print("GATE1277_SIGNAL cols: weekday signal_days gate_open gate_rate cand_maskA_mean cand_maskA_med (signal day s=t-1, gate=above[s], cand=maskA[s])")
    for w in range(5):
        ss=[t-1 for t in range(a+1,b) if wd[t-1]==w]
        gate=[s for s in ss if p.above[s]]
        mask=[int(p.maskA[s].sum()) for s in ss]
        print(f"GATE1277_SIGNAL {WD[w]} signal_days={len(ss)} gate_open={len(gate)} gate_rate={len(gate)/len(ss):.4f} "
              f"cand_maskA_mean={np.mean(mask):.2f} cand_maskA_med={np.median(mask):.1f}")

    # ---- yearly weekday stability (entry weekday; per-seed median gross mean / win, n median) ----
    print("WDYEAR1277 cols: year weekday n_med gross_mean_med win_med (per-seed within year by entry weekday, 30-seed median; small cells)")
    for y in range(2021,2027):
        cells=[]
        for w in range(5):
            ns=[];gms=[];wins=[]
            for s in range(30):
                sel=[tr[3] for tr in alltr[s] if wd[tr[0]]==w and int(p.days[tr[0]][:4])==y]
                ns.append(len(sel))
                if sel: gms.append(np.mean(sel)); wins.append((np.array(sel)-0.005>0).mean())
            cells.append((np.median(ns),np.median(gms) if gms else np.nan,np.median(wins) if wins else np.nan))
            print(f"WDYEAR1277 {y} {WD[w]} n_med={cells[w][0]:.1f} gross_mean_med={cells[w][1]:.4f} win_med={cells[w][2]:.4f}")
        g=[c[1] for c in cells]
        print(f"WDYEAR1277_SUM {y} best={WD[int(np.nanargmax(g))]} worst={WD[int(np.nanargmin(g))]} spread={np.nanmax(g)-np.nanmin(g):.4f} "
              +" ".join(f"{WD[w]}={g[w]:.4f}" for w in range(5)))
    # rank stability: per year rank of each weekday (1=best gross mean median)
    ranks={w:[] for w in range(5)}
    for y in range(2021,2027):
        g=[]
        for w in range(5):
            gms=[np.mean([tr[3] for tr in alltr[s] if wd[tr[0]]==w and int(p.days[tr[0]][:4])==y])
                 for s in range(30) if any(wd[tr[0]]==w and int(p.days[tr[0]][:4])==y for tr in alltr[s])]
            g.append(np.median(gms) if gms else np.nan)
        order=np.argsort(-np.array(g))
        for rk,w in enumerate(order): ranks[w].append(rk+1)
    print("WDRANK1277 yearly_rank_1best "+" ".join(f"{WD[w]}:{','.join(map(str,ranks[w]))}(mean{np.mean(ranks[w]):.2f})" for w in range(5))+" years=2021..2026(2026 to 12-11 incomplete)")
    # two-segment weekday gross mean
    for label,yrs_ in (("2021-23",range(2021,2024)),("2024-26",range(2024,2027))):
        out=[]
        for w in range(5):
            gms=[];ns=[]
            for s in range(30):
                sel=[tr[3] for tr in alltr[s] if wd[tr[0]]==w and int(p.days[tr[0]][:4]) in yrs_]
                ns.append(len(sel));
                if sel: gms.append(np.mean(sel))
            out.append(f"{WD[w]}:n_med={np.median(ns):.1f},gmean_med={np.median(gms):.4f}")
        print(f"WDSEG1277 {label} "+" ".join(out))

    print("TRIALS1277 trials=1; descriptive entry/signal weekday grouping only (5 groups, 10 pairwise contrasts implicit), 0 new parameters, 0 search, no weekday filter/rule change; post-hoc grouping multiple comparisons uncorrected; rule frozen 62 maskA, engine 981, panel 942 ext; hist ~15000 param-set selection bias not removed")
    print("NOTE1277 per-trade t non-independent (10d overlapping holds, same-day entries correlated, 30 seeds share one history); pooled counts are seed-events; contribution share medians not additive; hold10 trading days exit weekday usually = entry weekday (see WDEXIT) so entry-weekday and exit-weekday effects confounded; gate/candidate composition by weekday reported, weekday return diff not separable from gate/candidate/year composition in this descriptive item; 2026-12-09..11 isST placeholder False/amount missing unverified; delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; pseudo-OOS. Paper only, no orders.")
    print("DONE1277")

if __name__=="__main__":
    main()
