#!/usr/bin/env python3
"""1279 cold-pool (maskA v2) conditional segmentation by market 20d return.
HS300 daily index data NOT found locally (searched ashare-data/research/data,
18w-work, data-3y for hs300/csi300/000300/index files 2026-12-13; only
unrelated binary hits). PROXY used instead: main-board equal-weight level
(engine p.mret cumprod, same series as gate) 20-trading-day return at signal
day t-1. Proxy != HS300 (EW small-cap tilted, no cap weighting, includes
delisted/ST names in mret); conclusions downgraded to proxy-regime only.
Frozen: main 3446 incl delisted, PIT isST excl, price>=3, listed>=120d,
bad60==0; elig r20 pct>0.6 & off60 pct<=0.2 & amt20 pct<=0.2 (maskA 62);
gate EW>MA20 judged t-1, entry t close, 8 slots hold10, sealed LU excl /
LD-suspension defer, random pick (981 run_cold). 2021-01-04..2026-12-11,
30 seeds, costs 0.25/0.5/1%. Panel 942 ext (2026-12-09..11 isST placeholder
False, amount missing, unverified).
Segmentation (ex-post descriptive, NO filter/rule): terciles of proxy20 over
ALL signal days in window (t-1 for entry days a..b-1) + pos/neg split.
Gate entanglement: gate is lvl>MA20 of the SAME EW level, so proxy20 tercile
and gate-open are mechanically correlated; entries only occur gate-open,
truncating low tercile. Per-seed layer stats, median across seeds; t =
net mean/(sd/sqrt(n)), overlapping holdings not independent, descriptive.
Contribution share = sum(entcap*(gross-0.005)) layer / total per seed.
trials=1 descriptive, 0 new params; historical ~15000 selection bias remains.
Paper only, no orders. Offline."""
import os, sys, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
sys.path.insert(0, os.path.expanduser('~/workspace/helper981'))
from run import Panel, run_cold, mdd, stats, weekly_log

def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    print("HS300CHECK local index daily NOT FOUND (ashare-data/research/data, 18w-work, data-3y searched hs300/csi300/000300/index); proxy=main-board EW 20d return, proxy!=HS300, conclusions downgraded")
    a, b = p.di["2021-01-04"], p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} nret={len(dates)-1}")
    # proxy level / 20d return / gate distance, engine caliber
    lvl = np.cumprod(1+p.mret)
    ma20 = pd.Series(lvl).rolling(20).mean().values
    assert np.array_equal(np.nan_to_num(p.above), np.nan_to_num(lvl>ma20)), "gate rebuild differs"
    proxy20 = np.full(p.T, np.nan); proxy20[20:] = lvl[20:]/lvl[:-20]-1
    gatedist = lvl/ma20-1
    sig = np.arange(a-1, b)          # signal days t-1 for entry t=a..b-1
    ps = proxy20[sig]; gate = p.above[sig]
    q1, q2 = np.quantile(ps, [1/3, 2/3])
    print(f"PROXY1279 signal_days={len(sig)} {p.days[sig[0]]}..{p.days[sig[-1]]} proxy20 q33={q1:.4f} q67={q2:.4f} "
          f"min={ps.min():.4f} med={np.median(ps):.4f} max={ps.max():.4f} frac_pos={(ps>0).mean():.4f} gate_open_rate={gate.mean():.4f}")
    print(f"ENTANGLE1279 corr(proxy20,gate)={np.corrcoef(ps,gate.astype(float))[0,1]:.4f} "
          f"corr(proxy20,gatedist)={np.corrcoef(ps,gatedist[sig])[0,1]:.4f} "
          f"proxy20_med_gateopen={np.median(ps[gate]):.4f} proxy20_med_gateclosed={np.median(ps[~gate]):.4f} "
          f"frac_gateopen_proxy20neg={(ps[gate]<0).mean():.4f} frac_gateclosed_proxy20pos={(ps[~gate]>0).mean():.4f}")
    def terc(x): return 0 if x<=q1 else (1 if x<=q2 else 2)
    for L,nm in enumerate(("low","mid","high")):
        m = np.array([terc(x)==L for x in ps])
        print(f"GATE1279 tercile={nm} sigdays={int(m.sum())} gate_open_days={int(gate[m].sum())} gate_open_rate={gate[m].mean():.4f} "
              f"proxy20_med={np.median(ps[m]):.4f}")
    for nm,m in (("neg",ps<=0),("pos",ps>0)):
        print(f"GATE1279 sign={nm} sigdays={int(m.sum())} gate_open_days={int(gate[m].sum())} gate_open_rate={gate[m].mean():.4f} "
              f"proxy20_med={np.median(ps[m]):.4f}")

    ew = np.concatenate([[1.0], np.cumprod(1+p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    def curve_stats(name, eqs):
        eqs=np.array(eqs); rets=eqs[:,1:]/eqs[:,:-1]-1
        tm,t10,t90=stats(eqs[:,-1]); dm,d10,d90=stats([mdd(e) for e in eqs])
        seg={nm:float(np.median([np.prod(1+rets[k,m]) for k in range(len(eqs))]))
             for nm,m in (("21-23",ret_yrs<=2023),("24-26",ret_yrs>=2024))}
        yrs={y:float(np.median([np.prod(1+rets[k,ret_yrs==y]) for k in range(len(eqs))])) for y in range(2021,2027)}
        ts,te=[],[]
        for k in range(len(eqs)):
            lw=weekly_log(eqs[k],dates); ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
            df=pd.concat([lw,ew_w],axis=1,join='inner').dropna(); d=(df.iloc[:,0]-df.iloc[:,1]).values
            te.append(d.mean()/(d.std(ddof=1)/np.sqrt(len(d))))
        med=np.median(eqs,axis=0); r=med[1:]/med[:-1]-1
        roll={f"{y0}-{y0+1}":float(np.prod(1+r[(ret_yrs>=y0)&(ret_yrs<=y0+1)])) for y0 in range(2021,2025)}
        print(f"CURVE1279 {name} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} min={eqs[:,-1].min():.4f} max={eqs[:,-1].max():.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
              +" ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021,2027))
              +f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
              +" ".join(f"roll{k}={v:.4f}" for k,v in roll.items()))
        return eqs
    store={}; trades05=None
    for cost in (0.0025,0.005,0.01):
        eqs,ntrs,alltr=[],[],[]
        for sd in range(30):
            eq,tr=run_cold(p,a,b,cost,sd); eqs.append(eq); ntrs.append(len(tr)); alltr.append(tr)
        store[cost]=curve_stats(f"cold cost={cost:.3%}",eqs)
        print(f"NTR1279 cost={cost:.3%} closed_med={np.median(ntrs):.1f} min={min(ntrs)} max={max(ntrs)} seed0={ntrs[0]}")
        if cost==0.005: trades05=alltr
    term05=float(np.median(store[0.005][:,-1]))
    print(f"ANCHOR1279 cost=0.500% term_med={term05:.4f} expected~1.9978 diff={term05-1.9978:+.4f} closed_med={np.median([len(t) for t in trades05]):.1f}")
    assert abs(term05-1.9978)<5e-4
    print(f"EW1279 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    er=ew[1:]/ew[:-1]-1
    print("EWYEAR1279 "+" ".join(f"yr{y}={np.prod(1+er[ret_yrs==y]):.4f}" for y in range(2021,2027))
          +f" seg21-23={np.prod(1+er[ret_yrs<=2023]):.4f} seg24-26={np.prod(1+er[ret_yrs>=2024]):.4f} weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f}")
    curve_stats("rand_elig cost=0.500%",[run_cold(p,a,b,0.005,sd,rand=True)[0] for sd in range(30)])

    # ---- segmentation of closed trades by proxy20 at signal day ent-1 ----
    # trade tuple: ent, exit, i, gross, entcap ; entry count == closed (open at end excluded, note)
    def seg_stats(label, groups):
        """groups: list of (name, fn(proxy20)->bool)"""
        per={nm:[] for nm,_ in groups}; diffs=[]
        for tr in trades05:
            tot=sum(t[4]*(t[3]-0.005) for t in tr); tote=sum(t[3]-0.005 for t in tr); row={}
            for nm,fn in groups:
                sub=[t for t in tr if fn(proxy20[t[0]-1])]
                g=np.array([t[3] for t in sub]); net=g-0.005
                d=dict(n=len(sub), gmean=g.mean() if len(g) else np.nan,
                       gmed=np.median(g) if len(g) else np.nan,
                       netmean=net.mean() if len(net) else np.nan,
                       win=(net>0).mean() if len(net) else np.nan,
                       t=net.mean()/(net.std(ddof=1)/np.sqrt(len(net))) if len(net)>2 and net.std(ddof=1)>0 else np.nan,
                       contrib=sum(t[4]*(t[3]-0.005) for t in sub)/tot if tot else np.nan,
                       eqw=net.sum()/tote if tote else np.nan,
                       pmed=np.median([proxy20[t[0]-1] for t in sub]) if sub else np.nan)
                per[nm].append(d); row[nm]=d
            if len(groups)==3:
                diffs.append((row['high']['gmean']-row['low']['gmean'], row['mid']['gmean']-row['low']['gmean'],
                              row['high']['gmean']-row['mid']['gmean'], row['high']['win']-row['low']['win']))
        for nm,_ in groups:
            ds=per[nm]
            med=lambda k: float(np.nanmedian([d[k] for d in ds]))
            pc=lambda k,qq: float(np.nanpercentile([d[k] for d in ds],qq))
            print(f"LAYER1279 {label} {nm} n_med={med('n'):.1f} n_p10={pc('n',10):.1f} n_p90={pc('n',90):.1f} "
                  f"proxy20_med_of_trades={med('pmed'):.4f} gross_mean_med={med('gmean'):.4f} gross_mean_p10={pc('gmean',10):.4f} gross_mean_p90={pc('gmean',90):.4f} "
                  f"gross_med_med={med('gmed'):.4f} net_mean_med={med('netmean'):.4f} win_med={med('win'):.4f} win_p10={pc('win',10):.4f} win_p90={pc('win',90):.4f} "
                  f"t_net_med={med('t'):.2f} contrib_share_med={med('contrib'):.4f} contrib_p10={pc('contrib',10):.4f} contrib_p90={pc('contrib',90):.4f} eqw_share_med={med('eqw'):.4f}")
        if diffs:
            for j,k in enumerate(("gmean_high-low","gmean_mid-low","gmean_high-mid","win_high-low")):
                v=np.array([d[j] for d in diffs])
                print(f"DIFF1279 {k} med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} seeds_pos={int((v>0).sum())}/30")
    seg_stats("tercile",[("low",lambda x:x<=q1),("mid",lambda x:q1<x<=q2),("high",lambda x:x>q2)])
    seg_stats("sign",[("neg",lambda x:x<=0),("pos",lambda x:x>0)])
    alltr=[t for tr in trades05 for t in tr]
    for nm,fn in (("low",lambda x:x<=q1),("mid",lambda x:q1<x<=q2),("high",lambda x:x>q2),
                  ("neg",lambda x:x<=0),("pos",lambda x:x>0),("all",lambda x:True)):
        sub=[t for t in alltr if fn(proxy20[t[0]-1])]; g=np.array([t[3] for t in sub]); net=g-0.005
        print(f"POOLED1279 {nm} n_stacked={len(sub)} gross_mean={g.mean():.4f} gross_med={np.median(g):.4f} net_mean={net.mean():.4f} "
              f"win={(net>0).mean():.4f} t_net_stacked={net.mean()/(net.std(ddof=1)/np.sqrt(len(net))):.2f}")
    # yearly tercile (pooled stacked, per-seed avg n)
    for y in range(2021,2027):
        parts=[]
        for nm,fn in (("low",lambda x:x<=q1),("mid",lambda x:q1<x<=q2),("high",lambda x:x>q2)):
            sub=[t for t in alltr if fn(proxy20[t[0]-1]) and int(p.days[t[0]][:4])==y]
            g=np.array([t[3] for t in sub]) if sub else np.array([np.nan])
            parts.append(f"{nm}_nseed={len(sub)/30:.1f} {nm}_gmean={np.nanmean(g):.4f} {nm}_win={(g>0.005).mean():.4f}")
        print(f"YEARLAYER1279 {y} "+" ".join(parts))
    print("ENTRYEAR1279 "+" ".join(f"{y}={np.median([sum(int(p.days[t[0]][:4])==y for t in tr) for tr in trades05]):.1f}" for y in range(2021,2027)))
    print("TRIALS1279 trials=1; descriptive proxy-regime segmentation only (tercile+sign of same proxy20), 0 new parameters, 0 search, "
          "no filter/rule change; maskA frozen (62), engine 981, panel 942 ext; historical ~15000 param-set selection bias not removed")
    print("NOTE1279 HS300 daily NOT FOUND locally -> proxy main-board EW 20d (same level as gate), proxy!=HS300, downgraded; "
          "gate lvl>MA20 mechanically entangled with proxy20, entries truncated to gate-open days so low-tercile entries are a selected subset; "
          "ex-post segmentation must not become a condition filter without pre-registered OOS test; per-trade t descriptive (overlapping 10d, seeds share history); "
          "closed trades only (期末未平仓 excluded); 2026-12-09..11 isST placeholder/amount missing unverified; delisted final-crash, dividends, "
          "slippage beyond fixed cost unverified; pseudo-OOS. Paper only, no orders, no passing candidate claimed.")
    print("DONE1279")

if __name__=="__main__":
    main()
