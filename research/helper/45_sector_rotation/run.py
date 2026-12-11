#!/usr/bin/env python3
"""HELPER_TODO #45 sector rotation.
Requested: SW L1 20d momentum top3/bottom3, monthly, incl delisted.
SW PIT classification UNAVAILABLE (unverified): swsresearch.com proxy-blocked
(hist clf file + component API), Eastmoney push2 rate-limited (stopped),
baostock TCP reset. Proxy used: Sina 49-industry CURRENT constituents fetched
2026-12-11 (sina_industry_members.csv, akshare stock_sector_spot/detail).
NOT SW, NOT PIT: delisted/former members missing (survivorship), industry
changes unknown -> all results are proxy/upper-bound flavour, labelled.
Signal: month-end T close, sector 20d momentum = compounded daily EW return
of eligible constituents. Entry T+1 (first trading day next month) OPEN,
exit next rebalance OPEN; sealed limit-up at entry open excluded, limit-down/
suspended at exit deferred <=10d else last close. Sector-equal (1/3 each),
within-sector EW. Cost = round-trip % deducted per monthly rebalance
(full-turnover assumption). Universe v2 main board, PIT isST excluded,
price>=3, >=60 traded days in panel, |ret|>25% days clipped/excluded as prior items.
Trials: primary top3+bottom3, neighbours mom{10,60}xk{3}, mom20xk{1,5}
(top+bottom) = 10 configs; rolling-OOS grid 9/yr counted separately;
random-3-sector 500 seeds is a control, not a search.
Run: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 run.py
"""
import json, os
import numpy as np, pandas as pd
from scipy import stats
W=os.path.expanduser("~/workspace/18w-work"); OUT=os.path.dirname(os.path.abspath(__file__))
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV"); days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape; bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True); ISST=bs["isST"].astype(bool)
print(f"DATA v2 T={T} N={N} {days[0]}..{days[-1]}")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0); Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=60)&(Cf>=3)&(~ISST)&(bad60==0)
# industry proxy
mem=pd.read_csv(f"{OUT}/sina_industry_members.csv",dtype=str)
mem=mem[mem.sector_name!="次新股"].copy()  # time-varying board, not an industry
sym_i={s[-6:]:j for j,s in enumerate(syms)}
sectors=sorted(mem.sector_name.unique()); sec_i={s:k for k,s in enumerate(sectors)}
ind=np.full(N,-1)
dup=0
for r in mem.itertuples():
    j=sym_i.get(r.code)
    if j is None: continue
    if ind[j]>=0: dup+=1; continue
    ind[j]=sec_i[r.sector_name]
print(f"INDUSTRY proxy=Sina49 current snapshot 2026-12-11 members_rows={len(mem)} sectors={len(sectors)} codes_in_panel={int((ind>=0).sum())} main_with_industry={int(((ind>=0)&main).sum())}/{int(main.sum())} dup_ignored={dup}")
print("SW_PIT: UNVERIFIED unavailable (swsresearch proxy-blocked, EM push2 rate-limited stopped, baostock TCP reset); delisted constituents NOT included")
S=len(sectors)
# daily sector EW returns (eligible constituents)
sec_ret=np.full((T,S),np.nan); sec_n=np.zeros((T,S),int)
for k in range(S):
    m=(ind==k)
    e=elig[:,m]; sec_n[:,k]=e.sum(1)
    sec_ret[:,k]=np.where(e.sum(1)>0,(Rc[:,m]*e).sum(1)/np.maximum(e.sum(1),1),np.nan)
# month-end signal days and rebalance (next trading day) entry
months=sorted(set(x[:7] for x in days))
sig=[]  # (month_label, signal_t, entry_t)
for mo in months:
    idx=[t for t,x in enumerate(days) if x[:7]==mo]
    t=idx[-1]
    if t+1<T and days[t]>="2020-12-31" and days[t]<="2026-10-31": sig.append((mo,t,t+1))
print(f"REBALANCES {len(sig)} first={sig[0]} {days[sig[0][1]]}->{days[sig[0][2]]} last={sig[-1]} {days[sig[-1][1]]}->{days[sig[-1][2]]}")
# sector momentum at signal t for windows
def momentum(t,w):
    seg=sec_ret[t-w+1:t+1]
    return np.nanprod(1+np.where(np.isfinite(seg),seg,0),axis=0)-1, np.isfinite(seg).sum(0)
# stock open-to-open return entry->next entry, entry filters
Of=np.where(np.isfinite(O),O,Cf)
def basket_ret(entry,exit_t,mask_cols):
    """EW open-to-open for stocks in mask_cols eligible day before entry, not sealed LU at entry open."""
    prev=entry-1
    lu_open=Of[entry]>=Cf[prev]*1.095
    ok=mask_cols&elig[prev]&traded[entry]&~lu_open&(Of[entry]>=3)
    idx=np.where(ok)[0]
    if len(idx)==0: return np.nan,0,0,set()
    rets=[]; deferred=0
    for j in idx:
        xt=exit_t
        # defer exit if suspended or limit-down close that day
        while xt<min(exit_t+10,T-1) and (not traded[xt,j] or (traded[xt,j] and Rc[xt,j]<=-0.095)):
            xt+=1; deferred+=1
        exit_px=Of[xt,j] if traded[xt,j] else Cf[xt,j]
        r=exit_px/Of[entry,j]-1
        rets.append(np.clip(r,-0.9,3.0))
    return float(np.mean(rets)),len(idx),deferred,set(idx.tolist())
# precompute sector-month returns + bench
M=len(sig)
sec_month=np.full((M,S),np.nan); sec_month_n=np.zeros((M,S),int); bench_month=np.full(M,np.nan); bench_n=np.zeros(M,int)
sec_sets=[[set() for _ in range(S)] for _ in range(M)]; bench_sets=[set() for _ in range(M)]
for i,(mo,t,entry) in enumerate(sig):
    exit_t=sig[i+1][2] if i+1<M else min(entry+21,T-1)
    for k in range(S):
        sec_month[i,k],sec_month_n[i,k],_,sec_sets[i][k]=basket_ret(entry,exit_t,ind==k)
    bench_month[i],bench_n[i],_,bench_sets[i]=basket_ret(entry,exit_t,main)
labels=[s[0] for s in sig]
# note last month partial if exit beyond data
print(f"MONTHS {labels[0]}..{labels[-1]} bench_n_med={np.median(bench_n):.0f} sec_n_med={np.median(sec_month_n[sec_month_n>0]):.0f} sec_valid_per_month_med={np.median(np.isfinite(sec_month).sum(1)):.0f}")
def picks(w,k,side):
    out=[]
    for i,(mo,t,entry) in enumerate(sig):
        mom,cnt=momentum(t,w)
        valid=np.isfinite(mom)&(cnt>=w-2)&np.isfinite(sec_month[i])&(sec_month_n[i]>=5)
        order=np.argsort(np.where(valid,mom,-np.inf))
        chosen=order[-k:] if side=="top" else np.argsort(np.where(valid,mom,np.inf))[:k]
        out.append(chosen)
    return out
def series(w,k,side):
    pk=picks(w,k,side)
    return np.array([np.nanmean(sec_month[i,pk[i]]) for i in range(M)]),pk
def stats_of(r,cost):
    net=(1+r)*(1-cost)-1; eq=np.cumprod(1+net); peak=np.maximum.accumulate(eq)
    return dict(term=float(eq[-1]),mdd=float((eq/peak-1).min()),mean_m=float(np.mean(net)),win=float(np.mean(net>0)),worst_m=float(net.min()))
def seg(r,cost,a,b):
    idx=[i for i,x in enumerate(labels) if a<=x<=b]
    net=(1+r[idx])*(1-cost)-1; return float(np.prod(1+net))
def yearly(r,cost):
    out={}
    for y in sorted(set(x[:4] for x in labels)):
        idx=[i for i,x in enumerate(labels) if x[:4]==y]
        out[y]=round(float(np.prod(1+((1+r[idx])*(1-cost)-1))),4)
    return out
configs={}
for side in ["top","bottom"]:
    for w,k in [(20,3),(10,3),(60,3),(20,1),(20,5)]:
        r,pk=series(w,k,side); configs[f"{side}{k}_mom{w}"]=(r,pk)
def turnover(pk):
    out=[]; prev={}
    for i in range(M):
        cur={}
        for k in pk[i]:
            w=1.0/len(pk[i])
            for j in sec_sets[i][k]: cur[j]=cur.get(j,0)+w/max(len(sec_sets[i][k]),1)
        out.append(1.0-sum(min(cur.get(j,0),prev.get(j,0)) for j in set(cur)|set(prev)) if prev else 1.0)
        prev=cur
    return np.array(out)
def bench_turnover():
    out=[]; prev=set()
    for i in range(M):
        cur=bench_sets[i]
        out.append(1.0-len(cur&prev)/max(len(cur),1) if prev else 1.0); prev=cur
    return np.array(out)
for nm in ["top3_mom20","bottom3_mom20"]:
    to=turnover(configs[nm][1]); r=configs[nm][0]
    print(f"TURNOVER {nm} mean={to.mean():.4f} med={np.median(to):.4f} term_cost0.5_turnover_adj={np.prod((1+r)*(1-0.005*to)):.4f} term_gross={np.prod(1+r):.4f}")
bto=bench_turnover(); print(f"TURNOVER bench mean={bto.mean():.4f} term_cost0.5_turnover_adj={np.prod((1+bench_month)*(1-0.005*bto)):.4f} term_gross={np.prod(1+bench_month):.4f}")
print("TRIALS configs=10 (top/bottom x mom10/20/60 k3 + mom20 k1/k5) + rolling grid 9/yr; random control 500 seeds")
results={}
for name,(r,pk) in configs.items():
    results[name]={f"cost{c}":stats_of(r,c) for c in (0.0025,0.005,0.01)}
    results[name]["seg21_23_0.5"]=seg(r,0.005,"2021-01","2023-12"); results[name]["seg24_26_0.5"]=seg(r,0.005,"2024-01","2026-12")
    results[name]["yearly_0.5"]=yearly(r,0.005)
    print(name,json.dumps(results[name],ensure_ascii=False))
bench={f"cost{c}":stats_of(bench_month,c) for c in (0.0025,0.005,0.01)}
bench["seg21_23_0.5"]=seg(bench_month,0.005,"2021-01","2023-12"); bench["seg24_26_0.5"]=seg(bench_month,0.005,"2024-01","2026-12"); bench["yearly_0.5"]=yearly(bench_month,0.005)
print("BENCH_main_EW",json.dumps(bench))
# random 3 sectors
rng=np.random.default_rng(0); rand_terms=[]; rand_monthly=[]
for s_ in range(500):
    rr=[]
    for i in range(M):
        valid=np.where(np.isfinite(sec_month[i])&(sec_month_n[i]>=5))[0]
        ch=rng.choice(valid,3,replace=False); rr.append(np.mean(sec_month[i,ch]))
    rr=np.array(rr); rand_monthly.append(rr); rand_terms.append(np.prod(1+((1+rr)*0.995-1)))
rand_terms=np.array(rand_terms); rand_med=np.median(np.array(rand_monthly),axis=0)
print(f"RANDOM3 cost0.5 term p10={np.percentile(rand_terms,10):.4f} med={np.median(rand_terms):.4f} p90={np.percentile(rand_terms,90):.4f}")
# monthly t vs bench and vs random-median (months are non-overlapping; weekly t below for primary)
for name in ["top3_mom20","bottom3_mom20"]:
    r=configs[name][0]
    for nm,base in [("bench",bench_month),("randmed",rand_med)]:
        diff=r-base; tt=stats.ttest_1samp(diff,0)
        print(f"T_MONTHLY {name} vs {nm}: mean_diff={diff.mean():.5f} t={tt.statistic:.3f} p={tt.pvalue:.4f} n={M}")
    # concentration + breakeven
    net=(1+r)*0.995-1; logr=np.log1p(net); top3=np.argsort(-logr)[:3]
    print(f"CONC {name} top3months={[(labels[i],round(float(net[i]),4)) for i in top3]} share_log={logr[top3].sum()/logr.sum() if logr.sum()!=0 else float('nan'):.4f} ex_top3_term={np.exp(logr.sum()-logr[top3].sum()):.4f} pos_months={int((net>0).sum())}/{M}")
    for c in [0,0.0025,0.005,0.01,0.015,0.02,0.03]:
        print(f"BREAKEVEN {name} cost={c} term={np.prod(1+((1+r)*(1-c)-1)):.4f}")
# daily marking for weekly t (primary top3/bottom3/bench): sector daily EW, effective entry day
def daily_series(pk):
    out=np.zeros(T)
    for i,(mo,t,entry) in enumerate(sig):
        exit_t=sig[i+1][2] if i+1<M else min(entry+21,T-1)
        seg=np.nanmean(sec_ret[entry:exit_t,pk[i]],axis=1) if pk is not None else None
        out[entry:exit_t]=np.where(np.isfinite(seg),seg,0)
    return out
bench_daily=np.zeros(T)
for tt in range(T):
    m=elig[tt]; bench_daily[tt]=Rc[tt,m].mean() if m.any() else 0
def weekly(rdaily):
    # ISO week sums of log returns within window
    s0=sig[0][2]; e0=sig[-1][2]+21
    df=pd.DataFrame({"day":days[s0:e0],"lr":np.log1p(np.clip(rdaily[s0:e0],-0.5,0.5))})
    df["wk"]=pd.to_datetime(df.day).dt.strftime("%G-%V")
    return df.groupby("wk").lr.sum()
bw=weekly(bench_daily)
for name in ["top3_mom20","bottom3_mom20"]:
    wk=weekly(daily_series(configs[name][1])); diff=(wk-bw).dropna()
    tt=stats.ttest_1samp(diff,0)
    print(f"T_WEEKLY {name} vs bench(daily-mark approx): n_weeks={len(diff)} mean_wk_excess={diff.mean():.5f} t={tt.statistic:.3f} p={tt.pvalue:.4f}")
# rolling OOS: choose (w,k) top-side by prior 3y term at 0.5%, test next year
grid=[(w,k) for w in (10,20,60) for k in (1,3,5)]
grid_series={g:series(g[0],g[1],"top")[0] for g in grid}
oos=[]
for y in [2024,2025,2026]:
    tr=[i for i,x in enumerate(labels) if f"{y-3}-01"<=x<=f"{y-1}-12"]
    te=[i for i,x in enumerate(labels) if x[:4]==str(y)]
    if not te: continue
    scored={g:float(np.prod((1+grid_series[g][tr])*0.995)) for g in grid}
    best=max(scored,key=scored.get)
    oos.append((y,best,scored[best],float(np.prod((1+grid_series[best][te])*0.995)),float(np.prod((1+configs['top3_mom20'][0][te])*0.995))))
    print(f"ROLLING_OOS year={y} chosen={best} train_term={scored[best]:.4f} test_term={oos[-1][3]:.4f} fixed_top3mom20_test={oos[-1][4]:.4f} n_test_months={len(te)}")
print(f"ROLLING_OOS cum chosen={np.prod([x[3] for x in oos]):.4f} cum_fixed={np.prod([x[4] for x in oos]):.4f}")
# funnel + picks table
print(f"FUNNEL panel_stocks={N} main={int(main.sum())} main_with_sina_industry={int(((ind>=0)&main).sum())} sectors={S} months={M} sector_month_cells_valid={int(np.isfinite(sec_month).sum())}/{M*S}")
pk=configs["top3_mom20"][1]; pkb=configs["bottom3_mom20"][1]
rows=[]
for i,(mo,t,entry) in enumerate(sig):
    mom,_=momentum(t,20)
    rows.append(dict(month=mo,signal=days[t],entry=days[entry],top3="|".join(sectors[k] for k in pk[i]),top3_mom="|".join(f"{mom[k]:.4f}" for k in pk[i]),top3_ret=round(float(configs['top3_mom20'][0][i]),5),bottom3="|".join(sectors[k] for k in pkb[i]),bottom3_ret=round(float(configs['bottom3_mom20'][0][i]),5),bench_ret=round(float(bench_month[i]),5)))
pd.DataFrame(rows).to_csv(f"{OUT}/monthly.csv",index=False)
json.dump({"results":results,"bench":bench,"random3_term_p10_med_p90":[float(np.percentile(rand_terms,10)),float(np.median(rand_terms)),float(np.percentile(rand_terms,90))],"rolling_oos":[[y,str(b),tr,te,fx] for y,b,tr,te,fx in oos]},open(f"{OUT}/results.json","w"),ensure_ascii=False,indent=1)
print("WROTE monthly.csv results.json")
