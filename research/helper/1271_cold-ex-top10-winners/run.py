#!/usr/bin/env python3
"""1271 cold-pool v2 (62 maskA, no eps) ex-top-winners terminal value (luck removal).
Frozen: main-board 3446 incl delisted, PIT isST excl, price>=3, listed>=120d, bad60==0;
elig inner r20 pct>0.6 & off60 pct<=0.2 & amt20 pct<=0.2; gate main EW>MA20 (t-1);
t close entry (lag1), 8 slots hold10 close sell, sealed-LU excl / LD-suspension defer,
pool>free slots random pick. Engine: helper981 Panel+run_cold verbatim import.
Panel helper942 ext to 2026-12-11 (12-09..11 isST placeholder False, amount missing,
unverified). Window 2021-01-04..2026-12-11, 30 seeds, main cost 0.5%.

Definitions frozen for this item (descriptive, ex-post, NOT an executable rule):
Per seed, rank that seed's CLOSED trades by gross return r (before cost) descending;
top q in {1%,5%,10%}: k=ceil(q*n_closed). Unclosed-at-end positions are never in
the ranking and keep original MTM in every path.
(a) trade level: drop top-k closed trades; equal-weight net mean (r-cost) and net
    win rate (r-cost>0) of remaining vs all closed, per seed, then median/p10/p90.
(b) path level: replay identical picks/slot occupancy (asserted trade sequence
    identical), top-k trades gross return set to 0 for the whole hold (MTM flat at
    entry capital) and cost still deducted at exit: cap *= (1-cost). Recompute
    terminal median/p10/p90, segments, yearly, MDD, weekly t.
Contribution shares per seed: top-k gross sum / all closed gross sum; / positive
gross sum; net sum share; log-growth share log(term_orig/term_zeroed)/log(term_orig).
Year distribution of top10% by EXIT year. Trials = 3 tiers x 2 conventions = 6
descriptive cells, 0 search; hist ~15000 param-set selection bias not removed.
Offline, local npz only. Paper only, no orders."""
import os, sys, math, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
sys.path.insert(0, os.path.expanduser('~/workspace/helper981'))
from run import Panel, run_cold, weekly_log, mdd, stats, COSTS

def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def run_cold_zero(p,a,b,cost,seed,zero_keys):
    """run_cold copy; trades whose (entry_idx,sym_idx) in zero_keys get gross 0:
    MTM flat at entry capital during hold, exit cap*=(1-cost). Picks/slots must
    be identical to run_cold (rng stream untouched by capital)."""
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; entcap=[0.0]*K
    eq=np.zeros(b-a+1); trades=[]
    for t in range(a,b+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((p.traded[t,i] and not p.dnS[t,i]) or t==b):
                r=p.P[t,i]/p.P[ent[j],i]-1
                if (ent[j],i) in zero_keys:
                    cap[j]*=(1.0-cost)
                else:
                    cap[j]*=(1+r-cost)
                trades.append((ent[j],t,i,float(r),float(entcap[j]))); hold[j]=-1
        if t<b and p.above[t-1]:
            cand=np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]
            free=[j for j in range(K) if hold[j]<0]; held={h for h in hold if h>=0}
            cl=[int(i) for i in cand if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                for j,i in zip(free,pick):
                    hold[j]=int(i); ent[j]=t; exd[j]=t+10; entcap[j]=cap[j]
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0 and (ent[j],hold[j]) not in zero_keys:
                v[j]=cap[j]*p.P[t,hold[j]]/p.P[ent[j],hold[j]]
        eq[t-a]=v.sum()
    return eq,trades

def curve_stats(eqs,dates,ret_yrs,ew_w):
    eqs=np.array(eqs); rets=eqs[:,1:]/eqs[:,:-1]-1
    tm,t10,t90=stats(eqs[:,-1]); dm,d10,d90=stats([mdd(e) for e in eqs])
    seg={}; seg10={}; seg90={}
    for nm,m in (("21-23",ret_yrs<=2023),("24-26",ret_yrs>=2024)):
        vals=[np.prod(1+rets[k,m]) for k in range(len(eqs))]
        seg[nm],seg10[nm],seg90[nm]=stats(vals)
    yrs={}
    for y in range(2021,2027):
        yrs[y]=float(np.median([np.prod(1+rets[k,ret_yrs==y]) for k in range(len(eqs))]))
    ts=[];te=[]
    for k in range(len(eqs)):
        lw=weekly_log(eqs[k],dates)
        ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
        df=pd.concat([lw,ew_w],axis=1,join='inner').dropna(); diff=(df.iloc[:,0]-df.iloc[:,1]).values
        te.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
    med=np.median(eqs,axis=0); r=med[1:]/med[:-1]-1; roll={}
    for y0 in range(2021,2025):
        m=(ret_yrs>=y0)&(ret_yrs<=y0+1); roll[f"{y0}-{y0+1}"]=float(np.prod(1+r[m]))
    return dict(term=(tm,t10,t90),tmin=float(eqs[:,-1].min()),tmax=float(eqs[:,-1].max()),
                mdd=(dm,d10,d90),seg=seg,seg10=seg10,seg90=seg90,yrs=yrs,
                t_self=float(np.median(ts)),t_ew=float(np.median(te)),roll=roll)

def fmt_curve(tag,s,extra=""):
    tm,t10,t90=s['term']; dm,d10,d90=s['mdd']
    return (f"{tag} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} min={s['tmin']:.4f} max={s['tmax']:.4f} "
            f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
            f"seg21-23={s['seg']['21-23']:.4f} seg21-23_p10={s['seg10']['21-23']:.4f} seg21-23_p90={s['seg90']['21-23']:.4f} "
            f"seg24-26={s['seg']['24-26']:.4f} seg24-26_p10={s['seg10']['24-26']:.4f} seg24-26_p90={s['seg90']['24-26']:.4f} "
            +" ".join(f"yr{y}={s['yrs'][y]:.4f}" for y in range(2021,2027))
            +f" weekly_t_self_med={s['t_self']:.2f} vsEW_t_med={s['t_ew']:.2f} "
            +" ".join(f"roll{k}={v:.4f}" for k,v in s['roll'].items())+extra)

def main():
    ext=os.path.expanduser('~/workspace/helper942')
    p=Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST1271 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a=p.di["2021-01-04"]; b=p.di["2026-12-11"]; dates=p.days[a:b+1]; ret_dates=dates[1:]
    ret_yrs=np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1271 {dates[0]}..{dates[-1]} ndays={b-a+1} nrets={len(ret_dates)} main={int(p.main.sum())}")
    print("CONV1271 cold-v2=62 maskA no-eps; gate EW>MA20 t-1; t close entry lag1; 8slot hold10 close; sealedLU excl/LD-susp defer; pool>free rng.choice; "
          "top-q per seed among closed by gross r desc, k=ceil(q*n), q=1/5/10%; (a) drop top-k, eq-weight net mean/win(r-cost>0); "
          "(b) replay same picks/slots, top-k gross=0 whole hold (MTM flat), cost deducted at exit; unclosed-at-end never ranked, MTM kept; "
          "ex-post luck-dependence measure, NOT executable; trials=3tiers x2conv=6 descriptive cells, 0 search")
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]); ew_w=weekly_log(ew,dates)
    print(f"EW1271 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f}")
    def factors(eqs,keys):
        rets=eqs[:,1:]/eqs[:,:-1]-1; out={}
        for k in sorted(set(keys)):
            m=np.array([x==k for x in keys]); out[k]=np.prod(1+rets[:,m],axis=1)
        return out
    ew_y=factors(ew[None,:],[x[:4] for x in ret_dates])
    print("EWYEAR1271 "+" ".join(f"yr{y}={ew_y[str(y)][0]:.4f}" for y in range(2021,2027)))
    store={}
    for cost in COSTS:
        eqs=[]; ntr=[]; alltr=[]
        for sd in range(30):
            eq,tr=run_cold(p,a,b,cost,sd); eqs.append(eq); ntr.append(len(tr)); alltr.append(tr)
        eqs=np.array(eqs); store[cost]=(eqs,alltr)
        s=curve_stats(eqs,dates,ret_yrs,ew_w)
        print(fmt_curve(f"CURVE1271 cold cost={cost:.3%}",s,
              f" ntr_med={np.median(ntr):.1f} ntr_seed0={ntr[0]} ntr_min={min(ntr)} ntr_max={max(ntr)}"))
    eqs,alltr=store[0.005]; cost=0.005
    tm=float(np.median(eqs[:,-1])); ntr_med=float(np.median([len(t) for t in alltr]))
    print(f"ANCHOR1271 term_med_0.5={tm:.4f} expected~1.9978 diff={tm-1.9978:+.4f} ntr_med={ntr_med:.1f} expected~686.0 ntr_seed0={len(alltr[0])} expected~687")
    assert abs(tm-1.9978)<5e-5 and ntr_med==686.0 and len(alltr[0])==687
    # random-elig control 0.5% (same as 1262)
    reqs=[]; rntr=[]
    for sd in range(30):
        eq,tr=run_cold(p,a,b,0.005,sd,rand=True); reqs.append(eq); rntr.append(len(tr))
    rs=curve_stats(np.array(reqs),dates,ret_yrs,ew_w)
    print(fmt_curve("RAND1271 elig-random cost=0.500%",rs,f" ntr_med={np.median(rntr):.1f}"))
    # ---- ex-top tiers ----
    for q in (0.01,0.05,0.10):
        rows=[]; zeqs=[]
        for sd in range(30):
            tr=alltr[sd]; n=len(tr); k=int(math.ceil(q*n))
            order=sorted(range(n),key=lambda j:-tr[j][3])
            top_idx=set(order[:k]); top=[tr[j] for j in order[:k]]; rest=[tr[j] for j in range(n) if j not in top_idx]
            r_all=np.array([t[3] for t in tr]); r_top=np.array([t[3] for t in top]); r_rest=np.array([t[3] for t in rest])
            zeq,ztr=run_cold_zero(p,a,b,cost,sd,{(t[0],t[2]) for t in top})
            assert [(t[0],t[1],t[2]) for t in ztr]==[(t[0],t[1],t[2]) for t in tr], (q,sd)
            zeqs.append(zeq)
            rows.append(dict(
                n=n,k=k,cut=float(r_top.min()),top_med=float(np.median(r_top)),top_max=float(r_top.max()),
                top_mean=float(r_top.mean()),rest_max=float(r_rest.max()),
                netmean_all=float((r_all-cost).mean()),netmean_rest=float((r_rest-cost).mean()),
                grossmean_all=float(r_all.mean()),grossmean_rest=float(r_rest.mean()),
                netmed_all=float(np.median(r_all-cost)),netmed_rest=float(np.median(r_rest-cost)),
                win_all=float(np.mean(r_all-cost>0)),win_rest=float(np.mean(r_rest-cost>0)),
                share_gross=float(r_top.sum()/r_all.sum()),
                share_pos=float(r_top.sum()/r_all[r_all>0].sum()),
                share_net=float((r_top-cost).sum()/(r_all-cost).sum()),
                top_gross_sum=float(r_top.sum()),all_gross_sum=float(r_all.sum()),
                rest_gross_sum=float(r_rest.sum()),
                logshare=float(np.log(eqs[sd,-1]/zeq[-1])/np.log(eqs[sd,-1])) if eqs[sd,-1]>1 else np.nan,
                term_ratio=float(zeq[-1]/eqs[sd,-1])))
        zeqs=np.array(zeqs); zs=curve_stats(zeqs,dates,ret_yrs,ew_w)
        def ms(key,fmt="{:.4f}"):
            v=np.array([r[key] for r in rows],float)
            return fmt.format(np.median(v))+"/"+fmt.format(np.percentile(v,10))+"/"+fmt.format(np.percentile(v,90))
        print(f"TIER1271 q={q:.0%} k_med/p10/p90={ms('k','{:.1f}')} n_closed_med={np.median([r['n'] for r in rows]):.1f} "
              f"cutoff_gross_med/p10/p90={ms('cut')} top_gross_med_of_top={ms('top_med')} top_gross_max={ms('top_max')} top_gross_mean={ms('top_mean')} rest_max_gross={ms('rest_max')}")
        print(f"TRADE1271 q={q:.0%} netmean_all={ms('netmean_all')} netmean_ex_top={ms('netmean_rest')} "
              f"grossmean_all={ms('grossmean_all')} grossmean_ex_top={ms('grossmean_rest')} "
              f"netmed_all={ms('netmed_all')} netmed_ex_top={ms('netmed_rest')} "
              f"netwin_all={ms('win_all')} netwin_ex_top={ms('win_rest')}")
        print(f"SHARE1271 q={q:.0%} top_gross_sum={ms('top_gross_sum')} all_gross_sum={ms('all_gross_sum')} rest_gross_sum={ms('rest_gross_sum')} "
              f"share_of_all_gross={ms('share_gross')} share_of_pos_gross={ms('share_pos')} share_of_net_sum={ms('share_net')} "
              f"log_growth_share_zeroed={ms('logshare')} term_ratio_zeroed_over_orig={ms('term_ratio')}")
        print(fmt_curve(f"PATH1271 q={q:.0%} zeroed cost=0.500%",zs," picks_assert=identical 30/30 seeds"))
        if q==0.10:
            # year distribution by exit year
            for y in range(2021,2027):
                cn=[]; ct=[]; sh_c=[]; sh_g=[]; gtop=[]
                for sd in range(30):
                    tr=alltr[sd]; n=len(tr); k=int(math.ceil(0.10*n))
                    order=sorted(range(n),key=lambda j:-tr[j][3]); top_idx=set(order[:k])
                    yr_all=[j for j in range(n) if int(p.days[tr[j][1]][:4])==y]
                    yr_top=[j for j in yr_all if j in top_idx]
                    cn.append(len(yr_all)); ct.append(len(yr_top))
                    sh_c.append(len(yr_top)/k if k else np.nan)
                    tot_top=sum(tr[j][3] for j in top_idx)
                    sh_g.append(sum(tr[j][3] for j in yr_top)/tot_top if tot_top!=0 else np.nan)
                    gtop.append(sum(tr[j][3] for j in yr_top))
                print(f"YEAR1271 exit_yr={y} closed_med={np.median(cn):.1f} top10_n_med={np.median(ct):.1f} top10_n_p10={np.percentile(ct,10):.1f} top10_n_p90={np.percentile(ct,90):.1f} "
                      f"share_of_top10_count_med={np.median(sh_c):.4f} top10_gross_sum_med={np.median(gtop):.4f} share_of_top10_gross_med={np.median(sh_g):.4f}")
            # seed0 detail for audit
            tr=alltr[0]; n=len(tr); k=int(math.ceil(0.10*n))
            order=sorted(range(n),key=lambda j:-tr[j][3])
            print(f"SEED0_1271 n={n} k={k} cutoff_gross={tr[order[k-1]][3]:.4f} next_gross={tr[order[k]][3]:.4f} "
                  f"top1_gross={tr[order[0]][3]:.4f} top1_sym={p.syms[tr[order[0]][2]]} top1_entry={p.days[tr[order[0]][0]]} top1_exit={p.days[tr[order[0]][1]]}")
    print("TRIALS1271 trials=6 descriptive cells (3 tiers 1/5/10% x 2 conventions trade-drop/path-zero); 0 new parameters, 0 search, no new filter/rule; "
          "rule frozen 62 maskA, engine 981, panel 942 ext; hist ~15000 param-set selection bias not removed")
    print("NOTE1271 ex-post removal is a luck-dependence measure, NOT an executable rule (winners unknown at entry; no replacement pick modelled in path-zero, slot stays occupied earning 0-cost); "
          "2026-12-09..11 isST placeholder False/amount missing unverified; delisted final-crash completeness unverified; dividend adjustment unverified; "
          "slippage beyond fixed cost unverified; unclosed-at-end MTM kept in all paths (median 7 positions, 1262); per-seed ranking, seeds overlap, not independent samples; pseudo-OOS. Paper only, no orders.")
    print("DONE1271")

if __name__=="__main__":
    main()
