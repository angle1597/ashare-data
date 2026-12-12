#!/usr/bin/env python3
"""1276 cold-pool v2 next-day open limit-up unbuyable proportion statistics.
Frozen cold v2 = 62 maskA: main-board 3446 incl delisted, PIT isST excl,
price>=3, listed>=120d, bad60==0, elig-inner r20 pct>0.6 & off60 pct<=0.2 &
amt20 pct<=0.2; gate t-1 (main EW>MA20), entry t close, 8 slots hold10,
sealed-LU excl / sealed-LD-suspension defer, random pick if pool>free slots.
Engine ~/workspace/helper981/run.py Panel+run_cold verbatim import; panel
helper942 ext (O/C/H/L/V) to 2026-12-11 (12-09..11 placeholder, unverified).
Definitions (entry day t, signal t-1):
 openLU        O[t]/Cf[t-1] >= 1.095  (open at/near limit-up; at the open
               auction it is sealed, a buy cannot be assumed filled at open)
 openSealedDay openLU & L[t] >= O[t]*0.999 (never traded below open all day,
               one-word board; unbuyable all day, tick tolerance 0.1%)
 openLU_opened openLU & not openSealedDay (sealed at open, opened intraday;
               fillable only after opening, not at open price)
 luS (engine)  traded & R[t]>=0.095 & Cf[t]>=Hf[t]*0.999 (CLOSE sealed;
               engine excludes these at t close entry). Distinct from openLU:
               most luS opened normally and sealed intraday (buyable at open),
               some openLU open intraday and close non-sealed (engine buys).
Levels: (1) candidate pool maskA[t-1]&traded[t] on gate-open entry days
(deterministic stock-days; all-days supplementary), (2) actual A entries
(after luS exclusion, by construction luS=0), (3) raw picks incl luS under
1030-C dynamics (slot reserved, retry t+1) = picks before exclusion.
Open-buy impact: descriptive approximation only, declared assumptions in
output (fixed 1/8 slot weight, no cascade/compounding interaction, exit
t+10 close with dnS/not-traded deferral, cost 0.5%); NOT an open-entry
backtest, no new rule. Descriptive only, trials=1 (+hist ~15000 bias).
1030 already did exclusion/retry terminal comparison (strict 2.0435);
this item is proportion statistics + 1030 reconciliation. Offline. Paper."""
import os, sys, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
sys.path.insert(0, os.path.expanduser('~/workspace/helper981'))
from run import Panel, run_cold, weekly_log, mdd, stats, COSTS

def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def run_log(p,a,b,cost,seed,mode):
    """run_cold copy + pick/entry log. mode A=baseline (~luS cand);
    mode C=1030-C raw picks (cand incl luS, luS pick reserves slot, retry
    t+1 close traded&~luS else drop, no gate recheck). A asserted == run_cold."""
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; entcap=[0.0]*K
    pend=[-1]*K; pend_day=[-1]*K
    eq=np.zeros(b-a+1); trades=[]; picks=[]; entries=[]
    for t in range(a,b+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((p.traded[t,i] and not p.dnS[t,i]) or t==b):
                r=p.P[t,i]/p.P[ent[j],i]-1; cap[j]*=(1+r-cost)
                trades.append((ent[j],t,i,float(r),float(entcap[j]))); hold[j]=-1
        if mode=='C':
            for j in range(K):
                if pend[j]>=0 and t>=pend_day[j]:
                    i=pend[j]; pend[j]=-1
                    if t<b and p.traded[t,i] and not p.luS[t,i]:
                        hold[j]=int(i); ent[j]=t; exd[j]=t+10; entcap[j]=cap[j]
                        entries.append((t,int(i)))
        if t<b and p.above[t-1]:
            if mode=='A':
                cand=np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]
            else:
                cand=np.where(p.maskA[t-1] & p.traded[t])[0]
            free=[j for j in range(K) if hold[j]<0 and pend[j]<0]
            held={h for h in hold if h>=0} | {h for h in pend if h>=0}
            cl=[int(i) for i in cand if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                for j,i in zip(free,pick):
                    i=int(i); picks.append((t,i))
                    if mode=='C' and p.luS[t,i]:
                        if t+1<b: pend[j]=i; pend_day[j]=t+1
                    else:
                        hold[j]=i; ent[j]=t; exd[j]=t+10; entcap[j]=cap[j]
                        entries.append((t,i))
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*p.P[t,hold[j]]/p.P[ent[j],hold[j]]
        eq[t-a]=v.sum()
    return eq,trades,picks,entries

def main():
    ext=os.path.expanduser('~/workspace/helper942')
    p=Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST1276 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a=p.di["2021-01-04"]; b=p.di["2026-12-11"]; dates=p.days[a:b+1]; ret_dates=dates[1:]
    ret_yrs=np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1276 {dates[0]}..{dates[-1]} ndays={b-a+1} nrets={len(ret_dates)} main={int(p.main.sum())}")
    print("CONV1276 cold-v2=62 maskA; gate t-1; t close entry; 8slot hold10; luS excl/dnS-susp defer; "
          "openLU=O[t]/Cf[t-1]>=1.095; openSealedDay=openLU&L[t]>=O[t]*0.999; openLU_opened=openLU&~openSealedDay; "
          "luS=traded&R>=0.095&Cf>=Hf*0.999 (close sealed, engine excl); levels=candidate(gate days)/A entries/C raw picks(1030-C); trials=1 descriptive")
    # open-limit flags
    opr=np.full_like(p.C,np.nan); opr[1:]=p.O[1:]/p.Cf[:-1]
    openLU=np.isfinite(opr)&(opr>=1.095)
    openSealed=openLU&np.isfinite(p.L)&(p.L>=p.O*0.999)
    openOpened=openLU&~openSealed
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]); ew_w=weekly_log(ew,dates)
    print(f"EW1276 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f}")
    def factors(eqs,keys):
        rets=eqs[:,1:]/eqs[:,:-1]-1; out={}
        for k in sorted(set(keys)):
            m=np.array([x==k for x in keys]); out[k]=np.prod(1+rets[:,m],axis=1)
        return out
    ew_y=factors(ew[None,:],[x[:4] for x in ret_dates])
    print("EWYEAR1276 "+" ".join(f"yr{y}={ew_y[str(y)][0]:.4f}" for y in range(2021,2027)))
    store={}
    for cost in COSTS:
        eqs=[]; ntr=[]
        for sd in range(30):
            eq,tr=run_cold(p,a,b,cost,sd); eqs.append(eq); ntr.append(len(tr))
        eqs=np.array(eqs); store[cost]=eqs
        tm,t10,t90=stats(eqs[:,-1]); dm,d10,d90=stats([mdd(e) for e in eqs])
        rets=eqs[:,1:]/eqs[:,:-1]-1
        seg={}; seg10={}; seg90={}
        for nm,m in (("21-23",ret_yrs<=2023),("24-26",ret_yrs>=2024)):
            v=[np.prod(1+rets[k,m]) for k in range(30)]
            seg[nm]=float(np.median(v)); seg10[nm]=float(np.percentile(v,10)); seg90[nm]=float(np.percentile(v,90))
        yrs=factors(eqs,[x[:4] for x in ret_dates]); ts=[]; te=[]
        for k in range(30):
            lw=weekly_log(eqs[k],dates)
            ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
            df=pd.concat([lw,ew_w],axis=1,join='inner').dropna(); diff=(df.iloc[:,0]-df.iloc[:,1]).values
            te.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
        med=np.median(eqs,axis=0); r=med[1:]/med[:-1]-1; roll={}
        for y0 in range(2021,2025):
            m=(ret_yrs>=y0)&(ret_yrs<=y0+1); roll[f"{y0}-{y0+1}"]=float(np.prod(1+r[m]))
        print(f"CURVE1276 cold cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} min={eqs[:,-1].min():.4f} max={eqs[:,-1].max():.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg['21-23']:.4f} seg21-23_p10={seg10['21-23']:.4f} seg21-23_p90={seg90['21-23']:.4f} "
              f"seg24-26={seg['24-26']:.4f} seg24-26_p10={seg10['24-26']:.4f} seg24-26_p90={seg90['24-26']:.4f} "
              +" ".join(f"yr{y}={np.median(yrs[str(y)]):.4f}" for y in range(2021,2027))
              +f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} ntr_med={np.median(ntr):.1f} ntr_seed0={ntr[0]} ntr_min={min(ntr)} ntr_max={max(ntr)} "
              +" ".join(f"roll{k}={v:.4f}" for k,v in roll.items()))
    eqs=store[0.005]; tm=float(np.median(eqs[:,-1]))
    # instrumented A + C at 0.5%
    A_picks=[]; A_entries=[]; C_picks=[]; C_entries=[]; C_eqs=[]; A_closed=[]
    for sd in range(30):
        eq,tr,pk,en=run_log(p,a,b,0.005,sd,'A')
        assert np.array_equal(eq,eqs[sd])
        A_picks.append(pk); A_entries.append(en); A_closed.append(len(tr))
        eqc,trc,pkc,enc=run_log(p,a,b,0.005,sd,'C')
        C_picks.append(pkc); C_entries.append(enc); C_eqs.append(eqc)
    C_eqs=np.array(C_eqs)
    print(f"ANCHOR1276 term_med_0.5={tm:.4f} expected~1.9978 diff={tm-1.9978:+.4f} "
          f"A_entries_med={np.median([len(e) for e in A_entries]):.1f} A_closed_med={np.median(A_closed):.1f} "
          f"A_unclosed_med={np.median([len(A_entries[s])-A_closed[s] for s in range(30)]):.1f} logcopy_assert=eq identical 30/30 seeds")
    assert abs(tm-1.9978)<5e-5
    print(f"RECON1030 C_term_med_0.5={np.median(C_eqs[:,-1]):.4f} expected1030=1.9406 "
          f"C_picks_med={np.median([len(x) for x in C_picks]):.1f} expected1030=696 "
          f"C_picks_luS_med={np.median([sum(1 for t,i in x if p.luS[t,i]) for x in C_picks]):.1f} expected1030=16")
    assert abs(float(np.median(C_eqs[:,-1]))-1.9406)<5e-5
    # random-elig control 0.5% (P2)
    reqs=[]; rntr=[]
    for sd in range(30):
        eq,tr=run_cold(p,a,b,0.005,sd,rand=True); reqs.append(eq); rntr.append(len(tr))
    reqs=np.array(reqs); rrets=reqs[:,1:]/reqs[:,:-1]-1
    rseg={nm:float(np.median([np.prod(1+rrets[k,m]) for k in range(30)]))
          for nm,m in (("21-23",ret_yrs<=2023),("24-26",ret_yrs>=2024))}
    ry=factors(reqs,[x[:4] for x in ret_dates]); rts=[]; rte=[]
    for k in range(30):
        lw=weekly_log(reqs[k],dates); rts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
        df=pd.concat([lw,ew_w],axis=1,join='inner').dropna(); diff=(df.iloc[:,0]-df.iloc[:,1]).values
        rte.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
    print(f"RAND1276 elig-random cost=0.500% term_med={np.median(reqs[:,-1]):.4f} p10={np.percentile(reqs[:,-1],10):.4f} p90={np.percentile(reqs[:,-1],90):.4f} "
          f"mdd_med={stats([mdd(e) for e in reqs])[0]:.4f} seg21-23={rseg['21-23']:.4f} seg24-26={rseg['24-26']:.4f} yr2026={np.median(ry['2026']):.4f} "
          f"weekly_t_self_med={np.median(rts):.2f} vsEW_t_med={np.median(rte):.2f} ntr_med={np.median(rntr):.1f}")

    # ---- candidate level ----
    def cand_stats(gate_only):
        rows=[]  # (t,i)
        days_with=dict(openLU=0,openSealed=0,luS=0); ndays=0; poolsizes=[]
        for t in range(a,b):  # entry day t<b as engine
            if gate_only and not p.above[t-1]: continue
            cand=np.where(p.maskA[t-1]&p.traded[t])[0]
            ndays+=1; poolsizes.append(len(cand))
            if len(cand)==0: continue
            if openLU[t,cand].any(): days_with['openLU']+=1
            if openSealed[t,cand].any(): days_with['openSealed']+=1
            if p.luS[t,cand].any(): days_with['luS']+=1
            rows.extend((t,int(i)) for i in cand)
        return rows,ndays,poolsizes,days_with
    def cat_counts(rows):
        n=len(rows)
        c=dict(n=n,
               openLU=sum(1 for t,i in rows if openLU[t,i]),
               openSealed=sum(1 for t,i in rows if openSealed[t,i]),
               openOpened=sum(1 for t,i in rows if openOpened[t,i]),
               luS=sum(1 for t,i in rows if p.luS[t,i]),
               LU=sum(1 for t,i in rows if p.LU[t,i]),
               both=sum(1 for t,i in rows if openLU[t,i] and p.luS[t,i]),
               openLU_not_luS=sum(1 for t,i in rows if openLU[t,i] and not p.luS[t,i]),
               luS_not_openLU=sum(1 for t,i in rows if p.luS[t,i] and not openLU[t,i]),
               neither=sum(1 for t,i in rows if not openLU[t,i] and not p.luS[t,i]),
               opr_nan=sum(1 for t,i in rows if not np.isfinite(opr[t,i])))
        return c
    def fmt_c(label,c):
        n=c['n']
        print(f"{label} n={n} openLU={c['openLU']} ({c['openLU']/n:.4%}) openSealedDay={c['openSealed']} ({c['openSealed']/n:.4%}) "
              f"openLU_opened={c['openOpened']} ({c['openOpened']/n:.4%}) luS_closeSealed={c['luS']} ({c['luS']/n:.4%}) LU_close={c['LU']} "
              f"both_openLU_luS={c['both']} openLU_not_luS={c['openLU_not_luS']} luS_not_openLU={c['luS_not_openLU']} neither={c['neither']} opr_nan={c['opr_nan']}")
    cand_rows,gate_days,pools,days_with=cand_stats(True)
    cc=cat_counts(cand_rows); fmt_c("CAND1276 gate_open_entry_days",cc)
    print(f"CANDDAYS1276 gate_days={gate_days} expected1030=820 pool_per_gate_day_med={np.median(pools):.1f} mean={np.mean(pools):.2f} "
          f"min={min(pools)} max={max(pools)} days_with_openLU_cand={days_with['openLU']} ({days_with['openLU']/gate_days:.4%}) "
          f"days_with_openSealed_cand={days_with['openSealed']} days_with_luS_cand={days_with['luS']} ({days_with['luS']/gate_days:.4%})")
    assert gate_days==820 and cc['luS']==133 and cc['opr_nan']==0  # 1030 reconciliation
    all_rows,all_days,_,_=cand_stats(False)
    fmt_c("CANDALL1276 all_entry_days_no_gate",cat_counts(all_rows))
    print(f"CANDALLDAYS1276 entry_days={all_days}")
    # candidate yearly
    for y in range(2021,2027):
        rows=[(t,i) for t,i in cand_rows if p.days[t][:4]==str(y)]
        c=cat_counts(rows)
        gd=sum(1 for t in range(a,b) if p.above[t-1] and p.days[t][:4]==str(y))
        print(f"CANDYEAR1276 {y} gate_days={gd} n={c['n']} openLU={c['openLU']} ({c['openLU']/c['n']:.4%}) "
              f"openSealedDay={c['openSealed']} ({c['openSealed']/c['n']:.4%}) openLU_opened={c['openOpened']} "
              f"luS={c['luS']} ({c['luS']/c['n']:.4%}) both={c['both']} openLU_not_luS={c['openLU_not_luS']} luS_not_openLU={c['luS_not_openLU']}")

    # ---- pick levels (pooled seed-events + per-seed median) ----
    def pick_stats(label,per_seed):
        pooled=[x for lst in per_seed for x in lst]; c=cat_counts(pooled)
        fmt_c(label+"_pooled30seeds",c)
        distinct=sorted(set(pooled)); dc=cat_counts(distinct)
        print(f"{label}_distinct_stockdays n={dc['n']} openLU={dc['openLU']} openSealedDay={dc['openSealed']} "
              f"openLU_opened={dc['openOpened']} luS={dc['luS']} both={dc['both']} (seed-events cluster on few stock-days; pooled n not independent)")
        for key,flag in (("openLU",lambda t,i: openLU[t,i]),("openSealed",lambda t,i: openSealed[t,i]),
                         ("openOpened",lambda t,i: openOpened[t,i]),("luS",lambda t,i: p.luS[t,i])):
            cnts=np.array([sum(1 for t,i in lst if flag(t,i)) for lst in per_seed],float)
            rates=np.array([sum(1 for t,i in lst if flag(t,i))/len(lst) for lst in per_seed])
            print(f"{label}_perseed {key}_cnt_med={np.median(cnts):.1f} min={cnts.min():.0f} max={cnts.max():.0f} "
                  f"rate_med={np.median(rates):.4%} rate_p10={np.percentile(rates,10):.4%} rate_p90={np.percentile(rates,90):.4%}")
        tot=np.array([len(lst) for lst in per_seed],float)
        print(f"{label}_perseed total_med={np.median(tot):.1f} min={tot.min():.0f} max={tot.max():.0f}")
        for y in range(2021,2027):
            rows=[(t,i) for t,i in pooled if p.days[t][:4]==str(y)]; c=cat_counts(rows)
            print(f"{label}YEAR {y} n_pooled={c['n']} openLU={c['openLU']} ({c['openLU']/c['n']:.4%}) "
                  f"openSealedDay={c['openSealed']} ({c['openSealed']/c['n']:.4%}) openLU_opened={c['openOpened']} "
                  f"luS={c['luS']} ({c['luS']/c['n']:.4%}) both={c['both']}")
    pick_stats("AENTRY1276",A_entries)
    pick_stats("CRAW1276",C_picks)
    # A entries must have luS=0 / openSealed=0 by construction
    assert all(not p.luS[t,i] and not openSealed[t,i] for lst in A_entries for t,i in lst)
    print("CHECK1276 A_entries luS=0 and openSealedDay=0 all seeds (by construction: sealed-day implies close-sealed luS, excluded)")

    # ---- descriptive open-buy impact estimate (assumptions declared) ----
    def horizon(t,i):
        """exit x>=t+10 first traded&~dnS, cap b; returns (r_open, r_close, complete)"""
        x=min(t+10,b)
        while x<b and not (p.traded[x,i] and not p.dnS[x,i]): x+=1
        complete = (t+10<=b)
        r_close=p.P[x,i]/p.P[t,i]-1
        r_open=(p.P[x,i]/p.P[t,i])*(p.Cf[t,i]/p.O[t,i])-1  # intraday C/O x subsequent close ret (engine P)
        return float(r_open),float(r_close),complete
    print("OPENEST1276 assumptions: raw picks=C/1030-C picks; buy at t open instead of t close; exit t+10 close (dnS/not-traded deferral, cap b); "
          "cost 0.5% once; slot weight fixed 1/8; log-contribution approx w*log1p(r-cost); NO cascade/slot-timing/compounding interaction; "
          "cash scenario=openLU picks skipped, slot cash 10d; replacement scenario=skipped slot refilled same day at mean log-ret of that seed's non-openLU raw picks; "
          "descriptive estimate only, NOT an open-entry backtest")
    groups={"openLU":lambda t,i: openLU[t,i],"openSealed":lambda t,i: openSealed[t,i],
            "openOpened":lambda t,i: openOpened[t,i],"luS_not_openLU":lambda t,i: p.luS[t,i] and not openLU[t,i],
            "non_openLU":lambda t,i: not openLU[t,i]}
    for gname,flag in groups.items():
        ro=[]; rc=[]; incomplete=0; ev=[]
        for lst in C_picks:
            for t,i in lst:
                if flag(t,i):
                    a_,b_,comp=horizon(t,i); ro.append(a_); rc.append(b_); incomplete+=0 if comp else 1; ev.append((t,i))
        ro=np.array(ro); rc=np.array(rc)
        if len(ro):
            print(f"OPENRET1276 {gname} n_pooled={len(ro)} distinct_stockdays={len(set(ev))} incomplete_horizon={incomplete} "
                  f"r_open_to_t10_mean={ro.mean():.4%} med={np.median(ro):.4%} win={(ro>0).mean():.4%} "
                  f"r_close_to_t10_mean={rc.mean():.4%} med={np.median(rc):.4%}")
    # per-seed cash / replacement drag factors (openLU and openSealed subsets)
    for gname,flag in (("openLU",groups["openLU"]),("openSealed",groups["openSealed"])):
        cash_f=[]; repl_f=[]; ns=[]
        for lst in C_picks:
            bad=[horizon(t,i)[0] for t,i in lst if flag(t,i)]
            good=[horizon(t,i)[0] for t,i in lst if not openLU[t,i]]
            ns.append(len(bad))
            cash_f.append(float(np.exp(sum(np.log1p(r-0.005)/8 for r in bad))) if bad else 1.0)
            gmean=float(np.mean([np.log1p(r-0.005) for r in good]))
            repl_f.append(float(np.exp(sum((np.log1p(r-0.005)-gmean)/8 for r in bad))) if bad else 1.0)
        print(f"OPENDRAG1276 {gname} picks_per_seed_med={np.median(ns):.1f} min={min(ns)} max={max(ns)} "
              f"cash_scenario_foregone_factor_med={np.median(cash_f):.4f} p10={np.percentile(cash_f,10):.4f} p90={np.percentile(cash_f,90):.4f} "
              f"replacement_scenario_net_factor_med={np.median(repl_f):.4f} p10={np.percentile(repl_f,10):.4f} p90={np.percentile(repl_f,90):.4f} "
              f"(factor>1 means skipped picks would have added vs cash/replacement under stated approx)")
    # candidate-level event returns (overlapping stock-days, not portfolio)
    for gname,flag in groups.items():
        ro=np.array([horizon(t,i)[0] for t,i in cand_rows if flag(t,i)])
        if len(ro):
            print(f"CANDRET1276 {gname} n_stockdays={len(ro)} r_open_to_t10_mean={ro.mean():.4%} med={np.median(ro):.4%} win={(ro>0).mean():.4%} (overlapping, descriptive)")
    print("TRIALS1276 trials=1; proportion statistics + descriptive open-buy approximation only, 0 new parameters/search/filter; "
          "rule frozen 62 maskA, engine 981, panel 942 ext; 1030 exclusion/retry comparison already done (strict 2.0435, retry 1.9406); hist ~15000 param-set selection bias not removed")
    print("NOTE1276 openLU uses O/Cf prev-close (Cf=C on signal day since maskA requires traded t-1); limit price tick rounding/ex-div adjustment of O vs C unverified; "
          "openSealedDay L>=O*0.999 is a daily-bar proxy for one-word board, intraday queue/fill unverified; "
          "2026-12-09..11 isST placeholder False/amount missing unverified; delisted final-crash completeness unverified; dividend adjustment unverified; "
          "pooled pick counts are seed-events (30 seeds, not independent); pseudo-OOS. Paper only, no orders.")
    print("DONE1276")

if __name__=="__main__":
    main()
