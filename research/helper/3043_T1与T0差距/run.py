import numpy as np, pathlib
base=pathlib.Path.home()/"workspace/18w-work"
d=np.load(base/"data/cache_full5_v2.npz",allow_pickle=True); b=np.load(base/"bs_aligned_v2.npz",allow_pickle=True)
O,C,H,L,days,syms=d["O"],d["C"],d["H"],d["L"],d["days"].astype(str),d["syms"].astype(str); isST=b["isST"]; amt=b["amt"]
ret=np.full_like(C,np.nan); ret[1:]=C[1:]/C[:-1]-1
limit=ret>=0.098
events=[]
for t in range(60,len(days)-2):
    cand=np.where(limit[t]&~limit[t-1]&~limit[t-2])[0]
    if len(cand)==0: continue
    w=C[t-59:t+1][:,cand]; lo=np.nanmin(w,axis=0); hi=np.nanmax(w,axis=0)
    rp=(C[t,cand]-lo)/np.where(hi>lo,hi-lo,np.nan)
    cand=cand[rp<=0.5]
    cand=cand[(~isST[t,cand])&(C[t,cand]>=3)]
    gap=O[t+1,cand]/C[t,cand]-1
    cand=cand[(gap>=-0.04)&(gap<=-0.03)]
    for j in cand:
        if np.isfinite(O[t+1,j]) and np.isfinite(C[t+1,j]) and np.isfinite(C[t+2,j]):
            events.append((t,j))
print("W4 events",len(events))
# 3043 T+1 vs T+0: T+0 sell same day close t+1; T+1 sell t+2 close; also best intraday (H) upper bound
t0=np.array([C[t+1,j]/O[t+1,j]-1 for t,j in events])-0.005
t1=np.array([C[t+2,j]/O[t+1,j]-1 for t,j in events])-0.005
th=np.array([H[t+1,j]/O[t+1,j]-1 for t,j in events])-0.005
for nm,x in [("T0 same-day close",t0),("T1 next close (actual)",t1),("T0 intraday high upper",th)]:
    print(f"3043 {nm}: n={len(x)} mean%={x.mean()*100:.3f} median%={np.median(x)*100:.3f} win%={(x>0).mean()*100:.1f}")
print(f"3043 diff T1-T0 mean pp={(t1-t0).mean()*100:.3f}")
# 3044 sealed limit buy constraint: entry day t+1 open at limit-down sealed? W4 entry low open -3~-4% not limit; exit day t+2 limit-down sealed cannot sell -> delay to t+3
sealed_exit=0; delayed=[]
for t,j in events:
    r=C[t+2,j]/C[t+1,j]-1
    if r<=-0.098: sealed_exit+=1; delayed.append(C[min(t+3,len(days)-1),j]/O[t+1,j]-1-0.005)
print(f"3044 exit-day limit-down sealed: {sealed_exit}/{len(events)} delayed mean%={np.mean(delayed)*100 if delayed else 0:.3f}")
# general: signals where t+1 open limit-up sealed (cannot buy) among pre-gap candidates - count approx: gap>=9.8%
# 3045 weekly vs daily t on EW PIT daily returns and W4 event returns grouped by ISO week
idx=[i for i,x in enumerate(days) if "2021-01-04"<=x<="2026-11-30"]
daily=np.array([np.nanmean(ret[i,(~isST[i-1])&(C[i-1]>=3)&np.isfinite(ret[i])]) for i in idx])
def tstat(x): return x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))
print(f"3045 EW daily t={tstat(daily):.3f} n={len(daily)} mean%={daily.mean()*100:.4f}")
import collections, datetime
wk=collections.defaultdict(list)
for k,i in enumerate(idx):
    y,w,_=datetime.date.fromisoformat(days[i]).isocalendar(); wk[(y,w)].append(daily[k])
weekly=np.array([np.prod(1+np.array(v))-1 for v in wk.values()])
print(f"3045 EW weekly-compound t={tstat(weekly):.3f} nweeks={len(weekly)} mean%={weekly.mean()*100:.4f}")
wk2=collections.defaultdict(list)
for (t,j),x in zip(events,t1):
    y,w,_=datetime.date.fromisoformat(days[t+1]).isocalendar(); wk2[(y,w)].append(x)
w4w=np.array([np.mean(v) for v in wk2.values()])
print(f"3045 W4 event t={tstat(t1):.3f} n={len(t1)}; W4 weekly-mean t={tstat(w4w):.3f} nweeks={len(w4w)}")
# 3046 two segments W4 + EW
for lab,cond in [("2021-23",lambda s:s<="2023-12-31"),("2024-26",lambda s:s>="2024-01-01")]:
    x=np.array([v for (t,j),v in zip(events,t1) if cond(days[t+1])])
    dd=np.array([daily[k] for k,i in enumerate(idx) if cond(days[i])])
    print(f"3046 {lab} W4 n={len(x)} mean%={x.mean()*100:.3f} median%={np.median(x)*100:.3f} win%={(x>0).mean()*100:.1f} | EW terminal={np.prod(1+dd):.4f}")
# 3047 yearly EW + W4
nav=np.cumprod(1+daily)
print(f"3047 EW terminal={nav[-1]:.4f} mdd={(nav/np.maximum.accumulate(nav)-1).min():.4f}")
for y in range(2021,2027):
    dd=np.array([daily[k] for k,i in enumerate(idx) if days[i][:4]==str(y)])
    x=np.array([v for (t,j),v in zip(events,t1) if days[t+1][:4]==str(y)])
    print(f"3047 {y} EW={np.prod(1+dd):.4f} W4 n={len(x)} mean%={x.mean()*100 if len(x) else 0:.3f}")
print("formal_pass=0")
