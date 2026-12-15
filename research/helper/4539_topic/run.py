#!/usr/bin/env python3
"""4539 62 2025 second-selection (ordinal=2) leg decomposition (continuation of 4534):
2025 ordinal=2 legs by gap since first selection (trading-day bands) and entry
month, win rate / net contribution, same-calibre contrast vs other years ordinal=2;
attribution only, formal_pass=0. Base 4534 below unchanged.
Base 4529 below unchanged (leg c=w_entry*log(net_factor), 0.5% tier, 30-seed median).
Base engine/output copied from 4524 (itself from 4519); 4524 concentration/removal
section replaced by YEARLEG section: per entry-year, per-seed leg log contribution
c=w_entry*log(net_factor) (w_entry=slot cap / marked NAV at entry) split into
positive total / negative total / net, win rate, positive-leg mean+median c,
negative-leg mean+median c, net per leg. Identity per seed-year:
net = n*[p*mu_pos + (1-p)*mu_neg]. 2025 vs other-years contrast decomposed by
exact Shapley (average over all factor orderings) over (n, p, mu_pos, mu_neg),
three ways: (i) synthetic inputs = yearly medians vs median-of-other-yearly-medians
(residual vs median-net gap printed), (ii) aggregate ratios pooled over seeds
(exact), (iii) per-seed Shapley vs that seed's other-years pooled per-year average
(median of contributions). Attribution only, frozen rule unchanged, formal_pass=0.
Costs 0.25/0.5/0.75/1% (per-leg round-trip deduction in the frozen 62 engine:
slot capital *= gross_factor - cost at exit), matched-cost PIT mainboard EW bench.
Weekly log returns (302 ISO weeks, 30-seed pointwise median curve, per-seed alongside),
OLS y=alpha+beta*x vs bench. Breakpoints by piecewise-linear interpolation between the
four simulated tiers (plus 4-point linear fit for alpha=0 extrapolation, labelled);
no extra cost tiers simulated, trials_new=0, audit only, formal_pass=0.
Slippage kill line: median one-sided >0.15% downgrades, judge only after >=30 paper legs
(buys/sells >=10 each); paper legs = 0, so not judgeable -- mapping arithmetic only.
Replica asserts vs 4504: 0.5% beta=0.7060 alpha_ann=0.1444 t_alpha=1.97 term=2.7307;
1% alpha_ann=0.0585 t_alpha=0.79.
Run: python3 run.py > output.txt (read-only local 18w-work panel)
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
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=0 (cost-breakpoint audit on frozen 62, no new rule search)")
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
print(f"WINDOW {days[s]}..{days[e]} days={L_} seg_split={days[t23]} universe=mainboard PIT_isST incl_delisted_in_panel")
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
yr_end={yr:max(i for i,x in enumerate(days) if x<=f'{yr}-12-31') for yr in range(2021,2026)}
yr_end[2026]=e

# ---------- PIT equal-weight benchmark (4504/4494 canonical) ----------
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
COSTS=(0.0025,0.005,0.0075,0.01)
bench={r:bench_nav(r) for r in (0.0,)+COSTS}
for rate in (0.0,)+COSTS:
    b=bench[rate]
    print(f"BENCH rate={rate:.4f} term={b[-1]:.4f} dd={np.min(b/np.maximum.accumulate(b)-1):.4f} seg1={b[t23-s]:.4f} seg2={b[-1]/b[t23-s]:.4f}")
assert abs(bench[0.0][-1]-1.3380)<0.00005 and abs(bench[0.005][-1]-1.2434)<0.00005
print(f"REPLICA_OK bench gross={bench[0.0][-1]:.4f} cost05={bench[0.005][-1]:.4f}")

# ---------- 62 frozen engine (4504) ----------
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
print(f"CAND62 total={sum(len(v) for v in cv.values())} cand_days={len(cv)}")
def run62(seed,cost):
    K=8; rng=np.random.default_rng(seed)
    cap=np.full(K,0.125); hold_i=np.full(K,-1); ent_f=np.ones(K); exd=np.zeros(K,int)
    eq=np.zeros(L_); legs=0; leg_list=[]; open_leg=[None]*K
    for t in range(s,e+1):
        for j in range(K):
            if hold_i[j]>=0 and t>=exd[j] and ((traded[t,hold_i[j]] and not dnS[t,hold_i[j]]) or t==e):
                gross=float(P[t,hold_i[j]]/ent_f[j]); cap[j]*=float(gross-cost); legs+=1
                lg=open_leg[j]; lg['exit_t']=t; lg['gross']=gross; lg['net']=gross-cost
                leg_list.append(lg); open_leg[j]=None; hold_i[j]=-1
        if t<e and t in cv:
            free=[j for j in range(K) if hold_i[j]<0]
            held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                tot=float(sum(cap[k]*(P[t,hold_i[k]]/ent_f[k] if hold_i[k]>=0 else 1.0) for k in range(K)))
                for j,i in zip(free,pick):
                    hold_i[j]=int(i); exd[j]=t+10; ent_f[j]=P[t,i]
                    open_leg[j]=dict(seed=seed,slot=j,stock=int(i),sym=syms[int(i)],entry_t=t,
                                     w_entry=float(cap[j]/tot),cap_entry=float(cap[j]))
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/ent_f[j]
        eq[t-s]=v.sum()
    for j in range(K):  # still-open legs at window end: exit sentinel e+1, marked gross at e
        if open_leg[j] is not None:
            lg=open_leg[j]; lg['exit_t']=e+1; lg['gross']=float(P[e,hold_i[j]]/ent_f[j]); lg['net']=lg['gross']-cost
            leg_list.append(lg)
    return eq,legs,leg_list

# ---------- weekly + OLS ----------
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
                ymean=float(y.mean()),xmean=float(x.mean()),yvol=float(y.std(ddof=1)),
                xvol=float(x.std(ddof=1)),resid_vol=float(np.sqrt(s2)),
                se_alpha=float(se[0]),se_beta=float(se[1]),
                sxx=float(((x-x.mean())**2).sum()))
bench_wk={r:weekly_log(b) for r,b in bench.items()}
for rate in COSTS:
    bw=bench_wk[rate]
    print(f"BENCHWK rate={rate:.4f} n={len(bw)} mean_wk={bw.mean():.5f} vol_wk={bw.std(ddof=1):.4f} week_t={tstat(bw):.3f}")

rows=[]
for cost in COSTS:
    rr=[run62(sd,cost) for sd in range(30)]
    eqs=np.array([x[0] for x in rr]); legs=[x[1] for x in rr]; legs_list=[x[2] for x in rr]
    med=np.median(eqs,axis=0); y=weekly_log(med); x=bench_wk[cost]
    r=ols(y,x); r1=ols(y[wk_yr<=2023],x[wk_yr<=2023]); r2=ols(y[wk_yr>=2024],x[wk_yr>=2024])
    dd=float(np.median([np.min(q/np.maximum.accumulate(q)-1) for q in eqs]))
    seg1=float(np.median(eqs[:,t23-s])); seg2=float(np.median(eqs[:,-1]/eqs[:,t23-s]))
    yrf={}; prev=np.ones(30)
    for yr in range(2021,2027):
        cur=eqs[:,yr_end[yr]-s]; yrf[yr]=float(np.median(cur/prev)); prev=cur
    seed_r=[ols(weekly_log(q),x) for q in eqs]
    sa=np.array([q['alpha']*52 for q in seed_r]); sb=np.array([q['beta'] for q in seed_r])
    st=np.array([q['t_alpha'] for q in seed_r])
    row=dict(cost=cost,term=float(np.median(eqs[:,-1])),p10=float(np.percentile(eqs[:,-1],10)),
             p90=float(np.percentile(eqs[:,-1],90)),dd=dd,seg1=seg1,seg2=seg2,yrf=yrf,
             week_t=tstat(y),excess_t=tstat(y-x),excess_mean=float((y-x).mean()),
             legs_med=float(np.median(legs)),r=r,r1=r1,r2=r2,
             seed_alpha_med=float(np.median(sa)),seed_alpha_p10=float(np.percentile(sa,10)),
             seed_alpha_p90=float(np.percentile(sa,90)),seed_beta_med=float(np.median(sb)),
             seed_t_med=float(np.median(st)),seed_t_gt196=float((st>1.96).mean()),y=y,x=x,eqs=eqs,legs_list=legs_list)
    rows.append(row)
    print(f"COST62 cost={cost:.4f} term={row['term']:.4f} p10={row['p10']:.4f} p90={row['p90']:.4f} dd_med={dd:.4f} "
          f"seg1={seg1:.4f} seg2={seg2:.4f} week_t={row['week_t']:.3f} excess_t={row['excess_t']:.3f} "
          f"excess_mean_wk={row['excess_mean']:.5f} legs_med={row['legs_med']:.0f} "
          +" ".join(f"y{yr}={yrf[yr]:.4f}" for yr in range(2021,2027)))
    print(f"REG62 cost={cost:.4f} FULL n={r['n']} alpha_wk={r['alpha']:.5f} alpha_ann52={r['alpha']*52:.4f} "
          f"t_alpha={r['t_alpha']:.2f} beta={r['beta']:.4f} t_beta={r['t_beta']:.2f} corr={r['corr']:.4f} R2={r['r2']:.4f} "
          f"ymean_wk={r['ymean']:.5f} xmean_wk={r['xmean']:.5f} resid_vol_wk={r['resid_vol']:.4f}")
    print(f"REG62 cost={cost:.4f} SEG1_2021_23 n={r1['n']} alpha_ann52={r1['alpha']*52:.4f} t_alpha={r1['t_alpha']:.2f} beta={r1['beta']:.4f} corr={r1['corr']:.4f}")
    print(f"REG62 cost={cost:.4f} SEG2_2024_26 n={r2['n']} alpha_ann52={r2['alpha']*52:.4f} t_alpha={r2['t_alpha']:.2f} beta={r2['beta']:.4f} corr={r2['corr']:.4f}")
    print(f"SEEDREG62 cost={cost:.4f} alpha_ann_med={row['seed_alpha_med']:.4f} p10={row['seed_alpha_p10']:.4f} p90={row['seed_alpha_p90']:.4f} "
          f"beta_med={row['seed_beta_med']:.4f} t_alpha_med={row['seed_t_med']:.2f} frac_seeds_t_gt1.96={row['seed_t_gt196']:.3f}")

# replica vs 4504
r05=rows[1]['r']; r10=rows[3]['r']
assert abs(rows[1]['term']-2.7307)<0.00005 and abs(r05['beta']-0.7060)<0.00015
assert abs(r05['alpha']*52-0.1444)<0.00015 and abs(r05['t_alpha']-1.97)<0.015
assert abs(r10['alpha']*52-0.0585)<0.00015 and abs(r10['t_alpha']-0.79)<0.015
print(f"REPLICA_OK 4504 cost05 term={rows[1]['term']:.4f} beta={r05['beta']:.4f} alpha_ann={r05['alpha']*52:.4f} t_alpha={r05['t_alpha']:.2f} "
      f"| cost10 alpha_ann={r10['alpha']*52:.4f} t_alpha={r10['t_alpha']:.2f}")


# ---------- 4514: by-year / two-seg alpha,t and t=1.96 cost breakpoint ----------
# Formula: cost enters per-leg at exit, legs/turnover fixed across tiers, so weekly
# log return is approx linear in cost: y_w(c) ~= y_w(c0) - k*(c-c0) (k=effective
# legs/week incl. bench-cost offset, compounding/median make it approx, not exact).
# Hence alpha(c) ~= alpha(c0)+slope_alpha*(c-c0), SE_alpha(c) approx slowly varying,
# t(c)=alpha(c)/SE_alpha(c). Breakpoint solved two ways: (i) piecewise-linear interp
# of simulated t(c) tiers when crossing inside [0.25%,1%]; (ii) 4-point linear fit
# t(c)=a+b*c -> c*=(1.96-a)/b (used/labelled EXTRAP when crossing outside tiers).
cs=np.array([r['cost'] for r in rows])
segs={'FULL':np.ones(len(wk_yr),bool),
      'SEG1_2021_23':wk_yr<=2023,'SEG2_2024_26':wk_yr>=2024}
for yr in range(2021,2027): segs[f'Y{yr}']=wk_yr==yr
for yr in range(2021,2027): segs[f'FULL_EXCL_Y{yr}']=wk_yr!=yr
def breakpoint(ts):
    ts=np.asarray(ts,float)
    for i in range(3):
        if (ts[i]-1.96)*(ts[i+1]-1.96)<=0 and ts[i]!=ts[i+1]:
            c=float(cs[i]+(1.96-ts[i])*(cs[i+1]-cs[i])/(ts[i+1]-ts[i]))
            return c,'interp_in_[0.25,1.0]pct'
    A=np.column_stack([np.ones(4),cs]); coef,_,_,_=np.linalg.lstsq(A,ts,rcond=None)
    c=float((1.96-coef[0])/coef[1]) if coef[1]!=0 else float('nan')
    side='below_0.25pct' if ts[0]<1.96 else 'above_1.0pct'
    return c,f'EXTRAP_linear4pt_{side}'
def alpha_zero(alphas):
    A=np.column_stack([np.ones(4),cs]); coef,_,_,_=np.linalg.lstsq(A,np.asarray(alphas),rcond=None)
    return float(-coef[0]/coef[1]), float(coef[1])
print("SEG_TABLE seg n | alpha_ann@0.25/0.5/0.75/1.0 | t_alpha@same | beta@0.5 | bp_t1.96 method | alpha0_cost_extrap slope_alpha_per_1pp")
seg_res={}
for name,m in segs.items():
    regs=[ols(r['y'][m],r['x'][m]) for r in rows]
    alphas=np.array([q['alpha']*52 for q in regs]); ts=np.array([q['t_alpha'] for q in regs])
    bp,meth=breakpoint(ts); az,slope=alpha_zero(alphas)
    seg_res[name]=dict(n=int(m.sum()),alphas=alphas,ts=ts,bp=bp,meth=meth,az=az,beta05=regs[1]['beta'])
    print(f"SEG {name} n={int(m.sum())} alpha_ann="+"/".join(f"{v:.4f}" for v in alphas)+
          " t_alpha="+"/".join(f"{v:.2f}" for v in ts)+
          f" beta05={regs[1]['beta']:.4f} bp_t196_cost={bp:.4f} ({bp*100:.3f}%) method={meth} "
          f"alpha0_cost={az:.4f} ({az*100:.3f}%) slope_alpha_per_1pp={slope*0.01:+.4f}")
# replica vs 4509 full-sample breakpoint
assert abs(seg_res['FULL']['ts'][1]-1.97)<0.015 and abs(seg_res['FULL']['bp']-0.00505)<0.0002
print(f"REPLICA_OK 4509 FULL t_alpha@0.5pct={seg_res['FULL']['ts'][1]:.2f} bp_t196={seg_res['FULL']['bp']*100:.3f}% (4509: t~1.97, bp~0.505%)")
# driver diagnostics at 0.5%: alpha share approx (alpha_yr*n_yr)/(alpha_full*n_full), LOYO shifts
full_a=seg_res['FULL']['alphas'][1]; full_t=seg_res['FULL']['ts'][1]; full_bp=seg_res['FULL']['bp']
for yr in range(2021,2027):
    y=seg_res[f'Y{yr}']; ex=seg_res[f'FULL_EXCL_Y{yr}']
    share=y['alphas'][1]*y['n']/(full_a*seg_res['FULL']['n'])
    print(f"DRIVER Y{yr} alpha05={y['alphas'][1]:.4f} t05={y['ts'][1]:.2f} bp={y['bp']*100:.3f}%({y['meth']}) "
          f"alpha_share_approx={share:.3f} | excl_this_year alpha05={ex['alphas'][1]:.4f} t05={ex['ts'][1]:.2f} "
          f"bp={ex['bp']*100:.3f}%({ex['meth']}) d_t_vs_full={ex['ts'][1]-full_t:+.2f} d_bp_pp={(ex['bp']-full_bp)*100:+.3f}")
# per-seed yearly at 0.5% (robustness of median curve)
eqs05=rows[1]['eqs']; x05=rows[1]['x']
for yr in range(2021,2027):
    m=wk_yr==yr
    sr=[ols(weekly_log(q)[m],x05[m]) for q in eqs05]
    sa=np.array([q['alpha']*52 for q in sr]); st=np.array([q['t_alpha'] for q in sr])
    print(f"SEED_Y{yr} n={int(m.sum())} alpha_ann_med={np.median(sa):.4f} p10={np.percentile(sa,10):.4f} p90={np.percentile(sa,90):.4f} "
          f"t_med={np.median(st):.2f} frac_t_gt1.96={(st>1.96).mean():.3f}")

# ---------- 4519: yearly significance source decomposition (0.5% tier, median curve) ----------
# OLS y_w = alpha + beta*x_w + eps_w, weekly log returns, x = matched-cost PIT mainboard EW bench.
# se_alpha = sigma_eps * sqrt(1/n + xbar^2/Sxx), sigma_eps=sqrt(RSS/(n-2)) (resid_vol),
# Sxx=sum((x-xbar)^2)=(n-1)*sigma_x^2 (sigma_x ddof=1). So se is driven by residual vol,
# sample weeks n, and bench mean/dispersion via xbar^2/Sxx (small when |xbar|<<sigma_x).
# Replica gate vs 4514 before any new numbers are interpreted:
assert abs(seg_res['Y2025']['ts'][1]-2.34)<0.015, seg_res['Y2025']['ts'][1]
assert abs(seg_res['FULL_EXCL_Y2025']['ts'][1]-1.16)<0.015, seg_res['FULL_EXCL_Y2025']['ts'][1]
assert abs(seg_res['FULL']['bp']-0.00505)<0.0002, seg_res['FULL']['bp']
print(f"REPLICA_OK 4514 Y2025 t05={seg_res['Y2025']['ts'][1]:.2f} excl2025_t05={seg_res['FULL_EXCL_Y2025']['ts'][1]:.2f} "
      f"FULL bp={seg_res['FULL']['bp']*100:.3f}% alpha_share2025_approx={seg_res['Y2025']['alphas'][1]*seg_res['Y2025']['n']/(full_a*seg_res['FULL']['n']):.3f}")
y05=rows[1]['y']  # x05 defined above
print("DECOMP_TABLE cost=0.0050 seg n alpha_wk alpha_ann52 se_alpha_wk t_alpha beta sigma_eps sigma_x yvol R2 corr xmean_wk lev_sqrt(1/n+xbar2/Sxx) se_check")
decomp={}
for name,m in [('FULL',np.ones(len(wk_yr),bool)),('SEG1_2021_23',wk_yr<=2023),('SEG2_2024_26',wk_yr>=2024)]+[(f'Y{yr}',wk_yr==yr) for yr in range(2021,2027)]+[('FULL_EXCL_Y2025',wk_yr!=2025)]:
    q=ols(y05[m],x05[m]); lev=float(np.sqrt(1/q['n']+q['xmean']**2/q['sxx']))
    se_check=q['resid_vol']*lev
    assert abs(se_check-q['se_alpha'])<1e-12
    q['lev']=lev; decomp[name]=q
    print(f"DECOMP {name} n={q['n']} alpha_wk={q['alpha']:.5f} alpha_ann52={q['alpha']*52:.4f} se_alpha_wk={q['se_alpha']:.5f} "
          f"t_alpha={q['t_alpha']:.2f} beta={q['beta']:.4f} sigma_eps={q['resid_vol']:.4f} sigma_x={q['xvol']:.4f} yvol={q['yvol']:.4f} "
          f"R2={q['r2']:.4f} corr={q['corr']:.4f} xmean_wk={q['xmean']:.5f} lev={lev:.4f} se_check={se_check:.5f}")
# also alpha/t/se at other cost tiers for 2025 vs full (cost sensitivity of source, descriptive)
for ci,cost in enumerate(COSTS):
    q25=ols(rows[ci]['y'][wk_yr==2025],rows[ci]['x'][wk_yr==2025]); qf=rows[ci]['r']
    print(f"DECOMP_COST cost={cost:.4f} Y2025 alpha_ann52={q25['alpha']*52:.4f} se_alpha_wk={q25['se_alpha']:.5f} t_alpha={q25['t_alpha']:.2f} "
          f"sigma_eps={q25['resid_vol']:.4f} sigma_x={q25['xvol']:.4f} beta={q25['beta']:.4f} | FULL alpha_ann52={qf['alpha']*52:.4f} t_alpha={qf['t_alpha']:.2f} sigma_eps={qf['resid_vol']:.4f}")
# counterfactuals: swap alpha / se between 2025 and references (other-years median, full-sample)
oth=[decomp[f'Y{yr}'] for yr in range(2021,2027) if yr!=2025]
a25=decomp['Y2025']['alpha']; se25=decomp['Y2025']['se_alpha']; t25=a25/se25
a_oth_med=float(np.median([q['alpha'] for q in oth])); se_oth_med=float(np.median([q['se_alpha'] for q in oth]))
a_oth_mean=float(np.mean([q['alpha'] for q in oth])); se_oth_mean=float(np.mean([q['se_alpha'] for q in oth]))
a_full=decomp['FULL']['alpha']
sig_oth_med=float(np.median([q['resid_vol'] for q in oth])); sigx_oth_med=float(np.median([q['xvol'] for q in oth]))
beta_oth_med=float(np.median([q['beta'] for q in oth])); r2_oth_med=float(np.median([q['r2'] for q in oth]))
print(f"CF_REF other_years(2021-24,2026) alpha_wk_med={a_oth_med:.5f} alpha_ann52_med={a_oth_med*52:.4f} alpha_wk_mean={a_oth_mean:.5f} "
      f"se_alpha_wk_med={se_oth_med:.5f} se_alpha_wk_mean={se_oth_mean:.5f} sigma_eps_med={sig_oth_med:.4f} sigma_x_med={sigx_oth_med:.4f} "
      f"beta_med={beta_oth_med:.4f} R2_med={r2_oth_med:.4f} | Y2025 alpha_wk={a25:.5f} se_alpha_wk={se25:.5f} t={t25:.2f} "
      f"sigma_eps={decomp['Y2025']['resid_vol']:.4f} sigma_x={decomp['Y2025']['xvol']:.4f} beta={decomp['Y2025']['beta']:.4f} R2={decomp['Y2025']['r2']:.4f} n={decomp['Y2025']['n']}")
print(f"CF t_actual_2025={t25:.2f}")
print(f"CF t_alpha_other_med__se_2025={a_oth_med/se25:.2f} (alpha_ann52={a_oth_med*52:.4f} with 2025 se)")
print(f"CF t_alpha_other_mean__se_2025={a_oth_mean/se25:.2f}")
print(f"CF t_alpha_full__se_2025={a_full/se25:.2f} (full alpha_ann52={a_full*52:.4f} with 2025 se; full n=302 alpha, not a yearly alpha)")
print(f"CF t_alpha_2025__se_other_med={a25/se_oth_med:.2f} (2025 alpha with other-years median se)")
print(f"CF t_alpha_2025__se_other_mean={a25/se_oth_mean:.2f}")
print(f"CF t_ref_synthetic_alpha_other_med_over_se_other_med={a_oth_med/se_oth_med:.2f}")
for yr in range(2021,2027):
    if yr==2025: continue
    q=decomp[f'Y{yr}']
    print(f"CF_SWAP Y{yr} t_actual={q['t_alpha']:.2f} t_alpha_{yr}__se_2025={q['alpha']/se25:.2f} t_alpha_2025__se_{yr}={a25/q['se_alpha']:.2f} "
          f"alpha_ratio_2025_over_{yr}={a25/q['alpha']:.3f} se_ratio_2025_over_{yr}={se25/q['se_alpha']:.3f}")
# log decomposition vs synthetic reference: ln t25 - ln t_ref = ln(a25/a_ref) - ln(se25/se_ref)
la=float(np.log(a25/a_oth_med)); ls=float(np.log(se25/se_oth_med)); lt=la-ls
print(f"LOGDECOMP vs_other_med ln_t_ratio={lt:.4f} = ln_alpha_ratio({a25/a_oth_med:.3f})={la:.4f} - ln_se_ratio({se25/se_oth_med:.3f})={ls:.4f} "
      f"alpha_share_of_log_gap={la/lt:.3f} se_share_of_log_gap={-ls/lt:.3f}")
# se component counterfactuals: replace sigma_eps / lev separately
lev25=decomp['Y2025']['lev']; lev_oth_med=float(np.median([q['lev'] for q in oth]))
print(f"SE_DECOMP se25={se25:.5f} sigma_eps25={decomp['Y2025']['resid_vol']:.4f} lev25={lev25:.4f} n25={decomp['Y2025']['n']} "
      f"one_over_sqrt_n25={1/np.sqrt(decomp['Y2025']['n']):.4f} xbar2_over_Sxx25={decomp['Y2025']['xmean']**2/decomp['Y2025']['sxx']:.6f} "
      f"| other_med sigma_eps={sig_oth_med:.4f} lev={lev_oth_med:.4f} sigma_ratio={decomp['Y2025']['resid_vol']/sig_oth_med:.3f} lev_ratio={lev25/lev_oth_med:.3f}")
print(f"CF t_alpha_2025__se_sigma_other_med_lev_2025={a25/(sig_oth_med*lev25):.2f}")
print(f"CF t_alpha_2025__se_sigma_2025_lev_other_med={a25/(decomp['Y2025']['resid_vol']*lev_oth_med):.2f}")
# rank context
alphas_yr={yr:decomp[f'Y{yr}']['alpha'] for yr in range(2021,2027)}
ses_yr={yr:decomp[f'Y{yr}']['se_alpha'] for yr in range(2021,2027)}
sigs_yr={yr:decomp[f'Y{yr}']['resid_vol'] for yr in range(2021,2027)}
print("RANK alpha_desc="+" ".join(f"Y{yr}:{alphas_yr[yr]*52:.4f}" for yr in sorted(alphas_yr,key=lambda k:-alphas_yr[k])))
print("RANK se_asc="+" ".join(f"Y{yr}:{ses_yr[yr]:.5f}" for yr in sorted(ses_yr,key=lambda k:ses_yr[k])))
print("RANK sigma_eps_asc="+" ".join(f"Y{yr}:{sigs_yr[yr]:.4f}" for yr in sorted(sigs_yr,key=lambda k:sigs_yr[k])))
print("NOTE counterfactuals are arithmetic swaps of alpha/se (se bundles sigma_eps,n,xbar/Sxx), not re-simulated years; yearly n~47-53, descriptive attribution only")

# ---------- 4529: yearly net-contribution source decomposition ----------
import itertools
def leg_c(lg):
    return lg['w_entry']*float(np.log(lg['net']))
def seed_year_stats(cost_idx, years):
    """per-seed stats for legs entered in `years` (set), exit<=e (4524 definition)."""
    out=[]
    for sd in range(30):
        lgs=[l for l in rows[cost_idx]['legs_list'][sd]
             if int(days[l['entry_t']][:4]) in years and l['exit_t']<=e]
        c=np.array([leg_c(l) for l in lgs]); w=np.array([l['w_entry'] for l in lgs])
        ln=np.array([np.log(l['net']) for l in lgs])
        pos=c[c>0]; neg=c[c<0]
        st=dict(n=len(c),n_pos=int((c>0).sum()),n_neg=int((c<0).sum()),
                pos_total=float(pos.sum()),neg_total=float(neg.sum()),net=float(c.sum()),
                win=float((c>0).mean()),mu_pos=float(pos.mean()),med_pos=float(np.median(pos)),
                mu_neg=float(neg.mean()),med_neg=float(np.median(neg)),
                net_per_leg=float(c.mean()),w_mean=float(w.mean()),
                w_pos=float(w[c>0].mean()),w_neg=float(w[c<0].mean()),
                ln_pos_mean=float(ln[c>0].mean()),ln_pos_med=float(np.median(ln[c>0])),
                ln_neg_mean=float(ln[c<0].mean()),ln_neg_med=float(np.median(ln[c<0])),
                pos_q90=float(np.percentile(pos,90)),neg_q10=float(np.percentile(neg,10)),
                c_all=c)
        # exact identities per seed-year
        assert abs(st['net']-(st['pos_total']+st['neg_total']))<1e-12
        assert abs(st['net_per_leg']-(st['win']*st['mu_pos']+(1-st['win'])*st['mu_neg']))<1e-12
        out.append(st)
    return out
def medof(stats,k): return float(np.median([s[k] for s in stats]))
def pctof(stats,k,q): return float(np.percentile([s[k] for s in stats],q))
FIELDS=('n','n_pos','n_neg','pos_total','neg_total','net','win','mu_pos','med_pos',
        'mu_neg','med_neg','net_per_leg','w_mean','w_pos','w_neg','ln_pos_mean',
        'ln_pos_med','ln_neg_mean','ln_neg_med','pos_q90','neg_q10')

year_stats={yr:seed_year_stats(1,{yr}) for yr in range(2021,2027)}  # 0.5% tier
year_med={yr:{k:medof(year_stats[yr],k) for k in FIELDS} for yr in range(2021,2027)}
# replica gate vs 4524 (0.5%): 2025 legs184 net0.5008 pos0.9029 win0.587; yearly net medians
assert abs(year_med[2025]['n']-184)<1.0 and abs(year_med[2025]['net']-0.5008)<0.00005  # 4524 printed legs_med with :.0f
assert abs(year_med[2025]['pos_total']-0.9029)<0.00005 and abs(year_med[2025]['win']-0.587)<0.0005
for yr,ref in [(2021,0.1711),(2022,0.1189),(2023,-0.0050),(2024,0.0909),(2026,-0.2025)]:
    assert abs(year_med[yr]['net']-ref)<0.00005, (yr,year_med[yr]['net'])
print(f"REPLICA_OK 4524 Y2025 legs_med={year_med[2025]['n']:.0f} net_med={year_med[2025]['net']:.4f} "
      f"pos_total_med={year_med[2025]['pos_total']:.4f} win_med={year_med[2025]['win']:.3f} "
      f"other_year_net_meds="+" ".join(f"Y{yr}:{year_med[yr]['net']:.4f}" for yr in (2021,2022,2023,2024,2026)))

print("YEARLEG_TABLE cost=0.0050 yr legs_med(p10-p90) pos_legs neg_legs pos_total neg_total net(p10-p90) win(p10-p90) "
      "mu_pos med_pos mu_neg med_neg net_per_leg  [all medians over 30 seeds; median components need not satisfy identity exactly]")
for yr in range(2021,2027):
    m=year_med[yr]; st=year_stats[yr]
    print(f"YEARLEG yr={yr} legs_med={m['n']:.0f}({pctof(st,'n',10):.0f}-{pctof(st,'n',90):.0f}) "
          f"pos_legs_med={m['n_pos']:.0f} neg_legs_med={m['n_neg']:.0f} "
          f"pos_total_med={m['pos_total']:.4f} neg_total_med={m['neg_total']:.4f} "
          f"net_med={m['net']:.4f}({pctof(st,'net',10):.4f}-{pctof(st,'net',90):.4f}) "
          f"win_med={m['win']:.3f}({pctof(st,'win',10):.3f}-{pctof(st,'win',90):.3f}) "
          f"mu_pos_med={m['mu_pos']:.4f} med_pos_med={m['med_pos']:.4f} "
          f"mu_neg_med={m['mu_neg']:.4f} med_neg_med={m['med_neg']:.4f} "
          f"net_per_leg_med={m['net_per_leg']:.4f} pos_q90_med={m['pos_q90']:.4f} neg_q10_med={m['neg_q10']:.4f}")
print("YEARLEG_W yr w_mean_med w_pos_med w_neg_med ln_net_pos_mean_med ln_net_pos_med_med ln_net_neg_mean_med ln_net_neg_med_med "
      "[c=w*log(net); separates slot-weight drift from leg return amplitude]")
for yr in range(2021,2027):
    m=year_med[yr]
    print(f"YEARLEG_W yr={yr} w_mean={m['w_mean']:.4f} w_pos={m['w_pos']:.4f} w_neg={m['w_neg']:.4f} "
          f"ln_pos_mean={m['ln_pos_mean']:.4f} ln_pos_med={m['ln_pos_med']:.4f} "
          f"ln_neg_mean={m['ln_neg_mean']:.4f} ln_neg_med={m['ln_neg_med']:.4f}")

# other-years median-of-medians contrast
oth_yrs=(2021,2022,2023,2024,2026)
oth_med={k:float(np.median([year_med[yr][k] for yr in oth_yrs])) for k in FIELDS}
m25=year_med[2025]
print("OTHER_MEDIAN median of the 5 other yearly medians (2021-24,2026; 2026 partial to 2026-11-30): "
      +" ".join(f"{k}={oth_med[k]:.4f}" for k in ('n','pos_total','neg_total','net','win','mu_pos','med_pos','mu_neg','med_neg','net_per_leg')))
print("CONTRAST25 2025 minus other_median: "
      +" ".join(f"d_{k}={m25[k]-oth_med[k]:+.4f}" for k in ('n','pos_total','neg_total','net','win','mu_pos','med_pos','mu_neg','med_neg','net_per_leg','w_mean','ln_pos_mean','ln_pos_med','ln_neg_mean','ln_neg_med'))
      +f" | ratios 2025/other: n={m25['n']/oth_med['n']:.3f} pos_total={m25['pos_total']/oth_med['pos_total']:.3f} "
        f"|neg_total|={abs(m25['neg_total'])/abs(oth_med['neg_total']):.3f} win={m25['win']/oth_med['win']:.3f} "
        f"mu_pos={m25['mu_pos']/oth_med['mu_pos']:.3f} |mu_neg|={abs(m25['mu_neg'])/abs(oth_med['mu_neg']):.3f} "
        f"net_per_leg_ratio_unstable_if_other_near0={m25['net_per_leg']/oth_med['net_per_leg']:.3f}")
# rank of 2025 among 6 years per field
for k in ('n','pos_total','neg_total','net','win','mu_pos','med_pos','mu_neg','med_neg','net_per_leg'):
    order=sorted(range(2021,2027),key=lambda yr:-year_med[yr][k])
    print(f"RANK25 field={k} rank_desc={order.index(2025)+1}/6 order="+" ".join(f"Y{yr}:{year_med[yr][k]:.4f}" for yr in order))

def shapley(a,b):
    """exact Shapley decomposition of f(a)-f(b), f=n*(p*mu_pos+(1-p)*mu_neg),
    factors (n,p,mu_pos,mu_neg); average marginal over all 24 orderings."""
    keys=('n','p','mu_pos','mu_neg')
    def f(v): return v['n']*(v['p']*v['mu_pos']+(1-v['p'])*v['mu_neg'])
    contrib={k:0.0 for k in keys}; perms=list(itertools.permutations(keys))
    for perm in perms:
        cur=dict(b); prev=f(cur)
        for k in perm:
            cur[k]=a[k]; new=f(cur); contrib[k]+=new-prev; prev=new
    for k in keys: contrib[k]/=len(perms)
    assert abs(sum(contrib.values())-(f(a)-f(b)))<1e-12
    return contrib,f(a),f(b)

# (i) synthetic median-input decomposition (task wording: 2025 vs other-years median)
a_syn=dict(n=m25['n'],p=m25['win'],mu_pos=m25['mu_pos'],mu_neg=m25['mu_neg'])
b_syn=dict(n=oth_med['n'],p=oth_med['win'],mu_pos=oth_med['mu_pos'],mu_neg=oth_med['mu_neg'])
con,fa,fb=shapley(a_syn,b_syn); d_syn=fa-fb; d_med=m25['net']-oth_med['net']
print(f"SHAPLEY_SYNTH_MEDIAN f_2025_median_inputs={fa:.4f} (median net={m25['net']:.4f}) "
      f"f_other_median_inputs={fb:.4f} (other median net={oth_med['net']:.4f}) "
      f"delta_synth={d_syn:.4f} delta_median_net={d_med:.4f} residual_median_vs_synth={d_med-d_syn:+.4f}")
print("SHAPLEY_SYNTH_MEDIAN contrib: "+" ".join(f"{k}={con[k]:+.4f}(share={con[k]/d_syn:.3f})" for k in con)
      +" [n=leg count, p=win rate, mu_pos=pos amplitude, mu_neg=neg amplitude/shallowness]")
# per-leg version (n fixed at 1): win/amplitude only
con1,fa1,fb1=shapley(dict(a_syn,n=1.0),dict(b_syn,n=1.0))
print(f"SHAPLEY_SYNTH_PERLEG net_per_leg_synth_2025={fa1:.4f} other={fb1:.4f} delta={fa1-fb1:.4f} contrib: "
      +" ".join(f"{k}={con1[k]:+.4f}(share={con1[k]/(fa1-fb1):.3f})" for k in ('p','mu_pos','mu_neg')))

# (ii) aggregate ratios pooled over seeds (exact; per seed-year averages)
def agg_factors(cost_idx,years):
    stats=seed_year_stats(cost_idx,years); ny=len(years)
    tot_n=sum(s['n'] for s in stats); tot_pos=sum(s['n_pos'] for s in stats)
    return dict(n=tot_n/(30*ny),p=tot_pos/tot_n,
                mu_pos=sum(s['pos_total'] for s in stats)/tot_pos,
                mu_neg=sum(s['neg_total'] for s in stats)/(tot_n-tot_pos),
                net_per_seed_year=sum(s['net'] for s in stats)/(30*ny),
                pos_total_per_seed_year=sum(s['pos_total'] for s in stats)/(30*ny),
                neg_total_per_seed_year=sum(s['neg_total'] for s in stats)/(30*ny))
agg25=agg_factors(1,{2025}); aggoth=agg_factors(1,set(oth_yrs))
con,fa,fb=shapley({k:agg25[k] for k in ('n','p','mu_pos','mu_neg')},
                  {k:aggoth[k] for k in ('n','p','mu_pos','mu_neg')})
print(f"AGG 2025 n_per_seed={agg25['n']:.2f} p={agg25['p']:.4f} mu_pos={agg25['mu_pos']:.4f} mu_neg={agg25['mu_neg']:.4f} "
      f"pos_total={agg25['pos_total_per_seed_year']:.4f} neg_total={agg25['neg_total_per_seed_year']:.4f} net={agg25['net_per_seed_year']:.4f}")
print(f"AGG other_per_year n_per_seed={aggoth['n']:.2f} p={aggoth['p']:.4f} mu_pos={aggoth['mu_pos']:.4f} mu_neg={aggoth['mu_neg']:.4f} "
      f"pos_total={aggoth['pos_total_per_seed_year']:.4f} neg_total={aggoth['neg_total_per_seed_year']:.4f} net={aggoth['net_per_seed_year']:.4f}")
print(f"SHAPLEY_AGG delta_net={fa-fb:.4f} contrib: "
      +" ".join(f"{k}={con[k]:+.4f}(share={con[k]/(fa-fb):.3f})" for k in con))

# (iii) per-seed Shapley: 2025 vs same seed's other-years pooled per-year average
oth_stats=seed_year_stats(1,set(oth_yrs)); per_seed_con=[]; per_seed_delta=[]
for sd in range(30):
    s25=year_stats[2025][sd]; so=oth_stats[sd]
    a=dict(n=float(s25['n']),p=s25['win'],mu_pos=s25['mu_pos'],mu_neg=s25['mu_neg'])
    b=dict(n=so['n']/5,p=so['win'],mu_pos=so['mu_pos'],mu_neg=so['mu_neg'])
    c,fa,fb=shapley(a,b); per_seed_con.append(c); per_seed_delta.append(fa-fb)
print(f"SHAPLEY_PERSEED delta_net_med={float(np.median(per_seed_delta)):.4f} "
      f"(p10={float(np.percentile(per_seed_delta,10)):.4f},p90={float(np.percentile(per_seed_delta,90)):.4f}) contrib_medians: "
      +" ".join(f"{k}={float(np.median([c[k] for c in per_seed_con])):+.4f}"
                f"(p10={float(np.percentile([c[k] for c in per_seed_con],10)):+.4f},"
                f"p90={float(np.percentile([c[k] for c in per_seed_con],90)):+.4f})" for k in ('n','p','mu_pos','mu_neg'))
      +" [medians of contributions need not sum to median delta]")
for k in ('n','p','mu_pos','mu_neg'):
    print(f"SHAPLEY_PERSEED frac_seeds_{k}_contrib_positive={float(np.mean([c[k]>0 for c in per_seed_con])):.3f} "
          f"frac_{k}_largest_contrib={float(np.mean([max(c,key=lambda kk:c[kk])==k for c in per_seed_con])):.3f}")

# cost sensitivity (compact): 2025 vs other-median at each tier
for ci,cost in enumerate(COSTS):
    ys={yr:seed_year_stats(ci,{yr}) for yr in range(2021,2027)}
    ym={yr:{k:medof(ys[yr],k) for k in ('n','pos_total','neg_total','net','win','mu_pos','mu_neg','net_per_leg')} for yr in ys}
    om={k:float(np.median([ym[yr][k] for yr in oth_yrs])) for k in ym[2025]}
    print(f"COSTSENS cost={cost:.4f} Y2025 net={ym[2025]['net']:.4f} pos={ym[2025]['pos_total']:.4f} neg={ym[2025]['neg_total']:.4f} "
          f"win={ym[2025]['win']:.3f} mu_pos={ym[2025]['mu_pos']:.4f} mu_neg={ym[2025]['mu_neg']:.4f} net_per_leg={ym[2025]['net_per_leg']:.4f} | "
          f"other_med net={om['net']:.4f} pos={om['pos_total']:.4f} neg={om['neg_total']:.4f} win={om['win']:.3f} "
          f"mu_pos={om['mu_pos']:.4f} mu_neg={om['mu_neg']:.4f} net_per_leg={om['net_per_leg']:.4f} | d_net={ym[2025]['net']-om['net']:+.4f}")

print("NOTE legs defined by entry year, exit<=window end; 2026 partial (to 2026-11-30, late-2026 entries still open excluded), 2021 from 2021-01-04")
print("NOTE c=w_entry*log(net_factor): amplitude in c mixes leg return log(net) and slot weight w_entry (winner-slot drift); YEARLEG_W separates the two descriptively")
print("NOTE median pos/neg leg c (med_pos/med_neg) is the typical leg and is NOT in the identity (means are); mean>>median gap = fat tail (4524)")
print("NOTE Shapley shares are accounting attribution of an ex-post year contrast, not causal/tradable; no threshold scanning, frozen rule unchanged")
# ---------- 4534: 2025 win rate by entry month and repeat-vs-first (0.5% tier) ----------
# Legs: entry year defined, exit<=e (4529 definition). c=w_entry*log(net), win c>0.
# Repeat definition (per seed): legs sorted chronologically by (entry_t, slot);
# a leg is REPEAT if the same stock index was selected in any earlier leg of the
# same seed (any prior year, regardless of that leg's exit), else FIRST.
# Ordinal = 1st/2nd/3rd+ selection of that stock within the seed.
# Note mechanical effect: 2021 legs are mostly FIRST (history starts 2021-01-04),
# repeat share rises with calendar time by construction; interpret cross-year
# repeat shares with that in mind. Same-year-repeat sensitivity also printed.
legs05=[]
for sd in range(30):
    lgs=sorted([l for l in rows[1]['legs_list'][sd] if l['exit_t']<=e],
               key=lambda l:(l['entry_t'],l['slot']))
    seen={}; seen_yr={}
    for l in lgs:
        yr=int(days[l['entry_t']][:4]); mo=int(days[l['entry_t']][5:7])
        l2=dict(l); l2['yr']=yr; l2['mo']=mo; l2['c']=leg_c(l)
        l2['ordinal']=seen.get(l['stock'],0)+1
        l2['repeat']=l2['ordinal']>1
        l2['repeat_sameyr']=seen_yr.get((yr,l['stock']),0)>0
        seen[l['stock']]=l2['ordinal']; seen_yr[(yr,l['stock'])]=seen_yr.get((yr,l['stock']),0)+1
        legs05.append(l2)
# replica gate vs 4529
c25=[l['c'] for l in legs05 if l['yr']==2025]
net25_med=medof(year_stats[2025],'net'); win25_med=medof(year_stats[2025],'win')
assert abs(net25_med-0.5008)<0.00005 and abs(win25_med-0.587)<0.0005
print(f"REPLICA_OK 4529 Y2025 net_med={net25_med:.4f} win_med={win25_med:.3f} legs_med={medof(year_stats[2025],'n'):.1f}")

def subset_stats(sel):
    """per-seed stats for legs matching sel(l); medians + pooled per-seed means."""
    per=[]
    for sd in range(30):
        ls=[l for l in legs05 if l['seed']==sd and sel(l)]
        c=np.array([l['c'] for l in ls]) if ls else np.array([])
        per.append(dict(n=len(ls),n_pos=int((c>0).sum()) if len(c) else 0,
                        net=float(c.sum()) if len(c) else 0.0,
                        pos=float(c[c>0].sum()) if len(c) else 0.0,
                        neg=float(c[c<0].sum()) if len(c) else 0.0,
                        win=float((c>0).mean()) if len(c) else float('nan')))
    tot_n=sum(x['n'] for x in per); tot_pos=sum(x['n_pos'] for x in per)
    return dict(
        n_med=float(np.median([x['n'] for x in per])),
        win_med=float(np.nanmedian([x['win'] for x in per])),
        win_p10=float(np.nanpercentile([x['win'] for x in per],10)),
        win_p90=float(np.nanpercentile([x['win'] for x in per],90)),
        net_med=float(np.median([x['net'] for x in per])),
        net_p10=float(np.percentile([x['net'] for x in per],10)),
        net_p90=float(np.percentile([x['net'] for x in per],90)),
        pos_med=float(np.median([x['pos'] for x in per])),
        neg_med=float(np.median([x['neg'] for x in per])),
        # pooled over seeds, per-seed mean (exact additivity across partitions)
        n_pool=tot_n/30, win_pool=tot_pos/tot_n if tot_n else float('nan'),
        net_pool=sum(x['net'] for x in per)/30,
        pos_pool=sum(x['pos'] for x in per)/30,
        neg_pool=sum(x['neg'] for x in per)/30,
        distinct_med=float(np.median([len({l['stock'] for l in legs05 if l['seed']==sd and sel(l)}) for sd in range(30)])),
    )

# --- month decomposition: 2025 vs other years (pooled per-year + median-of-yearly-medians) ---
tot25=subset_stats(lambda l:l['yr']==2025)
tototh_pool_net=sum(subset_stats(lambda l,yr=yr:l['yr']==yr)['net_pool'] for yr in oth_yrs)/5
print(f"MONTH_TOT 2025 n_med={tot25['n_med']:.1f} win_med={tot25['win_med']:.3f} net_med={tot25['net_med']:.4f} "
      f"net_pool_per_seed={tot25['net_pool']:.4f} win_pool={tot25['win_pool']:.3f} distinct_stocks_med={tot25['distinct_med']:.0f}")
print("MONTH_TABLE mo | 2025 n_med win_med(p10-p90) net_med net_pool share_of_2025_net_pool pos_pool neg_pool | "
      "other_pooled_per_year n win net | other_median_of_yearly_medians win net | d_win_vs_other_pool d_net_vs_other_pool")
month_rows={}
for mo in range(1,13):
    a=subset_stats(lambda l,mo=mo:l['yr']==2025 and l['mo']==mo)
    # other years pooled: divide pooled totals by 5 years (2026 has no Dec entries: window ends 2026-11-30)
    o=subset_stats(lambda l,mo=mo:l['yr']!=2025 and l['mo']==mo)
    yrs_with=[yr for yr in oth_yrs if any(l['yr']==yr and l['mo']==mo for l in legs05)]
    ny=len(yrs_with)
    o_n=o['n_pool']/ny; o_net=o['net_pool']/ny; o_win=o['win_pool']
    yearly=[subset_stats(lambda l,yr=yr,mo=mo:l['yr']==yr and l['mo']==mo) for yr in yrs_with]
    o_win_med=float(np.median([y['win_med'] for y in yearly]))
    o_net_med=float(np.median([y['net_med'] for y in yearly]))
    share=a['net_pool']/tot25['net_pool'] if tot25['net_pool']!=0 else float('nan')
    month_rows[mo]=dict(a=a,o_n=o_n,o_net=o_net,o_win=o_win,share=share,ny=ny)
    print(f"MONTH mo={mo:02d} 2025 n_med={a['n_med']:.1f} win_med={a['win_med']:.3f}({a['win_p10']:.3f}-{a['win_p90']:.3f}) "
          f"net_med={a['net_med']:.4f} net_pool={a['net_pool']:.4f} share_net={share:.3f} pos_pool={a['pos_pool']:.4f} neg_pool={a['neg_pool']:.4f} "
          f"win_pool={a['win_pool']:.3f} | other_pool/yr(ny={ny}) n={o_n:.1f} win={o_win:.3f} net={o_net:.4f} | "
          f"other_med_of_meds win={o_win_med:.3f} net={o_net_med:.4f} | d_win={a['win_pool']-o_win:+.3f} d_net={a['net_pool']-o_net:+.4f}")
# concentration across months, same calibre each year (pooled per-seed month nets)
def month_conc(yr):
    nets=np.array([subset_stats(lambda l,yr=yr,mo=mo:l['yr']==yr and l['mo']==mo)['net_pool'] for mo in range(1,13)])
    wins=np.array([subset_stats(lambda l,yr=yr,mo=mo:l['yr']==yr and l['mo']==mo)['win_pool'] for mo in range(1,13)])
    ns=np.array([subset_stats(lambda l,yr=yr,mo=mo:l['yr']==yr and l['mo']==mo)['n_pool'] for mo in range(1,13)])
    active=ns>0; nets_a=nets[active]; wins_a=wins[active]
    tot=nets_a.sum(); pos=nets_a[nets_a>0].sum()
    srt=np.sort(nets_a)[::-1]
    return dict(nets=nets,wins=wins,ns=ns,tot=tot,
                top1_share=srt[0]/tot if tot>0 else float('nan'),
                top3_share=srt[:3].sum()/tot if tot>0 else float('nan'),
                top3_of_pos=srt[:3].sum()/pos if pos>0 else float('nan'),
                n_pos_months=int((nets_a>0).sum()),n_active=int(active.sum()),
                n_win_gt50=int((wins_a>0.5).sum()),
                win_min=float(wins_a.min()),win_max=float(wins_a.max()),
                win_std=float(wins_a.std(ddof=1)),
                hhi_abs=float(((np.abs(nets_a)/np.abs(nets_a).sum())**2).sum()),
                best_mo=int(np.argmax(nets))+1,worst_mo=int(np.argmin(np.where(active,nets,np.inf)))+1)
for yr in range(2021,2027):
    mc=month_conc(yr)
    print(f"MONTHCONC yr={yr} net_pool={mc['tot']:.4f} active_months={mc['n_active']} pos_net_months={mc['n_pos_months']} "
          f"win_gt0.50_months={mc['n_win_gt50']} win_range={mc['win_min']:.3f}-{mc['win_max']:.3f} win_std_across_months={mc['win_std']:.3f} "
          f"top1_share_net={mc['top1_share']:.3f} top3_share_net={mc['top3_share']:.3f} top3_of_pos_months={mc['top3_of_pos']:.3f} "
          f"hhi_abs_net={mc['hhi_abs']:.3f} best_mo={mc['best_mo']:02d} worst_mo={mc['worst_mo']:02d}")
# halves / quarters 2025 vs other pooled
for label,mos in [('H1',range(1,7)),('H2',range(7,13)),('Q1',range(1,4)),('Q2',range(4,7)),('Q3',range(7,10)),('Q4',range(10,13))]:
    mos=set(mos)
    a=subset_stats(lambda l,mos=mos:l['yr']==2025 and l['mo'] in mos)
    o=subset_stats(lambda l,mos=mos:l['yr']!=2025 and l['mo'] in mos)
    ny=4 if label=='Q4' and 12 in mos else 5  # Dec missing 2026; Q4/H2 other pooled approx per available year-months, labelled
    print(f"PERIOD {label} 2025 n_med={a['n_med']:.1f} win_med={a['win_med']:.3f} win_pool={a['win_pool']:.3f} net_med={a['net_med']:.4f} "
          f"net_pool={a['net_pool']:.4f} share_net={a['net_pool']/tot25['net_pool']:.3f} | other_pool win={o['win_pool']:.3f} "
          f"net_per_year_approx={o['net_pool']/5:.4f} (2026 Dec absent, slight understate for H2/Q4)")

# --- repeat vs first ---
print("REPEAT_DEF per seed chronological (entry_t,slot); repeat=same stock selected in any earlier leg of same seed (any prior year); first=never before in seed")
for yr in list(range(2021,2027)):
    tot=subset_stats(lambda l,yr=yr:l['yr']==yr)
    for lab,sel in [('first',lambda l,yr=yr:l['yr']==yr and not l['repeat']),
                    ('repeat',lambda l,yr=yr:l['yr']==yr and l['repeat'])]:
        a=subset_stats(sel)
        print(f"REPEAT yr={yr} grp={lab} n_med={a['n_med']:.1f} n_share_pool={a['n_pool']/tot['n_pool']:.3f} "
              f"win_med={a['win_med']:.3f}({a['win_p10']:.3f}-{a['win_p90']:.3f}) win_pool={a['win_pool']:.3f} "
              f"net_med={a['net_med']:.4f} net_pool={a['net_pool']:.4f} share_of_year_net_pool={a['net_pool']/tot['net_pool'] if tot['net_pool']!=0 else float('nan'):.3f} "
              f"net_per_leg_pool={a['net_pool']/a['n_pool'] if a['n_pool'] else float('nan'):.4f} pos_pool={a['pos_pool']:.4f} neg_pool={a['neg_pool']:.4f} distinct_med={a['distinct_med']:.0f}")
# other years pooled per year
for lab,rep in [('first',False),('repeat',True)]:
    o=subset_stats(lambda l,rep=rep:l['yr']!=2025 and l['repeat']==rep)
    tot_o=subset_stats(lambda l:l['yr']!=2025)
    print(f"REPEAT yr=other_pool_per_year grp={lab} n_per_year={o['n_pool']/5:.1f} n_share={o['n_pool']/tot_o['n_pool']:.3f} "
          f"win_pool={o['win_pool']:.3f} net_per_year={o['net_pool']/5:.4f} share_of_other_net={o['net_pool']/tot_o['net_pool'] if tot_o['net_pool']!=0 else float('nan'):.3f} "
          f"net_per_leg={o['net_pool']/o['n_pool']:.4f}")
    # median of yearly medians
    ym=[subset_stats(lambda l,yr=yr,rep=rep:l['yr']==yr and l['repeat']==rep) for yr in oth_yrs]
    print(f"REPEAT yr=other_median_of_yearly_medians grp={lab} n_med={float(np.median([y['n_med'] for y in ym])):.1f} "
          f"win_med={float(np.median([y['win_med'] for y in ym])):.3f} net_med={float(np.median([y['net_med'] for y in ym])):.4f}")
# ordinal strata 2025 vs other
for lab,cond in [('ord1_first',lambda l:l['ordinal']==1),('ord2',lambda l:l['ordinal']==2),('ord3plus',lambda l:l['ordinal']>=3)]:
    a=subset_stats(lambda l,cond=cond:l['yr']==2025 and cond(l))
    o=subset_stats(lambda l,cond=cond:l['yr']!=2025 and cond(l))
    print(f"ORDINAL grp={lab} 2025 n_med={a['n_med']:.1f} n_share_pool={a['n_pool']/tot25['n_pool']:.3f} win_pool={a['win_pool']:.3f} win_med={a['win_med']:.3f} "
          f"net_pool={a['net_pool']:.4f} share_net={a['net_pool']/tot25['net_pool']:.3f} net_per_leg={a['net_pool']/a['n_pool'] if a['n_pool'] else float('nan'):.4f} | "
          f"other_pool win={o['win_pool']:.3f} net_per_year={o['net_pool']/5:.4f} net_per_leg={o['net_pool']/o['n_pool'] if o['n_pool'] else float('nan'):.4f}")
# same-year repeat sensitivity 2025
for lab,rep in [('first_in_year',False),('repeat_same_year',True)]:
    a=subset_stats(lambda l,rep=rep:l['yr']==2025 and l['repeat_sameyr']==rep)
    print(f"REPEAT_SAMEYR 2025 grp={lab} n_med={a['n_med']:.1f} n_share_pool={a['n_pool']/tot25['n_pool']:.3f} win_pool={a['win_pool']:.3f} "
          f"net_pool={a['net_pool']:.4f} share_net={a['net_pool']/tot25['net_pool']:.3f} net_per_leg={a['net_pool']/a['n_pool'] if a['n_pool'] else float('nan'):.4f}")
# month x repeat 2025 (pooled): repeat share and win by group within month
for mo in range(1,13):
    f=subset_stats(lambda l,mo=mo:l['yr']==2025 and l['mo']==mo and not l['repeat'])
    r=subset_stats(lambda l,mo=mo:l['yr']==2025 and l['mo']==mo and l['repeat'])
    print(f"MONTHxREPEAT 2025 mo={mo:02d} first n_pool={f['n_pool']:.1f} win_pool={f['win_pool']:.3f} net_pool={f['net_pool']:.4f} | "
          f"repeat n_pool={r['n_pool']:.1f} win_pool={r['win_pool']:.3f} net_pool={r['net_pool']:.4f} repeat_n_share={r['n_pool']/(f['n_pool']+r['n_pool']) if f['n_pool']+r['n_pool'] else float('nan'):.3f}")
# top repeat stocks 2025 pooled across seeds (concentration check)
from collections import Counter,defaultdict
cnt=Counter(); net_by=defaultdict(float); win_by=defaultdict(int)
for l in legs05:
    if l['yr']==2025 and l['repeat']:
        cnt[l['sym']]+=1; net_by[l['sym']]+=l['c']; win_by[l['sym']]+=int(l['c']>0)
top=cnt.most_common(10)
print("TOP_REPEAT_STOCKS_2025 pooled_across_30_seeds (count is seed-legs, max 30+ if multiple entries/seed): "
      +" ".join(f"{s}:n={n},win={win_by[s]/n:.2f},net_pool_per_seed={net_by[s]/30:.4f}" for s,n in top))
print(f"REPEAT_STOCK_BREADTH 2025 distinct_repeat_stocks_pooled={len(cnt)} repeat_legs_pooled={sum(cnt.values())} "
      f"top10_repeat_leg_share={sum(n for _,n in top)/max(sum(cnt.values()),1):.3f}")
print("NOTE month shares use pooled per-seed net (exact additivity); medians across seeds need not sum to yearly median")
print("NOTE other-years pooled divides by available years per month (Dec: 4, 2026 window ends 2026-11-30); 2026 partial year included in other")
print("NOTE repeat share mechanically rises over time (history accumulates from 2021); 2021 first-heavy by construction")
print("NOTE attribution only: month/repeat splits are ex-post accounting, not tradable signals; no threshold scanning")
# ---------- 4539: 2025 ordinal=2 legs by gap-since-first and month (0.5% tier) ----------
# Gap = entry_t(ordinal=2) - entry_t(ordinal=1) in panel trading days, same seed+stock.
# Bands fixed ex ante (no scanning): <=20, 21-60, 61-120, 121-250, >250 trading days.
# fast equivalent of subset_stats (pre-grouped by seed; identical arithmetic)
_legs_by_seed=[[l for l in legs05 if l['seed']==sd] for sd in range(30)]
def subset_stats2(sel):
    per=[]
    for sd in range(30):
        ls=[l for l in _legs_by_seed[sd] if sel(l)]
        c=np.array([l['c'] for l in ls]) if ls else np.array([])
        per.append(dict(n=len(ls),n_pos=int((c>0).sum()) if len(c) else 0,
                        net=float(c.sum()) if len(c) else 0.0,
                        pos=float(c[c>0].sum()) if len(c) else 0.0,
                        neg=float(c[c<0].sum()) if len(c) else 0.0,
                        win=float((c>0).mean()) if len(c) else float('nan'),
                        distinct=len({l['stock'] for l in ls})))
    tot_n=sum(x['n'] for x in per); tot_pos=sum(x['n_pos'] for x in per)
    return dict(n_med=float(np.median([x['n'] for x in per])),
        win_med=float(np.nanmedian([x['win'] for x in per])),
        win_p10=float(np.nanpercentile([x['win'] for x in per],10)),
        win_p90=float(np.nanpercentile([x['win'] for x in per],90)),
        net_med=float(np.median([x['net'] for x in per])),
        net_p10=float(np.percentile([x['net'] for x in per],10)),
        net_p90=float(np.percentile([x['net'] for x in per],90)),
        pos_med=float(np.median([x['pos'] for x in per])),
        neg_med=float(np.median([x['neg'] for x in per])),
        n_pool=tot_n/30, win_pool=tot_pos/tot_n if tot_n else float('nan'),
        net_pool=sum(x['net'] for x in per)/30,
        pos_pool=sum(x['pos'] for x in per)/30,
        neg_pool=sum(x['neg'] for x in per)/30,
        distinct_med=float(np.median([x['distinct'] for x in per])))
_first_t={}
for l in legs05:  # legs05 is per-seed chronological
    key=(l['seed'],l['stock'])
    if l['ordinal']==1:
        _first_t[key]=l['entry_t']; l['gap_td']=None; l['first_yr']=l['yr']
    else:
        ft=_first_t.get(key)
        l['gap_td']=(l['entry_t']-ft) if ft is not None else None
        l['first_yr']=int(days[ft][:4]) if ft is not None else None
assert all(l['gap_td'] is not None and l['gap_td']>0 for l in legs05 if l['ordinal']==2)
ord2_25=subset_stats2(lambda l:l['yr']==2025 and l['ordinal']==2)
# replica gate vs 4534 ORDINAL ord2: n_med=52.5 win_pool=0.599 net_pool=0.2434 share_net=0.491
assert abs(ord2_25['n_med']-52.5)<0.01 and abs(ord2_25['win_pool']-0.599)<0.0005, ord2_25
assert abs(ord2_25['net_pool']-0.2434)<0.00005 and abs(ord2_25['net_pool']/tot25['net_pool']-0.491)<0.0005
print(f"REPLICA_OK 4534 ORD2_2025 n_med={ord2_25['n_med']:.1f} n_pool={ord2_25['n_pool']:.1f} win_pool={ord2_25['win_pool']:.3f} "
      f"win_med={ord2_25['win_med']:.3f} net_pool={ord2_25['net_pool']:.4f} share_of_2025_net={ord2_25['net_pool']/tot25['net_pool']:.3f} "
      f"net_per_leg={ord2_25['net_pool']/ord2_25['n_pool']:.4f} distinct_med={ord2_25['distinct_med']:.0f}")
print("GAP_DEF gap_td=entry_t(ord2)-entry_t(ord1) panel trading days same seed+stock; bands <=20/21-60/61-120/121-250/>250 fixed ex ante")
def gap_quant(sel,label):
    g=np.array([l['gap_td'] for l in legs05 if sel(l)],dtype=float)
    if len(g)==0:
        print(f"GAPDIST {label} n_pooled=0"); return
    print(f"GAPDIST {label} n_pooled={len(g)} n_per_seed={len(g)/30:.1f} min={g.min():.0f} p10={np.percentile(g,10):.0f} "
          f"p25={np.percentile(g,25):.0f} med={np.median(g):.0f} p75={np.percentile(g,75):.0f} p90={np.percentile(g,90):.0f} max={g.max():.0f} mean={g.mean():.1f}")
gap_quant(lambda l:l['yr']==2025 and l['ordinal']==2,"2025_ord2")
for yr in range(2021,2027):
    gap_quant(lambda l,yr=yr:l['yr']==yr and l['ordinal']==2,f"yr{yr}_ord2")
gap_quant(lambda l:l['yr']!=2025 and l['ordinal']==2,"other_pooled_ord2")
# first-entry year of 2025 ord2 legs (where the first selection happened)
for fyr in range(2021,2026):
    a=subset_stats2(lambda l,fyr=fyr:l['yr']==2025 and l['ordinal']==2 and l['first_yr']==fyr)
    if a['n_pool']>0:
        print(f"FIRSTYR 2025_ord2 first_yr={fyr} n_pool={a['n_pool']:.1f} n_share_ord2={a['n_pool']/ord2_25['n_pool']:.3f} "
              f"win_pool={a['win_pool']:.3f} net_pool={a['net_pool']:.4f} share_ord2_net={a['net_pool']/ord2_25['net_pool']:.3f} "
              f"net_per_leg={a['net_pool']/a['n_pool']:.4f}")
BANDS=[('le20',0,20),('21_60',21,60),('61_120',61,120),('121_250',121,250),('gt250',251,10**9)]
print("GAPBAND_TABLE band | 2025_ord2 n_med n_pool share_ord2_legs win_med win_pool net_med net_pool share_ord2_net share_2025_net net_per_leg pos_pool neg_pool | other_ord2_pool_per_year n win net net_per_leg share_other_ord2_net | d_win d_net_per_leg")
ord2_oth=subset_stats2(lambda l:l['yr']!=2025 and l['ordinal']==2)
for lab,lo,hi in BANDS:
    a=subset_stats2(lambda l,lo=lo,hi=hi:l['yr']==2025 and l['ordinal']==2 and lo<=l['gap_td']<=hi)
    o=subset_stats2(lambda l,lo=lo,hi=hi:l['yr']!=2025 and l['ordinal']==2 and lo<=l['gap_td']<=hi)
    print(f"GAPBAND band={lab} 2025 n_med={a['n_med']:.1f} n_pool={a['n_pool']:.1f} n_share_ord2={a['n_pool']/ord2_25['n_pool'] if ord2_25['n_pool'] else float('nan'):.3f} "
          f"win_med={a['win_med']:.3f}({a['win_p10']:.3f}-{a['win_p90']:.3f}) win_pool={a['win_pool']:.3f} net_med={a['net_med']:.4f} net_pool={a['net_pool']:.4f} "
          f"share_ord2_net={a['net_pool']/ord2_25['net_pool']:.3f} share_2025_net={a['net_pool']/tot25['net_pool']:.3f} "
          f"net_per_leg={a['net_pool']/a['n_pool'] if a['n_pool'] else float('nan'):.4f} pos_pool={a['pos_pool']:.4f} neg_pool={a['neg_pool']:.4f} | "
          f"other/yr n={o['n_pool']/5:.1f} n_share_other_ord2={o['n_pool']/ord2_oth['n_pool'] if ord2_oth['n_pool'] else float('nan'):.3f} win_pool={o['win_pool']:.3f} "
          f"net_per_year={o['net_pool']/5:.4f} share_other_ord2_net={o['net_pool']/ord2_oth['net_pool'] if ord2_oth['net_pool']!=0 else float('nan'):.3f} "
          f"net_per_leg={o['net_pool']/o['n_pool'] if o['n_pool'] else float('nan'):.4f} | d_win={a['win_pool']-o['win_pool']:+.3f} "
          f"d_net_per_leg={(a['net_pool']/a['n_pool'] if a['n_pool'] else float('nan'))-(o['net_pool']/o['n_pool'] if o['n_pool'] else float('nan')):+.4f}")
# coarse split <=60 vs >60 (sum of fixed bands, descriptive)
for lab,cond in [('le60',lambda l:l['gap_td']<=60),('gt60',lambda l:l['gap_td']>60),
                 ('le120',lambda l:l['gap_td']<=120),('gt120',lambda l:l['gap_td']>120)]:
    a=subset_stats2(lambda l,cond=cond:l['yr']==2025 and l['ordinal']==2 and cond(l))
    o=subset_stats2(lambda l,cond=cond:l['yr']!=2025 and l['ordinal']==2 and cond(l))
    print(f"GAPCOARSE grp={lab} 2025 n_pool={a['n_pool']:.1f} n_share_ord2={a['n_pool']/ord2_25['n_pool']:.3f} win_pool={a['win_pool']:.3f} "
          f"net_pool={a['net_pool']:.4f} share_ord2_net={a['net_pool']/ord2_25['net_pool']:.3f} net_per_leg={a['net_pool']/a['n_pool'] if a['n_pool'] else float('nan'):.4f} | "
          f"other win_pool={o['win_pool']:.3f} net_per_year={o['net_pool']/5:.4f} net_per_leg={o['net_pool']/o['n_pool'] if o['n_pool'] else float('nan'):.4f} "
          f"n_share_other_ord2={o['n_pool']/ord2_oth['n_pool']:.3f}")
# gap-band concentration per year (ord2 only, pooled per-seed band nets)
for yr in range(2021,2027):
    nets=np.array([subset_stats2(lambda l,yr=yr,lo=lo,hi=hi:l['yr']==yr and l['ordinal']==2 and lo<=l['gap_td']<=hi)['net_pool'] for _,lo,hi in BANDS])
    wins=np.array([subset_stats2(lambda l,yr=yr,lo=lo,hi=hi:l['yr']==yr and l['ordinal']==2 and lo<=l['gap_td']<=hi)['win_pool'] for _,lo,hi in BANDS])
    ns=np.array([subset_stats2(lambda l,yr=yr,lo=lo,hi=hi:l['yr']==yr and l['ordinal']==2 and lo<=l['gap_td']<=hi)['n_pool'] for _,lo,hi in BANDS])
    tot=nets.sum(); srt=np.sort(nets)[::-1]; pos=nets[nets>0].sum()
    print(f"GAPCONC yr={yr} ord2_net_pool={tot:.4f} ord2_n_pool={ns.sum():.1f} pos_bands={int((nets>0).sum())}/5 "
          f"top1_band_share_net={srt[0]/tot if tot>0 else float('nan'):.3f} top2_share_net={srt[:2].sum()/tot if tot>0 else float('nan'):.3f} "
          f"top2_of_pos_bands={srt[:2].sum()/pos if pos>0 else float('nan'):.3f} "
          f"hhi_abs_net={float(((np.abs(nets)/np.abs(nets).sum())**2).sum()) if np.abs(nets).sum()>0 else float('nan'):.3f} "
          f"band_nets="+" ".join(f"{lab}:{v:.4f}" for (lab,_,_),v in zip(BANDS,nets))+" band_wins="+" ".join(f"{lab}:{v:.3f}" for (lab,_,_),v in zip(BANDS,wins)))
# per-year ord2 headline (same calibre)
for yr in range(2021,2027):
    a=subset_stats2(lambda l,yr=yr:l['yr']==yr and l['ordinal']==2)
    ty=subset_stats2(lambda l,yr=yr:l['yr']==yr)
    print(f"ORD2YR yr={yr} n_med={a['n_med']:.1f} n_pool={a['n_pool']:.1f} n_share_year={a['n_pool']/ty['n_pool']:.3f} win_pool={a['win_pool']:.3f} "
          f"win_med={a['win_med']:.3f} net_pool={a['net_pool']:.4f} share_year_net={a['net_pool']/ty['net_pool'] if ty['net_pool']!=0 else float('nan'):.3f} "
          f"net_per_leg={a['net_pool']/a['n_pool'] if a['n_pool'] else float('nan'):.4f}")
print(f"ORD2YR yr=other_pool_per_year n_per_year={ord2_oth['n_pool']/5:.1f} win_pool={ord2_oth['win_pool']:.3f} "
      f"net_per_year={ord2_oth['net_pool']/5:.4f} net_per_leg={ord2_oth['net_pool']/ord2_oth['n_pool']:.4f}")
# month decomposition of ord2: 2025 vs other years ord2 same month
print("MONTH_ORD2_TABLE mo | 2025_ord2 n_med n_pool win_med win_pool net_pool share_ord2_net share_2025_net net_per_leg | other_ord2_pool_per_year(ny) n win net net_per_leg | d_win d_net")
for mo in range(1,13):
    a=subset_stats2(lambda l,mo=mo:l['yr']==2025 and l['ordinal']==2 and l['mo']==mo)
    o=subset_stats2(lambda l,mo=mo:l['yr']!=2025 and l['ordinal']==2 and l['mo']==mo)
    yrs_with=[yr for yr in oth_yrs if any(l['yr']==yr and l['ordinal']==2 and l['mo']==mo for l in legs05)]
    ny=len(yrs_with)
    print(f"MONTH_ORD2 mo={mo:02d} 2025 n_med={a['n_med']:.1f} n_pool={a['n_pool']:.1f} win_med={a['win_med']:.3f}({a['win_p10']:.3f}-{a['win_p90']:.3f}) "
          f"win_pool={a['win_pool']:.3f} net_med={a['net_med']:.4f} net_pool={a['net_pool']:.4f} share_ord2_net={a['net_pool']/ord2_25['net_pool']:.3f} "
          f"share_2025_net={a['net_pool']/tot25['net_pool']:.3f} net_per_leg={a['net_pool']/a['n_pool'] if a['n_pool'] else float('nan'):.4f} "
          f"pos_pool={a['pos_pool']:.4f} neg_pool={a['neg_pool']:.4f} | other/yr(ny={ny}) n={o['n_pool']/ny if ny else float('nan'):.1f} win={o['win_pool']:.3f} "
          f"net={o['net_pool']/ny if ny else float('nan'):.4f} net_per_leg={o['net_pool']/o['n_pool'] if o['n_pool'] else float('nan'):.4f} | "
          f"d_win={a['win_pool']-o['win_pool']:+.3f} d_net={a['net_pool']-(o['net_pool']/ny if ny else 0):+.4f}")
# month concentration of ord2 per year
for yr in range(2021,2027):
    nets=np.array([subset_stats2(lambda l,yr=yr,mo=mo:l['yr']==yr and l['ordinal']==2 and l['mo']==mo)['net_pool'] for mo in range(1,13)])
    wins=np.array([subset_stats2(lambda l,yr=yr,mo=mo:l['yr']==yr and l['ordinal']==2 and l['mo']==mo)['win_pool'] for mo in range(1,13)])
    ns=np.array([subset_stats2(lambda l,yr=yr,mo=mo:l['yr']==yr and l['ordinal']==2 and l['mo']==mo)['n_pool'] for mo in range(1,13)])
    active=ns>0; nets_a=nets[active]; wins_a=wins[active]; tot=nets_a.sum(); pos=nets_a[nets_a>0].sum(); srt=np.sort(nets_a)[::-1]
    print(f"MONTHCONC_ORD2 yr={yr} ord2_net_pool={tot:.4f} active_months={int(active.sum())} pos_net_months={int((nets_a>0).sum())} "
          f"win_gt0.50_months={int((wins_a>0.5).sum())} win_range={wins_a.min():.3f}-{wins_a.max():.3f} win_std={wins_a.std(ddof=1) if len(wins_a)>1 else float('nan'):.3f} "
          f"top1_share_net={srt[0]/tot if tot>0 else float('nan'):.3f} top3_share_net={srt[:3].sum()/tot if tot>0 else float('nan'):.3f} "
          f"top3_of_pos_months={srt[:3].sum()/pos if pos>0 else float('nan'):.3f} "
          f"hhi_abs_net={float(((np.abs(nets_a)/np.abs(nets_a).sum())**2).sum()):.3f} best_mo={int(np.argmax(nets))+1:02d}")
# halves/quarters ord2 2025 vs other
for label,mos in [('H1',range(1,7)),('H2',range(7,13)),('Q1',range(1,4)),('Q2',range(4,7)),('Q3',range(7,10)),('Q4',range(10,13))]:
    mos=set(mos)
    a=subset_stats2(lambda l,mos=mos:l['yr']==2025 and l['ordinal']==2 and l['mo'] in mos)
    o=subset_stats2(lambda l,mos=mos:l['yr']!=2025 and l['ordinal']==2 and l['mo'] in mos)
    print(f"PERIOD_ORD2 {label} 2025 n_pool={a['n_pool']:.1f} win_pool={a['win_pool']:.3f} net_pool={a['net_pool']:.4f} "
          f"share_ord2_net={a['net_pool']/ord2_25['net_pool']:.3f} net_per_leg={a['net_pool']/a['n_pool'] if a['n_pool'] else float('nan'):.4f} | "
          f"other win_pool={o['win_pool']:.3f} net_per_year_approx={o['net_pool']/5:.4f} net_per_leg={o['net_pool']/o['n_pool'] if o['n_pool'] else float('nan'):.4f} (2026 Dec absent)")
# gap x half-year coarse (is short-gap strength a single half?)
for lab,mos in [('H1',set(range(1,7))),('H2',set(range(7,13)))]:
    for glab,cond in [('le60',lambda l:l['gap_td']<=60),('gt60',lambda l:l['gap_td']>60)]:
        a=subset_stats2(lambda l,mos=mos,cond=cond:l['yr']==2025 and l['ordinal']==2 and l['mo'] in mos and cond(l))
        print(f"GAPxHALF 2025 {lab} {glab} n_pool={a['n_pool']:.1f} win_pool={a['win_pool']:.3f} net_pool={a['net_pool']:.4f} "
              f"share_ord2_net={a['net_pool']/ord2_25['net_pool']:.3f} net_per_leg={a['net_pool']/a['n_pool'] if a['n_pool'] else float('nan'):.4f}")
# top ord2 stocks 2025 pooled
from collections import Counter as _Counter, defaultdict as _dd
cnt2=_Counter(); net2=_dd(float); win2=_dd(int)
for l in legs05:
    if l['yr']==2025 and l['ordinal']==2:
        cnt2[l['sym']]+=1; net2[l['sym']]+=l['c']; win2[l['sym']]+=int(l['c']>0)
top2=cnt2.most_common(10)
print("TOP_ORD2_STOCKS_2025 pooled_across_30_seeds: "+" ".join(f"{s}:n={n},win={win2[s]/n:.2f},net_pool_per_seed={net2[s]/30:.4f}" for s,n in top2))
print(f"ORD2_STOCK_BREADTH 2025 distinct_ord2_stocks_pooled={len(cnt2)} ord2_legs_pooled={sum(cnt2.values())} "
      f"top10_ord2_leg_share={sum(n for _,n in top2)/max(sum(cnt2.values()),1):.3f} "
      f"top2_net_share_of_2025_net={sum(sorted(net2.values(),reverse=True)[:2])/30/tot25['net_pool']:.3f}")
print("NOTE ord2 share mechanically constrained early (history from 2021-01-04); other-years pool includes 2021 with few ord2 legs and 2026 partial year")
print("NOTE gap bands/months are ex-post accounting splits of frozen legs, not tradable filters; no threshold scanning, frozen rule unchanged")
print("formal_pass=0 (2025 ordinal=2 gap/month attribution only; frozen rule unchanged, 62 remains paper-only)")
