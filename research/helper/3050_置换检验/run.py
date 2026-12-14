import numpy as np, pathlib
base=pathlib.Path.home()/"workspace/18w-work"
d=np.load(base/"data/cache_full5_v2.npz",allow_pickle=True); b=np.load(base/"bs_aligned_v2.npz",allow_pickle=True)
O,C,days=d["O"],d["C"],d["days"].astype(str); isST=b["isST"]
ret=np.full_like(C,np.nan); ret[1:]=C[1:]/C[:-1]-1
idx=[i for i,x in enumerate(days) if "2021-01-04"<=x<="2026-11-30"]
daily=np.array([np.nanmean(ret[i,(~isST[i-1])&(C[i-1]>=3)&np.isfinite(ret[i])]) for i in idx])
nav=np.cumprod(1+daily)
def report(x,label):
    n=np.cumprod(1+x); print(f"{label}: terminal={n[-1]:.4f} mdd={(n/np.maximum.accumulate(n)-1).min():.4f}")
report(daily,"3048 EW always-in")
for ma in [60,120,200]:
    # signal at prior close: nav[t-1] vs MA of nav up to t-1; need warmup use expanding from start (nav series starts 2021)
    sig=np.ones(len(daily),bool)
    for t in range(len(daily)):
        if t>=ma: sig[t]=nav[t-1]>np.mean(nav[t-ma:t])
    x=np.where(sig,daily,0.0)
    print(f"3048 MA{ma} in-market%={sig.mean()*100:.1f} switches={int(np.sum(sig[1:]!=sig[:-1]))}")
    report(x,f"3048 EW MA{ma} timing gross")
    # cost 0.5% per switch roundtrip approx 0.25% per switch
    xc=x.copy(); sw=np.where(sig[1:]!=sig[:-1])[0]+1; xc[sw]-=0.0025
    report(xc,f"3048 EW MA{ma} timing switch-cost0.25%")
# 3050 permutation: W4 events, shuffle entry dates among candidate pool? simpler: random stocks same entry dates, same hold, 1000x mean distribution
limit=ret>=0.098; events=[]
for t in range(60,len(days)-2):
    cand=np.where(limit[t]&~limit[t-1]&~limit[t-2])[0]
    if len(cand)==0: continue
    w=C[t-59:t+1][:,cand]; lo=np.nanmin(w,axis=0); hi=np.nanmax(w,axis=0)
    rp=(C[t,cand]-lo)/np.where(hi>lo,hi-lo,np.nan); cand=cand[rp<=0.5]
    cand=cand[(~isST[t,cand])&(C[t,cand]>=3)]
    gap=O[t+1,cand]/C[t,cand]-1; cand=cand[(gap>=-0.04)&(gap<=-0.03)]
    events += [(t,int(j)) for j in cand]
obs=np.mean([C[t+2,j]/O[t+1,j]-1-0.005 for t,j in events])
print(f"3050 W4 obs mean%={obs*100:.3f} n={len(events)}")
rng=np.random.default_rng(0); means=[]
# eligible pool per entry date: nonST, >=3, finite O/C
for trial in range(1000):
    vals=[]
    for t,j in events:
        pool=np.where((~isST[t])&(C[t]>=3)&np.isfinite(O[t+1])&np.isfinite(C[t+2])&(O[t+1]>0))[0]
        k=rng.choice(pool); vals.append(C[t+2,k]/O[t+1,k]-1-0.005)
    means.append(np.mean(vals))
means=np.array(means)
print(f"3050 random-same-dates 1000x mean%={means.mean()*100:.3f} sd%={means.std()*100:.3f} p95%={np.percentile(means,95)*100:.3f} p99%={np.percentile(means,99)*100:.3f} obs_percentile={(means<obs).mean()*100:.1f} p={(np.sum(means>=obs)+1)/1001:.4f}")
print("formal_pass=0")
