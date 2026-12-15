#!/usr/bin/env python3
"""4533 62种子段间持续性成本稳健审计(续4528): 30种子段1-段2 alpha/终值相关
在0.25/0.5/1%三档与Spearman, 判定无持续性是否成本档一致.
口径: 4528的62引擎原样(K=8冻结/30种子/段分割2023-12-29/周OLS对同档成本
PIT主板等权基准, 段1=2021-23周151/段2=2024-26周151); 段终值=段内复利
(段1=eq@2023-12-29, 段2=终值/段1). 每成本档算段1 vs 段2 的 alpha_ann/t/段终值
跨30种子 Pearson+Spearman, 置换p(20000次, 固定种子4533, 同一置换联合用于
9组合族wise max|r|) + 解析t p(df=28) + Fisher 95%CI(Pearson).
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
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} K=8 frozen seeds=30 costs=0.25/0.5/1% (persistence cost-robustness audit, no new rule search)")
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

# ---------- segment persistence correlations ----------
def pearson(a,b): return float(np.corrcoef(a,b)[0,1])
def ranks(a):
    a=np.asarray(a,float); o=np.argsort(a); r=np.empty(30,float); r[o]=np.arange(1,31)
    sa=a[o]; i=0
    while i<30:
        j=i
        while j+1<30 and sa[j+1]==sa[i]: j+=1
        if j>i: r[o[i:j+1]]=r[o[i:j+1]].mean()
        i=j+1
    return r
def spearman(a,b): return pearson(ranks(a),ranks(b))
def analytic_p(r,n=30):
    if abs(r)>=1: return 0.0
    t=r*math.sqrt((n-2)/(1-r*r)); return float(2*stats.t.sf(abs(t),n-2))
def fisher_ci(r,n=30):
    z=np.arctanh(np.clip(r,-0.999999,0.999999)); se=1/math.sqrt(n-3)
    return float(np.tanh(z-1.959964*se)),float(np.tanh(z+1.959964*se))

METRICS=('alpha_ann','t_alpha','seg_term')
combos=[(c,m) for c in COSTS for m in METRICS]  # 9 primary combos
obs={}
for c,m in combos:
    a,b=seg[c][m]; obs[(c,m)]=(pearson(a,b),spearman(a,b))
# check 4528 headline
r05=obs[(0.005,'alpha_ann')][0]
assert abs(r05-0.011)<0.0005, r05
print(f"REPLICA_OK cost=0.0050 alpha_ann seg1-seg2 pearson={r05:+.4f} rounds_to=+0.011 (4528 SEG1SEG2)")

NPERM=20000; rngp=np.random.default_rng(4533)
perms=np.array([rngp.permutation(30) for _ in range(NPERM)])  # same shuffle all combos (joint)
# permuted correlations: shuffle seg2 seed labels
perm_r={}; perm_rho={}
for c,m in combos:
    a,b=seg[c][m]
    za=(a-a.mean())/a.std(ddof=0); zb=(b-b.mean())/b.std(ddof=0)
    perm_r[(c,m)]=(zb[perms]@za)/30
    ra,rb=ranks(a),ranks(b)
    zra=(ra-ra.mean())/ra.std(ddof=0); zrb=(rb-rb.mean())/rb.std(ddof=0)
    perm_rho[(c,m)]=(zrb[perms]@zra)/30
for c,m in combos:
    r,rho=obs[(c,m)]
    p_r=float((1+(np.abs(perm_r[(c,m)])>=abs(r)-1e-12).sum())/(NPERM+1))
    p_rho=float((1+(np.abs(perm_rho[(c,m)])>=abs(rho)-1e-12).sum())/(NPERM+1))
    lo,hi=fisher_ci(r)
    print(f"PERSIST cost={c:.4f} metric={m} n=30 pearson={r:+.4f} p_perm_two={p_r:.4f} p_analytic_t_df28={analytic_p(r):.4f} fisher95CI=[{lo:+.3f},{hi:+.3f}] "
          f"spearman={rho:+.4f} p_perm_two={p_rho:.4f} p_analytic_t_df28={analytic_p(rho):.4f}")
# log seg term (robustness to term skew; secondary)
for c in COSTS:
    a,b=seg[c]['log_seg_term']; r,rho=pearson(a,b),spearman(a,b)
    print(f"PERSIST_LOGTERM cost={c:.4f} metric=log_seg_term n=30 pearson={r:+.4f} p_analytic_t_df28={analytic_p(r):.4f} spearman={rho:+.4f} [spearman identical to seg_term by monotonicity]")

# family-wise max|r| across 9 combos (joint permutation preserves cross-cost/metric dependence)
maxr_perm=np.max(np.abs(np.array([perm_r[k] for k in combos])),axis=0)
maxrho_perm=np.max(np.abs(np.array([perm_rho[k] for k in combos])),axis=0)
obs_maxr=max(abs(obs[k][0]) for k in combos); obs_maxrho=max(abs(obs[k][1]) for k in combos)
best_r=max(combos,key=lambda k:abs(obs[k][0])); best_rho=max(combos,key=lambda k:abs(obs[k][1]))
p_fam_r=float((1+(maxr_perm>=obs_maxr-1e-12).sum())/(NPERM+1))
p_fam_rho=float((1+(maxrho_perm>=obs_maxrho-1e-12).sum())/(NPERM+1))
print(f"FAMILY combos=9 (3costs x alpha/t/seg_term) nperm={NPERM} perm_seed=4533 joint_shuffle=1 "
      f"max_abs_pearson={obs_maxr:.4f} at cost={best_r[0]:.4f}/{best_r[1]} p_familywise={p_fam_r:.4f} perm_max_median={np.median(maxr_perm):.4f} perm_max_p90={np.percentile(maxr_perm,90):.4f}")
print(f"FAMILY max_abs_spearman={obs_maxrho:.4f} at cost={best_rho[0]:.4f}/{best_rho[1]} p_familywise={p_fam_rho:.4f} perm_max_median={np.median(maxrho_perm):.4f} perm_max_p90={np.percentile(maxrho_perm,90):.4f}")
# sign consistency + cross-cost spread per metric
for m in METRICS:
    rs=[obs[(c,m)][0] for c in COSTS]; rhos=[obs[(c,m)][1] for c in COSTS]
    print(f"CONSIST metric={m} pearson_by_cost025_05_10="+" ".join(f"{x:+.4f}" for x in rs)+
          f" range={max(rs)-min(rs):.4f} spearman_by_cost="+" ".join(f"{x:+.4f}" for x in rhos)+f" range={max(rhos)-min(rhos):.4f}")
# cross-cost dependence of seed metrics (why 3 tiers are not 3 independent tests)
for m in METRICS:
    for seg_i,lab in [(0,'seg1'),(1,'seg2')]:
        v025=seg[0.0025][m][seg_i]; v05=seg[0.005][m][seg_i]; v10=seg[0.01][m][seg_i]
        print(f"XCOST metric={m} {lab} corr_025_vs_05={pearson(v025,v05):+.4f} corr_05_vs_10={pearson(v05,v10):+.4f} corr_025_vs_10={pearson(v025,v10):+.4f} spearman_025_vs_10={spearman(v025,v10):+.4f}")
# quartile persistence descriptive @ each cost (alpha): seg1 top8 vs bottom8 -> seg2 alpha median
for c in COSTS:
    a,b=seg[c]['alpha_ann']; o=np.argsort(a); bot,top=o[:8],o[-8:]
    at,bt=seg[c]['seg_term']
    print(f"QUART cost={c:.4f} alpha seg1_bottom8_seg2_alpha_med={np.median(b[bot]):.4f} seg1_top8_seg2_alpha_med={np.median(b[top]):.4f} "
          f"seg1_bottom8_seg2_term_med={np.median(bt[bot]):.4f} seg1_top8_seg2_term_med={np.median(bt[top]):.4f} "
          f"overlap_seg1top8_seg2top8={len(set(top.tolist())&set(np.argsort(b)[-8:].tolist()))}/8 expected_under_indep={8*8/30:.2f}")
print(f"NULLSCALE n=30 pearson_null_sd_approx={1/math.sqrt(29):.4f} two_sided_5pct_crit_abs_r={float(stats.t.ppf(0.975,28)/math.sqrt(28+stats.t.ppf(0.975,28)**2)):.4f} power_note=moderate_true_rho_0.3_not_excludable_at_n30")
print("NOTE same 30 seeds/picks at all 3 costs (legs/occ identical, asserted): tiers differ only by per-leg cost drag + same-tier bench; cross-cost agreement is NOT 3 independent replications")
print("NOTE seg_term seg2=full/seg1 (segment-internal compounding); alpha/t from weekly OLS vs same-tier-cost bench, seg weeks 151/151; OLS t descriptive (autocorr/non-normal/in-sample rule)")
print("NOTE permutation null = seg2 seed labels exchangeable vs seg1 (no persistence); analytic p assumes bivariate normal (spearman analytic is t-approx); fisher CI likewise")
print("formal_pass=0 (segment-persistence cost-robustness audit only; in-sample sensitivity not adopted, frozen 8-slot unchanged, 62 remains paper-only)")
