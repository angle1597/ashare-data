#!/usr/bin/env python3
"""1406 delisted-stock loss share in three main legs (cold_A / W4 / panic),
paper only, no orders. Engine helper981 Panel/run_cold/w4_events/run_w4/
run_panic, frozen definitions, 30 seeds (panic deterministic, 1 run),
costs 0.25/0.5/1%, panel helper942 ext 2021-01-04..2026-12-11.
Delisted proxy from panel only (UNVERIFIED boundary, lookahead label used
for attribution diagnosis only, never for selection): last traded day
(traded=finite close & vol>0) vs panel end b=2026-12-11.
 main tier D60: last>=0 and b-last>60 trading days (long no-trade);
 sensitivity D0: b-last>0; D250: b-last>250. Never-traded stocks excluded
 (cannot be bought). Long suspension/merger vs true delisting cannot be
 distinguished in panel -> unverified. Exit price is engine price (last
 available close forward-filled / P); post-last-trade delisting crash is
 NOT in panel -> delisted losses are a lower bound, unverified.
Contribution: per-trade capital increment entcap*(r-cost) (cold/panic) or
capb*f*(r-cost) (W4); closed-trade increments telescope to terminal-1
minus open-position mark at panel end (residual printed; W4 residual ~0,
cold/panic hold positions entered within hold window of end). Loss share = gross negative increments of
delisted trades / gross negative increments of all trades. Additive
counterfactual term_excl = term - delisted contribution (no refill rerun).
Control: main-board EW gross + rand-elig versions @0.5%. Rolling:
calendar-year standalone 2023-2026 @0.5% frozen = pseudo-OOS only.
Trials: 0 new parameters, 3 proxy tiers descriptive. Offline local npz."""
import os, sys, math, warnings, collections
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser("~/workspace/helper981"))
import numpy as np, pandas as pd
from run import Panel, mdd, stats, weekly_log, run_cold, w4_events, run_w4, run_panic

p = Panel(os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz"),
          os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz"))
days, syms, T, N = p.days, p.syms, p.T, p.N
a, b = p.di["2021-01-04"], p.di["2026-12-11"]
dates = days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
ewr = ew[1:]/ew[:-1]-1
print(f"ITEM1406 WINDOW {dates[0]}..{dates[-1]} PANEL {days[0]}..{days[-1]} T={T} N={N} main={int(p.main.sum())}")
print(f"EW term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} seg21-23={np.prod(1+ewr[ret_yrs<=2023]):.4f} "
      f"seg24-26={np.prod(1+ewr[ret_yrs>=2024]):.4f} " +
      " ".join(f"yr{y}={np.prod(1+ewr[ret_yrs==y]):.4f}" for y in range(2021,2027)))
def tstat(v):
    v=np.asarray(v,float); v=v[np.isfinite(v)]
    if len(v)<2 or v.std(ddof=1)==0: return len(v),float('nan'),float('nan')
    return len(v),float(v.mean()),float(v.mean()/(v.std(ddof=1)/math.sqrt(len(v))))

# --- delisted proxy funnel ---
last=np.full(N,-1); first=np.full(N,-1)
for i in range(N):
    idx=np.where(p.traded[:,i])[0]
    if len(idx): last[i]=idx[-1]; first[i]=idx[0]
print(f"FUNNEL1406 universe={N} never_traded={int((last<0).sum())} last_eq_end={int((last==b).sum())} "
      f"last_before_end={int(((last>=0)&(last<b)).sum())}")
print("FUNNEL1406 last_traded_year=" + str(dict(sorted(collections.Counter(
    days[x][:4] for x in last if x>=0).items()))))
tiers={}
for gap in (0,60,250):
    m=(last>=0)&(b-last>gap); tiers[gap]=m
    lp=p.C[last[m],np.where(m)[0]] if m.any() else np.array([])
    print(f"FUNNEL1406 D{gap} n={int(m.sum())} share_universe={m.mean():.4f} "
          f"everST_share={p.ISST[:,m].any(0).mean() if m.any() else float('nan'):.4f} "
          f"lastclose_med={np.median(lp):.4f} lastclose_lt1_share={(lp<1).mean():.4f} "
          f"last_range={days[last[m].min()]}..{days[last[m].max()]}")
D=tiers[60]
print("FUNNEL1406 D60_examples=" + ",".join(
    f"{syms[i]}@{days[last[i]]}" for i in np.where(D)[0][:10]))

by=w4_events(p,a,b)
print(f"FUNNEL1406 w4_events={sum(len(v) for v in by.values())} w4_entry_days={len(by)}")

def leg_runs(leg,cost,aa=a,bb=b,rand=False):
    """return eqs list, trades-per-seed list of (en,ex,i,r,increment_weight)"""
    eqs,trs=[],[]
    seeds=[0] if (leg=='panic' and not rand) else range(30)
    for sd in seeds:
        if leg=='cold':
            eq,tr=run_cold(p,aa,bb,cost,sd,rand=rand)
            tr=[(en,ex,i,r,cap) for en,ex,i,r,cap in tr]
        elif leg=='w4':
            eq,tr=run_w4(p,aa,bb,cost,sd,by,rand=rand)
            tr=[(en,ex,i,r,cap*f) for en,ex,i,r,cap,f,px in tr]
        else:
            eq,tr,_=run_panic(p,aa,bb,cost,sd,rand=rand)
            tr=[(en,ex,i,r,cap) for en,ex,i,r,cap in tr]
        eqs.append(eq); trs.append(tr)
    return eqs,trs

def summarize(tag,eqs,trs):
    eqs=np.array(eqs); rets=eqs[:,1:]/eqs[:,:-1]-1
    tm,t10,t90=stats(eqs[:,-1]); dm,_,_=stats([mdd(e) for e in eqs])
    ts,te=[],[]
    for k in range(len(eqs)):
        lw=weekly_log(eqs[k],dates); ts.append(tstat(lw.values)[2])
        df=pd.concat([lw,ew_w],axis=1,join='inner').dropna()
        te.append(tstat((df.iloc[:,0]-df.iloc[:,1]).values)[2])
    print(f"{tag} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} "
          f"ntr_med={np.median([len(t) for t in trs]):.0f} nseeds={len(eqs)} "
          f"seg21-23={np.median([np.prod(1+rets[k,ret_yrs<=2023]) for k in range(len(eqs))]):.4f} "
          f"seg24-26={np.median([np.prod(1+rets[k,ret_yrs>=2024]) for k in range(len(eqs))]):.4f} " +
          " ".join(f"yr{y}={np.median([np.prod(1+rets[k,ret_yrs==y]) for k in range(len(eqs))]):.4f}" for y in range(2021,2027)) +
          f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f}")
    return tm

def decomp(leg,cost,trs,eqs,tier_gap):
    Dm=tiers[tier_gap]; rows=[]
    for tr,eq in zip(trs,eqs):
        inc=np.array([w*(r-cost) for _,_,_,r,w in tr]); net=np.array([r-cost for _,_,_,r,_ in tr])
        isd=np.array([Dm[i] for _,_,i,_,_ in tr])
        gl=-inc[inc<0].sum(); gg=inc[inc>0].sum()
        rows.append(dict(
            n=len(tr), nd=int(isd.sum()), share=isd.mean() if len(tr) else np.nan,
            uniqd=len({i for _,_,i,_,_ in tr if Dm[i]}),
            contrib_d=inc[isd].sum(), contrib_all=inc.sum(), term=float(eq[-1]),
            residual=(eq[-1]-1)-inc.sum(),
            days_entry_to_last=np.median([last[i]-en for en,ex,i,r,w in tr if Dm[i]]) if isd.any() else np.nan,
            loss_share=(-inc[isd&(inc<0)].sum()/gl) if gl>0 else np.nan,
            gain_share=(inc[isd&(inc>0)].sum()/gg) if gg>0 else np.nan,
            gross_loss_d=-inc[isd&(inc<0)].sum(), gross_loss_all=gl,
            mean_net_d=net[isd].mean() if isd.any() else np.nan,
            mean_net_nd=net[~isd].mean() if (~isd).any() else np.nan,
            win_d=(net[isd]>0).mean() if isd.any() else np.nan,
            win_nd=(net[~isd]>0).mean() if (~isd).any() else np.nan,
            term_excl=float(eq[-1])-inc[isd].sum(),
            stuck_d=sum(1 for en,ex,i,r,w in tr if Dm[i] and ex==b and last[i]<ex),
            hold_d=np.median([ex-en for en,ex,i,r,w in tr if Dm[i]]) if isd.any() else np.nan,
            contrib_d_2123=sum(w*(r-cost) for en,ex,i,r,w in tr if Dm[i] and int(days[en][:4])<=2023),
            contrib_d_2426=sum(w*(r-cost) for en,ex,i,r,w in tr if Dm[i] and int(days[en][:4])>=2024),
            nd_2123=sum(1 for en,ex,i,r,w in tr if Dm[i] and int(days[en][:4])<=2023),
            nd_2426=sum(1 for en,ex,i,r,w in tr if Dm[i] and int(days[en][:4])>=2024),
        ))
    med=lambda k: float(np.median([r[k] for r in rows]))
    pooled_uniq=len({i for tr in trs for _,_,i,_,_ in tr if Dm[i]})
    print(f"DECOMP1406 leg={leg} cost={cost:.3%} tier=D{tier_gap} ntr_med={med('n'):.0f} "
          f"del_trades_med={med('nd'):.0f} del_share_med={med('share'):.4f} uniq_del_per_seed_med={med('uniqd'):.0f} "
          f"pooled_uniq_del={pooled_uniq} contrib_del_med={med('contrib_d'):.4f} contrib_all_med={med('contrib_all'):.4f} "
          f"term_med={med('term'):.4f} term_excl_del_additive_med={med('term_excl'):.4f} "
          f"gross_loss_del_med={med('gross_loss_d'):.4f} gross_loss_all_med={med('gross_loss_all'):.4f} "
          f"loss_share_med={med('loss_share'):.4f} gain_share_med={med('gain_share'):.4f} "
          f"mean_net_del={med('mean_net_d'):.4f} mean_net_nondel={med('mean_net_nd'):.4f} "
          f"win_del={med('win_d'):.4f} win_nondel={med('win_nd'):.4f} "
          f"stuck_to_end_del_med={med('stuck_d'):.0f} hold_days_del_med={med('hold_d'):.0f} "
          f"del_trades_21-23_med={med('nd_2123'):.0f} del_trades_24-26_med={med('nd_2426'):.0f} "
          f"contrib_del_21-23_med={med('contrib_d_2123'):.4f} contrib_del_24-26_med={med('contrib_d_2426'):.4f} "
          f"open_residual_med={med('residual'):.4f} days_entry_to_last_del_med={med('days_entry_to_last'):.0f}")
    return rows

for leg in ('cold','w4','panic'):
    for cost in (0.0025,0.005,0.01):
        eqs,trs=leg_runs(leg,cost)
        summarize(f"LEG1406 {leg} cost={cost:.3%}",eqs,trs)
        decomp(leg,cost,trs,eqs,60)
        if cost==0.005:
            for gap in (0,250):
                decomp(leg,cost,trs,eqs,gap)
            # worst delisted trades pooled across seeds (counting seed repeats labelled)
            worst=collections.Counter(); worst_inc=collections.defaultdict(float)
            for tr in trs:
                for en,ex,i,r,w in tr:
                    if D[i]: worst[i]+=1; worst_inc[i]+=w*(r-cost)
            top=sorted(worst_inc.items(),key=lambda kv:kv[1])[:8]
            print(f"WORST1406 leg={leg} cost=0.500% pooled_seed_repeats " +
                  ",".join(f"{syms[i]}(last={days[last[i]]},seedtrades={worst[i]},sum_inc={v:.4f})" for i,v in top))
    eqs,trs=leg_runs(leg,0.005,rand=True)
    summarize(f"CTRL1406 {leg} rand cost=0.500%",eqs,trs)
    for y in range(2023,2027):
        idx=[t for t in range(a,b+1) if int(days[t][:4])==y]; aa,bb=idx[0],idx[-1]
        eqs,trs=leg_runs(leg,0.005,aa,bb)
        eqsA=np.array(eqs); tm,t10,t90=stats(eqsA[:,-1])
        print(f"ROLL1406 leg={leg} year={y} {days[aa]}..{days[bb]} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={np.median([mdd(e) for e in eqs]):.4f} ntr_med={np.median([len(t) for t in trs]):.0f} "
              f"ew_gross={np.prod(1+p.mret[aa+1:bb+1]):.4f} pseudoOOS_norefit")
print("TRIALS1406 0 new parameters; 3 delisted-proxy tiers descriptive, main D60; label is lookahead diagnosis only")
print("NOTE1406 delisted proxy unverified (long suspension/merger indistinguishable); post-last-trade crash "
      "not in panel so delisted loss is lower bound unverified; 2026-12-09..11 isST placeholder unverified; "
      "dividend adjustment, fill/slippage beyond fixed cost unverified. Paper only, no orders.")
print("DONE1406")
