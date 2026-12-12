#!/usr/bin/env python3
"""1411 max-drawdown per-trade attribution, paper only, no orders.
Legs frozen from helper981: cold_A 8 slots hold10 lag1 close (gate t-1);
W4 prior-day LU, none at en-2, rp60<=0.5, open in [0.96,0.97]x prev close,
sell next close (defer limit-down); panic LD>=50 prior day, 3 slots hold10
t+1 close (deterministic, seed-invariant). Panel helper942 ext
2021-01-04..2026-12-11 (12-09..11 isST placeholder unverified).
Attribution convention (declared, 0 new params): main cost 0.5%; for cold/W4
pick the seed whose MDD is closest to the 30-seed median MDD (median-MDD seed,
NOT median-terminal seed); panic single deterministic curve. Peak=trough
interval of that seed's equity. Per-trade contribution =
(segment end value - segment start value)/peak equity, segment clipped to
[peak,trough]: start=MTM at peak if entered <=peak else entry capital
(cash before entry); end=net exit value if exit<=trough else MTM at trough.
Cash/idle periods contribute 0, so contributions sum to the drawdown
(asserted). Full sorted list printed worst-first. Offline local npz only."""
import os, sys, math, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser("~/workspace/helper981"))
import numpy as np, pandas as pd
from run import Panel, mdd, stats, weekly_log, w4_events, run_cold, run_w4, run_panic
p = Panel(os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz"),
          os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz"))
a, b = p.di["2021-01-04"], p.di["2026-12-11"]
dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
by = w4_events(p, a, b)
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
ewr = ew[1:]/ew[:-1]-1
print(f"ITEM1411 WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_events={sum(len(v) for v in by.values())} "
      f"w4_days={len(by)} panic_trigger_days={int((p.nDN[a:b]>=50).sum())}")
print(f"EW term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} seg21-23={np.prod(1+ewr[ret_yrs<=2023]):.4f} "
      f"seg24-26={np.prod(1+ewr[ret_yrs>=2024]):.4f} "
      + " ".join(f"yr{y}={np.prod(1+ewr[ret_yrs==y]):.4f}" for y in range(2021,2027)))

def tstat(v):
    v=np.asarray(v,float); v=v[np.isfinite(v)]
    return float(v.mean()/(v.std(ddof=1)/math.sqrt(len(v)))) if len(v)>1 and v.std(ddof=1)>0 else float('nan')

store={}
for leg in ("cold","w4","panic"):
    for cost in (0.0025,0.005,0.01):
        seeds = range(30) if leg!="panic" else [0]
        eqs=[]; trs=[]
        for sd in seeds:
            if leg=="cold": eq,tr = run_cold(p,a,b,cost,sd)
            elif leg=="w4": eq,tr = run_w4(p,a,b,cost,sd,by)
            else: eq,tr,_ = run_panic(p,a,b,cost,sd)
            eqs.append(eq); trs.append(tr)
        eqs=np.array(eqs); rets=eqs[:,1:]/eqs[:,:-1]-1
        tm,t10,t90=stats(eqs[:,-1]); dm,d10,d90=stats([mdd(e) for e in eqs])
        ts=[]; te=[]
        for k in range(len(eqs)):
            lw=weekly_log(eqs[k],dates); ts.append(tstat(lw.values))
            df=pd.concat([lw,ew_w],axis=1,join='inner').dropna()
            te.append(tstat((df.iloc[:,0]-df.iloc[:,1]).values))
        print(f"LEG1411 {leg} cost={cost:.3%} nseeds={len(eqs)} ntr_med={np.median([len(t) for t in trs]):.0f} "
              f"term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
              f"seg21-23={np.median([np.prod(1+rets[k,ret_yrs<=2023]) for k in range(len(eqs))]):.4f} "
              f"seg24-26={np.median([np.prod(1+rets[k,ret_yrs>=2024]) for k in range(len(eqs))]):.4f} "
              + " ".join(f"yr{y}={np.median([np.prod(1+rets[k,ret_yrs==y]) for k in range(len(eqs))]):.4f}" for y in range(2021,2027))
              + f" weekly_t_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f}")
        if cost==0.005: store[leg]=(eqs,trs)

def seg_values(leg,tr,peak,trough,cost=0.005):
    en,x,i,r = tr[0],tr[1],tr[2],tr[3]
    if leg=="cold":
        cap=tr[4]; mtm=lambda t: cap*p.P[t,i]/p.P[en,i]; exitv=cap*(1+r-cost); entrycap=cap
    elif leg=="panic":
        cap=tr[4]; mtm=lambda t: cap*p.Cf[t,i]/p.Cf[en,i]; exitv=cap*(1+r-cost); entrycap=cap
    else:
        cap,f,px=tr[4],tr[5],tr[6]; mtm=lambda t: cap*(1+f*(p.Cf[t,i]/px-1))
        exitv=cap*(1+f*(r-cost)); entrycap=cap
    start = mtm(peak) if en<=peak else entrycap
    end = exitv if x<=trough else mtm(trough)
    return start,end

for leg in ("cold","w4","panic"):
    eqs,trs = store[leg]
    mdds=np.array([mdd(e) for e in eqs]); med=float(np.median(mdds))
    sd=int(np.argmin(np.abs(mdds-med))); eq=eqs[sd]
    pk=np.maximum.accumulate(eq); dd=eq/pk-1; ti=int(np.argmin(dd)); pi=int(np.argmax(eq[:ti+1]))
    peak,trough=a+pi,a+ti; peak_eq=float(eq[pi]); trough_eq=float(eq[ti]); ddv=float(dd[ti])
    rec=[j for j in range(ti+1,len(eq)) if eq[j]>=peak_eq]
    rows=[]
    for tr in trs[sd]:
        en,x,i,r=tr[0],tr[1],tr[2],tr[3]
        if x<=peak or en>trough: continue
        s,e=seg_values(leg,tr,peak,trough)
        rows.append(dict(en=en,x=x,i=i,r=float(r),contrib=(e-s)/peak_eq,
                         clipped=int(en<peak or x>trough)))
    rows.sort(key=lambda z:z['contrib'])
    tot=sum(z['contrib'] for z in rows)
    assert abs(tot-ddv)<1e-9,(leg,tot,ddv)
    neg=[z for z in rows if z['contrib']<0]; pos=[z for z in rows if z['contrib']>0]
    w5=sum(z['contrib'] for z in rows[:5]); w10=sum(z['contrib'] for z in rows[:10])
    print(f"ATTR1411 {leg} cost=0.500% seed={sd} seed_mdd={mdds[sd]:.4f} mdd_med30={med:.4f} "
          f"peak={dates[pi]} peak_eq={peak_eq:.4f} trough={dates[ti]} trough_eq={trough_eq:.4f} dd={ddv:.4f} "
          f"span_trading_days={ti-pi} recovery={dates[rec[0]] if rec else 'none_by_2026-12-11'} "
          f"overlap_trades={len(rows)} neg={len(neg)} pos={len(pos)} clipped={sum(z['clipped'] for z in rows)} "
          f"sum_contrib={tot:.4f} sum_neg={sum(z['contrib'] for z in neg):.4f} sum_pos={sum(z['contrib'] for z in pos):.4f} "
          f"worst1={rows[0]['contrib']:.4f} worst5_sum={w5:.4f} worst5_share_of_dd={w5/ddv:.4f} "
          f"worst10_sum={w10:.4f} worst10_share_of_dd={w10/ddv:.4f} best1={rows[-1]['contrib']:.4f} "
          f"median_contrib={np.median([z['contrib'] for z in rows]):.4f}")
    for rank,z in enumerate(rows,1):
        print(f"ROW1411 {leg} rank={rank} sym={p.syms[z['i']]} entry={p.days[z['en']]} exit={p.days[z['x']]} "
              f"full_gross_r={z['r']:.4f} contrib={z['contrib']:.4f} clipped={z['clipped']}")
print("TRIALS1411 0 new parameters selected; frozen legs, median-MDD seed declared")
print("NOTE1411 2026-12-09..11 isST placeholder unverified; delisted final-crash, dividend adjustment, "
      "fill/slippage beyond fixed cost, W4 auction-band fill unverified; cold/panic slot MTM uses panel "
      "close/P ratio; contribution is accounting attribution of one seed curve, not causal/ tradable removal. Paper only.")
print("DONE1411")
