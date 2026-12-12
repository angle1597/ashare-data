"""642 W4 dedup & cluster robustness. W4 event generation verbatim from 638 appendix
(44_w4_executability signal def on 9y panel, event layer). Dedup variants pre-defined,
deterministic, return-blind (except del-best-5 diagnostic vs 638). No parameter scan.
Paper only."""
import os, hashlib, time, datetime as _dt
from collections import Counter, defaultdict
import numpy as np, pandas as pd
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(FILES[1],allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL9Y T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25
valid=np.isfinite(C)&~bad; LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().values
L60=pd.DataFrame(L).rolling(60,min_periods=1).min().values
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(all="ignore"):
    rp60=(Cf-L60)/(H60-L60)
w_t=[];w_j=[];w_g=[];w_x=[];w_drop=0
for t in range(61,T-1):
    cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
    if not len(cand): continue
    op=O[t,cand]/Cf[t-1,cand]
    keep=cand[(op>=0.96)&(op<=0.97)]
    for i in keep:
        x=t+1
        while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
        if x>=T or not np.isfinite(C[x,i]) or x<=t: w_drop+=1; continue
        w_t.append(t);w_j.append(int(i));w_g.append(C[x,i]/O[t,i]-1.0);w_x.append(x)
w_t=np.array(w_t);w_j=np.array(w_j);w_g=np.array(w_g);w_x=np.array(w_x)
order=np.lexsort((w_j,w_t)); w_t,w_j,w_g,w_x=w_t[order],w_j[order],w_g[order],w_x[order]
years=np.array([int(days[t][:4]) for t in w_t])
months=np.array([days[t][:7] for t in w_t])
weeks=np.array([f"{_dt.date.fromisoformat(days[t]).isocalendar()[0]}-{_dt.date.fromisoformat(days[t]).isocalendar()[1]:02d}" for t in w_t])
print(f"W4APP642 signals_filled={len(w_g)} dropped_no_exit={w_drop} period={days[w_t.min()]}..{days[w_t.max()]} deferred_exit_gt_t1={int((w_x>w_t+1).sum())} max_hold_td={int((w_x-w_t).max())}")
print(f"REPRO642 base gross_mean={w_g.mean()*100:+.3f}% net_mean@0.5%={(w_g.mean()-0.005)*100:+.3f}% (638 ref n=344 net@0.5% +0.856%)")
assert len(w_g)==344 and abs((w_g.mean()-0.005)*100-0.856)<0.0005

def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>1 and x.std(ddof=1)>0 else float("nan")
def cluster_t(vals,keys):
    if keys is None: return float("nan"),0
    df=pd.DataFrame({"v":vals,"k":keys}); m=df.groupby("k").v.mean().values
    return tstat(m),len(m)

# ---- cluster diagnostics ----
day_c=Counter(w_t.tolist()); stk_c=Counter(w_j.tolist()); wk_c=Counter(weeks.tolist())
print(f"CLUSTER642 days={len(day_c)} events_per_day_dist={dict(sorted(Counter(day_c.values()).items()))} multi_days={sum(1 for v in day_c.values() if v>=2)} events_on_multi_days={sum(v for v in day_c.values() if v>=2)} max_per_day={max(day_c.values())}")
print(f"CLUSTER642 weeks={len(wk_c)} events_per_week_dist={dict(sorted(Counter(wk_c.values()).items()))} max_per_week={max(wk_c.values())}")
print(f"CLUSTER642 stocks={len(stk_c)} events_per_stock_dist={dict(sorted(Counter(stk_c.values()).items()))} repeat_stocks={sum(1 for v in stk_c.values() if v>=2)} events_from_repeat_stocks={sum(v for v in stk_c.values() if v>=2)} max_per_stock={max(stk_c.values())}")
gaps=[]
last={}
for t,j in zip(w_t,w_j):
    if j in last: gaps.append(int(t-last[j]))
    last[j]=t
gaps=np.array(gaps)
if len(gaps):
    print(f"CLUSTER642 same_stock_repeat_gaps_td n={len(gaps)} min={gaps.min()} median={np.median(gaps):.0f} <=5:{int((gaps<=5).sum())} <=10:{int((gaps<=10).sum())} <=20:{int((gaps<=20).sum())} <=60:{int((gaps<=60).sum())}")
multi=[(days[t],v,[syms[w_j[i]] for i in np.where(w_t==t)[0]]) for t,v in sorted(day_c.items()) if v>=3]
print(f"CLUSTER642 days_with_ge3={len(multi)} "+" | ".join(f"{a} x{b} {','.join(c)}" for a,b,c in multi[:12]))
topstk=sorted(stk_c.items(),key=lambda kv:-kv[1])[:8]
print("CLUSTER642 top_repeat_stocks "+" | ".join(f"{syms[j]} x{v} "+",".join(days[t] for t in w_t[w_j==j]) for j,v in topstk))

# ---- pre-defined dedup variants (return-blind selection) ----
def keep_day1(idx):
    seen=set(); out=[]
    for i in idx:  # idx already sorted by (t,j): lowest panel index per day
        if w_t[i] in seen: continue
        seen.add(w_t[i]); out.append(i)
    return np.array(out)
def keep_stock_month(idx):
    seen=set(); out=[]
    for i in idx:
        k=(w_j[i],months[i])
        if k in seen: continue
        seen.add(k); out.append(i)
    return np.array(out)
def keep_cooldown(idx,cd=10):
    lastk={}; out=[]
    for i in idx:
        if w_j[i] in lastk and w_t[i]-lastk[w_j[i]]<=cd: continue
        lastk[w_j[i]]=w_t[i]; out.append(i)
    return np.array(out)
def keep_first_ever(idx):
    seen=set(); out=[]
    for i in idx:
        if w_j[i] in seen: continue
        seen.add(w_j[i]); out.append(i)
    return np.array(out)
ALL=np.arange(len(w_g))
EVENT_VARIANTS={
 "BASE":ALL,
 "DAY_KEEP1":keep_day1(ALL),
 "STOCK_FIRST_MONTH":keep_stock_month(ALL),
 "STOCK_COOLDOWN10":keep_cooldown(ALL,10),
 "STOCK_FIRST_EVER":keep_first_ever(ALL),
 "COMBINED_DAY1_CD10":keep_cooldown(keep_day1(ALL),10),
 "COMBINED_DAY1_MONTH":keep_stock_month(keep_day1(ALL)),
}
def agg_obs(idx,key):
    """Equal-weight aggregate gross by key ('day'/'stock'); obs week = week of first event in group (day) else None."""
    groups=defaultdict(list)
    for i in idx: groups[w_t[i] if key=="day" else w_j[i]].append(i)
    vals=[];wks=[];nev=[]
    for k in sorted(groups):
        ii=groups[k]; vals.append(w_g[ii].mean()); nev.append(len(ii))
        wks.append(weeks[ii[0]] if key=="day" else None)
    return np.array(vals),(np.array(wks) if key=="day" else None),np.array(nev)

def report(name,vals,wks,n_events,cost,del_best,note=""):
    net=vals-cost
    wt,nw=cluster_t(net,wks)
    print(f"DEDUP642 {name} cost={cost*100:.2f}% del_best={del_best} n_obs={len(vals)} n_events={n_events} "
          f"net_mean={net.mean()*100:+.3f}% net_median={np.median(net)*100:+.3f}% net_p10={np.quantile(net,.1)*100:+.2f}% net_p90={np.quantile(net,.9)*100:+.2f}% "
          f"win={(net>0).mean()*100:.1f}% t_obs={tstat(net):+.3f} t_weekly={wt:+.3f}(weeks={nw}) worst={net.min()*100:+.2f}%{note}")
    return net

print("== event variants: del_best deletes k highest-gross EVENTS within variant (638 caliber) ==")
for name,idx in EVENT_VARIANTS.items():
    for cost in [0.0025,0.005,0.01]:
        for k in [0,5]:
            sel=idx[np.argsort(w_g[idx])[:len(idx)-k]] if k else idx
            report(name,w_g[sel],weeks[sel],len(sel),cost,k)
print("== equal-weight aggregate variants: del_best deletes k highest-gross EVENTS first, then re-aggregates ==")
for name,key in [("DAY_EW","day"),("STOCK_EW","stock")]:
    for cost in [0.0025,0.005,0.01]:
        for k in [0,5]:
            sel=ALL[np.argsort(w_g)[:len(ALL)-k]] if k else ALL
            vals,wks,nev=agg_obs(sel,key)
            report(name,vals,wks,int(nev.sum()),cost,k,note=" weekly_t=n/a_stock_agg" if key=="stock" else "")

print("== segments @0.5%, del5 within segment ==")
for name in ["BASE","DAY_KEEP1","STOCK_COOLDOWN10","COMBINED_DAY1_CD10"]:
    idx=EVENT_VARIANTS[name]
    for lab,ym in [("2018-20",years<=2020),("2021-23",(years>=2021)&(years<=2023)),("2024-26",(years>=2024)&(years<=2026))]:
        gi=idx[ym[idx]]
        for k in [0,5]:
            sel=gi[np.argsort(w_g[gi])[:len(gi)-k]] if k and len(gi)>k else gi
            net=w_g[sel]-0.005; wt,nw=cluster_t(net,weeks[sel])
            print(f"SEG642 {name} {lab} del_best_in_seg={k} n={len(sel)} net_mean@0.5%={net.mean()*100:+.3f}% t_event={tstat(net):+.3f} t_weekly={wt:+.3f}(weeks={nw})")
print("== yearly @0.5% BASE vs COMBINED_DAY1_CD10 (no del) ==")
for y in sorted(set(years.tolist())):
    parts=[]
    for name in ["BASE","COMBINED_DAY1_CD10"]:
        idx=EVENT_VARIANTS[name]; sel=idx[years[idx]==y]; net=w_g[sel]-0.005
        parts.append(f"{name} n={len(sel)} mean={net.mean()*100:+.3f}% t={tstat(net):+.2f}")
    print(f"YEAR642 {y} "+" | ".join(parts))

# ---- controls: main-board EW and seeded random, same entry day t open -> t+1 close ----
# (W4 exit may defer past t+1 on suspension/sealed limit-down; control fixed t+1, noted.)
def control(idx,label):
    ew=[]; 
    for i in idx:
        t=w_t[i]
        elig=np.where(main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(O[t])&(O[t]>0)&np.isfinite(C[t+1]))[0]
        ew.append(np.mean(C[t+1,elig]/O[t,elig]-1.0))
    ew=np.array(ew); diff=w_g[idx]-ew
    wt,nw=cluster_t(diff,weeks[idx])
    print(f"CTRL642 {label} n={len(idx)} w4_gross_mean={w_g[idx].mean()*100:+.3f}% mainEW_gross_mean={ew.mean()*100:+.3f}% diff_mean={diff.mean()*100:+.3f}% t_diff_event={tstat(diff):+.3f} t_diff_weekly={wt:+.3f}(weeks={nw})")
    rng=np.random.default_rng(642); reps=500; rmeans=np.empty(reps)
    pools={}
    for i in idx:
        t=int(w_t[i])
        if t not in pools:
            pools[t]=np.where(main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(O[t])&(O[t]>0)&np.isfinite(C[t+1]))[0]
    for r in range(reps):
        vals=[C[w_t[i]+1,j]/O[w_t[i],j]-1.0 for i in idx for j in [rng.choice(pools[int(w_t[i])])]]
        rmeans[r]=np.mean(vals)
    print(f"CTRL642 {label} random500 seed=642 rand_gross_mean_of_means={rmeans.mean()*100:+.3f}% p5={np.quantile(rmeans,.05)*100:+.3f}% p95={np.quantile(rmeans,.95)*100:+.3f}% share_rand_ge_w4={(rmeans>=w_g[idx].mean()).mean()*100:.1f}%")
control(EVENT_VARIANTS["BASE"],"BASE")
control(EVENT_VARIANTS["COMBINED_DAY1_CD10"],"COMBINED_DAY1_CD10")

print("\nTRIALS 1 frozen W4 rule x 9 pre-defined dedup/aggregate variants (return-blind selection, cooldown10/month/day1 fixed a priori, no scan) x del_best in {0,5} x 3 costs; 0 new signal filters")
print("NOTE dedup selection is deterministic (lowest panel index per day / first occurrence) and return-blind; del-best-5 is ex-post diagnostic vs 638 appendix (BASE del5 must match 638 W4 del5); "
      "event t naive, weekly cluster t reported, no HAC/multiple-testing correction; control fixed t+1 exit vs W4 deferred exit; 9y-panel event layer differs from canonical v2-window portfolio; "
      "survivorship/delisted unverified; extra slippage/impact unverified. Paper only.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
