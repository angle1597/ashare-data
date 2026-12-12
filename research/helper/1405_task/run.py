#!/usr/bin/env python3
"""1405 cold-pool price-threshold sensitivity 2/3/4/5 yuan, descriptive 4 cells,
NO cell selected. Paper only, no orders. Engine helper981 Panel/run_cold
(cold_A: maskA gate t-1, market above MA20 gate t-1, 8 slots, hold10 close
exit defer limit-down/no-trade, T+1-executable close entry at t). Only change
per cell: elig price floor Cf>=thr (thr=3 is frozen original), with elig
percentiles (r20/amt20/off60) recomputed inside each cell's elig pool exactly
as Panel.build does; maskA=elig&(pr>0.6)&(po<=0.2)&(pa<=0.2).
Panel helper942 ext 2021-01-04..2026-12-11 (12-09..11 isST placeholder
unverified). 30 seeds, costs 0.25/0.5/1%. Control: run_cold rand=True (random
from same-thr elig) @0.5% + main-board EW gross. Rolling: calendar-year
standalone slices 2023-2026 @0.5%, frozen rule no refit = pseudo-OOS only.
Trials: 4 descriptive cells, 0 selected. Offline local npz only."""
import os, sys, math, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser("~/workspace/helper981"))
import numpy as np, pandas as pd
from run import Panel, mdd, stats, weekly_log, run_cold

p = Panel(os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz"),
          os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz"))
days, T, N = p.days, p.T, p.N
a, b = p.di["2021-01-04"], p.di["2026-12-11"]
dates = days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
ewr = ew[1:]/ew[:-1]-1
print(f"ITEM1405 WINDOW {dates[0]}..{dates[-1]} PANEL {days[0]}..{days[-1]} T={T} N={N} main={int(p.main.sum())}")
print(f"EW term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} seg21-23={np.prod(1+ewr[ret_yrs<=2023]):.4f} "
      f"seg24-26={np.prod(1+ewr[ret_yrs>=2024]):.4f} " +
      " ".join(f"yr{y}={np.prod(1+ewr[ret_yrs==y]):.4f}" for y in range(2021,2027)))

def tstat(v):
    v=np.asarray(v,float); v=v[np.isfinite(v)]
    if len(v)<2 or v.std(ddof=1)==0: return len(v),float('nan'),float('nan')
    return len(v),float(v.mean()),float(v.mean()/(v.std(ddof=1)/math.sqrt(len(v))))

# --- recompute elig inputs exactly as Panel.build ---
C,O,H,L,V,Cf = p.C,p.O,p.H,p.L,p.V,p.Cf
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60 = rsum(p.bad,61)
AMTc = np.where(p.traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMTc,20)/20
Hf = np.where(np.isfinite(H),H,Cf)
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(p.traded,0); r20=p.r20
def mask_for(thr):
    elig = p.main & p.traded & (nhist>=120) & (Cf>=thr) & (~p.ISST) & (bad60==0) \
           & np.isfinite(r20) & np.isfinite(off60) & (amt20>0)
    mask=np.zeros_like(elig)
    for t in range(a-1,b):  # maskA[t-1] needed for entries t in [a,b]
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        def pct(x):
            o=np.argsort(np.argsort(x[t,idx])); return (o+0.5)/len(idx)
        pr,pa,po=pct(r20),pct(amt20),pct(off60)
        sel=idx[(pr>0.6)&(po<=0.2)&(pa<=0.2)]; mask[t,sel]=True
    return elig,mask

orig_mask=p.maskA.copy(); orig_elig=p.elig.copy()
cells={}
for thr in (2,3,4,5):
    elig,mask=mask_for(thr); cells[thr]=(elig,mask)
    jac = (mask[a:b]&orig_mask[a:b]).sum()/max((mask[a:b]|orig_mask[a:b]).sum(),1)
    print(f"FUNNEL1405 thr={thr} elig_per_day={elig[a:b+1].sum(1).mean():.1f} "
          f"maskA_per_day={mask[a:b].sum(1).mean():.2f} maskA_stockdays={int(mask[a:b].sum())} "
          f"days_maskA_gt0={int((mask[a:b].sum(1)>0).sum())}/{b-a} uniq_stocks={int((mask[a:b].sum(0)>0).sum())} "
          f"jaccard_vs_thr3={jac:.4f}")
print(f"CHECK1405 thr3_mask_diff_vs_panel={int((cells[3][1][a:b]!=orig_mask[a:b]).sum())} "
      f"thr3_elig_diff={int((cells[3][0][a:b+1]!=orig_elig[a:b+1]).sum())}")

def summarize(tag,eqs,ntrs):
    eqs=np.array(eqs); rets=eqs[:,1:]/eqs[:,:-1]-1
    tm,t10,t90=stats(eqs[:,-1]); dm,_,_=stats([mdd(e) for e in eqs])
    ts,te=[],[]
    for k in range(len(eqs)):
        lw=weekly_log(eqs[k],dates); ts.append(tstat(lw.values)[2])
        df=pd.concat([lw,ew_w],axis=1,join='inner').dropna()
        te.append(tstat((df.iloc[:,0]-df.iloc[:,1]).values)[2])
    print(f"{tag} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} ntr_med={np.median(ntrs):.0f} "
          f"seg21-23={np.median([np.prod(1+rets[k,ret_yrs<=2023]) for k in range(len(eqs))]):.4f} "
          f"seg24-26={np.median([np.prod(1+rets[k,ret_yrs>=2024]) for k in range(len(eqs))]):.4f} " +
          " ".join(f"yr{y}={np.median([np.prod(1+rets[k,ret_yrs==y]) for k in range(len(eqs))]):.4f}" for y in range(2021,2027)) +
          f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f}")
    return tm

for thr in (2,3,4,5):
    p.elig,p.maskA=cells[thr]
    for cost in (0.0025,0.005,0.01):
        eqs,ntrs,allr=[],[],[]
        for sd in range(30):
            eq,tr=run_cold(p,a,b,cost,sd); eqs.append(eq); ntrs.append(len(tr))
            if cost==0.005: allr += [r-cost for _,_,_,r,_ in tr]
        summarize(f"COLD1405 thr={thr} cost={cost:.3%}",eqs,ntrs)
        if cost==0.005:
            allr=np.array(allr)
            print(f"TRADE1405 thr={thr} cost=0.500% pooled30seed_trades={len(allr)} net_mean={allr.mean():.4f} "
                  f"net_median={np.median(allr):.4f} winrate={(allr>0).mean():.4f} (seeds overlap, not independent)")
    # control: random from same-thr elig @0.5%
    eqs,ntrs=[],[]
    for sd in range(30):
        eq,tr=run_cold(p,a,b,0.005,sd,rand=True); eqs.append(eq); ntrs.append(len(tr))
    summarize(f"CTRL1405 thr={thr} rand_elig cost=0.500%",eqs,ntrs)
    # rolling pseudo-OOS calendar slices @0.5%
    for y in range(2023,2027):
        idx=[t for t in range(a,b+1) if int(days[t][:4])==y]; aa,bb=idx[0],idx[-1]
        eqs,ntrs=[],[]
        for sd in range(30):
            eq,tr=run_cold(p,aa,bb,0.005,sd); eqs.append(eq); ntrs.append(len(tr))
        eqs=np.array(eqs); tm,t10,t90=stats(eqs[:,-1])
        print(f"ROLL1405 thr={thr} year={y} {days[aa]}..{days[bb]} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={np.median([mdd(e) for e in eqs]):.4f} ntr_med={np.median(ntrs):.0f} "
              f"ew_gross={np.prod(1+p.mret[aa+1:bb+1]):.4f} pseudoOOS_norefit")
print("TRIALS1405 4 descriptive cells (2/3/4/5 yuan), 0 selected, no best-cell picking; frozen cold_A otherwise")
print("NOTE1405 2026-12-09..11 isST placeholder unverified; delisted final-crash, dividend adjustment, "
      "fill/slippage beyond fixed cost unverified. Paper only, no orders.")
print("DONE1405")
