import numpy as np, pathlib
base=pathlib.Path.home()/"workspace/18w-work"
d=np.load(base/"data/cache_full5_v2.npz",allow_pickle=True); b=np.load(base/"bs_aligned_v2.npz",allow_pickle=True)
C,days,syms=d["C"],d["days"].astype(str),d["syms"].astype(str); isST=b["isST"]
ret=np.full_like(C,np.nan); ret[1:]=C[1:]/C[:-1]-1
idx=[i for i,x in enumerate(days) if "2021-01-04"<=x<="2026-11-30"]
def ew(extra_mask,label):
    daily=[]
    for i in idx:
        m=(~isST[i-1])&(C[i-1]>=3)&extra_mask&np.isfinite(ret[i])
        daily.append(np.nanmean(ret[i,m]))
    daily=np.array(daily); nav=np.cumprod(1+daily)
    print(f"{label}: terminal={nav[-1]:.4f} mdd={(nav/np.maximum.accumulate(nav)-1).min():.4f} daily_mean%={daily.mean()*100:.4f}")
    return nav[-1]
# delisted proxy: last finite close before 2026-11-30 minus 20 trading days? use last finite < idx[-1]-20
last=np.array([np.max(np.where(np.isfinite(C[:,j]))[0]) if np.isfinite(C[:,j]).any() else -1 for j in range(C.shape[1])])
for thresh,label in [(idx[-1]-20,"last<end-20d"),(idx[-1]-120,"last<end-120d")]:
    delisted=last<thresh
    print(f"delisted proxy {label}: n={delisted.sum()} / {C.shape[1]}")
    ew(np.ones(C.shape[1],bool),f"retain all ({label})")
    ew(~delisted,f"exclude delisted ex-post ({label})")
# >=3 filter variants (3042)
def ew2(mask_fn,label):
    daily=[]
    for i in idx:
        m=mask_fn(i)&np.isfinite(ret[i]); daily.append(np.nanmean(ret[i,m]))
    nav=np.cumprod(1+np.array(daily)); print(f"{label}: terminal={nav[-1]:.4f} mdd={(nav/np.maximum.accumulate(nav)-1).min():.4f} avg_n={np.mean([ (mask_fn(i)&np.isfinite(ret[i])).sum() for i in idx]):.0f}")
print("---3042---")
ew2(lambda i:(~isST[i-1])&(C[i-1]>=3),"PIT nonST + >=3")
ew2(lambda i:~isST[i-1],"PIT nonST only (no price filter)")
ew2(lambda i:(~isST[i-1])&(C[i-1]>=5),"PIT nonST + >=5")
ew2(lambda i:(~isST[i-1])&(C[i-1]<3),"PIT nonST + <3 only")
print("formal_pass=0")
