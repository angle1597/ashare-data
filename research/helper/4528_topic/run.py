#!/usr/bin/env python3
"""4528 62删失种子事前可识别性审计(续4523): 段1及事前特征区分删失4种子与其余26种子的AUC与置换尾部
原4523: 8槽断点<0.25%删失4种子与低分位(底四分位8种子)
的alpha/t/终值/beta/残差波动/腿数/占用/两段构成, 判定左尾是选票运气还是结构.
原4512: 62扩槽x成本交叉审计 8/12/16槽 x 成本0.25/0.5/0.75/1% 12格
终值与alpha t, 判定扩槽是否改变成本断点. 样本内敏感性不采纳, formal_pass=0.
口径: 4507扩槽引擎(K槽等权随机抽取/单槽权重1/K/空槽现金0/其余冻结) +
4509 alpha回归(30种子中位曲线周对数收益302周, OLS对同档成本PIT主板等权基准,
逐种子并列; 两段2021-23/2024-26按周末日归段).
断点: t_alpha=1.96等档间分段线性插值; alpha=0/log终值=0为四点线性外推(标注).
对账assert: 8槽0.5%终值2.7307/alpha t~1.97(4509), 12/16槽0.5%终值2.6968/2.4702(4507).
复跑: python3 run.py > output.txt (只读本地18w-work面板)
"""
import pathlib, datetime, warnings
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} cells=12 (K=8/12/16 x cost 0.25/0.5/0.75/1%; cross audit, no new rule search)")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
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
print(f"WINDOW {days[s]}..{days[e]} days={L_} entry_days={e-s} seg_split={days[t23]} universe=mainboard PIT_isST<0.5 incl_delisted_in_panel")
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
yr_end={yr:max(i for i,x in enumerate(days) if x<=f'{yr}-12-31') for yr in range(2021,2026)}
yr_end[2026]=e

# ---------- PIT equal-weight benchmark (4509 canonical) ----------
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=(main[None,:]&valid[:-1]&(ISST[:-1]<0.5)&(Cf[:-1]>=3)&valid[1:])
cnt_b=elig_b.sum(1)
r_b=np.where(cnt_b>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt_b,1),0.0)
print(f"BENCH_FUNNEL elig_stockdays={int(elig_b[s:e+1].sum())} per_day_mean={cnt_b[s:e+1].mean():.1f} min={int(cnt_b[s:e+1].min())} max={int(cnt_b[s:e+1].max())}")
months={}
for t in range(s,e):
    idx=np.where(elig_b[t])[0]; nxt=np.where(elig_b[t+1])[0]
    w=np.zeros(N); w[idx]=(1/len(idx))*(1+R[t,idx])/(1+r_b[t]); tgt=np.zeros(N); tgt[nxt]=1/len(nxt)
    months[days[t][:7]]=months.get(days[t][:7],0.0)+0.5*np.abs(w-tgt).sum()
print(f"BENCH_TURNOVER total_oneway={sum(months.values()):.4f} months={len(months)} method=monthly_oneway_4473")
def bench_nav(rate):
    nav=np.zeros(L_); eq=1.0
    for k,t in enumerate(range(s,e+1)):
        eq*=(1+r_b[t])
        if t==e or days[t+1][:7]!=days[t][:7]: eq*=(1-rate*months.get(days[t][:7],0.0))
        nav[k]=eq
    return nav
COSTS=(0.0025,0.005,0.0075,0.01); KS=(8,12,16)
bench={r:bench_nav(r) for r in (0.0,)+COSTS}
for rate in (0.0,)+COSTS:
    b=bench[rate]
    print(f"BENCH rate={rate:.4f} term={b[-1]:.4f} dd={np.min(b/np.maximum.accumulate(b)-1):.4f} seg1={b[t23-s]:.4f} seg2={b[-1]/b[t23-s]:.4f}")
assert abs(bench[0.0][-1]-1.3380)<0.00005 and abs(bench[0.005][-1]-1.2434)<0.00005
print(f"REPLICA_OK bench gross={bench[0.0][-1]:.4f} cost05={bench[0.005][-1]:.4f}")

# ---------- 62 frozen candidate pool + K-slot engine (4507) ----------
def pct_mats(price_floor=3.0):
    elig=main&traded&(nhist>=120)&(Cf>=price_floor)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
    def pct(x):
        Pp=np.full_like(x,np.nan)
        for t in range(T):
            ii=np.where(elig[t])[0]
            if len(ii)<300: continue
            o=np.argsort(np.argsort(x[t,ii])); Pp[t,ii]=(o+0.5)/len(ii)
        return Pp
    return elig,pct(r20),pct(amt20),pct(off60)
elig,pr,pa,po=pct_mats()
mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
cv={}
for t in range(s,e):
    if int(mask[t-1].sum())>20: continue
    ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
    if len(ii): cv[t]=ii
cand_total=sum(len(v) for v in cv.values())
print(f"CAND62 total={cand_total} cand_days={len(cv)} cand_per_day_mean={np.mean([len(v) for v in cv.values()]):.2f}")
assert cand_total==6258 and len(cv)==1182
def run62(seed,cost,K):
    w0=1.0/K; rng=np.random.default_rng(seed)
    cap=np.full(K,w0); hold_i=np.full(K,-1); ent_f=np.ones(K); exd=np.zeros(K,int)
    eq=np.zeros(L_); legs=0; legs1=0; occ=np.zeros(L_)
    for t in range(s,e+1):
        for j in range(K):
            if hold_i[j]>=0 and t>=exd[j] and ((traded[t,hold_i[j]] and not dnS[t,hold_i[j]]) or t==e):
                cap[j]*=float(P[t,hold_i[j]]/ent_f[j]-cost); legs+=1; legs1+=int(t<=t23); hold_i[j]=-1
        if t<e and t in cv:
            free=[j for j in range(K) if hold_i[j]<0]
            held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold_i[j]=int(i); exd[j]=t+10; ent_f[j]=P[t,i]
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/ent_f[j]
        eq[t-s]=v.sum(); occ[t-s]=float((hold_i>=0).sum())
    return eq,legs,occ,legs1

# ---------- weekly + OLS (4509) ----------
wk_keys=[]; wk_endk=[]; seen={}
for k,t in enumerate(range(s,e+1)):
    key=datetime.date.fromisoformat(days[t]).isocalendar()[:2]
    if key not in seen:
        seen[key]=len(wk_keys); wk_keys.append(key); wk_endk.append(k)
    else:
        wk_endk[seen[key]]=k
wk_endk=np.array(wk_endk); wk_end_dates=[days[s+k] for k in wk_endk]
wk_yr=np.array([int(x[:4]) for x in wk_end_dates[1:]])
print(f"WEEKS n_nav={len(wk_endk)} n_ret={len(wk_endk)-1} first_end={wk_end_dates[0]} last_end={wk_end_dates[-1]} "
      f"per_year="+" ".join(f"y{yr}:{int((wk_yr==yr).sum())}" for yr in range(2021,2027)))
def weekly_log(nav): return np.diff(np.log(nav[wk_endk]))
def ols(y,x):
    y=np.asarray(y,float); x=np.asarray(x,float); n=len(y)
    X=np.column_stack([np.ones(n),x]); coef,_,_,_=np.linalg.lstsq(X,y,rcond=None)
    resid=y-X@coef; s2=float(resid@resid/(n-2)); cov=s2*np.linalg.inv(X.T@X); se=np.sqrt(np.diag(cov))
    corr=float(np.corrcoef(x,y)[0,1])
    return dict(n=n,alpha=float(coef[0]),beta=float(coef[1]),corr=corr,r2=corr**2,
                t_alpha=float(coef[0]/se[0]),t_beta=float(coef[1]/se[1]),
                ymean=float(y.mean()),xmean=float(x.mean()),resid_vol=float(np.sqrt(s2)))
bench_wk={r:weekly_log(b) for r,b in bench.items()}

rows={}  # (K,cost) -> row
for K in KS:
    for cost in COSTS:
        rr=[run62(sd,cost,K) for sd in range(30)]
        eqs=np.array([x[0] for x in rr]); legs=[x[1] for x in rr]; legs1=[x[3] for x in rr]
        med=np.median(eqs,axis=0); y=weekly_log(med); x=bench_wk[cost]
        r=ols(y,x); r1=ols(y[wk_yr<=2023],x[wk_yr<=2023]); r2=ols(y[wk_yr>=2024],x[wk_yr>=2024])
        dd=float(np.median([np.min(q/np.maximum.accumulate(q)-1) for q in eqs]))
        seg1=float(np.median(eqs[:,t23-s])); seg2=float(np.median(eqs[:,-1]/eqs[:,t23-s]))
        yrf={}; prev=np.ones(30)
        for yr in range(2021,2027):
            cur=eqs[:,yr_end[yr]-s]; yrf[yr]=float(np.median(cur/prev)); prev=cur
        seed_r=[ols(weekly_log(q),x) for q in eqs]
        sa=np.array([q['alpha']*52 for q in seed_r]); st=np.array([q['t_alpha'] for q in seed_r])
        seed_r1=[ols(weekly_log(q)[wk_yr<=2023],x[wk_yr<=2023]) for q in eqs]
        seed_r2=[ols(weekly_log(q)[wk_yr>=2024],x[wk_yr>=2024]) for q in eqs]
        seed_yr=np.array([[q[yr_end[yr]-s]/(q[yr_end[yr-1]-s] if yr>2021 else 1.0) for yr in range(2021,2027)] for q in eqs])
        occ_rate=float(np.median([x_[2].mean()/K for x_ in rr]))
        row=dict(K=K,cost=cost,term=float(np.median(eqs[:,-1])),p10=float(np.percentile(eqs[:,-1],10)),
                 p90=float(np.percentile(eqs[:,-1],90)),dd=dd,seg1=seg1,seg2=seg2,yrf=yrf,
                 week_t=tstat(y),excess_t=tstat(y-x),legs_med=float(np.median(legs)),
                 occ_rate=occ_rate,r=r,r1=r1,r2=r2,
                 seed_alpha_med=float(np.median(sa)),seed_t_med=float(np.median(st)),
                 seed_t_gt196=float((st>1.96).mean()),seed_t=st,seed_alpha=sa,
                 seed_term=eqs[:,-1].copy(),seed_dd=np.array([np.min(q/np.maximum.accumulate(q)-1) for q in eqs]),
                 seed_seg1=eqs[:,t23-s].copy(),seed_seg2=(eqs[:,-1]/eqs[:,t23-s]).copy(),
                 seed_beta=np.array([q['beta'] for q in seed_r]),seed_resid=np.array([q['resid_vol'] for q in seed_r]),
                 seed_legs=np.array(legs,float),seed_occ=np.array([x_[2].mean()/K for x_ in rr]),
                 seed_alpha1=np.array([q['alpha']*52 for q in seed_r1]),seed_t1=np.array([q['t_alpha'] for q in seed_r1]),
                 seed_alpha2=np.array([q['alpha']*52 for q in seed_r2]),seed_t2=np.array([q['t_alpha'] for q in seed_r2]),
                 seed_beta1=np.array([q['beta'] for q in seed_r1]),seed_resid1=np.array([q['resid_vol'] for q in seed_r1]),
                 seed_occ1=np.array([x_[2][:t23-s+1].mean()/K for x_ in rr]),seed_legs1=np.array(legs1,float),
                 seed_yr=seed_yr)
        rows[(K,cost)]=row
        print(f"CELL K={K} cost={cost:.4f} term={row['term']:.4f} p10={row['p10']:.4f} p90={row['p90']:.4f} dd_med={dd:.4f} "
              f"seg1={seg1:.4f} seg2={seg2:.4f} week_t={row['week_t']:.3f} excess_t={row['excess_t']:.3f} "
              f"legs_med={row['legs_med']:.0f} occ_rate_med={occ_rate:.4f} "
              +" ".join(f"y{yr}={yrf[yr]:.4f}" for yr in range(2021,2027)))
        print(f"REG K={K} cost={cost:.4f} FULL n={r['n']} alpha_ann52={r['alpha']*52:.4f} t_alpha={r['t_alpha']:.2f} "
              f"beta={r['beta']:.4f} corr={r['corr']:.4f} R2={r['r2']:.4f} resid_vol_wk={r['resid_vol']:.4f} "
              f"SEG1 alpha_ann52={r1['alpha']*52:.4f} t_alpha={r1['t_alpha']:.2f} beta={r1['beta']:.4f} "
              f"SEG2 alpha_ann52={r2['alpha']*52:.4f} t_alpha={r2['t_alpha']:.2f} beta={r2['beta']:.4f} "
              f"seed_alpha_med={row['seed_alpha_med']:.4f} seed_t_med={row['seed_t_med']:.2f} frac_seeds_t_gt1.96={row['seed_t_gt196']:.3f}")

# ---------- replica vs 4507/4509 ----------
r8=rows[(8,0.005)]
assert abs(r8['term']-2.7307)<0.00005 and abs(r8['r']['t_alpha']-1.97)<0.015 and abs(r8['r']['alpha']*52-0.1444)<0.00015
assert abs(rows[(12,0.005)]['term']-2.6968)<0.00005 and abs(rows[(16,0.005)]['term']-2.4702)<0.00005
assert abs(rows[(12,0.0025)]['term']-3.4749)<0.00005 and abs(rows[(12,0.01)]['term']-1.6280)<0.00005
assert abs(rows[(16,0.0025)]['term']-3.0992)<0.00005 and abs(rows[(16,0.01)]['term']-1.5782)<0.00005
assert abs(rows[(8,0.0025)]['term']-3.5975)<0.00005 and abs(rows[(8,0.0075)]['term']-2.0724)<0.00005 and abs(rows[(8,0.01)]['term']-1.5725)<0.00005
print(f"REPLICA_OK K8 cost05 term={r8['term']:.4f} alpha_ann={r8['r']['alpha']*52:.4f} t_alpha={r8['r']['t_alpha']:.2f} (4509) | "
      f"K12 cost05 term={rows[(12,0.005)]['term']:.4f} K16 cost05 term={rows[(16,0.005)]['term']:.4f} (4507)")

# ---------- cross table + breakpoints per K ----------
cs=np.array(COSTS)
print("CROSS term_rows_K_cols_cost025_05_075_10: "+" | ".join(
    f"K{K}="+" ".join(f"{rows[(K,c)]['term']:.4f}" for c in COSTS) for K in KS))
print("CROSS t_alpha_rows_K_cols_cost025_05_075_10: "+" | ".join(
    f"K{K}="+" ".join(f"{rows[(K,c)]['r']['t_alpha']:.2f}" for c in COSTS) for K in KS))
print("CROSS alpha_ann_rows_K_cols_cost025_05_075_10: "+" | ".join(
    f"K{K}="+" ".join(f"{rows[(K,c)]['r']['alpha']*52:.4f}" for c in COSTS) for K in KS))
print("CROSS beta_rows_K_cols_cost025_05_075_10: "+" | ".join(
    f"K{K}="+" ".join(f"{rows[(K,c)]['r']['beta']:.4f}" for c in COSTS) for K in KS))
for c in COSTS:
    print(f"RATIO cost={c:.4f} term_K12_over_K8={rows[(12,c)]['term']/rows[(8,c)]['term']:.4f} "
          f"term_K16_over_K8={rows[(16,c)]['term']/rows[(8,c)]['term']:.4f} "
          f"t_alpha_K12_minus_K8={rows[(12,c)]['r']['t_alpha']-rows[(8,c)]['r']['t_alpha']:+.3f} "
          f"t_alpha_K16_minus_K8={rows[(16,c)]['r']['t_alpha']-rows[(8,c)]['r']['t_alpha']:+.3f}")
def interp_cost(v,target):
    for i in range(3):
        if (v[i]-target)*(v[i+1]-target)<=0 and v[i]!=v[i+1]:
            return float(cs[i]+(target-v[i])*(cs[i+1]-cs[i])/(v[i+1]-v[i]))
    return float('nan')
bp={}
for K in KS:
    series=dict(alpha_ann=np.array([rows[(K,c)]['r']['alpha']*52 for c in COSTS]),
                t_alpha=np.array([rows[(K,c)]['r']['t_alpha'] for c in COSTS]),
                beta=np.array([rows[(K,c)]['r']['beta'] for c in COSTS]),
                week_t=np.array([rows[(K,c)]['week_t'] for c in COSTS]),
                excess_t=np.array([rows[(K,c)]['excess_t'] for c in COSTS]),
                log_term=np.log([rows[(K,c)]['term'] for c in COSTS]),
                alpha_seg1=np.array([rows[(K,c)]['r1']['alpha']*52 for c in COSTS]),
                alpha_seg2=np.array([rows[(K,c)]['r2']['alpha']*52 for c in COSTS]),
                t_seg1=np.array([rows[(K,c)]['r1']['t_alpha'] for c in COSTS]),
                t_seg2=np.array([rows[(K,c)]['r2']['t_alpha'] for c in COSTS]))
    for name in ('alpha_ann','t_alpha','week_t','log_term'):
        v=series[name]
        print(f"DECAY K={K} {name} per_+0.25pp_cost_steps="+" ".join(f"{v[i+1]-v[i]:+.4f}" for i in range(3))+
              f" total_0.25_to_1.0={v[-1]-v[0]:+.4f}")
    bp[K]={}
    for name,target in [('t_alpha',1.96),('t_alpha',1.0),('week_t',1.96),('week_t',1.0),('excess_t',1.96),('excess_t',1.0)]:
        c=interp_cost(series[name],target); bp[K][(name,target)]=c
        print(f"BREAKPOINT K={K} {name}={target} interp_cost={c:.4f} ({c*100:.3f}% round-trip) [piecewise-linear between tiers, descriptive]")
    for name in ('alpha_ann','alpha_seg1','alpha_seg2','log_term'):
        v=series[name]; A=np.column_stack([np.ones(4),cs]); coef,_,_,_=np.linalg.lstsq(A,v,rcond=None)
        c0=-coef[0]/coef[1]; bp[K][(name,0.0)]=c0
        print(f"EXTRAP K={K} {name}=0 linear4pt cost={c0:.4f} ({c0*100:.3f}%) slope_per_1pp_cost={coef[1]*0.01:+.4f} "
              f"[EXTRAPOLATION beyond 1% tier, not simulated, descriptive only]")
    slope=(series['alpha_ann'][-1]-series['alpha_ann'][0])/(cs[-1]-cs[0])
    print(f"SENS K={K} alpha_ann slope_per_+0.1pp_roundtrip={slope*0.001:+.4f} beta_range={series['beta'].max():.4f}..{series['beta'].min():.4f} "
          f"legs_med={rows[(K,0.005)]['legs_med']:.0f} occ_rate_med={rows[(K,0.005)]['occ_rate']:.4f}")
for name,target in [('t_alpha',1.96),('week_t',1.96),('alpha_ann',0.0),('log_term',0.0)]:
    print(f"BP_SHIFT {name}={target} K8={bp[8][(name,target)]*100:.3f}% K12={bp[12][(name,target)]*100:.3f}% K16={bp[16][(name,target)]*100:.3f}% "
          f"K12_minus_K8_pp={(bp[12][(name,target)]-bp[8][(name,target)])*100:+.3f} K16_minus_K8_pp={(bp[16][(name,target)]-bp[8][(name,target)])*100:+.3f}")

# ---------- 4518 per-seed t_alpha=1.96 breakpoint distribution ----------
# same piecewise-linear interp as 4512 median-curve bp, applied per seed to its
# 4-tier t_alpha series (each tier vs same-tier bench). No crossing in
# [0.25%,1%] -> censored: below (t@0.25%<=1.96, bp<0.25%) / above (t@1%>1.96, bp>1%).
assert abs(bp[8][('t_alpha',1.96)]*100-0.505)<0.002 and abs(bp[12][('t_alpha',1.96)]*100-0.638)<0.002 and abs(bp[16][('t_alpha',1.96)]*100-0.632)<0.002
print(f"REPLICA_OK median_curve_bp_t196 K8={bp[8][('t_alpha',1.96)]*100:.3f}% K12={bp[12][('t_alpha',1.96)]*100:.3f}% K16={bp[16][('t_alpha',1.96)]*100:.3f}% (4512 0.505/0.638/0.632) K8_term05={rows[(8,0.005)]['term']:.4f}")
seed_bp={}; seed_cls={}
for K in KS:
    T=np.array([rows[(K,c)]['seed_t'] for c in COSTS])  # 4 x 30
    bps=np.full(30,np.nan); cls=[]
    for j in range(30):
        v=T[:,j]; bps[j]=interp_cost(v,1.96)
        if np.isfinite(bps[j]): cls.append('in')
        elif v[0]<=1.96: cls.append('below')
        elif v[-1]>1.96: cls.append('above')
        else: cls.append('nonmono_nan')
    seed_bp[K]=bps; seed_cls[K]=cls
    fin=bps[np.isfinite(bps)]
    n_below=cls.count('below'); n_above=cls.count('above'); n_nm=cls.count('nonmono_nan')
    # frac bp>0.5%: above-range counts yes, below-range no, finite compare directly
    gt05=int(((bps>0.005)&np.isfinite(bps)).sum())+n_above
    mono=int(sum(1 for j in range(30) if np.all(np.diff(T[:,j])<0)))
    print(f"SEEDBP K={K} n_seeds=30 n_finite={len(fin)} n_below_0.25pct={n_below} n_above_1pct={n_above} n_nonmono_nan={n_nm} monotone_decr_seeds={mono}/30")
    print(f"SEEDBP K={K} bp_pct finite_only median={np.median(fin)*100:.3f} p10={np.percentile(fin,10)*100:.3f} p90={np.percentile(fin,90)*100:.3f} min={fin.min()*100:.3f} max={fin.max()*100:.3f} mean={fin.mean()*100:.3f} sd={fin.std(ddof=1)*100:.3f}")
    bnd=np.where(np.isfinite(bps),bps,np.where(np.array(cls)=='below',0.0025,0.01))
    print(f"SEEDBP K={K} bp_pct censored_at_bounds(below=0.250,above=1.000) median={np.median(bnd)*100:.3f} p10={np.percentile(bnd,10)*100:.3f} p90={np.percentile(bnd,90)*100:.3f} [bound approx, below-seeds true bp<0.250]")
    print(f"SEEDBP K={K} frac_bp_gt_0.5pct={gt05}/30={gt05/30:.3f} (check t@0.5pct>1.96 frac={rows[(K,0.005)]['seed_t_gt196']:.3f}) median_curve_bp_pct={bp[K][('t_alpha',1.96)]*100:.3f}")
    print(f"SEEDBP K={K} bp_pct_list="+" ".join(f"{x*100:.3f}" if np.isfinite(x) else ("<0.250" if c=='below' else ">1.000" if c=='above' else "nan") for x,c in zip(bps,cls)))
    print(f"SEEDBP K={K} t_at_costs_median="+" ".join(f"{np.median(T[i]):.2f}" for i in range(4))+" t_p10="+" ".join(f"{np.percentile(T[i],10):.2f}" for i in range(4))+" t_p90="+" ".join(f"{np.percentile(T[i],90):.2f}" for i in range(4)))
def rank_bp(K,j):
    # order key: below < finite < above; nan nonmono -> None
    c=seed_cls[K][j]
    if c=='below': return (0,0.0)
    if c=='in': return (1,float(seed_bp[K][j]))
    if c=='above': return (2,0.0)
    return None
for K in (12,16):
    gt=lt=eq=ind=0; diffs=[]
    for j in range(30):
        a,b=rank_bp(K,j),rank_bp(8,j)
        if a is None or b is None: ind+=1; continue
        if a>b: gt+=1
        elif a<b: lt+=1
        else: eq+=1
        if np.isfinite(seed_bp[K][j]) and np.isfinite(seed_bp[8][j]):
            diffs.append((seed_bp[K][j]-seed_bp[8][j])*100)
    diffs=np.array(diffs)
    print(f"PAIRED K{K}_vs_K8 same_seed bp_gt={gt}/30={gt/30:.3f} bp_lt={lt}/30={lt/30:.3f} bp_eq={eq} indeterminate={ind} "
          f"finite_pairs={len(diffs)} diff_pp median={np.median(diffs):+.3f} p10={np.percentile(diffs,10):+.3f} p90={np.percentile(diffs,90):+.3f} min={diffs.min():+.3f} max={diffs.max():+.3f} frac_diff_gt0_finite={(diffs>0).mean():.3f}")
# ---------- 4523 left-tail seed composition (K=8 focus) ----------
# Groups pre-defined by bp rank only (censored tied lowest): censored(<0.25%),
# lowQ1=bottom 8 seeds by bp, mid=next 14, topQ4=top 8. No threshold scan.
def bp_bound(K):
    return np.where(np.isfinite(seed_bp[K]),seed_bp[K],np.where(np.array(seed_cls[K])=='below',0.0025,0.01))
b8=bp_bound(8)
order=np.lexsort((np.arange(30),b8))  # censored bound 0.0025 sorts lowest
cens=[j for j in range(30) if seed_cls[8][j]=='below']
groups={'censored':cens,'lowQ1_bottom8':list(order[:8]),'mid14':list(order[8:22]),'topQ4_top8':list(order[22:]),'rest22':list(order[8:])}
print(f"LEFT groups censored_seeds={cens} lowQ1_seeds={list(order[:8])} mid14_seeds={list(order[8:22])} topQ4_seeds={list(order[22:])}")
print("LEFT bp_pct_by_rank="+" ".join(f"s{j}:{'<0.250' if seed_cls[8][j]=='below' else format(seed_bp[8][j]*100,'.3f')}" for j in order))
def med_rng(a,idx):
    v=np.asarray(a,float)[idx]; return f"{np.median(v):.4f}[{v.min():.4f},{v.max():.4f}]"
for cost in COSTS:
    r=rows[(8,cost)]
    for g,idx in groups.items():
        se=r['seed_alpha'][idx]/r['seed_t'][idx]
        print(f"LEFT K=8 cost={cost:.4f} group={g} n={len(idx)} alpha_ann_med={med_rng(r['seed_alpha'],idx)} t_med={med_rng(r['seed_t'],idx)} "
              f"se_alpha_ann_med={np.median(se):.4f} beta_med={med_rng(r['seed_beta'],idx)} resid_vol_wk_med={med_rng(r['seed_resid'],idx)} "
              f"term_med={med_rng(r['seed_term'],idx)} dd_med={med_rng(r['seed_dd'],idx)} legs_med={np.median(r['seed_legs'][idx]):.0f}[{r['seed_legs'][idx].min():.0f},{r['seed_legs'][idx].max():.0f}] "
              f"occ_med={med_rng(r['seed_occ'],idx)}")
r=rows[(8,0.005)]
for g,idx in groups.items():
    print(f"LEFTSEG K=8 cost=0.0050 group={g} n={len(idx)} seg1_term_med={med_rng(r['seed_seg1'],idx)} seg2_term_med={med_rng(r['seed_seg2'],idx)} "
          f"alpha1_med={med_rng(r['seed_alpha1'],idx)} t1_med={med_rng(r['seed_t1'],idx)} alpha2_med={med_rng(r['seed_alpha2'],idx)} t2_med={med_rng(r['seed_t2'],idx)} "
          +" ".join(f"y{yr}_med={np.median(r['seed_yr'][idx,yr-2021]):.4f}" for yr in range(2021,2027)))
# individual censored + lowQ1 seeds at 0.5%
for j in order[:8]:
    print(f"LEFTSEED seed={j} bp={'<0.250' if seed_cls[8][j]=='below' else format(seed_bp[8][j]*100,'.3f')+'%'} "
          f"alpha025={rows[(8,0.0025)]['seed_alpha'][j]:.4f} t025={rows[(8,0.0025)]['seed_t'][j]:.2f} term025={rows[(8,0.0025)]['seed_term'][j]:.4f} "
          f"alpha05={r['seed_alpha'][j]:.4f} t05={r['seed_t'][j]:.2f} term05={r['seed_term'][j]:.4f} alpha10={rows[(8,0.01)]['seed_alpha'][j]:.4f} t10={rows[(8,0.01)]['seed_t'][j]:.2f} term10={rows[(8,0.01)]['seed_term'][j]:.4f} "
          f"beta05={r['seed_beta'][j]:.4f} resid05={r['seed_resid'][j]:.4f} dd05={r['seed_dd'][j]:.4f} legs={r['seed_legs'][j]:.0f} occ={r['seed_occ'][j]:.4f} "
          f"alpha1={r['seed_alpha1'][j]:.4f} t1={r['seed_t1'][j]:.2f} alpha2={r['seed_alpha2'][j]:.4f} t2={r['seed_t2'][j]:.2f}")
# correlations across 30 seeds (bp at censored bound; descriptive, n=30)
def corr(a,b): return float(np.corrcoef(a,b)[0,1])
def spear(a,b):
    ra=np.argsort(np.argsort(a)); rb=np.argsort(np.argsort(b)); return corr(ra,rb)
for name,a in [('alpha05',r['seed_alpha']),('t05',r['seed_t']),('term05',r['seed_term']),('beta05',r['seed_beta']),
               ('resid05',r['seed_resid']),('legs',r['seed_legs']),('occ',r['seed_occ']),('dd05',r['seed_dd']),
               ('alpha1',r['seed_alpha1']),('alpha2',r['seed_alpha2'])]:
    print(f"LEFTCORR bp_bound_vs_{name} pearson={corr(b8,a):+.3f} spearman={spear(b8,a):+.3f} (n=30, censored at 0.250 bound)")
print(f"LEFTCORR alpha05_vs_resid05 pearson={corr(r['seed_alpha'],r['seed_resid']):+.3f} alpha05_vs_beta05={corr(r['seed_alpha'],r['seed_beta']):+.3f} alpha1_vs_alpha2={corr(r['seed_alpha1'],r['seed_alpha2']):+.3f}")
# t-gap decomposition: alpha level vs SE (resid-driven), group medians at 0.5%
for g in ('censored','lowQ1_bottom8','topQ4_top8'):
    idx=groups[g]; se=r['seed_alpha'][idx]/r['seed_t'][idx]
    print(f"LEFTDECOMP group={g} alpha_med={np.median(r['seed_alpha'][idx]):.4f} se_med={np.median(se):.4f} t_med={np.median(r['seed_t'][idx]):.2f} resid_med={np.median(r['seed_resid'][idx]):.4f}")
# recovery when slots expand: same seed indices at K=12/16 (rng-aligned, different picks)
for K in (8,12,16):
    rk=rows[(K,0.005)]; bk=bp_bound(K)
    for g in ('censored','lowQ1_bottom8'):
        idx=groups[g]
        ranks=[int((bk<bk[j]).sum())+1 for j in idx]
        print(f"LEFTRECOVER K={K} group={g} bp_pct_med={np.median(bk[idx])*100:.3f} bp_list="+" ".join(f"{bk[j]*100:.3f}" for j in idx)+
              f" rank_in_K={ranks} alpha05_med={np.median(rk['seed_alpha'][idx]):.4f} t05_med={np.median(rk['seed_t'][idx]):.2f} term05_med={np.median(rk['seed_term'][idx]):.4f} "
              f"all30_alpha05_med={np.median(rk['seed_alpha']):.4f} all30_t05_med={np.median(rk['seed_t']):.2f} all30_term05_med={np.median(rk['seed_term']):.4f}")
print("NOTE groups defined by bp rank only (censored tied lowest, bottom8/next14/top8); no threshold scan, no rule change")
print("NOTE seeds differ only by rng pick from same frozen candidate pool; mechanical channels checked = legs/occ/beta/resid_vol; alpha/term gaps beyond those = pick luck by construction")
print("NOTE per-seed bp = 4512 piecewise-linear interp on each seed 4-tier t_alpha (vs same-tier bench); censored below not extrapolated, bound used only for rank/corr")
print("NOTE cost in engine = per-leg round-trip deduction at exit (gross_factor-cost); bench cost = monthly one-way turnover x same rate (matched tiers, approx)")
print("NOTE OLS t descriptive (autocorr/non-normal/in-sample rule, burst-day variant in-sample-inspired); n=30 seeds, group medians noisy")

# ---------- 4528 ex-ante identifiability: AUC + label permutation ----------
# Positive class = censored 4 seeds (bp<0.25%, K=8); negative = other 26.
# AUC = P(feat_pos > feat_neg) + 0.5*P(tie). AUC>0.5: censored higher; AUC<0.5: censored lower.
# Primary features per task: occ/legs/beta/resid (full-period @0.5% cost, 4523 defs; NOT strictly
# ex-ante, contain seg2) + seg1 alpha/t/term (2021-23, @0.5%). Secondary stricter seg1 mechanical:
# beta1/resid1/occ1/legs1. No post-hoc multi-feature combo (none reported).
# Permutation: 20000 label shuffles, fixed rng seed 4528, same shuffles for all features;
# p_two=(1+#{|AUCp-0.5|>=|AUCo-0.5|})/20001, p_dir likewise in observed direction.
# Exact check: enumerate all C(30,4)=27405 label sets. Family-wise: max|AUC-0.5| over primary 7.
import itertools
r=rows[(8,0.005)]
y=np.array([1 if seed_cls[8][j]=='below' else 0 for j in range(30)])
assert y.sum()==4 and list(np.where(y==1)[0])==[0,11,16,17]
feats_primary=[('occ_full',r['seed_occ']),('legs_full',r['seed_legs']),('beta05_full',r['seed_beta']),
               ('resid05_full',r['seed_resid']),('alpha1_seg1',r['seed_alpha1']),('t1_seg1',r['seed_t1']),
               ('term1_seg1',r['seed_seg1'])]
feats_seg1mech=[('beta1_seg1',r['seed_beta1']),('resid1_seg1',r['seed_resid1']),
                ('occ1_seg1',r['seed_occ1']),('legs1_seg1',r['seed_legs1'])]
def auc_of(f,yy):
    pos=f[yy==1]; neg=f[yy==0]
    return float(( (pos[:,None]>neg[None,:]).sum() + 0.5*(pos[:,None]==neg[None,:]).sum() )/(len(pos)*len(neg)))
NPERM=20000; rngp=np.random.default_rng(4528)
perms=np.array([rngp.permutation(30)[:4] for _ in range(NPERM)])  # positive index sets
def perm_aucs(f):
    # AUC for each permuted positive set via ranks (ties averaged)
    order=np.argsort(f); ranks=np.empty(30,float); ranks[order]=np.arange(1,31)
    # average ranks for ties
    sf=f[order]; i=0
    while i<30:
        j=i
        while j+1<30 and sf[j+1]==sf[i]: j+=1
        if j>i: ranks[order[i:j+1]]=ranks[order[i:j+1]].mean()
        i=j+1
    return (ranks[perms].sum(1)-4*5/2)/(4*26)
print(f"AUCSET n_pos_censored=4 seeds={list(np.where(y==1)[0])} n_neg=26 nperm={NPERM} perm_seed=4528 exact_combos=27405")
results={}
for tag,feats in [('PRIMARY',feats_primary),('SEG1MECH',feats_seg1mech)]:
    for name,f in feats:
        f=np.asarray(f,float); a=auc_of(f,y); pa=perm_aucs(f)
        dev=abs(a-0.5)
        p_two=float((1+(np.abs(pa-0.5)>=dev-1e-12).sum())/(NPERM+1))
        p_dir=float((1+(((pa>=a) if a>=0.5 else (pa<=a))).sum())/(NPERM+1))
        # exact enumeration
        ea=np.array([auc_of(f,np.isin(np.arange(30),list(c)).astype(int)) for c in itertools.combinations(range(30),4)])
        p_exact=float((np.abs(ea-0.5)>=dev-1e-12).mean())
        direction='censored_higher' if a>0.5 else ('censored_lower' if a<0.5 else 'equal')
        results[name]=(a,p_two)
        print(f"AUC {tag} feat={name} auc={a:.4f} discr_max_auc_1minus={max(a,1-a):.4f} direction={direction} "
              f"med_pos={np.median(f[y==1]):.4f} med_neg={np.median(f[y==0]):.4f} "
              f"range_pos=[{f[y==1].min():.4f},{f[y==1].max():.4f}] range_neg=[{f[y==0].min():.4f},{f[y==0].max():.4f}] "
              f"p_two_perm={p_two:.4f} p_dir_perm={p_dir:.4f} p_two_exact={p_exact:.4f}")
# family-wise max deviation across primary 7 (same permutations, joint)
pa_all=np.array([perm_aucs(np.asarray(f,float)) for _,f in feats_primary])  # 7 x NPERM
obs_dev=np.array([abs(results[n][0]-0.5) for n,_ in feats_primary])
maxdev_perm=np.abs(pa_all-0.5).max(0)
p_fam=float((1+(maxdev_perm>=obs_dev.max()-1e-12).sum())/(NPERM+1))
best=feats_primary[int(obs_dev.argmax())][0]
print(f"AUCFAMILY primary7 best_feat={best} max_abs_dev={obs_dev.max():.4f} p_familywise_maxdev_perm={p_fam:.4f} "
      f"perm_maxdev_median={np.median(maxdev_perm):.4f} perm_maxdev_p90={np.percentile(maxdev_perm,90):.4f}")
pa_all2=np.array([perm_aucs(np.asarray(f,float)) for _,f in feats_primary+feats_seg1mech])
obs_dev2=np.array([abs(results[n][0]-0.5) for n,_ in feats_primary+feats_seg1mech])
p_fam2=float((1+(np.abs(pa_all2-0.5).max(0)>=obs_dev2.max()-1e-12).sum())/(NPERM+1))
print(f"AUCFAMILY all11 best_feat={(feats_primary+feats_seg1mech)[int(obs_dev2.argmax())][0]} max_abs_dev={obs_dev2.max():.4f} p_familywise_maxdev_perm={p_fam2:.4f}")

# Genuine ex-ante check: seg1 features -> seg2 left tail (bottom-4 by alpha2 / by t2).
# Censored label is full-period, so seg1 alpha/t/term AUC vs censored overlaps the label
# definition; seg1->seg2 has no overlap. Also family-wise for mechanical-only sets.
for lab_name,lab in [('bottom4_alpha2',r['seed_alpha2']),('bottom4_t2',r['seed_t2'])]:
    pos=np.argsort(lab)[:4]; yy=np.zeros(30,int); yy[pos]=1
    print(f"SEG2PRED label={lab_name} pos_seeds={sorted(pos.tolist())} censored_seeds_alpha2_rank_asc={[int((r['seed_alpha2']<r['seed_alpha2'][j]).sum())+1 for j in [0,11,16,17]]} censored_in_bottom4={int(yy[[0,11,16,17]].sum())}/4")
    for name,f in [('alpha1_seg1',r['seed_alpha1']),('t1_seg1',r['seed_t1']),('term1_seg1',r['seed_seg1']),
                   ('occ1_seg1',r['seed_occ1']),('legs1_seg1',r['seed_legs1']),('beta1_seg1',r['seed_beta1']),('resid1_seg1',r['seed_resid1'])]:
        f=np.asarray(f,float); a=auc_of(f,yy); pa=perm_aucs(f); dev=abs(a-0.5)
        p_two=float((1+(np.abs(pa-0.5)>=dev-1e-12).sum())/(NPERM+1))
        print(f"AUC SEG2PRED label={lab_name} feat={name} auc={a:.4f} discr={max(a,1-a):.4f} direction={'pos_higher' if a>0.5 else 'pos_lower'} p_two_perm={p_two:.4f}")
for tag,names in [('mech_full4',['occ_full','legs_full','beta05_full','resid05_full']),
                  ('seg1mech4',['beta1_seg1','resid1_seg1','occ1_seg1','legs1_seg1']),
                  ('mech_all8',['occ_full','legs_full','beta05_full','resid05_full','beta1_seg1','resid1_seg1','occ1_seg1','legs1_seg1'])]:
    fd=dict(feats_primary+feats_seg1mech)
    pa=np.array([perm_aucs(np.asarray(fd[n],float)) for n in names])
    od=np.array([abs(results[n][0]-0.5) for n in names])
    pf=float((1+(np.abs(pa-0.5).max(0)>=od.max()-1e-12).sum())/(NPERM+1))
    print(f"AUCFAMILY {tag} best_feat={names[int(od.argmax())]} max_abs_dev={od.max():.4f} p_familywise_maxdev_perm={pf:.4f}")
print(f"SEG1SEG2 corr alpha1_alpha2={np.corrcoef(r['seed_alpha1'],r['seed_alpha2'])[0,1]:+.3f} t1_t2={np.corrcoef(r['seed_t1'],r['seed_t2'])[0,1]:+.3f} (n=30)")
print("NOTE no multi-feature combo fitted/reported (post-hoc selection avoided); single-feature AUCs only, family-wise max-deviation given for the best-of-set")
print("NOTE occ/legs/beta/resid full-period contain seg2 info (not strictly ex-ante); seg1 features overlap the full-period censored definition (seg1 is part of it), so even seg1 AUC is in-sample overlap, not a true forecast")
print("NOTE n_pos=4: AUC granularity 1/104=0.0096; permutation null sd of AUC approx sqrt((30+1)/(12*4*26))=0.157, so |AUC-0.5| must exceed ~0.31 for two-sided 5%")
print("formal_pass=0 (censored-seed ex-ante identifiability audit only; in-sample sensitivity not adopted, frozen 8-slot unchanged, 62 remains paper-only)")
