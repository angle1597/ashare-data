#!/usr/bin/env python3
"""2020 W4 2026 decay attribution.
Primary (task-literal): LU[t-1]>=9.5%, no LU[t-2] nor LU[t-3], rp60[t-1]<=0.5,
main board, PIT non-ST & valid & close>=3 at t-1; buy open t if O[t]/Cf[t-1]
in [0.96,0.97]; sell close t+1 (defer missing/limit-down close). T+1 executable.
Control variant: original W4 (only ~LU[t-2]), same otherwise -- reconciliation only.
Entry t in 2021-01-04..2026-11-30 (matches 2010/2012 eval window).
Data: ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz
Descriptive attribution, no parameter scan, no pass/fail claim (292 gate n/a).
"""
import os, hashlib, math, time
from datetime import date, timedelta
from collections import defaultdict
import numpy as np, pandas as pd
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
NSIM=5000
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=1 attribution + 1 definition-control, no scan; seeds sim=5000 base2020000, boot=2000 seed2020, random-control draws=200 seed2021")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape; di={x:i for i,x in enumerate(days)}
yrs=np.array([int(x[:4]) for x in days])
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy()
L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
s,e=di["2021-01-04"],di["2026-11-30"]
print(f"ENTRY_WINDOW {days[s]}..{days[e]} trading_days={e-s+1}")
tdays_year={y:int(((yrs>=y)&(yrs<=y)&(np.arange(T)>=s)&(np.arange(T)<=e)).sum()) for y in range(2021,2027)}
print("TDAYS_YEAR "+" ".join(f"{y}={tdays_year[y]}" for y in tdays_year))

def collect(no_lu_days):
    """rows: t,i,open_ratio,r_gross,exit_t,rp60 ; cand counts per year pre-band."""
    rows=[]; cand_year=defaultdict(int); funnel=dict(lu=0,after_nolu=0,after_rp=0,after_filters=0,no_open=0,band=0,no_exit=0)
    for t in range(s,e+1):
        lu=LU[t-1]; funnel['lu']+=int(lu.sum())
        m=lu.copy()
        for k in range(2,2+no_lu_days): m&=~LU[t-k]
        funnel['after_nolu']+=int(m.sum())
        m&=np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5); funnel['after_rp']+=int(m.sum())
        m&=main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3); funnel['after_filters']+=int(m.sum())
        cand_year[int(yrs[t])]+=int(m.sum())
        for i in np.where(m)[0]:
            if not (np.isfinite(O[t,i]) and O[t,i]>0):
                funnel['no_open']+=1; continue
            ratio=O[t,i]/Cf[t-1,i]
            if not (0.96<=ratio<=0.97): continue
            funnel['band']+=1
            x=t+1
            while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
            if x>=T or not np.isfinite(C[x,i]):
                funnel['no_exit']+=1; continue
            rows.append((t,int(i),ratio,C[x,i]/O[t,i]-1,x,rp60[t-1,i]))
    return funnel,dict(cand_year),np.array(rows,dtype=float)

def q(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))) if len(x)>1 and x.std(ddof=1)>0 else float('nan')

def simulate(rows,cost,seed,t_lo=None,t_hi=None):
    """Single-stock sequential, 10000 yuan 100-share lot, random same-day pick."""
    by=defaultdict(list)
    for r in rows:
        t=int(r[0])
        if t_lo is not None and not (t_lo<=t<=t_hi): continue
        by[t].append(r)
    rng=np.random.default_rng(seed); n=NSIM
    free=np.full(n,s,dtype=int); eq=np.ones(n); peak=np.ones(n); mdd=np.zeros(n); ntr=np.zeros(n,dtype=int)
    for t in sorted(by):
        arr=np.array(by[t]); j=rng.integers(len(arr),size=n)
        p=O[t,arr[j,1].astype(int)]; sh=(10000.0//(p*100))*100; f=sh*p/10000.0
        active=(t>=free)&(f>0)
        if not active.any(): continue
        free=np.where(active,arr[j,4].astype(int)+1,free)
        fac=np.where(active,1+f*(arr[j,3]-cost),1.0)
        eq*=fac; peak=np.maximum(peak,eq); mdd=np.minimum(mdd,eq/peak-1); ntr+=active
    return eq,mdd,ntr

funnel,cand_year,rows=collect(2)
print(f"FUNNEL primary "+" ".join(f"{k}={v}" for k,v in funnel.items())+f" events={len(rows)} signal_days={len(np.unique(rows[:,0]))}")
yr=np.array([yrs[int(t)] for t in rows[:,0]])
net05=rows[:,3]-0.005
bins=[(0.96,0.9625),(0.9625,0.965),(0.965,0.9675),(0.9675,0.9700001)]
def summ(mask,label):
    n=int(mask.sum())
    if n==0: print(f"{label} n=0"); return
    print(f"{label} n={n} days={len(np.unique(rows[mask,0]))} gross_mean={rows[mask,3].mean():+.4f} net05_mean={net05[mask].mean():+.4f} "
          f"net05_med={np.median(net05[mask]):+.4f} win_net05={np.mean(net05[mask]>0):.3f} win_gross={np.mean(rows[mask,3]>0):.3f} "
          f"open_ratio_mean={rows[mask,2].mean():.4f} med={np.median(rows[mask,2]):.4f} rp60_mean={rows[mask,5].mean():.3f}")
print("\n== YEARLY (primary) ==")
for y in range(2021,2027):
    m=yr==y; td=tdays_year[y]
    print(f"YEAR {y} tdays={td} cand_preband={cand_year[y]} cand_per100d={cand_year[y]/td*100:.1f} band={int(m.sum())} "
          f"band_per100d={m.sum()/td*100:.2f} fill_rate={m.sum()/cand_year[y]*100:.1f}% band_days={len(np.unique(rows[m,0])) if m.sum() else 0}")
    summ(m,f"YEAR {y} EVENT")
    for lo,hi in bins:
        bm=m&(rows[:,2]>=lo)&(rows[:,2]<hi)
        print(f"YEAR {y} BIN [{lo:.4f},{hi:.4f}) n={int(bm.sum())} share={bm.sum()/max(m.sum(),1)*100:.1f}% net05_mean={net05[bm].mean() if bm.sum() else float('nan'):+.4f}")
print("\n== POOLED COMPARISON ==")
base=yr<=2025; y26=yr==2026
summ(base,"POOL 2021-25 EVENT"); summ(y26,"POOL 2026 EVENT"); summ(np.ones(len(rows),bool),"POOL ALL EVENT")
td_base=sum(tdays_year[y] for y in range(2021,2026)); td26=tdays_year[2026]
cand_base=sum(cand_year[y] for y in range(2021,2026))
print(f"RATE cand_per100d 2021-25={cand_base/td_base*100:.1f} 2026={cand_year[2026]/td26*100:.1f} ratio={(cand_year[2026]/td26)/(cand_base/td_base):.3f}")
print(f"RATE band_per100d 2021-25={base.sum()/td_base*100:.2f} 2026={y26.sum()/td26*100:.2f} ratio={(y26.sum()/td26)/(base.sum()/td_base):.3f}")
print(f"RATE fill 2021-25={base.sum()/cand_base*100:.1f}% 2026={y26.sum()/cand_year[2026]*100:.1f}%")
print(f"RATE band_days_share 2021-25={len(np.unique(rows[base,0]))/td_base*100:.1f}% 2026={len(np.unique(rows[y26,0]))/td26*100:.1f}%")
for lo,hi in bins:
    bb=base&(rows[:,2]>=lo)&(rows[:,2]<hi); b6=y26&(rows[:,2]>=lo)&(rows[:,2]<hi)
    print(f"BINPOOL [{lo:.4f},{hi:.4f}) 2021-25 n={int(bb.sum())} share={bb.sum()/base.sum()*100:.1f}% net05_mean={net05[bb].mean():+.4f} | "
          f"2026 n={int(b6.sum())} share={b6.sum()/max(y26.sum(),1)*100:.1f}% net05_mean={net05[b6].mean() if b6.sum() else float('nan'):+.4f}")
# decomposition: event net sum per 100 trading days = band_per100d * net mean
n100_b=base.sum()/td_base*100; n100_6=y26.sum()/td26*100
m_b=net05[base].mean(); m_6=net05[y26].mean()
tot_b,tot_6=n100_b*m_b,n100_6*m_6
rate_eff=(n100_6-n100_b)*m_b; trade_eff=n100_6*(m_6-m_b)
print(f"DECOMP net_sum_per100d 2021-25={tot_b:+.4f} 2026={tot_6:+.4f} delta={tot_6-tot_b:+.4f} rate_effect={rate_eff:+.4f} pertrade_effect={trade_eff:+.4f} check={rate_eff+trade_eff:+.4f}")
print(f"DECOMP pertrade net05_mean 2021-25={m_b:+.4f} 2026={m_6:+.4f} delta={m_6-m_b:+.4f}")
# day-cluster bootstrap diff of net mean 2026 - 2021-25
rng=np.random.default_rng(2020)
def day_groups(mask):
    dd=defaultdict(list)
    for t,v in zip(rows[mask,0],net05[mask]): dd[int(t)].append(v)
    return [np.array(v) for v in dd.values()]
gb,g6=day_groups(base),day_groups(y26); diffs=[]
for _ in range(2000):
    a=np.concatenate([gb[i] for i in rng.integers(len(gb),size=len(gb))])
    b=np.concatenate([g6[i] for i in rng.integers(len(g6),size=len(g6))])
    diffs.append(b.mean()-a.mean())
diffs=np.array(diffs)
print(f"BOOT day-cluster diff net05_mean 2026-2021_25 obs={m_6-m_b:+.4f} CI95=[{np.percentile(diffs,2.5):+.4f},{np.percentile(diffs,97.5):+.4f}] P(diff<0)={np.mean(diffs<0):.3f}")

print("\n== SEQUENTIAL TERMINAL (primary, 5000 seeds) ==")
for cost in (0.0025,0.005,0.01):
    eq,mdd,ntr=simulate(rows,cost,2020000)
    print(f"FIN cost={cost*100:.2f}% {q(eq)} share>1={np.mean(eq>1):.3f} MDDmed={np.median(mdd):.4f} MDDp10={np.percentile(mdd,10):.4f} ntr_med={np.median(ntr):.0f} ntr_p10={np.percentile(ntr,10):.0f} ntr_p90={np.percentile(ntr,90):.0f}")
for lab,lo_y,hi_y in (("2021-23",2021,2023),("2024-26",2024,2026)):
    lo=min(t for t in range(s,e+1) if yrs[t]==lo_y); hi=max(t for t in range(s,e+1) if yrs[t]==hi_y)
    eq,mdd,ntr=simulate(rows,0.005,2020100+lo_y,lo,hi)
    print(f"SEG {lab} cost=0.50% {q(eq)} MDDmed={np.median(mdd):.4f} ntr_med={np.median(ntr):.0f}")
for y in range(2021,2027):
    lo=min(t for t in range(s,e+1) if yrs[t]==y); hi=max(t for t in range(s,e+1) if yrs[t]==y)
    eq,mdd,ntr=simulate(rows,0.005,2020200+y,lo,hi)
    print(f"YEARFIN {y} cost=0.50% {q(eq)} MDDmed={np.median(mdd):.4f} ntr_med={np.median(ntr):.0f}")
print("ROLLING 3y windows cost=0.50% (descriptive, rule fixed on full sample, not true OOS):")
for lo_y in (2021,2022,2023,2024):
    hi_y=lo_y+2
    lo=min(t for t in range(s,e+1) if yrs[t]==lo_y); hi=max(t for t in range(s,e+1) if yrs[t]==hi_y)
    eq,mdd,ntr=simulate(rows,0.005,2020300+lo_y,lo,hi)
    print(f"ROLL {lo_y}-{hi_y} {q(eq)} MDDmed={np.median(mdd):.4f} ntr_med={np.median(ntr):.0f}")

# weekly equal-weight event + controls
def monday(ds):
    dt=date.fromisoformat(ds); return str(dt-timedelta(days=dt.weekday()))
wk=defaultdict(list)
for t,v in zip(rows[:,0],net05): wk[monday(days[int(t)])].append(v)
wk_keys=sorted(wk); wk_ret=np.array([np.mean(wk[k]) for k in wk_keys])
print(f"\nWEEKLY event-equal net05 weeks={len(wk_ret)} mean={wk_ret.mean():+.4f} med={np.median(wk_ret):+.4f} t={tstat(wk_ret):.2f} win={np.mean(wk_ret>0):.3f}")
for lab,mask in (("2021-25",base),("2026",y26)):
    w2=defaultdict(list)
    for t,v in zip(rows[mask,0],net05[mask]): w2[monday(days[int(t)])].append(v)
    wr=np.array([np.mean(v) for v in w2.values()])
    print(f"WEEKLY {lab} weeks={len(wr)} mean={wr.mean():+.4f} t={tstat(wr):.2f}")
# main-board EW control
Rc=np.where(np.abs(R)>0.25,0.0,R)
ew_ret=np.array([np.mean(Rc[t,main&valid[t]&~ISST[t]]) for t in range(T)])
ew_level=np.cumprod(1+ew_ret)
print(f"CONTROL mainEW gross terminal {days[s]}..{days[e]} = {ew_level[e]/ew_level[s-1]:.4f}")
ew_wk={}
for t in range(s,e+1): ew_wk.setdefault(monday(days[t]),[]).append(ew_ret[t])
ew_wk_ret=np.array([np.prod(1+np.array(ew_wk[k]))-1 for k in wk_keys])
print(f"CONTROL weekly paired W4event-EW weeks={len(wk_keys)} mean_diff={np.mean(wk_ret-ew_wk_ret):+.4f} t={tstat(wk_ret-ew_wk_ret):.2f} EW_weekly_mean={ew_wk_ret.mean():+.4f}")
# same-period random control: per signal draw random eligible main stock, same t, open->t+1 close defer
rng=np.random.default_rng(2021); DRAWS=200
rand_mean_per_signal=np.zeros(len(rows))
elig_cache={}
for idx,r in enumerate(rows):
    t=int(r[0])
    if t not in elig_cache:
        elig_cache[t]=np.where(main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(O[t])&(O[t]>0))[0]
    pool=elig_cache[t]; picks=pool[rng.integers(len(pool),size=DRAWS)]; vals=[]
    for i in picks:
        x=t+1
        while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
        if x<T and np.isfinite(C[x,i]): vals.append(C[x,i]/O[t,i]-1-0.005)
    rand_mean_per_signal[idx]=np.mean(vals) if vals else np.nan
print(f"CONTROL random same-day net05 mean={np.nanmean(rand_mean_per_signal):+.4f} W4 net05 mean={net05.mean():+.4f} diff={net05.mean()-np.nanmean(rand_mean_per_signal):+.4f}")
rwk=defaultdict(list); dwk=defaultdict(list)
for t,v,rv in zip(rows[:,0],net05,rand_mean_per_signal):
    rwk[monday(days[int(t)])].append(rv); dwk[monday(days[int(t)])].append(v-rv)
dwr=np.array([np.mean(dwk[k]) for k in wk_keys])
print(f"CONTROL weekly paired W4event-random weeks={len(wk_keys)} mean_diff={dwr.mean():+.4f} t={tstat(dwr):.2f}")

print("\n== CONTROL VARIANT original-W4 (only ~LU[t-2]) ==")
f2,c2,r2=collect(1)
print(f"FUNNEL orig "+" ".join(f"{k}={v}" for k,v in f2.items())+f" events={len(r2)}")
yr2=np.array([yrs[int(t)] for t in r2[:,0]]); net2=r2[:,3]-0.005
for y in range(2021,2027):
    m=yr2==y
    print(f"ORIG YEAR {y} cand={c2[y]} band={int(m.sum())} band_per100d={m.sum()/tdays_year[y]*100:.2f} net05_mean={net2[m].mean():+.4f} net05_med={np.median(net2[m]):+.4f} win_net05={np.mean(net2[m]>0):.3f}")
for lab,m in (("2021-25",yr2<=2025),("2026",yr2==2026)):
    print(f"ORIG POOL {lab} n={int(m.sum())} net05_mean={net2[m].mean():+.4f} net05_med={np.median(net2[m]):+.4f} win_net05={np.mean(net2[m]>0):.3f} open_ratio_mean={r2[m,2].mean():.4f}")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE auction fill/slippage beyond cost 未核实; 2026 is partial year to 2026-11-30 entry; overlapping same-day signals in event layer; paper only, no orders.")
