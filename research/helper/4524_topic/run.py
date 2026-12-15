#!/usr/bin/env python3
"""4524 62 2025 alpha leg-level concentration audit (continuation of 4519).
Base engine/output copied from 4519; added LEG section: per-seed 2025-entry legs,
log contribution c=w_entry*log(net_factor) (w_entry=slot cap / marked NAV at entry),
excess vs matched-cost bench over the holding window, top1/3/5/10 shares of net and
positive sums, repeat-stock contribution, and ex-post removal of top legs (slot in
cash, same subsequent legs, no re-picking) -> reconstructed median curve alpha/t.
Attribution only, frozen rule unchanged, formal_pass=0.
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

# ---------- 4524: 2025 leg-level concentration audit ----------
# Replica gate vs 4519 before interpreting leg numbers:
assert abs(decomp['Y2025']['alpha']*52-0.3506)<0.00015 and abs(decomp['Y2025']['t_alpha']-2.34)<0.015
assert abs(decomp['Y2025']['resid_vol']-0.0207)<0.00015
print(f"REPLICA_OK 4519 Y2025 alpha_ann={decomp['Y2025']['alpha']*52:.4f} t={decomp['Y2025']['t_alpha']:.2f} "
      f"sigma_eps={decomp['Y2025']['resid_vol']:.4f} se={decomp['Y2025']['se_alpha']:.5f}")
def leg_c(lg,cost):
    # c: entry-weight log net contribution; c_ex: same minus matched-cost bench log over hold
    bnav=bench[cost]; blog=float(np.log(bnav[lg['exit_t']-s]/bnav[lg['entry_t']-s]))
    return lg['w_entry']*float(np.log(lg['net'])), lg['w_entry']*(float(np.log(lg['net']))-blog), blog
def reconstruct(leg_list,removed_ids):
    # removed legs: slot in cash (factor 1, flat mark), same subsequent legs, no re-picking
    by_slot={j:sorted([l for l in leg_list if l['slot']==j],key=lambda l:l['entry_t']) for j in range(8)}
    eq=np.zeros(L_)
    state={j:dict(cap=0.125,idx=0,active=None,cap_entry=0.125) for j in range(8)}
    for t in range(s,e+1):
        tot=0.0
        for j in range(8):
            st=state[j]; lst=by_slot[j]
            if st['active'] is not None and t>=st['active']['exit_t']:
                lg=st['active']; st['cap']=st['cap_entry']*(1.0 if id(lg) in removed_ids else lg['net']); st['active']=None
            if st['active'] is None and st['idx']<len(lst) and lst[st['idx']]['entry_t']==t:
                st['active']=lst[st['idx']]; st['idx']+=1; st['cap_entry']=st['cap']
            if st['active'] is not None:
                lg=st['active']
                tot+=st['cap_entry'] if id(lg) in removed_ids else st['cap_entry']*float(P[t,lg['stock']]/P[lg['entry_t'],lg['stock']])
            else:
                tot+=st['cap']
        eq[t-s]=tot
    return eq
# reconstruction sanity at 0.5%
maxdiff=max(float(np.max(np.abs(reconstruct(rows[1]['legs_list'][sd],set())-rows[1]['eqs'][sd]))) for sd in range(30))
assert maxdiff<1e-9, maxdiff
print(f"RECON_OK max_abs_diff_vs_engine_0.5pct={maxdiff:.2e} (30 seeds)")
def conc_stats(cost,yr):
    per=[]
    for sd in range(30):
        lgs=[l for l in rows[[r['cost'] for r in rows].index(cost)]['legs_list'][sd]
             if int(days[l['entry_t']][:4])==yr and l['exit_t']<=e]
        cs=np.array([leg_c(l,cost)[0] for l in lgs]); cex=np.array([leg_c(l,cost)[1] for l in lgs])
        o=np.argsort(-cs); cs_s=cs[o]; oex=np.argsort(-cex); cex_s=cex[oex]
        net=cs.sum(); pos=cs[cs>0].sum(); netex=cex.sum(); posex=cex[cex>0].sum()
        per.append(dict(n=len(lgs),net=net,pos=pos,netex=netex,
                        **{f'top{k}_net':float(cs_s[:k].sum()/net) for k in (1,3,5,10,20)},
                        **{f'top{k}_pos':float(cs_s[:k].sum()/pos) for k in (1,3,5,10,20)},
                        **{f'top{k}_exnet':float(cex_s[:k].sum()/netex) for k in (5,10)},
                        top1_gross=float(lgs[o[0]]['gross']),win=float((cs>0).mean())))
    return per
def med(per,k): return float(np.median([p[k] for p in per]))
def pctl(per,k,q): return float(np.percentile([p[k] for p in per],q))
for cost in COSTS:
    per=conc_stats(cost,2025)
    print(f"CONC25 cost={cost:.4f} legs_med={med(per,'n'):.0f} sum_c_net_med={med(per,'net'):.4f} sum_c_pos_med={med(per,'pos'):.4f} "
          f"sum_cex_net_med={med(per,'netex'):.4f} winrate_med={med(per,'win'):.3f} top1_gross_med={med(per,'top1_gross'):.4f} "
          +" ".join(f"top{k}_share_net_med={med(per,f'top{k}_net'):.3f}(p10={pctl(per,f'top{k}_net',10):.3f},p90={pctl(per,f'top{k}_net',90):.3f})" for k in (1,3,5,10,20))
          +" ".join(f"top{k}_share_pos_med={med(per,f'top{k}_pos'):.3f}" for k in (5,10))
          +" ".join(f"top{k}_exshare_net_med={med(per,f'top{k}_exnet'):.3f}" for k in (5,10))
          +f" equal_share_top5={5/med(per,'n'):.3f} equal_share_top10={10/med(per,'n'):.3f}")
# other years concentration context at 0.5%
for yr in range(2021,2027):
    per=conc_stats(0.005,yr)
    print(f"YEARCONC yr={yr} legs_med={med(per,'n'):.0f} sum_c_net_med={med(per,'net'):.4f} "
          f"top5_share_net_med={med(per,'top5_net'):.3f} top10_share_net_med={med(per,'top10_net'):.3f} "
          f"top5_share_pos_med={med(per,'top5_pos'):.3f} top1_gross_med={med(per,'top1_gross'):.4f}")
# repeat-stock contribution 2025 at 0.5%, per seed
per_rep=[]
for sd in range(30):
    lgs=[l for l in rows[1]['legs_list'][sd] if int(days[l['entry_t']][:4])==2025 and l['exit_t']<=e]
    agg={}
    for l in lgs:
        c=leg_c(l,0.005)[0]; a=agg.setdefault(l['stock'],dict(n=0,c=0.0,sym=l['sym'])); a['n']+=1; a['c']+=c
    net=sum(a['c'] for a in agg.values()); pos=sum(a['c'] for a in agg.values() if a['c']>0)
    rep=[a for a in agg.values() if a['n']>=2]; rep3=[a for a in agg.values() if a['n']>=3]
    top_stock=max(agg.values(),key=lambda a:a['c'])
    per_rep.append(dict(n=len(lgs),uniq=len(agg),rep_stocks=len(rep),rep_legs=sum(a['n'] for a in rep),
                        rep_share_net=sum(a['c'] for a in rep)/net,rep3_share_net=sum(a['c'] for a in rep3)/net,
                        top_stock_share_net=top_stock['c']/net,top_stock_n=top_stock['n'],
                        max_count=max(a['n'] for a in agg.values())))
print(f"REPEAT25 cost=0.0050 legs_med={med(per_rep,'n'):.0f} uniq_stocks_med={med(per_rep,'uniq'):.0f} "
      f"repeat_stocks_med={med(per_rep,'rep_stocks'):.0f} repeat_legs_med={med(per_rep,'rep_legs'):.0f} "
      f"repeat_share_net_med={med(per_rep,'rep_share_net'):.3f}(p10={pctl(per_rep,'rep_share_net',10):.3f},p90={pctl(per_rep,'rep_share_net',90):.3f}) "
      f"repeat3_share_net_med={med(per_rep,'rep3_share_net'):.3f} top_stock_share_net_med={med(per_rep,'top_stock_share_net'):.3f} "
      f"top_stock_legs_med={med(per_rep,'top_stock_n'):.0f} max_count_med={med(per_rep,'max_count'):.0f}")
# removal: top-k 2025-entry legs per seed -> cash, median curve alpha/t (2025 + full), each cost
for ci,cost in enumerate(COSTS):
    base_y=rows[ci]['y']; base25=ols(base_y[wk_yr==2025],rows[ci]['x'][wk_yr==2025]); basef=rows[ci]['r']
    for k in (1,3,5,10,20):
        eqs_new=[]
        for sd in range(30):
            lgs=[l for l in rows[ci]['legs_list'][sd] if int(days[l['entry_t']][:4])==2025 and l['exit_t']<=e]
            lgs_sorted=sorted(lgs,key=lambda l:-leg_c(l,cost)[0])
            removed={id(l) for l in lgs_sorted[:k]}
            eqs_new.append(reconstruct(rows[ci]['legs_list'][sd],removed))
        med_curve=np.median(np.array(eqs_new),axis=0); yy=weekly_log(med_curve); xx=rows[ci]['x']
        q25=ols(yy[wk_yr==2025],xx[wk_yr==2025]); qf=ols(yy,xx)
        print(f"REMOVE25 cost={cost:.4f} top{k} alpha25_ann={q25['alpha']*52:.4f}(base={base25['alpha']*52:.4f}) t25={q25['t_alpha']:.2f}(base={base25['t_alpha']:.2f}) "
              f"beta25={q25['beta']:.4f} alpha_full_ann={qf['alpha']*52:.4f}(base={basef['alpha']*52:.4f}) t_full={qf['t_alpha']:.2f}(base={basef['t_alpha']:.2f}) "
              f"term_med={float(np.median(np.array(eqs_new)[:,-1])):.4f}(base={rows[ci]['term']:.4f})")
# removal of all legs of top repeat stock (by summed c) 2025, 0.5%
eqs_new=[]
for sd in range(30):
    lgs=[l for l in rows[1]['legs_list'][sd] if int(days[l['entry_t']][:4])==2025 and l['exit_t']<=e]
    agg={}
    for l in lgs: agg[l['stock']]=agg.get(l['stock'],0.0)+leg_c(l,0.005)[0]
    top_stock=max(agg,key=lambda kk:agg[kk])
    removed={id(l) for l in lgs if l['stock']==top_stock}
    eqs_new.append(reconstruct(rows[1]['legs_list'][sd],removed))
med_curve=np.median(np.array(eqs_new),axis=0); yy=weekly_log(med_curve)
q25=ols(yy[wk_yr==2025],x05[wk_yr==2025]); qf=ols(yy,x05)
print(f"REMOVE25 cost=0.0050 top_stock_all_legs alpha25_ann={q25['alpha']*52:.4f} t25={q25['t_alpha']:.2f} "
      f"alpha_full_ann={qf['alpha']*52:.4f} t_full={qf['t_alpha']:.2f} term_med={float(np.median(np.array(eqs_new)[:,-1])):.4f}")
# context: top5 removal effect on own-year alpha, each year, 0.5%
for yr in range(2021,2027):
    eqs_new=[]
    for sd in range(30):
        lgs=[l for l in rows[1]['legs_list'][sd] if int(days[l['entry_t']][:4])==yr and l['exit_t']<=e]
        removed={id(l) for l in sorted(lgs,key=lambda l:-leg_c(l,0.005)[0])[:5]}
        eqs_new.append(reconstruct(rows[1]['legs_list'][sd],removed))
    yy=weekly_log(np.median(np.array(eqs_new),axis=0)); m=wk_yr==yr
    q=ols(yy[m],x05[m]); qb=ols(y05[m],x05[m])
    print(f"YEARREMOVE_TOP5 yr={yr} alpha_ann={q['alpha']*52:.4f}(base={qb['alpha']*52:.4f}) t={q['t_alpha']:.2f}(base={qb['t_alpha']:.2f})")
# example: seed0 top10 2025 legs at 0.5% (illustrative only, stats above are 30-seed medians)
lgs0=sorted([l for l in rows[1]['legs_list'][0] if int(days[l['entry_t']][:4])==2025 and l['exit_t']<=e],key=lambda l:-leg_c(l,0.005)[0])
for rank,l in enumerate(lgs0[:10],1):
    c,cex,blog=leg_c(l,0.005)
    print(f"TOPLEG_SEED0 rank={rank} sym={l['sym']} entry={days[l['entry_t']]} exit={days[l['exit_t']]} gross={l['gross']:.4f} "
          f"net={l['net']:.4f} w_entry={l['w_entry']:.4f} c={c:.4f} c_ex={cex:.4f}")
print("NOTE leg c=w_entry*log(net_factor) is an entry-weighted log attribution, sum_c != portfolio log return exactly (8-slot compounding/marks); shares are concentration diagnostics")
print("NOTE 2025 legs defined by entry year; legs entered late-2024 exiting in 2025 and entered late-2025 exiting in 2026 cross the weekly-alpha year boundary")
print("NOTE removal is ex-post (top legs known after the fact, slot in cash, no re-picking/RNG change); it measures dependence, not a tradable rule")

print("NOTE yearly n~47-53 weeks: single-year t/breakpoint very noisy, descriptive only; OLS t no autocorr/HAC correction")
print("NOTE breakpoint outside [0.25%,1%] is linear extrapolation of 4 tiers, not simulated; negative bp means t<1.96 even at zero/negative cost in linear approx")
print("NOTE median curve not tradable; burst-day variant in-sample-inspired, no true OOS; no threshold scanning, frozen rule unchanged")
print("formal_pass=0 (2025 leg concentration attribution only; frozen rule unchanged, 62 remains paper-only)")
