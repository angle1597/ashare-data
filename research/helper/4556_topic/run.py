#!/usr/bin/env python3
"""4556 price-bucket attribution for frozen 62 candidate/entered legs.
Buckets by entry-day close: [3,5),[5,10),[10,20),[20,inf) (last added for
completeness). Frozen 62 engine identical to 4541/4539: mainboard, PIT
isST<0.5 (incl delisted in panel), price>=3, nhist>=120, bad60=0,
r20 pct>0.6/amt20 pct<=0.2/off60 pct<=0.2, burst cand>20 skip,
signal t-1, entry t close, exit t+10 close (dnS defer, sealed luS no entry),
8 slots random, 30 seeds. Attribution only, no freeze change, formal_pass=0.
Weekly t: pooled closed legs grouped by ISO week of entry, weekly mean of
log(net ratio); excess vs PIT mainboard EW bench over same holding window
(bench gross, descriptive). Pooled legs duplicate across seeds: t descriptive.
Run: python3 run.py > output.txt"""
import pathlib, datetime, warnings
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
W = pathlib.Path.home() / "workspace"
print("ITEM 4556 topic=price_bucket_3-5_5-10_10-20_ge20 date=2026-12-15 trials_new=0_attribution formal_pass=0")
print("PREREGISTERED buckets=[3,5),[5,10),[10,20),[20,inf) by entry_close; objects=candidates+entered_legs(30seed_pooled_closed); costs=0.25/0.5/1% weekly_t(entry-week mean log net) two_segments bench=PIT_mainboard_EW_same_window; attribution only, no adoption, no threshold scan")

d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
print(f"FUNNEL npz T={T} N={N} {days[0]}..{days[-1]} isST_true_last={int((ISST[-1]>=0.5).sum())}")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"FUNNEL mainboard_syms={int(main.sum())} nonmain_syms={int((~main).sum())} (panel incl delisted, PIT isST)")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
nhist=np.cumsum(traded,0); P=np.cumprod(1+Rc,axis=0)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan)
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1
s=days.index(next(x for x in days if x>='2021-01-04')); e=max(i for i,x in enumerate(days) if x<='2026-11-30')
t23=max(i for i,x in enumerate(days) if x<='2023-12-31'); L_=e-s+1
print(f"WINDOW hist {days[s]}..{days[e]} days={L_} seg_split={days[t23]} seg1=entry<={days[t23]} seg2=entry>{days[t23]}")

valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=(main[None,:]&valid[:-1]&(ISST[:-1]<0.5)&(Cf[:-1]>=3)&valid[1:])
cnt_b=elig_b.sum(1)
r_b=np.where(cnt_b>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt_b,1),0.0)
bench_nav=np.cumprod(1+r_b[s:e+1])  # index t-s
def bench_ratio(entry_t, exit_t):
    # gross EW bench from entry close to exit close
    return float(bench_nav[exit_t-s]/bench_nav[entry_t-s])
print(f"FUNNEL bench_elig_per_day_mean={cnt_b[s:e+1].mean():.1f} bench_gross_term={bench_nav[-1]:.4f} seg1={bench_nav[t23-s]:.4f} seg2={bench_nav[-1]/bench_nav[t23-s]:.4f}")

elig=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        ii=np.where(elig[t])[0]
        if len(ii)<300: continue
        o=np.argsort(np.argsort(x[t,ii])); Pp[t,ii]=(o+0.5)/len(ii)
    return Pp
pr,pa,po=pct(r20),pct(amt20),pct(off60)
mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
cv={}; burst_days=0; sealed_excl=0; cand_pre_seal=0
for t in range(s,e):
    if int(mask[t-1].sum())>20: burst_days+=1; continue
    pre=np.where(mask[t-1]&traded[t]&elig[t])[0]
    cand_pre_seal+=len(pre); sealed_excl+=int(luS[t,pre].sum()) if len(pre) else 0
    ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
    if len(ii): cv[t]=ii
print(f"FUNNEL elig_stockdays_hist={int(elig[s:e].sum())} burst_skip_days={burst_days} cand_days={len(cv)} cand_total={sum(len(v) for v in cv.values())} cand_pre_seal={cand_pre_seal} sealed_lu_excluded={sealed_excl}")

def run62(seed,cost):
    K=8; rng=np.random.default_rng(seed)
    cap=np.full(K,0.125); hold_i=np.full(K,-1); ent_f=np.ones(K); exd=np.zeros(K,int)
    eq=np.zeros(L_); leg_list=[]; open_leg=[None]*K
    for t in range(s,e+1):
        for j in range(K):
            if hold_i[j]>=0 and t>=exd[j] and ((traded[t,hold_i[j]] and not dnS[t,hold_i[j]]) or t==e):
                gross=float(P[t,hold_i[j]]/ent_f[j]); cap[j]*=float(gross-cost)
                lg=open_leg[j]; lg['exit_t']=t; lg['gross']=gross; lg['net']=gross-cost
                leg_list.append(lg); open_leg[j]=None; hold_i[j]=-1
        if t<e and t in cv:
            free=[j for j in range(K) if hold_i[j]<0]
            held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold_i[j]=int(i); exd[j]=t+10; ent_f[j]=P[t,i]
                    open_leg[j]=dict(seed=seed,slot=j,stock=int(i),sym=syms[int(i)],entry_t=t,entry_price=float(C[t,i]))
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/ent_f[j]
        eq[t-s]=v.sum()
    for j in range(K):
        if open_leg[j] is not None:
            lg=open_leg[j]; lg['exit_t']=e+1; lg['gross']=float(P[e,hold_i[j]]/ent_f[j]); lg['net']=lg['gross']-cost
            leg_list.append(lg)
    return eq,leg_list

def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
wk_endk=[]; seen={}
for k,t in enumerate(range(s,e+1)):
    key=datetime.date.fromisoformat(days[t]).isocalendar()[:2]
    if key not in seen: seen[key]=len(wk_endk); wk_endk.append(k)
    else: wk_endk[seen[key]]=k
wk_endk=np.array(wk_endk)

all_legs=None
for cost in (0.0025,0.005,0.01):
    rr=[run62(sd,cost) for sd in range(30)]
    eqs=np.array([q[0] for q in rr]); med=np.median(eqs,axis=0)
    wk=np.diff(np.log(med[wk_endk])); bwk=np.diff(np.log(bench_nav[wk_endk]))
    print(f"ANCHOR cost={cost:.4f} term_med={med[-1]:.4f} term_p10={np.percentile(eqs[:,-1],10):.4f} term_p90={np.percentile(eqs[:,-1],90):.4f} "
          f"dd_medcurve={np.min(med/np.maximum.accumulate(med)-1):.4f} seg1={med[t23-s]:.4f} seg2={med[-1]/med[t23-s]:.4f} week_t={tstat(wk):.3f} excess_week_t_vs_bench_gross={tstat(wk-bwk):.3f} weeks={len(wk)}")
    if cost==0.005: all_legs=[lg for q in rr for lg in q[1]]

closed=[lg for lg in all_legs if lg['exit_t']<=e]
print(f"FUNNEL legs_pooled={len(all_legs)} closed={len(closed)} open_at_end={len(all_legs)-len(closed)} entry_sealed={sum(1 for lg in all_legs if luS[lg['entry_t'],lg['stock']])}")
prices=np.array([lg['entry_price'] for lg in closed])
print(f"ENTRY_PRICE n={len(prices)} min={prices.min():.2f} p10={np.percentile(prices,10):.2f} med={np.median(prices):.2f} p90={np.percentile(prices,90):.2f} max={prices.max():.2f} lt3={int((prices<3).sum())}")

BUCKETS=[("3-5",3,5),("5-10",5,10),("10-20",10,20),("ge20",20,np.inf)]
def bucket_of(p):
    for name,lo,hi in BUCKETS:
        if lo<=p<hi: return name
    return "lt3"

# candidate-level forward (deterministic, same exit rule, entry t close)
cand_rows=[]
for t,ii in cv.items():
    for i in ii:
        ex=t+10
        while ex<e and not (traded[ex,i] and not dnS[ex,i]): ex+=1
        if ex>e: continue
        cand_rows.append(dict(entry_t=t,exit_t=ex,stock=int(i),entry_price=float(C[t,i]),
                              gross=float(P[ex,i]/P[t,i]),bench=bench_ratio(t,ex)))
print(f"FUNNEL cand_forward_rows={len(cand_rows)} (cand_total minus exit beyond window)")

def summarize(label, rows):
    # rows: dicts entry_t,exit_t,entry_price,gross,bench
    total=len(rows)
    for name,lo,hi in BUCKETS+[("ALL",0,np.inf)]:
        sel=[r for r in rows if (name=="ALL" or bucket_of(r['entry_price'])==name)]
        if not sel:
            print(f"{label} bucket={name} n=0"); continue
        g=np.array([r['gross'] for r in sel]); b=np.array([r['bench'] for r in sel])
        seg1=np.array([r['gross'] for r in sel if r['entry_t']<=t23])
        seg2=np.array([r['gross'] for r in sel if r['entry_t']>t23])
        # weekly t at 0.5% cost: entry ISO week mean log net, and excess log vs bench gross
        wkmap={}
        for r in sel:
            key=datetime.date.fromisoformat(days[r['entry_t']]).isocalendar()[:2]
            wkmap.setdefault(key,[]).append((np.log(max(r['gross']-0.005,1e-9)), np.log(max(r['gross']-0.005,1e-9))-np.log(r['bench'])))
        wk_net=np.array([np.mean([x[0] for x in v]) for v in wkmap.values()])
        wk_exc=np.array([np.mean([x[1] for x in v]) for v in wkmap.values()])
        parts=[]
        for cost in (0.0025,0.005,0.01):
            net=g-cost
            parts.append(f"c{cost*100:g}%_mean={net.mean()-1:+.4f}_med={np.median(net)-1:+.4f}_win={(net>1).mean():.4f}")
        print(f"{label} bucket={name} n={len(sel)} share={len(sel)/total:.4f} price_med={np.median([r['entry_price'] for r in sel]):.2f} "
              + " ".join(parts)
              + f" gross_p10={np.percentile(g,10)-1:+.4f} gross_p90={np.percentile(g,90)-1:+.4f}"
              + f" seg1_n={len(seg1)} seg1_net05_mean={seg1.mean()-0.005-1:+.4f} seg1_win={(seg1-0.005>1).mean():.4f}"
              + f" seg2_n={len(seg2)} seg2_net05_mean={seg2.mean()-0.005-1:+.4f} seg2_win={(seg2-0.005>1).mean():.4f}"
              + f" bench_mean={b.mean()-1:+.4f} excess05_mean={(g-0.005-b).mean():+.4f}"
              + f" weeks={len(wk_net)} week_t_net05={tstat(wk_net):.3f} week_t_excess05={tstat(wk_exc):.3f}"
              + f" hold_mean={np.mean([r['exit_t']-r['entry_t'] for r in sel]):.3f}")
    for name,lo,hi in BUCKETS:
        sel=[r for r in rows if bucket_of(r['entry_price'])==name]
        yr=[]
        for y in range(2021,2027):
            ys=[r['gross']-0.005 for r in sel if days[r['entry_t']][:4]==str(y)]
            yr.append(f"{y}:n{len(ys)},{(np.mean(ys)-1 if ys else float('nan')):+.4f}")
        print(f"{label}_YEAR bucket={name} net05_mean_by_entry_year " + " ".join(yr))

leg_rows=[dict(entry_t=lg['entry_t'],exit_t=lg['exit_t'],entry_price=lg['entry_price'],
               gross=lg['gross'],bench=bench_ratio(lg['entry_t'],lg['exit_t'])) for lg in closed]
summarize("LEG", leg_rows)
summarize("CAND", cand_rows)

# unique entered (entry_t,stock) dedup across seeds, sensitivity to pooling
uniq={}
for lg in closed: uniq[(lg['entry_t'],lg['stock'])]=lg
uniq_rows=[dict(entry_t=lg['entry_t'],exit_t=lg['exit_t'],entry_price=lg['entry_price'],
                gross=lg['gross'],bench=bench_ratio(lg['entry_t'],lg['exit_t'])) for lg in uniq.values()]
print(f"FUNNEL legs_unique_entry_stock={len(uniq_rows)} pooled={len(leg_rows)} dup_factor={len(leg_rows)/max(len(uniq_rows),1):.2f}")
summarize("LEGUNIQ", uniq_rows)

print("NOTE attribution only: bucket gaps do not change frozen 62 (no price filter added); any adoption would be a new trial needing five-line + odd/even split-half gate; pooled-leg weekly t descriptive (cross-seed duplicates), LEGUNIQ is dedup sensitivity; bench gross (no bench turnover cost) so excess optimistic; in-sample, no true OOS, paper 0/30, slippage unverified")
print("formal_pass=0")
