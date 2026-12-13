#!/usr/bin/env python3
"""2003 资金容量: W4信号票成交额分布与1%/5%上限可容纳规模. Paper only."""
import numpy as np, math, json
W="/home/hatch/workspace/18w-work"
d=np.load(f"{W}/data/cache_full5_v2.npz"); O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f"{W}/bs_aligned_v2.npz"); ISST=b['isST'].astype(bool); AMT=b['amt'].astype(float)
assert list(b['days'])==days and list(b['syms'])==syms
print(f"inspect cache O/C/H/L/V {C.shape} {days[0]}..{days[-1]} syms {N}; bs amt/isST {AMT.shape} amt finite {np.isfinite(AMT).mean():.4f} amt median(all finite) {np.nanmedian(AMT):,.0f} yuan")
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60)/(H60-L60)
didx={x:i for i,x in enumerate(days)}; s,e=didx['2021-01-04'],didx['2026-11-30']
sig=[]; cand_n=0
for t in range(s+1,e):
    cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
    cand_n+=len(cand)
    if len(cand)==0: continue
    op=O[t,cand]/Cf[t-1,cand]
    for i,r in zip(cand,op):
        if 0.96<=r<=0.97: sig.append((t,int(i)))
print(f"funnel cand(pre-band)={cand_n} W4 signals={len(sig)} signal_days={len(set(t for t,_ in sig))} per_day_median={np.median([sum(1 for tt,_ in sig if tt==t) for t in set(t for t,_ in sig)]):.1f} max_per_day={max(sum(1 for tt,_ in sig if tt==t) for t in set(t for t,_ in sig))}")
assert len(sig)==247, len(sig)
def stats(name,a):
    a=np.array(a,float); a=a[np.isfinite(a)]
    q=np.percentile(a,[10,25,50,75,90])
    print(f"{name} n={len(a)} p10={q[0]:,.0f} p25={q[1]:,.0f} median={q[2]:,.0f} p75={q[3]:,.0f} p90={q[4]:,.0f} mean={a.mean():,.0f} min={a.min():,.0f} max={a.max():,.0f}")
    return a
amt_sig=stats("amt_signal_day(t-1,yuan)",[AMT[t-1,i] for t,i in sig])
amt_buy=stats("amt_buy_day(t,yuan)",[AMT[t,i] for t,i in sig])
print(f"amt missing sig={sum(not np.isfinite(AMT[t-1,i]) for t,i in sig)} buy={sum(not np.isfinite(AMT[t,i]) for t,i in sig)}")
print(f"ratio buy/sig median={np.median(amt_buy/amt_sig):.3f} p25={np.percentile(amt_buy/amt_sig,25):.3f} p75={np.percentile(amt_buy/amt_sig,75):.3f}")
for label,amt in [("buy_day_expost",amt_buy),("signal_day_exante_proxy",amt_sig)]:
  for pct in (0.01,0.05):
    cap=amt*pct
    stats(f"cap_{label}_{pct:.0%}",cap)
    for capital in (100_000,1_000_000,10_000_000):
        over=(capital>cap).mean(); splits=np.ceil(capital/cap)
        print(f"  {label} cap{pct:.0%} capital={capital:,} over_frac={over:.3f} splits median={np.median(splits):.0f} p75={np.percentile(splits,75):.0f} p90={np.percentile(splits,90):.0f} max={splits.max():.0f} frac_1ticket={(splits==1).mean():.3f}")
# by year buy amt median
for y in sorted(set(days[t][:4] for t,_ in sig)):
    a=[AMT[t,i] for t,i in sig if days[t][:4]==y]
    print(f"year {y} n={len(a)} buy_amt_median={np.median(a):,.0f} p25={np.percentile(a,25):,.0f}")
# capital as % of buy amt
for capital in (100_000,1_000_000,10_000_000):
    share=capital/amt_buy*100
    print(f"capital {capital:,} as %buy_amt median={np.median(share):.3f}% p75={np.percentile(share,75):.3f}% p90={np.percentile(share,90):.3f}% max={share.max():.3f}%")
print("NOTE auction(09:25) share of daily amt: unverified, no auction amt in data; daily cap overstates auction capacity by unknown factor")
