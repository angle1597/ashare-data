#!/usr/bin/env python3
"""4514 62 alpha cost-breakpoint by-year audit (continuation of 4509).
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
    eq=np.zeros(L_); legs=0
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
        eq[t-s]=v.sum()
    return eq,legs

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
                xvol=float(x.std(ddof=1)),resid_vol=float(np.sqrt(s2)))
bench_wk={r:weekly_log(b) for r,b in bench.items()}
for rate in COSTS:
    bw=bench_wk[rate]
    print(f"BENCHWK rate={rate:.4f} n={len(bw)} mean_wk={bw.mean():.5f} vol_wk={bw.std(ddof=1):.4f} week_t={tstat(bw):.3f}")

rows=[]
for cost in COSTS:
    rr=[run62(sd,cost) for sd in range(30)]
    eqs=np.array([x[0] for x in rr]); legs=[x[1] for x in rr]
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
             seed_t_med=float(np.median(st)),seed_t_gt196=float((st>1.96).mean()),y=y,x=x,eqs=eqs)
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
print("NOTE yearly n~47-53 weeks: single-year t/breakpoint very noisy, descriptive only; OLS t no autocorr/HAC correction")
print("NOTE breakpoint outside [0.25%,1%] is linear extrapolation of 4 tiers, not simulated; negative bp means t<1.96 even at zero/negative cost in linear approx")
print("NOTE median curve not tradable; burst-day variant in-sample-inspired, no true OOS; no threshold scanning, frozen rule unchanged")
print("formal_pass=0 (by-year breakpoint audit only; 62 remains paper-only)")
