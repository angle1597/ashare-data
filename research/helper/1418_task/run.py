#!/usr/bin/env python3
"""Paper only, no orders. Reuses helper981 frozen engine + helper942 panel (to 2026-12-11; 12-09..11 isST/amt/turn unverified)."""
import importlib.util, numpy as np, pandas as pd, os
spec=importlib.util.spec_from_file_location("eng", os.path.expanduser("~/workspace/helper981/run.py"))
eng=importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
p=eng.Panel(os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz"), os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz"))
a=p.di["2021-01-04"]; b=p.di["2026-12-11"]; dates=p.days[a:b+1]

by=eng.w4_events(p,a,b)
for cost in eng.COSTS:
    L=[]
    for s in range(30):
        ec,_=eng.run_cold(p,a,b,cost,s); ew,_=eng.run_w4(p,a,b,cost,s,by); ep,_,_=eng.run_panic(p,a,b,cost)
        rets=np.vstack([ec[1:]/ec[:-1]-1,ew[1:]/ew[:-1]-1,ep[1:]/ep[:-1]-1])
        combo,_,_=eng.combine(rets,dates,"eq",rebal_cost=cost)
        L.append((ec[-1],ew[-1],ep[-1],combo[-1],eng.mdd(combo),eng.mdd(ec),eng.mdd(ew),eng.mdd(ep)))
    L=np.array(L)
    print(f"LEGS1418 cost={cost} terminal_med cold={np.median(L[:,0]):.4f} w4={np.median(L[:,1]):.4f} panic={np.median(L[:,2]):.4f} combo={np.median(L[:,3]):.4f} mdd_med combo={np.median(L[:,4]):.4f} cold={np.median(L[:,5]):.4f} w4={np.median(L[:,6]):.4f} panic={np.median(L[:,7]):.4f}")
ec,tc=eng.run_cold(p,a,b,0.005,0); ew,tw=eng.run_w4(p,a,b,0.005,0,by); ep,tp,_=eng.run_panic(p,a,b,0.005)
cnt=np.zeros(b-a+1,int)
for tr in (tc,tw,tp):
    for x in tr: cnt[x[0]-a:x[1]-a+1]+=1
print(f"CONCURRENT1418 seed0 trades cold={len(tc)} w4={len(tw)} panic={len(tp)} days_any={int((cnt>=1).sum())} days_multi={int((cnt>1).sum())} max_concurrent={int(cnt.max())} total_days={len(cnt)}")
print("NOTE1418 combo needs 3 sleeves / up to 12 slots; single-ticket rule cannot realise combo drawdown. Dual ledger: paper single-ticket (decision) + combo shadow (research only, never summed).")
