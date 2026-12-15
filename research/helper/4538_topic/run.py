#!/usr/bin/env python3
"""4538 62种子段间持续性功效审计(续4533): n=30下可检出相关阈值与段1顶8/底8段2表现差置换分布, 判定无持续性结论的功效边界.
口径: 4528的62引擎原样(K=8冻结/30种子/段分割2023-12-29/周OLS对同档成本
PIT主板等权基准, 段1=2021-23周151/段2=2024-26周151); 段终值=段内复利
(段1=eq@2023-12-29, 段2=终值/段1). 每成本档算段1 vs 段2 的 alpha_ann/t/段终值
跨30种子 Pearson+Spearman复现4533锚点; 功效: n=30临界|r|(解析t/Fisher/实际向量
置换零分布20000次种子4538)+rho网格功效(Fisher/非中心t/二元正态模拟20000次)+
MDE与所需n+TOST等价界; 段1顶8/底8段2均值/中位差+置换分布(20000次)与
二元正态下顶底差功效模拟.
校验: 复现4528的0.5%段间alpha Pearson +0.011.
样本内敏感性不采纳, formal_pass=0, 不改冻结.
复跑: python3 run.py > output.txt (只读本地18w-work面板)
"""
import pathlib, datetime, warnings, math
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
from scipy import stats
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} K=8 frozen seeds=30 costs=0.25/0.5/1% (persistence power audit, no new rule search)")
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
assert days[t23]=='2023-12-29'
print(f"WINDOW {days[s]}..{days[e]} days={L_} entry_days={e-s} seg_split={days[t23]} universe=mainboard PIT_isST<0.5 incl_delisted_in_panel")

# ---------- PIT equal-weight benchmark (4509/4528 canonical) ----------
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
COSTS=(0.0025,0.005,0.01); K=8
bench={r:bench_nav(r) for r in (0.0,)+COSTS}
for rate in (0.0,)+COSTS:
    b=bench[rate]
    print(f"BENCH rate={rate:.4f} term={b[-1]:.4f} dd={np.min(b/np.maximum.accumulate(b)-1):.4f} seg1={b[t23-s]:.4f} seg2={b[-1]/b[t23-s]:.4f}")
assert abs(bench[0.0][-1]-1.3380)<0.00005 and abs(bench[0.005][-1]-1.2434)<0.00005
print(f"REPLICA_OK bench gross={bench[0.0][-1]:.4f} cost05={bench[0.005][-1]:.4f}")

# ---------- 62 frozen candidate pool + 8-slot engine (4507/4528) ----------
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
def run62(seed,cost,K=8):
    w0=1.0/K; rng=np.random.default_rng(seed)
    cap=np.full(K,w0); hold_i=np.full(K,-1); ent_f=np.ones(K); exd=np.zeros(K,int)
    eq=np.zeros(L_); legs=0; occ=np.zeros(L_)
    for t in range(s,e+1):
        for j in range(K):
            if hold_i[j]>=0 and t>=exd[j] and ((traded[t,hold_i[j]] and not dnS[t,hold_i[j]]) or t==e):
                cap[j]*=float(P[t,hold_i[j]]/ent_f[j]-cost); legs+=1; hold_i[j]=-1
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
    return eq,legs,occ

# ---------- weekly + OLS (4509/4528) ----------
wk_keys=[]; wk_endk=[]; seen={}
for k,t in enumerate(range(s,e+1)):
    key=datetime.date.fromisoformat(days[t]).isocalendar()[:2]
    if key not in seen:
        seen[key]=len(wk_keys); wk_keys.append(key); wk_endk.append(k)
    else:
        wk_endk[seen[key]]=k
wk_endk=np.array(wk_endk); wk_end_dates=[days[s+k] for k in wk_endk]
wk_yr=np.array([int(x[:4]) for x in wk_end_dates[1:]])
print(f"WEEKS n_nav={len(wk_endk)} n_ret={len(wk_endk)-1} seg1_weeks={int((wk_yr<=2023).sum())} seg2_weeks={int((wk_yr>=2024).sum())} first_end={wk_end_dates[0]} last_end={wk_end_dates[-1]}")
def weekly_log(nav): return np.diff(np.log(nav[wk_endk]))
def ols(y,x):
    y=np.asarray(y,float); x=np.asarray(x,float); n=len(y)
    X=np.column_stack([np.ones(n),x]); coef,_,_,_=np.linalg.lstsq(X,y,rcond=None)
    resid=y-X@coef; s2=float(resid@resid/(n-2)); cov=s2*np.linalg.inv(X.T@X); se=np.sqrt(np.diag(cov))
    return dict(n=n,alpha=float(coef[0]),beta=float(coef[1]),
                t_alpha=float(coef[0]/se[0]),resid_vol=float(np.sqrt(s2)))
bench_wk={r:weekly_log(b) for r,b in bench.items()}

# ---------- per-seed segment metrics per cost ----------
seg={}  # cost -> dict metric -> (seg1 array30, seg2 array30)
for cost in COSTS:
    rr=[run62(sd,cost) for sd in range(30)]
    eqs=np.array([x[0] for x in rr]); legs=np.array([x[1] for x in rr],float)
    x=bench_wk[cost]
    r1=[ols(weekly_log(q)[wk_yr<=2023],x[wk_yr<=2023]) for q in eqs]
    r2=[ols(weekly_log(q)[wk_yr>=2024],x[wk_yr>=2024]) for q in eqs]
    seg1_term=eqs[:,t23-s].copy(); seg2_term=(eqs[:,-1]/eqs[:,t23-s]).copy()
    seg[cost]=dict(
        alpha_ann=(np.array([q['alpha']*52 for q in r1]),np.array([q['alpha']*52 for q in r2])),
        t_alpha=(np.array([q['t_alpha'] for q in r1]),np.array([q['t_alpha'] for q in r2])),
        seg_term=(seg1_term,seg2_term),
        log_seg_term=(np.log(seg1_term),np.log(seg2_term)),
        term_full=eqs[:,-1].copy(),legs=legs,
        occ=np.array([x_[2].mean()/K for x_ in rr]))
    med=np.median(eqs,axis=0); y=weekly_log(med); rf=ols(y,x)
    def tstat(v): return float(v.mean()/(v.std(ddof=1)/np.sqrt(len(v))))
    yr_end={yr:max(i for i,dd in enumerate(days) if dd<=f'{yr}-12-31') for yr in range(2021,2026)}; yr_end[2026]=e
    yrf={}; prev=np.ones(30)
    for yr in range(2021,2027):
        cur=eqs[:,yr_end[yr]-s]; yrf[yr]=float(np.median(cur/prev)); prev=cur
    print(f"WEEKT cost={cost:.4f} medcurve_week_t={tstat(y):.3f} excess_t_vs_bench={tstat(y-x):.3f} n_weeks={len(y)} "+" ".join(f"y{yr}={yrf[yr]:.4f}" for yr in range(2021,2027)))
    print(f"CELL K=8 cost={cost:.4f} term_med={np.median(eqs[:,-1]):.4f} p10={np.percentile(eqs[:,-1],10):.4f} p90={np.percentile(eqs[:,-1],90):.4f} "
          f"dd_med={np.median([np.min(q/np.maximum.accumulate(q)-1) for q in eqs]):.4f} seg1_term_med={np.median(seg1_term):.4f} seg2_term_med={np.median(seg2_term):.4f} "
          f"medcurve_alpha_ann={rf['alpha']*52:.4f} medcurve_t_alpha={rf['t_alpha']:.2f} legs_med={np.median(legs):.0f}")
    for m in ('alpha_ann','t_alpha','seg_term'):
        a,b=seg[cost][m]
        print(f"SEGMED cost={cost:.4f} metric={m} seg1_med={np.median(a):.4f} seg1_p10p90=[{np.percentile(a,10):.4f},{np.percentile(a,90):.4f}] "
              f"seg2_med={np.median(b):.4f} seg2_p10p90=[{np.percentile(b,10):.4f},{np.percentile(b,90):.4f}]")

# replica asserts vs 4528/4512
assert abs(np.median(seg[0.0025]['term_full'])-3.5975)<0.00005
assert abs(np.median(seg[0.005]['term_full'])-2.7307)<0.00005
assert abs(np.median(seg[0.01]['term_full'])-1.5725)<0.00005
# picks identical across costs (cost does not affect holdings): legs/occ identical
assert np.array_equal(seg[0.0025]['legs'],seg[0.005]['legs']) and np.array_equal(seg[0.005]['legs'],seg[0.01]['legs'])
assert np.allclose(seg[0.0025]['occ'],seg[0.01]['occ'])
print(f"REPLICA_OK K8 term_med 0.25%={np.median(seg[0.0025]['term_full']):.4f} 0.5%={np.median(seg[0.005]['term_full']):.4f} 1%={np.median(seg[0.01]['term_full']):.4f} (4528) legs_identical_across_costs=1")


# ---------- helpers ----------
def pearson(a,b): return float(np.corrcoef(a,b)[0,1])
def ranks(a):
    a=np.asarray(a,float); o=np.argsort(a); r=np.empty(len(a),float); r[o]=np.arange(1,len(a)+1)
    sa=a[o]; i=0
    while i<len(a):
        j=i
        while j+1<len(a) and sa[j+1]==sa[i]: j+=1
        if j>i: r[o[i:j+1]]=r[o[i:j+1]].mean()
        i=j+1
    return r
def spearman(a,b): return pearson(ranks(a),ranks(b))
def analytic_p(r,n=30):
    t=r*math.sqrt((n-2)/(1-r*r)); return float(2*stats.t.sf(abs(t),n-2))
def fisher_ci(r,n=30,level=0.95):
    z=np.arctanh(np.clip(r,-0.999999,0.999999)); se=1/math.sqrt(n-3)
    q=float(stats.norm.ppf(0.5+level/2)); return float(np.tanh(z-q*se)),float(np.tanh(z+q*se))

METRICS=('alpha_ann','t_alpha','seg_term')
combos=[(c,m) for c in COSTS for m in METRICS]
obs={k:(pearson(*seg[k[0]][k[1]]),spearman(*seg[k[0]][k[1]])) for k in combos}
r05=obs[(0.005,'alpha_ann')][0]
assert abs(r05-0.011)<0.0005, r05
print(f"REPLICA_OK cost=0.0050 alpha_ann seg1-seg2 pearson={r05:+.4f} rounds_to=+0.011 (4528/4533)")
for c,m in combos:
    r,rho=obs[(c,m)]; lo,hi=fisher_ci(r)
    print(f"PERSIST cost={c:.4f} metric={m} n=30 pearson={r:+.4f} p_analytic={analytic_p(r):.4f} fisher95CI=[{lo:+.3f},{hi:+.3f}] spearman={rho:+.4f} p_analytic={analytic_p(rho):.4f}")

# ---------- 1) detectable |r| at n=30: critical values ----------
n=30
for alpha in (0.10,0.05,0.01):
    tc=float(stats.t.ppf(1-alpha/2,n-2)); rc=tc/math.sqrt(n-2+tc*tc)
    zc=float(stats.norm.ppf(1-alpha/2)); rf=float(np.tanh(zc/math.sqrt(n-3)))
    tc1=float(stats.t.ppf(1-alpha,n-2)); rc1=tc1/math.sqrt(n-2+tc1*tc1)
    print(f"CRIT n=30 alpha={alpha:.2f} two_sided_crit_abs_r_t={rc:.4f} fisher={rf:.4f} one_sided_crit_r_t={rc1:.4f} null_sd_approx={1/math.sqrt(n-1):.4f}")
# permutation null scale for actual seg vectors (joint shuffle, seed 4538)
NPERM=20000; rngp=np.random.default_rng(4538)
perms=np.array([rngp.permutation(30) for _ in range(NPERM)])
for c,m in combos:
    a,b=seg[c][m]
    za=(a-a.mean())/a.std(ddof=0); zb=(b-b.mean())/b.std(ddof=0)
    pr=(zb[perms]@za)/30
    print(f"PERMNULL_R cost={c:.4f} metric={m} sd={pr.std(ddof=1):.4f} q90_abs={np.quantile(np.abs(pr),0.90):.4f} q95_abs={np.quantile(np.abs(pr),0.95):.4f} q99_abs={np.quantile(np.abs(pr),0.99):.4f} obs_abs_r={abs(obs[(c,m)][0]):.4f}")

# ---------- 2) power vs true rho: Fisher analytic + bivariate-normal simulation ----------
def fisher_power(rho,n=30,alpha=0.05):
    if rho==0: return alpha
    mu=math.atanh(rho)*math.sqrt(n-3); zc=float(stats.norm.ppf(1-alpha/2))
    return float(stats.norm.sf(zc-mu)+stats.norm.cdf(-zc-mu))
def nct_power(rho,n=30,alpha=0.05):
    # approx via noncentral t, delta=rho*sqrt(n-2)/sqrt(1-rho^2)
    df=n-2; tc=float(stats.t.ppf(1-alpha/2,df)); d=rho*math.sqrt(df)/math.sqrt(1-rho*rho)
    return float(stats.nct.sf(tc,df,d)+stats.nct.cdf(-tc,df,d))
rngs=np.random.default_rng(4538); NSIM=20000
# common random numbers across rho grid
X=rngs.standard_normal((NSIM,n)); E=rngs.standard_normal((NSIM,n))
def sim_r(rho):
    Y=rho*X+math.sqrt(1-rho*rho)*E
    Xc=X-X.mean(1,keepdims=True); Yc=Y-Y.mean(1,keepdims=True)
    return (Xc*Yc).sum(1)/np.sqrt((Xc*Xc).sum(1)*(Yc*Yc).sum(1))
rc05=float(stats.t.ppf(0.975,28)/math.sqrt(28+stats.t.ppf(0.975,28)**2))
for rho in (0.0,0.1,0.2,0.3,0.36,0.4,0.5,0.6,0.7):
    rs=sim_r(rho); pw=float((np.abs(rs)>=rc05).mean())
    # spearman power on subsample of sims (rank each row) for rho grid subset
    print(f"POWER n=30 alpha=0.05_two rho={rho:.2f} fisher_power={fisher_power(rho):.4f} nct_power={nct_power(rho):.4f} sim_power={pw:.4f} sim_r_med={np.median(rs):.4f} sim_r_p10p90=[{np.quantile(rs,0.1):.4f},{np.quantile(rs,0.9):.4f}] nsim={NSIM}")
# Spearman power (sim, 5000 reps, ranks via argsort argsort - no ties in continuous sim)
for rho in (0.3,0.5):
    Y=rho*X[:5000]+math.sqrt(1-rho*rho)*E[:5000]
    rx=np.argsort(np.argsort(X[:5000],axis=1),axis=1).astype(float); ry=np.argsort(np.argsort(Y,axis=1),axis=1).astype(float)
    rx-=rx.mean(1,keepdims=True); ry-=ry.mean(1,keepdims=True)
    rho_s=(rx*ry).sum(1)/np.sqrt((rx*rx).sum(1)*(ry*ry).sum(1))
    print(f"POWER_SPEARMAN n=30 rho={rho:.2f} sim_power_tcrit={float((np.abs(rho_s)>=rc05).mean()):.4f} sim_rho_med={np.median(rho_s):.4f} nsim=5000 note=gaussian_copula_spearman_pop=6/pi*asin(rho/2)={6/math.pi*math.asin(rho/2):.4f}")
# MDE: rho needed for 50/80/90% power (Fisher inversion + sim check at rounded)
for target in (0.5,0.8,0.9):
    lo_,hi_=0.0,0.95
    for _ in range(80):
        mid=(lo_+hi_)/2
        if fisher_power(mid)<target: lo_=mid
        else: hi_=mid
    mde=(lo_+hi_)/2; rs=sim_r(mde)
    print(f"MDE n=30 alpha=0.05_two target_power={target:.2f} fisher_mde_rho={mde:.4f} nct_power_at_mde={nct_power(mde):.4f} sim_power_at_mde={float((np.abs(rs)>=rc05).mean()):.4f}")
# required n for 80% power
for rho in (0.2,0.3,0.4,0.5):
    nn=4
    while fisher_power(rho,n=nn)<0.8: nn+=1
    print(f"REQN rho={rho:.2f} target_power=0.80 alpha=0.05_two fisher_required_n={nn} fisher_power_at_n={fisher_power(rho,n=nn):.4f} power_at_n30={fisher_power(rho):.4f}")
# what observed r excludes: one-sided upper bounds / TOST equivalence margin
for c,m in combos:
    r=obs[(c,m)][0]
    lo95,hi95=fisher_ci(r,level=0.95); lo90,hi90=fisher_ci(r,level=0.90)
    print(f"EXCLUDE cost={c:.4f} metric={m} r={r:+.4f} fisher90CI=[{lo90:+.3f},{hi90:+.3f}] fisher95CI=[{lo95:+.3f},{hi95:+.3f}] tost_equiv_margin90={max(abs(lo90),abs(hi90)):.4f} note=rho_outside_95CI_excluded_at_5pct_only")

# ---------- 3) seg1 top8/bottom8 -> seg2 diff + permutation ----------
# groups defined by seg1 of same metric; diffs in seg2 same metric (mean & median), plus alpha-groups->seg2 term/logterm
for c in COSTS:
    for m in METRICS+('log_seg_term',):
        a,b=seg[c][m]; o=np.argsort(a); bot,top=o[:8],o[-8:]
        d_mean=float(b[top].mean()-b[bot].mean()); d_med=float(np.median(b[top])-np.median(b[bot]))
        pooled=float(np.sqrt(((b[top].std(ddof=1)**2)*7+(b[bot].std(ddof=1)**2)*7)/14))
        # permutation: shuffle seg2 labels, same perms matrix; groups fixed by seg1
        bp=b[perms]  # 20000x30
        pd_mean=bp[:,top].mean(1)-bp[:,bot].mean(1)
        pd_med=np.median(bp[:,top],axis=1)-np.median(bp[:,bot],axis=1)
        p_mean=float((1+(np.abs(pd_mean)>=abs(d_mean)-1e-12).sum())/(NPERM+1))
        p_mean1=float((1+(pd_mean>=d_mean-1e-12).sum())/(NPERM+1))
        p_med=float((1+(np.abs(pd_med)>=abs(d_med)-1e-12).sum())/(NPERM+1))
        # Mann-Whitney on seg2 top vs bottom (descriptive, exact-ish normal approx via scipy)
        mw=float(stats.mannwhitneyu(b[top],b[bot],alternative='two-sided').pvalue)
        overlap=len(set(top.tolist())&set(np.argsort(b)[-8:].tolist()))
        hg=float(stats.hypergeom.sf(overlap-1,30,8,8))  # P(overlap>=obs) under indep
        print(f"TOPBOT cost={c:.4f} metric={m} seg1_top8_seg2_mean={b[top].mean():.4f} seg1_bot8_seg2_mean={b[bot].mean():.4f} diff_mean={d_mean:+.4f} diff_med={d_med:+.4f} "
              f"std_diff_mean_pooled={d_mean/pooled:+.4f} seg2_sd_all30={b.std(ddof=1):.4f} diff_mean_over_seg2sd={d_mean/b.std(ddof=1):+.4f} "
              f"perm_p_mean_two={p_mean:.4f} perm_p_mean_one_top_gt_bot={p_mean1:.4f} perm_p_med_two={p_med:.4f} mw_p_two={mw:.4f} "
              f"perm_diffmean_sd={pd_mean.std(ddof=1):.4f} perm_diffmean_q025q975=[{np.quantile(pd_mean,0.025):+.4f},{np.quantile(pd_mean,0.975):+.4f}] "
              f"perm_diffmed_sd={pd_med.std(ddof=1):.4f} perm_diffmed_q025q975=[{np.quantile(pd_med,0.025):+.4f},{np.quantile(pd_med,0.975):+.4f}] "
              f"overlap_top8={overlap}/8 expected_indep=2.13 hypergeom_p_ge={hg:.4f}")
# alpha-defined groups -> seg2 seg_term (4533 QUART replica + diff/perm)
for c in COSTS:
    a,_=seg[c]['alpha_ann']; _,bt=seg[c]['seg_term']; o=np.argsort(a); bot,top=o[:8],o[-8:]
    d_med=float(np.median(bt[top])-np.median(bt[bot])); d_mean=float(bt[top].mean()-bt[bot].mean())
    bp=bt[perms]; pd_mean=bp[:,top].mean(1)-bp[:,bot].mean(1); pd_med=np.median(bp[:,top],axis=1)-np.median(bp[:,bot],axis=1)
    print(f"TOPBOT_X cost={c:.4f} group_by=seg1_alpha outcome=seg2_seg_term top8_med={np.median(bt[top]):.4f} bot8_med={np.median(bt[bot]):.4f} diff_med={d_med:+.4f} diff_mean={d_mean:+.4f} "
          f"perm_p_mean_two={float((1+(np.abs(pd_mean)>=abs(d_mean)-1e-12).sum())/(NPERM+1)):.4f} perm_p_med_two={float((1+(np.abs(pd_med)>=abs(d_med)-1e-12).sum())/(NPERM+1)):.4f} "
          f"perm_diffmed_q025q975=[{np.quantile(pd_med,0.025):+.4f},{np.quantile(pd_med,0.975):+.4f}]")
# detectable top-bot diff scale: null sd -> 5% crit & 80% MDE (normal approx on perm sd), in seg2-sd units (cost-invariant-ish, report 0.5% alpha)
a,b=seg[0.005]['alpha_ann']; o=np.argsort(a); bot,top=o[:8],o[-8:]
bp=b[perms]; pd_mean=bp[:,top].mean(1)-bp[:,bot].mean(1); sd_perm=float(pd_mean.std(ddof=1))
print(f"TOPBOT_SCALE cost=0.0050 metric=alpha_ann perm_diffmean_sd={sd_perm:.4f} seg2_sd={b.std(ddof=1):.4f} sd_ratio={sd_perm/b.std(ddof=1):.4f} "
      f"crit95_abs_diffmean={1.959964*sd_perm:.4f} ({1.959964*sd_perm/b.std(ddof=1):.4f}_seg2sd) mde80_abs_diffmean={(1.959964+0.841621)*sd_perm:.4f} ({(1.959964+0.841621)*sd_perm/b.std(ddof=1):.4f}_seg2sd) "
      f"obs_diffmean={b[top].mean()-b[bot].mean():+.4f}")
# expected top-bot diff & power under bivariate normal rho (sim, standardized): seg1 top8/bot8 of 30
for rho in (0.0,0.2,0.3,0.5,0.7):
    Y=rho*X+math.sqrt(1-rho*rho)*E
    idx=np.argsort(X,axis=1); bot_i,top_i=idx[:,:8],idx[:,-8:]
    d=np.take_along_axis(Y,top_i,1).mean(1)-np.take_along_axis(Y,bot_i,1).mean(1)
    # two-sample t approx crit: use perm-scale sd 0.5 (sqrt(1/8+1/8)) -> crit 1.96*0.5
    print(f"TOPBOT_POWER rho={rho:.2f} sim_diff_mean={d.mean():.4f} sim_diff_sd={d.std(ddof=1):.4f} sim_p_diff_gt0={float((d>0).mean()):.4f} "
          f"sim_power_absdiff_gt_0.98={float((np.abs(d)>0.98).mean()):.4f} note=standardized_seg2_units_crit95approx1.96*sqrt(1/8+1/8)=0.98")
print("NOTE power/MDE/reqn are design calculations (Fisher/nct/bivariate-normal sim, seed4538), not new backtest evidence; sim assumes bivariate normal seed metrics - actual seg metrics may be heavier-tailed, perm nulls above are distribution-free for observed vectors")
print("NOTE top8/bot8 groups fixed by seg1, permutation shuffles seg2 labels (20000, joint perms seed4538); 3 costs same seeds/picks, not independent replications; metrics within cost correlated, no multiplicity rescue")
print("NOTE no-persistence reading: point estimates near zero AND low power - rho~0.3 (power~0.36) and top-bot diffs below ~1.4 seg2-sd (80% MDE) cannot be excluded at n=30; only large persistence rho>=~0.5 is well powered")
print("formal_pass=0 (persistence power audit only; in-sample sensitivity not adopted, frozen 8-slot unchanged, 62 remains paper-only)")
