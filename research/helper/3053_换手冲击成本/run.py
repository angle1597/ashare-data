#!/usr/bin/env python3
"""3053 冷门池v2 换手与冲击成本 (paper only).
Reuse 3037 engine: cold v2 D lag1, 8 slots, hold 10d, 30 seeds, window 2021-01-04..2026-11-30.
V unit check: cache V is in lots (手): cross-checked vs data-3y 2026-12-08 rows,
 volume_shares/V median=100.0, amount/(C*V) median=98.83 (close vs VWAP diff).
 Hence daily amount proxy AMT_YUAN = C * V * 100 (close-based, slight proxy error, flagged).
3033 report not found locally; unit verified directly as above instead.
Participation = slot_size_yuan / AMT_YUAN on entry day and exit day separately.
No order-book data: NO impact model numbers; participation distribution is proxy only, impact UNVERIFIED.
formal_pass=0 (diagnostic item; prior gates: odd half<2, weekly t ns).
"""
import numpy as np, csv, math
from collections import defaultdict

W='/home/hatch/workspace'
d=np.load(f'{W}/18w-work/data/cache_full5_v2.npz',allow_pickle=True)
bs=np.load(f'{W}/18w-work/bs_aligned_v2.npz',allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float).copy()
T,N=C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
print("VUNIT cache V=lots(手) verified 2026-12-08 vs data-3y: volume_shares/V med=100.0 amount/(C*V) med=98.83; AMT_YUAN=C*V*100 close-proxy")

main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
AMT_YUAN=np.where(traded,Cf*np.nan_to_num(V)*100.0,np.nan)  # yuan, close proxy
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P=np.full_like(x,np.nan)
    for t in range(T):
        ii=np.where(elig[t])[0]
        if len(ii)<300: continue
        o=np.argsort(np.argsort(x[t,ii])); P[t,ii]=(o+0.5)/len(ii)
    return P
mask=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P=np.cumprod(1+Rc,axis=0)

s=days.index(next(x for x in days if x>='2021-01-04'))
e=max(i for i,x in enumerate(days) if x<='2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")

cand={}
for t in range(s,e):
    mm=mask[t-1]&traded[t]&elig[t]&~luS[t]
    ii=np.where(mm)[0]
    if len(ii): cand[t]=ii
cn=[int(mask[t].sum()) for t in range(s,e)]
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={sum(c==0 for c in cn)}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in range(s,e)]):.0f}")

def run(seed,cost):
    rng=np.random.default_rng(seed); K,Hd=8,10
    cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    eq=np.zeros(e-s+1); trades=[]
    for t in range(s,e+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
                r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-cost); hold[j]=-1
                trades.append((ent[j],t,int(i),r))
        if t<e and t in cand:
            free=[j for j in range(K) if hold[j]<0]
            if free:
                held=set(h for h in hold if h>=0)
                cl=[i for i in cand[t] if i not in held]
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
        eq[t-s]=v.sum()
    return eq,trades

seeds=list(range(30))
all_trades=[]; terms_by_cost={}
for cost in (0.0,0.0025,0.005,0.0075,0.01,0.015,0.02):
    terms=[]
    for sd in seeds:
        eq,tr=run(sd,cost); terms.append(eq[-1])
        if cost==0.005: all_trades.append(tr)
    terms=np.array(terms); terms_by_cost[cost]=terms
    print(f"COST {cost:.4f} med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f}")
# approx break-even round-trip cost where median terminal=1 (linear interp in cost, diagnostic)
cs=sorted(terms_by_cost); meds=[float(np.median(terms_by_cost[c])) for c in cs]
be=None
for a,b,ma,mb in zip(cs,cs[1:],meds,meds[1:]):
    if ma>=1>=mb: be=a+(b-a)*(ma-1)/(ma-mb)
print(f"BREAKEVEN_COST approx_roundtrip={be if be is None else round(be,4)} (interp of median terminal=1; approx, UNVERIFIED precision)")

ntr=[len(tr) for tr in all_trades]
print(f"TRADES per_seed median={np.median(ntr):.0f} min={min(ntr)} max={max(ntr)} pooled={sum(ntr)} (30 seeds pooled, overlapping paths)")

# --- amount & participation, pooled over 30 seeds ---
ent_amt=np.array([AMT_YUAN[t0,i] for tr in all_trades for (t0,t1,i,r) in tr])
exit_amt=np.array([AMT_YUAN[t1,i] for tr in all_trades for (t0,t1,i,r) in tr])
for lab,a in [('ENTRY',ent_amt),('EXIT',exit_amt),('POOLED',np.concatenate([ent_amt,exit_amt]))]:
    a=a[np.isfinite(a)&(a>0)]
    q=np.percentile(a,[1,10,50,90,99])
    print(f"AMT {lab} n={len(a)} yuan p1={q[0]:.0f} p10={q[1]:.0f} med={q[2]:.0f} p90={q[3]:.0f} p99={q[4]:.0f} min={a.min():.0f} max={a.max():.0f} (wan med={q[2]/1e4:.1f})")
for size in (10000,100000,1000000):
    for lab,a in [('ENTRY',ent_amt),('EXIT',exit_amt)]:
        a=a[np.isfinite(a)&(a>0)]; part=size/a
        q=np.percentile(part,[50,90,99])
        print(f"PART size={size} {lab} med={q[0]:.6f} p90={q[1]:.6f} p99={q[2]:.6f} max={part.max():.6f} "
              f"share>0.1%={np.mean(part>0.001):.4f} >1%={np.mean(part>0.01):.4f} >5%={np.mean(part>0.05):.4f} >10%={np.mean(part>0.10):.4f}")
# capacity: slot size at which p90 participation =1% / 5%  (=0.01 * p10 amount)
pool=np.concatenate([ent_amt,exit_amt]); pool=pool[np.isfinite(pool)&(pool>0)]
for thr in (0.01,0.05):
    print(f"CAPACITY p90_part<={thr:.0%} => slot_size<={thr*np.percentile(pool,10):.0f} yuan; p99_part<={thr:.0%} => slot_size<={thr*np.percentile(pool,1):.0f} yuan (proxy only, impact UNVERIFIED)")
# worst participation examples at 100wan
worst=[]
for tr in all_trades[:1]:
    for (t0,t1,i,r) in tr:
        worst.append((1000000/AMT_YUAN[t0,i],days[t0],syms[i],AMT_YUAN[t0,i],'entry'))
        worst.append((1000000/AMT_YUAN[t1,i],days[t1],syms[i],AMT_YUAN[t1,i],'exit'))
for w in sorted(worst,reverse=True)[:5]:
    print(f"WORST seed0 part@100wan={w[0]:.4f} date={w[1]} sym={w[2]} amt_yuan={w[3]:.0f} side={w[4]}")

# --- turnover: per seed per entry-year, one-way = trades*(1/8), two-way = 2x ---
years=sorted(set(int(days[t0][:4]) for tr in all_trades for (t0,t1,i,r) in tr))
ndays_year={y:sum(1 for t in range(s,e+1) if int(days[t][:4])==y) for y in years}
for y in years:
    counts=[sum(1 for (t0,t1,i,r) in tr if int(days[t0][:4])==y) for tr in all_trades]
    med=float(np.median(counts))
    # annualize partial 2026 (to 11-30) by trading days vs 242
    ann=med*242/ndays_year[y]
    print(f"TURNOVER {y} ndays={ndays_year[y]} trades_med={med:.1f} oneway={med/8:.3f}x twoway={med/4:.3f}x annualized_trades={ann:.1f} ann_oneway={ann/8:.3f}x ann_twoway={ann/4:.3f}x")
tot_med=float(np.median(ntr)); yrs=(e-s+1)/242
print(f"TURNOVER FULL trades_med={tot_med:.0f} span_years~{yrs:.2f} trades/yr={tot_med/yrs:.1f} oneway/yr={tot_med/yrs/8:.3f}x twoway/yr={tot_med/yrs/4:.3f}x avg_hold_calendar_tradingdays=10(+defer) slot_weight=0.125")
# holding length incl deferral
holds=np.array([t1-t0 for tr in all_trades for (t0,t1,i,r) in tr])
print(f"HOLD days med={np.median(holds):.0f} mean={holds.mean():.2f} p90={np.percentile(holds,90):.0f} max={holds.max()} share>10={np.mean(holds>10):.4f}")

# --- 0.5% budget arithmetic ---
print("BUDGET roundtrip=0.0050 (50bp of slot capital); symmetric per-side=0.0025 (25bp) incl fees+slippage+impact")
for fee_rt in (0.0,0.001,0.002):
    print(f"BUDGET if explicit_fees_roundtrip={fee_rt:.4f} (ASSUMED, UNVERIFIED) residual_slippage+impact_roundtrip={0.005-fee_rt:.4f} per_side={(0.005-fee_rt)/2:.4f}")
print("IMPACT no order-book/tick data: impact bp at any participation = UNVERIFIED, no model numbers claimed")
print("TRIALS configs=1 frozen definition + cost/participation diagnostics; no threshold scan")
print("formal_pass=0")
