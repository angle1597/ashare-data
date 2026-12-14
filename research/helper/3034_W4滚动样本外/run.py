import numpy as np, pathlib
base=pathlib.Path.home()/"workspace/18w-work"
d=np.load(base/"data/cache_full5_v2.npz",allow_pickle=True)
b=np.load(base/"bs_aligned_v2.npz",allow_pickle=True)
O,C,days,syms=d["O"],d["C"],d["days"].astype(str),d["syms"].astype(str)
isST=b["isST"]
assert (days==b["days"].astype(str)).all() and (syms==b["syms"].astype(str)).all()
print(f"data {days[0]}~{days[-1]} shape={C.shape}")
# returns close/prevclose
ret=np.full_like(C,np.nan); ret[1:]=C[1:]/C[:-1]-1
limit=ret>=0.098
# 60d relative position at t: (C[t]-min60)/(max60-min60), window t-59..t
events=[] # (entry_date_idx t+1, sym, gross_ret)
funnel=dict(limit_days=0,after_no_prior=0,after_relpos=0,after_filter=0,filled=0)
for t in range(60,len(days)-2):
    cand=np.where(limit[t] & ~limit[t-1] & ~limit[t-2])[0]
    funnel['limit_days']+=int(limit[t].sum()); funnel['after_no_prior']+=len(cand)
    if len(cand)==0: continue
    w=C[t-59:t+1][:,cand]
    lo=np.nanmin(w,axis=0); hi=np.nanmax(w,axis=0)
    rp=(C[t,cand]-lo)/np.where(hi>lo,hi-lo,np.nan)
    keep=rp<=0.5; cand=cand[keep]; funnel['after_relpos']+=len(cand)
    keep=(~isST[t,cand])&(C[t,cand]>=3)&np.isfinite(O[t+1,cand])&np.isfinite(C[t+2,cand])&(O[t+1,cand]>0)
    cand=cand[keep]; funnel['after_filter']+=len(cand)
    gap=O[t+1,cand]/C[t,cand]-1
    keep=(gap>=-0.04)&(gap<=-0.03); cand=cand[keep]; funnel['filled']+=len(cand)
    for j in cand:
        events.append((t+1,int(j),C[t+2,j]/O[t+1,j]-1))
print("funnel",funnel,"events",len(events))
ev=np.array([(e[0],e[2]) for e in events],dtype=float)
def stats(x,label):
    if len(x)==0: print(label,"n=0"); return
    net=x-0.005
    print(f"{label} n={len(x)} mean_net%={net.mean()*100:.3f} median_net%={np.median(net)*100:.3f} win%={(net>0).mean()*100:.1f} p10%={np.percentile(net,10)*100:.3f} cum_event_compound={np.prod(1+net):.4f}")
stats(ev[:,1],"ALL baseline(3031口径复现)")
# rolling OOS: frozen params, test windows are successive 12 calendar months starting 2022-01; train=prior data only reported as reference, NO retuning
print("rolling OOS frozen-params (no retrain selection; train shown only as prior reference)")
for y in range(2022,2027):
    test=[e for e in events if days[e[0]][:4]==str(y)]
    train=[e for e in events if days[e[0]]<f"{y}-01-01"]
    if train: stats(np.array([e[2] for e in train]),f" train<{y}")
    if test: stats(np.array([e[2] for e in test]),f" TEST {y}")
    else: print(f" TEST {y} n=0")
# also 12m rolling windows ending each Dec, and last 12m
print("by entry year all:")
for y in sorted(set(days[int(i)][:4] for i in ev[:,0])):
    stats(np.array([e[2] for e in events if days[e[0]][:4]==y]),y)
# cost sensitivity on OOS pooled 2022+
oos=np.array([e[2] for e in events if days[e[0]]>="2022-01-01"])
for c in [0.0025,0.005,0.01]:
    net=oos-c; print(f"OOS2022+ cost{c*100:.2f}% n={len(oos)} mean%={net.mean()*100:.3f} median%={np.median(net)*100:.3f} win%={(net>0).mean()*100:.1f}")
# odd/even split half on OOS (only if needed; report anyway, no pass claim)
for parity,name in [(0,'even'),(1,'odd')]:
    x=np.array([e[2] for e in events if days[e[0]]>="2022-01-01" and int(syms[e[1]][-1])%2==parity])
    stats(x,f"OOS code-last-{name}")
print("formal_pass=0 (observation; no five-line pass claimed)")
