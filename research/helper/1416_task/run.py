#!/usr/bin/env python3
"""Paper only, no orders. Reuses helper981 frozen engine + helper942 panel (to 2026-12-11; 12-09..11 isST/amt/turn unverified)."""
import importlib.util, numpy as np, pandas as pd, os
spec=importlib.util.spec_from_file_location("eng", os.path.expanduser("~/workspace/helper981/run.py"))
eng=importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
p=eng.Panel(os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz"), os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz"))
a=p.di["2021-01-04"]; b=p.di["2026-12-11"]; dates=p.days[a:b+1]

turn=np.load(os.path.expanduser("~/workspace/helper942/turn_aligned_v3_ext.npz"))["turn"].astype(float)
mask=p.main[None,:]&p.traded&np.isfinite(p.AMT)&np.isfinite(turn)&(turn>0)&(p.V>0)
ratio=(p.AMT/(p.Cf*p.V))[mask]
print("RATIO1416 amt/(C*V) p1/p25/p50/p75/p99", np.round(np.nanpercentile(ratio,[1,25,50,75,99]),4), "=> V unit=100 shares (lot), amt in yuan")
imp=np.where(mask, p.V*100/(turn/100), np.nan)  # implied float shares
sel=[i for i,d in enumerate(p.days) if "2024-01-01"<=d<="2026-12-08"]
sub=imp[sel]; cnt=np.isfinite(sub).sum(0); med=np.nanmedian(sub,axis=0); cv=np.nanstd(sub,axis=0)/med; ok=cnt>=400
print(f"IMPSHARES1416 stocks={int(ok.sum())} CV p10/p25/p50/p75/p90", np.round(np.nanpercentile(cv[ok],[10,25,50,75,90]),6))
dl=np.abs(np.diff(np.log(sub),axis=0)); print("DLOG1416 |dlog implied float shares| p50/p90/p99", np.round(np.nanpercentile(dl,[50,90,99]),6))
cap=p.AMT/(turn/100)
print(f"CAP1416 median_yi={np.nanmedian(cap[mask])/1e8:.4f} turn_median_pct={np.nanmedian(turn[mask]):.4f}")
cap2=p.Cf*med[None,:]; agree=[]; within=[]
for tt in range(a,b-2):
    m=p.main&p.traded[tt]&~p.ISST[tt]&(p.Cf[tt]>=3)&np.isfinite(cap[tt])&np.isfinite(cap2[tt])
    if m.sum()<500: continue
    q1=pd.qcut(pd.Series(cap[tt][m]).rank(method="first"),5,labels=False); q2=pd.qcut(pd.Series(cap2[tt][m]).rank(method="first"),5,labels=False)
    agree.append((q1==q2).mean()); within.append((np.abs(q1-q2)<=1).mean())
print(f"QUINTILE1416 agree={np.mean(agree):.4f} within1={np.mean(within):.4f} days={len(agree)} (smoothed-shares cap uses full-sample median shares: consistency check only, not PIT)")
print("NOTE1416 no float-share/market-cap field in local panel (cache=OCHLV, bs=isST/amt, turn=turn): external cross-check unverified.")
