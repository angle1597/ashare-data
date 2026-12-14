import numpy as np, pathlib
base=pathlib.Path.home()/"workspace/18w-work"
d=np.load(base/"data/cache_full5_v2.npz",allow_pickle=True); b=np.load(base/"bs_aligned_v2.npz",allow_pickle=True)
C,days=d["C"],d["days"].astype(str); isST=b["isST"]
ret=np.full_like(C,np.nan); ret[1:]=C[1:]/C[:-1]-1
# clip? no; valid finite, prev>0. Suspension NaN excluded that day.
idx=[i for i,x in enumerate(days) if "2021-01-04"<=x<="2026-11-30"]
print(f"window {days[idx[0]]}~{days[idx[-1]]} days={len(idx)} universe={C.shape[1]}")
def ew(mask_fn,label):
    daily=[]
    for i in idx:
        m=mask_fn(i)&np.isfinite(ret[i])
        daily.append(np.nanmean(ret[i,m]) if m.sum()>50 else 0.0)
    daily=np.array(daily); nav=np.cumprod(1+daily)
    mdd=(nav/np.maximum.accumulate(nav)-1).min()
    print(f"{label}: terminal={nav[-1]:.4f} mdd={mdd:.4f} mean_daily%={daily.mean()*100:.4f}")
    # yearly
    for y in range(2021,2027):
        sel=[k for k,i in enumerate(idx) if days[i][:4]==str(y)]
        if sel: print(f"  {y} {np.prod(1+daily[sel]):.4f} ndays={len(sel)}")
    return nav[-1],daily
# PIT: filter known at i-1 (non-ST, prev close>=3)
ew(lambda i:(~isST[i-1])&(C[i-1]>=3),"PIT prev-day nonST & prevC>=3 gross")
ew(lambda i:(~isST[i])&(C[i]>=3),"same-day nonST & C>=3 (lookahead-ish filter)")
ew(lambda i:~isST[i-1],"PIT nonST only")
ew(lambda i:np.ones(C.shape[1],bool),"all incl ST")
# monthly turnover cost version on PIT: approx charge 0.5% per month on full turnover? and 0.5%*turnover estimate
_,daily=ew(lambda i:(~isST[i-1])&(C[i-1]>=3),"PIT again for cost")
months=sorted(set(days[i][:7] for i in idx))
for c in [0.0025,0.005,0.01]:
    nav=np.prod(1+daily)*(1-c)**len(months)
    print(f"PIT monthly full-turnover cost {c*100:.2f}% x{len(months)}mo terminal={nav:.4f}")
print("reference from HELPER_TODO history: K2 gross1.5202/cost1.4140; PIT规范1.3380; old-universe1.4387 (434/472项)")
print("formal_pass=0 benchmark only")
