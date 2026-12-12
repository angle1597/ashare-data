#!/usr/bin/env python3
"""1028 cold pool v2 slippage tiers 0.3/0.5/1% (+P2 0.25%) terminal & drawdown.
Frozen cold_A from helper981 (maskA t-1, gate above[t-1], t close entry, 8 slots hold10,
sealed-LU excluded, LD/suspension defer). cost param = roundtrip TOTAL cost; slippage
folded into total cost as approximation, commission/stamp not split, real slippage unverified.
Panel helper942 ext, window 2021-01-04..2026-12-11, 30 seeds, trials=4 cost tiers, no search.
Paper only, no orders, offline."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, summarize, weekly_log, mdd, stats = h.Panel, h.run_cold, h.summarize, h.weekly_log, h.mdd, h.stats
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()
ext = os.path.expanduser('~/workspace/helper942')
p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} main={int(p.main.sum())} maskA_days_with_cand={int((p.maskA[a:b].sum(1)>0).sum())} maskA_cand_per_day_med={float(np.median(p.maskA[a:b].sum(1))):.1f} gate_open_days={int(p.above[a:b].sum())}")
print("CONV1028 cold_A frozen maskA[t-1] gate above[t-1] t-close entry 8slot hold10 close sell sealedLU excl LD/susp defer; cost=roundtrip total (slippage folded in, commission/stamp not split, real slippage unverified); tiers 0.25/0.3/0.5/1% trials=4 no param search; 2026-12-09..11 isST placeholder False unverified")
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
ew_w = weekly_log(ew, dates)
print(f"EW1028 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
COSTS=[0.0025,0.003,0.005,0.01]
terms={}
for cost in COSTS:
    eqs=[]; ntrs=[]
    for sd in range(30):
        eq,tr = run_cold(p,a,b,cost,sd); eqs.append(eq); ntrs.append(len(tr))
    eqs=np.array(eqs); tm,t10,t90=stats(eqs[:,-1]); dm,d10,d90=stats([mdd(e) for e in eqs])
    terms[cost]=tm
    print(f"TIER1028 cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} ntr_seed0={ntrs[0]} ntr_med={float(np.median(ntrs)):.1f} seeds_term_gt1={int((eqs[:,-1]>1).sum())}/30 seeds_term_ge2={int((eqs[:,-1]>=2).sum())}/30")
    summarize(f"cold cost={cost:.3%}", eqs, dates, ret_yrs, ew_w)
base=terms[0.005]
print(f"ASSERT1028 baseline_0.5pct_term_med={base:.4f} expected_1005=1.9978 diff={base-1.9978:+.4f}")
assert abs(base-1.9978)<0.0006, "baseline mismatch, stop and investigate"
# breakeven interpolation: log(term_med) linear in cost between bracketing tiers
cs=sorted(terms)
for target in (2.0,1.0):
    done=False
    for c0,c1 in zip(cs,cs[1:]):
        y0,y1=np.log(terms[c0]),np.log(terms[c1])
        if (y0-np.log(target))*(y1-np.log(target))<=0 and y0!=y1:
            cstar=c0+(np.log(target)-y0)*(c1-c0)/(y1-y0)
            print(f"BREAKEVEN1028 target_term={target:.1f} interp_cost={cstar:.4%} bracket={c0:.3%}..{c1:.3%} method=log(term_med) linear in cost between tiers (median curve only, not per-seed)")
            done=True; break
    if not done:
        c0,c1=cs[-2],cs[-1]; y0,y1=np.log(terms[c0]),np.log(terms[c1])
        cex=c0+(np.log(target)-y0)*(c1-c0)/(y1-y0)
        print(f"BREAKEVEN1028 target_term={target:.1f} interp_cost=NA outside_tier_range term_med_range={terms[cs[-1]]:.4f}..{terms[cs[0]]:.4f} extrap_cost_last2tiers={cex:.4%} method=log(term_med) linear EXTRAPOLATION beyond 1% tier, unverified")
print("TRIALS1028 trials=4 cost tiers (0.25/0.3/0.5/1%), 30 seeds each, 0 new strategy params, no selection")
