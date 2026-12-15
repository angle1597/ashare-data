#!/usr/bin/env python3
"""4546 62滚动样本外:按年扩窗重估 vs 冻结规则(只审计不采纳).
预注册(运行前固定): 参数网格 pr> {0.5,0.6,0.7} x pa<= {0.1,0.2,0.3} x po<= {0.1,0.2,0.3}=27组,
冻结(0.6,0.2,0.2)在网格内; 折=test 2022..2026, train=2021..test-1扩窗;
选优=train期全候选腿均值(入t收盘出t+10收盘跌停/停牌顺延,扣0.5%,exit>train_end purge剔除);
test年8槽30种子NAV重置、年末强制平仓(两标签同口径),成本0.25/0.5/1%.
其余冻结: 主板/点时isST/含退市/价>=3/上市>=120/bad60=0/爆发日raw>20弃权/封涨停不入.
重估参数不采纳、不改冻结,formal_pass=0. 复跑: python3 run.py > output.txt
"""
import pathlib, datetime, warnings
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
W=pathlib.Path.home()/"workspace"
d=np.load(W/"18w-work/data/cache_full5_v2.npz",allow_pickle=True)
bs=np.load(W/"18w-work/bs_aligned_v2.npz",allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} K=8 seeds=30 costs=0.25/0.5/1% rolling_oos audit_only_no_adoption")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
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
assert days[t23]=='2023-12-29'
print(f"WINDOW {days[s]}..{days[e]} days={L_} seg_split={days[t23]} universe=mainboard PIT_isST<0.5 incl_delisted_in_panel")

# benchmark fixed (price>=3) as control, canonical 4533
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=(main[None,:]&valid[:-1]&(ISST[:-1]<0.5)&(Cf[:-1]>=3)&valid[1:])
cnt_b=elig_b.sum(1); r_b=np.where(cnt_b>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt_b,1),0.0)
months={}
for t in range(s,e):
    idx=np.where(elig_b[t])[0]; nxt=np.where(elig_b[t+1])[0]
    w=np.zeros(N); w[idx]=(1/len(idx))*(1+R[t,idx])/(1+r_b[t]); tgt=np.zeros(N); tgt[nxt]=1/len(nxt)
    months[days[t][:7]]=months.get(days[t][:7],0.0)+0.5*np.abs(w-tgt).sum()
def bench_nav(rate):
    nav=np.zeros(L_); eq=1.0
    for k,t in enumerate(range(s,e+1)):
        eq*=(1+r_b[t])
        if t==e or days[t+1][:7]!=days[t][:7]: eq*=(1-rate*months.get(days[t][:7],0.0))
        nav[k]=eq
    return nav
COSTS=(0.0025,0.005,0.01); K=8
bench={r:bench_nav(r) for r in (0.0,)+COSTS}
for rate in (0.0,)+COSTS:
    b=bench[rate]; print(f"BENCH rate={rate:.4f} term={b[-1]:.4f} dd={np.min(b/np.maximum.accumulate(b)-1):.4f} seg1={b[t23-s]:.4f} seg2={b[-1]/b[t23-s]:.4f}")
assert abs(bench[0.0][-1]-1.3380)<5e-5 and abs(bench[0.005][-1]-1.2434)<5e-5
print(f"REPLICA_OK bench gross={bench[0.0][-1]:.4f} cost05={bench[0.005][-1]:.4f}")

wk_endk=[]; seen={}
for k,t in enumerate(range(s,e+1)):
    key=datetime.date.fromisoformat(days[t]).isocalendar()[:2]
    if key not in seen: seen[key]=len(wk_endk); wk_endk.append(k)
    else: wk_endk[seen[key]]=k
wk_endk=np.array(wk_endk); wk_yr=np.array([int(days[s+k][:4]) for k in wk_endk[1:]])
def weekly_log(nav): return np.diff(np.log(nav[wk_endk]))
def ols(y,x):
    n=len(y); X=np.column_stack([np.ones(n),x]); coef,_,_,_=np.linalg.lstsq(X,y,rcond=None)
    resid=y-X@coef; s2=float(resid@resid/(n-2)); cov=s2*np.linalg.inv(X.T@X); se=np.sqrt(np.diag(cov))
    return float(coef[0]*52),float(coef[0]/se[0])
def tstat(v): return float(v.mean()/(v.std(ddof=1)/np.sqrt(len(v))))
bench_wk={r:weekly_log(b) for r,b in bench.items()}
print(f"WEEKS n_ret={len(wk_endk)-1} seg1={int((wk_yr<=2023).sum())} seg2={int((wk_yr>=2024).sum())}")


luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
elig=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        ii=np.where(elig[t])[0]
        if len(ii)<300: continue
        o=np.argsort(np.argsort(x[t,ii])); Pp[t,ii]=(o+0.5)/len(ii)
    return Pp
pr,pa,po=pct(r20),pct(amt20),pct(off60)
def build_cv(pr_thr,pa_thr,po_thr):
    mask=elig&(pr>pr_thr)&(pa<=pa_thr)&(po<=po_thr)
    cv={}; burst=0
    for t in range(s,e):
        raw=int(mask[t-1].sum())
        if raw>20: burst+=1; continue
        ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
        if len(ii): cv[t]=ii
    return cv,burst,int(mask[s-1:e].sum())
def run_window(cv,seed,cost,a,b):
    rng=np.random.default_rng(seed); cap=np.full(K,1.0/K)
    hold_i=np.full(K,-1); ent_f=np.ones(K); exd=np.zeros(K,int)
    eq=np.zeros(b-a+1); legs=0; defer=0
    for t in range(a,b+1):
        for j in range(K):
            if hold_i[j]>=0 and t>=exd[j]:
                if (traded[t,hold_i[j]] and not dnS[t,hold_i[j]]) or t==b:
                    cap[j]*=float(P[t,hold_i[j]]/ent_f[j]-cost); legs+=1; hold_i[j]=-1
                else: defer+=1
        if t<b and t in cv:
            free=[j for j in range(K) if hold_i[j]<0]; held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick): hold_i[j]=int(i); exd[j]=t+10; ent_f[j]=P[t,i]
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/ent_f[j]
        eq[t-a]=v.sum()
    return eq,legs,defer
def leg_mean(cv,a,b):
    # all-candidate basket, entry t in [a,b], exit t+10 defer dn/susp, purge exit>b excluded; cost 0.5%
    vals=[]
    for t,ii in cv.items():
        if t<a or t>b: continue
        for i in ii:
            x=t+10
            while x<=b and not (traded[x,i] and not dnS[x,i]): x+=1
            if x>b: continue
            vals.append(P[x,i]/P[t,i]-1-0.005)
    return (float(np.mean(vals)),len(vals)) if vals else (float('nan'),0)
# frozen replica full window
cv_f,burst_f,raw_f=build_cv(0.6,0.2,0.2)
cand_f=sum(len(v) for v in cv_f.values())
print(f"FUNNEL frozen elig_stockdays={int(elig[s:e+1].sum())} raw_cand={raw_f} burst_days={burst_f} cand_days={len(cv_f)} cand_total={cand_f}")
assert cand_f==6258 and len(cv_f)==1182
rr=[run_window(cv_f,sd,0.005,s,e) for sd in range(30)]
term05=float(np.median([x[0][-1] for x in rr])); assert abs(term05-2.7307)<5e-5,term05
print(f"REPLICA_OK frozen term_med_cost05={term05:.4f} cand=6258/1182 bench_gross={bench[0.0][-1]:.4f} bench_cost05={bench[0.005][-1]:.4f}")
GRID=[(a,b,c) for a in (0.5,0.6,0.7) for b in (0.1,0.2,0.3) for c in (0.1,0.2,0.3)]
print(f"PREREGISTERED grid pr=[0.5,0.6,0.7] pa=[0.1,0.2,0.3] po=[0.1,0.2,0.3] combos={len(GRID)} frozen=(0.6,0.2,0.2) in_grid=1 select=train_allcand_leg_mean_net05 purge_exit>train_end folds=test2022..2026 expanding_train audit_only_no_adoption")
CVS={}
for g in GRID:
    cv,bu,raw=build_cv(*g); CVS[g]=cv
    print(f"FUNNEL grid={g} raw={raw} burst={bu} cand_days={len(cv)} cand_total={sum(len(v) for v in cv.values())}")
years={y:(next(i for i,x in enumerate(days) if x>=f'{y}-01-01'),max(i for i,x in enumerate(days) if x<=f'{y}-12-31')) for y in range(2021,2027)}
years[2021]=(s,years[2021][1]); years[2026]=(years[2026][0],e)
# weekly helper for chained curve: build week-end indices within chained array with year tags
results={}  # (label,cost) -> list yearly median curves, legs
for test_y in range(2022,2027):
    a,b=years[test_y]; tr_a,tr_b=s,years[test_y-1][1]
    scores=[]
    for g in GRID:
        m,n=leg_mean(CVS[g],tr_a,tr_b); scores.append((m,n,g))
    scores_sorted=sorted(scores,reverse=True)
    best=scores_sorted[0]; froz=[x for x in scores if x[2]==(0.6,0.2,0.2)][0]
    rank=1+[x[2] for x in scores_sorted].index((0.6,0.2,0.2))
    print(f"FOLD test={test_y} train={days[tr_a]}..{days[tr_b]} chosen={best[2]} train_leg_mean05={best[0]:.4f} train_legs={best[1]} frozen_train_leg_mean05={froz[0]:.4f} frozen_train_legs={froz[1]} frozen_rank={rank}/27 runner_up={scores_sorted[1][2]}:{scores_sorted[1][0]:.4f}")
    for label,cv in (('frozen',cv_f),('reest',CVS[best[2]])):
        cand_y=sum(len(v) for t,v in cv.items() if a<=t<=b); days_y=sum(1 for t in cv if a<=t<=b)
        for cost in COSTS:
            rr=[run_window(cv,sd,cost,a,b) for sd in range(30)]
            eqs=np.array([x[0] for x in rr]); med=np.median(eqs,axis=0)
            bench_y=bench[cost][b-s]/bench[cost][a-1-s] if a>s else bench[cost][b-s]
            results.setdefault((label,cost),[]).append((test_y,med,float(np.median([x[1] for x in rr]))))
            print(f"YEAR label={label} test={test_y} cost={cost:.4f} term_med={np.median(eqs[:,-1]):.4f} p10={np.percentile(eqs[:,-1],10):.4f} p90={np.percentile(eqs[:,-1],90):.4f} dd_med={np.median([np.min(q/np.maximum.accumulate(q)-1) for q in eqs]):.4f} bench_term={bench_y:.4f} cand={cand_y} cand_days={days_y} legs_med={np.median([x[1] for x in rr]):.0f} defer_med={np.median([x[2] for x in rr]):.0f}")
# chained OOS 2022-2026 + weekly t (week ends within chained, year tag by date)
chain_dates=[]
for y in range(2022,2027):
    a,b=years[y]; chain_dates+=days[a:b+1]
wk=[]; seen={}
for k,dt in enumerate(chain_dates):
    key=datetime.date.fromisoformat(dt).isocalendar()[:2]
    if key not in seen: seen[key]=len(wk); wk.append(k)
    else: wk[seen[key]]=k
wk=np.array(wk); wk_yr_c=np.array([int(chain_dates[k][:4]) for k in wk[1:]])
bench_chain={}
for cost in COSTS:
    parts=[]
    for y in range(2022,2027):
        a,b=years[y]; seg=bench[cost][a-s:b-s+1]/bench[cost][a-1-s]; parts.append(seg)
    # chain multiplicatively
    out=[]; base=1.0
    for seg in parts: out.append(seg*base); base*=seg[-1]
    bench_chain[cost]=np.concatenate(out)
for label in ('frozen','reest'):
    for cost in COSTS:
        out=[]; base=1.0; yterms=[]
        for y,med,legs in results[(label,cost)]:
            out.append(med*base); base*=med[-1]; yterms.append(med[-1])
        nav=np.concatenate(out); yv=np.diff(np.log(nav[wk])); xb=np.diff(np.log(bench_chain[cost][wk]))
        seg1=float(np.prod([t for (yy,_,_),t in zip(results[(label,cost)],yterms) if yy<=2023]))
        seg2=float(np.prod([t for (yy,_,_),t in zip(results[(label,cost)],yterms) if yy>=2024]))
        print(f"CHAIN label={label} cost={cost:.4f} oos2022_2026_term_medcurve={nav[-1]:.4f} dd={np.min(nav/np.maximum.accumulate(nav)-1):.4f} seg2022_23={seg1:.4f} seg2024_26={seg2:.4f} bench_chain={bench_chain[cost][-1]:.4f} weeks={len(yv)} week_t={tstat(yv):.3f} excess_t={tstat(yv-xb):.3f} year_terms_medcurve={','.join(f'{t:.4f}' for t in yterms)}")
print("TRIALS grid_combos=27 x folds=5 selections=135 + frozen_comparator; each test 30seeds x 3costs; train scoring all-candidate legs (not 8-slot) preregistered; no adoption of re-estimated params")
print("NOTE yearly NAV reset, Dec legs force-closed at year-end both labels; 2026 partial to 2026-11-30; train purge exit>train_end; features PIT ranks within elig")
print("formal_pass=0 (rolling-OOS audit only; re-estimated params not adopted, frozen 62 unchanged, paper 0/30; no split-half pass claimed)")
