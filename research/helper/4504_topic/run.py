#!/usr/bin/env python3
"""4504 candidate vs mainboard equal-weight benchmark yearly correlation/beta audit.
Mechanism: if 62/548 are just market exposure, weekly beta~exposure, corr/R2 high and alpha~0;
 if selection adds return, alpha>0 with beta well below exposure-implied level. Audit only, formal_pass=0.
Reuse 4494 canonical PIT EW benchmark (gross 1.3380 / 0.5% cost 1.2434 assert) and 4486/4499
62 (t close -> t+10 close, 8 slots) / 548 (pubDate+1 open -> t+4 close, sequential, idle cash) engines,
30 seeds, costs 0.25/0.5/1% matched candidate-vs-bench. Baseline assert 62=2.7307, 548=1.9259 (0.5%).
Weekly returns: ISO-week last NAV, log diff (302 weeks), primary = 30-seed pointwise median curve;
 per-seed full-sample distribution alongside (median curve not tradable). Week assigned to year/segment
 by week-end date. OLS y=alpha+beta*x weekly; alpha also x52 annualised (approx, log). t = OLS SE
 (descriptive; weekly returns autocorrelated/non-normal, no significance claim).
548 exposure ~0.10: primary weekly series INCLUDES idle-cash weeks (y=0 while bench moves), which
 mechanically shrinks beta/corr toward 0; sensitivity = exposed weeks only (>=15/30 seeds held a
 position on >=1 trading day in the week interval), plus per-seed exposed-only median.
Run: python3 run.py > output.txt (read-only local 18w-work panel + fin_bs)
"""

import pathlib, datetime, warnings, bisect
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
yrs=np.array([int(x[:4]) for x in days])
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=0 (beta/corr audit on frozen curves, no new rule search)")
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
t23=max(i for i,x in enumerate(days) if x<='2023-12-31')
L_=e-s+1
print(f"WINDOW {days[s]}..{days[e]} days={L_} seg_split={days[t23]} universe=mainboard PIT_isST incl_delisted_in_panel")
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
yr_end={yr:max(i for i,x in enumerate(days) if x<=f'{yr}-12-31') for yr in range(2021,2026)}
yr_end[2026]=e
def metrics(eqs):
    med=np.median(eqs,axis=0)
    wk={}
    for k,t in enumerate(range(s,e+1)):
        wk[datetime.date.fromisoformat(days[t]).isocalendar()[:2]]=med[k]
    vals=np.array(list(wk.values())); wret=np.diff(np.log(vals))
    dd=float(np.median([np.min(q/np.maximum.accumulate(q)-1) for q in eqs]))
    seg1=float(np.median(eqs[:,t23-s])); seg2=float(np.median(eqs[:,-1]/eqs[:,t23-s]))
    yrf={}; prev=np.ones(eqs.shape[0])
    for yr in range(2021,2027):
        cur=eqs[:,yr_end[yr]-s]; yrf[yr]=float(np.median(cur/prev)); prev=cur
    return dict(term=float(np.median(eqs[:,-1])),p10=float(np.percentile(eqs[:,-1],10)),
                p90=float(np.percentile(eqs[:,-1],90)),dd=dd,seg1=seg1,seg2=seg2,yrf=yrf,
                week_t=tstat(wret),nweeks=len(wret))

# ---------- PIT equal-weight benchmark (4473 canonical) ----------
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
bench={0.0:bench_nav(0.0),0.0025:bench_nav(0.0025),0.005:bench_nav(0.005),0.01:bench_nav(0.01)}
for rate in (0.0,0.0025,0.005,0.01):
    b=bench[rate]
    print(f"BENCH rate={rate:.4f} term={b[-1]:.4f} dd={np.min(b/np.maximum.accumulate(b)-1):.4f} "
          f"seg1={b[t23-s]:.4f} seg2={b[-1]/b[t23-s]:.4f}")
assert abs(bench[0.0][-1]-1.3380)<0.00005, f"bench gross replica failed {bench[0.0][-1]}"
assert abs(bench[0.005][-1]-1.2434)<0.00005, f"bench cost replica failed {bench[0.005][-1]}"
print(f"REPLICA_OK bench gross={bench[0.0][-1]:.4f} cost05={bench[0.005][-1]:.4f}")

# ---------- 62 baseline (4486 engine, base cell only) ----------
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

# ---------- 548 baseline (4486 engine, base cell only) ----------
fin=pd.read_csv(W/"18w-work/data/fin_bs.csv.gz",dtype={'code':str})
fin=fin.dropna(subset=['epsTTM','pubDate','statDate'])
fin['statDate']=pd.to_datetime(fin.statDate); fin['pubDate']=pd.to_datetime(fin.pubDate)
fin=fin.sort_values(['code','statDate','pubDate']).drop_duplicates(subset=['code','statDate'],keep='first')
fin['eps_prev']=fin.groupby('code').epsTTM.shift(1)
m=fin[(fin.statDate.dt.month.isin([3,6,9]))&(fin.epsTTM>0)&(fin.eps_prev<0)].copy()
m['code6']=m.code.str[-6:]; m['pub']=m.pubDate.dt.strftime('%Y-%m-%d')
allr=m[['code6','pub']].sort_values(['code6','pub'])
code_idx={}
for i,sym in enumerate(syms): code_idx.setdefault(sym[-6:],i)
pos60=np.full((T,N),np.nan)
for j0 in range(0,N,512):
    w=sw(C[:,j0:j0+512],60,axis=0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore"); mn=np.nanmin(w,axis=2); mx=np.nanmax(w,axis=2)
    pos60[59:,j0:j0+512]=np.where(mx>mn,(C[59:,j0:j0+512]-mn)/np.where(mx>mn,mx-mn,np.nan),np.nan)
sell=np.isfinite(C)&(R>-0.095); jdx=np.arange(N)
_next=np.full((T,N),T-1,dtype=np.int32); _nxt=np.full(N,T-1,dtype=np.int32)
for _t in range(T-1,-1,-1):
    _nxt=np.where(sell[_t],_t,_nxt); _next[_t]=_nxt
CAP=10000.0
keep=[]; last={}
for c,sd in zip(allr.code6,allr.pub):
    dd=datetime.date.fromisoformat(sd)
    if c not in last or (dd-last[c]).days>180: keep.append((c,sd)); last[c]=dd
sig=np.zeros((T,N),bool)
for code,sd in keep:
    bi=bisect.bisect_right(days,sd)
    if bi<T and code in code_idx: sig[bi,code_idx[code]]=True
sig[:s]=False; sig[e+1:]=False
low=np.zeros((T,N),bool); low[61:]=(pos60[60:-1]<=0.40)&(Cf[60:-1]/Cf[40:-21]-1<=0)
sig=sig&low
by={}
for t in range(s,e+1):
    if not sig[t].any(): continue
    ex_tgt=t+5-1
    if ex_tgt>=T: continue
    ex_all=np.minimum(_next[min(ex_tgt,T-1),jdx],min(ex_tgt+60,T-1))
    ok=(ex_all<T)&np.isfinite(C[ex_all,jdx])&(R[ex_all,jdx]>-0.095)
    lst=[]
    for i in np.where(sig[t])[0]:
        o=O[t,i]
        if not np.isfinite(o) or o<=0 or ISST[t,i]>=0.5 or Cf[t-1,i]<3.0 or o>=1.095*Cf[t-1,i] or not ok[i]: continue
        sh=int(CAP//(o*100))*100
        if sh<=0: continue
        lst.append(dict(en=t,ex=int(ex_all[i]),i=int(i),o=float(o),f=float(sh*o/CAP),
                        r=float(C[ex_all[i],i]/o-1)))
    if lst: by[t]=lst
print(f"EVENTS548 total={sum(len(v) for v in by.values())} days={len(by)}")
def run548(seed,cost):
    rng=np.random.default_rng(seed); taken=[]; free=-1
    for t in sorted(by):
        if t<=free: continue
        tr=by[t][int(rng.integers(len(by[t])))]
        taken.append(tr); free=tr['ex']
    eq=np.ones(L_); nav=1.0; prev_k=0
    for tr in taken:
        en_k=max(tr['en']-s,0); ex_k=tr['ex']-s
        if en_k>prev_k: eq[prev_k:en_k]=nav
        hi=min(ex_k,L_)
        if hi>en_k:
            tt=np.arange(tr['en'],tr['en']+(hi-en_k))
            eq[en_k:hi]=nav*(1+tr['f']*(Cf[tt,tr['i']]/tr['o']-1))
        nav_after=nav*(1+tr['f']*(tr['r']-cost))
        if ex_k<L_:
            eq[ex_k]=nav_after; prev_k=ex_k+1; nav=nav_after
        else:
            prev_k=L_; nav=nav_after
    if prev_k<L_: eq[prev_k:]=nav
    return eq,len(taken),[(tr['en'],tr['ex']) for tr in taken]

# ---------- weekly returns + OLS beta/corr ----------
# week structure: ISO week -> last trading-day index k (0-based in window)
wk_keys=[]; wk_endk=[]
seen={}
for k,t in enumerate(range(s,e+1)):
    key=datetime.date.fromisoformat(days[t]).isocalendar()[:2]
    if key not in seen:
        seen[key]=len(wk_keys); wk_keys.append(key); wk_endk.append(k)
    else:
        wk_endk[seen[key]]=k
wk_endk=np.array(wk_endk); wk_end_dates=[days[s+k] for k in wk_endk]
wk_yr=np.array([int(x[:4]) for x in wk_end_dates[1:]])   # return i ends at wk_endk[i+1]
print(f"WEEKS n_nav={len(wk_endk)} n_ret={len(wk_endk)-1} first_end={wk_end_dates[0]} last_end={wk_end_dates[-1]} "
      f"per_year="+" ".join(f"y{yr}:{int((wk_yr==yr).sum())}" for yr in range(2021,2027)))
def weekly_log(nav):
    return np.diff(np.log(nav[wk_endk]))
def ols(y,x):
    y=np.asarray(y,float); x=np.asarray(x,float); n=len(y)
    if n<3 or x.std(ddof=1)==0 or y.std(ddof=1)==0:
        return dict(n=n,alpha=np.nan,beta=np.nan,corr=np.nan,r2=np.nan,t_alpha=np.nan,t_beta=np.nan,
                    ymean=float(np.mean(y)) if n else np.nan,xmean=float(np.mean(x)) if n else np.nan,
                    yvol=float(np.std(y,ddof=1)) if n>1 else np.nan,xvol=float(np.std(x,ddof=1)) if n>1 else np.nan,
                    resid_vol=np.nan)
    X=np.column_stack([np.ones(n),x])
    coef,_,_,_=np.linalg.lstsq(X,y,rcond=None)
    resid=y-X@coef; dof=n-2
    s2=float(resid@resid/dof); cov=s2*np.linalg.inv(X.T@X); se=np.sqrt(np.diag(cov))
    corr=float(np.corrcoef(x,y)[0,1])
    return dict(n=n,alpha=float(coef[0]),beta=float(coef[1]),corr=corr,r2=corr**2,
                t_alpha=float(coef[0]/se[0]) if se[0]>0 else float('nan'),t_beta=float(coef[1]/se[1]) if se[1]>0 else float('nan'),
                ymean=float(y.mean()),xmean=float(x.mean()),
                yvol=float(y.std(ddof=1)),xvol=float(x.std(ddof=1)),
                resid_vol=float(np.sqrt(s2)))
def reg_line(tag,label,r):
    print(f"REG{tag} {label} n={r['n']} alpha_wk={r['alpha']:.5f} alpha_ann52={r['alpha']*52:.4f} "
          f"t_alpha={r['t_alpha']:.2f} beta={r['beta']:.4f} t_beta={r['t_beta']:.2f} corr={r['corr']:.4f} "
          f"R2={r['r2']:.4f} ymean_wk={r['ymean']:.5f} xmean_wk={r['xmean']:.5f} "
          f"yvol_wk={r['yvol']:.4f} xvol_wk={r['xvol']:.4f} resid_vol_wk={r['resid_vol']:.4f}")
bench_wk={rate:weekly_log(b) for rate,b in bench.items()}
for rate in (0.0025,0.005,0.01):
    bw=bench_wk[rate]
    print(f"BENCHWK rate={rate:.4f} n={len(bw)} mean_wk={bw.mean():.5f} vol_wk={bw.std(ddof=1):.4f} week_t={tstat(bw):.3f}")
def cand_report(tag,runner,expect,is548=False):
    store={}
    for cost in (0.0025,0.005,0.01):
        rr=[runner(sd,cost) for sd in range(30)]
        eqs=np.array([x[0] for x in rr]); mm=metrics(eqs)
        legs=[x[1] for x in rr]
        yrf=" ".join(f"y{yr}={mm['yrf'][yr]:.4f}" for yr in range(2021,2027))
        print(f"CAND{tag} cost={cost:.4f} term={mm['term']:.4f} p10={mm['p10']:.4f} p90={mm['p90']:.4f} "
              f"dd_med={mm['dd']:.4f} seg1={mm['seg1']:.4f} seg2={mm['seg2']:.4f} week_t={mm['week_t']:.3f} "
              f"nweeks={mm['nweeks']} legs_med={np.median(legs):.0f} {yrf}")
        if cost==0.005:
            assert abs(mm['term']-expect)<0.00005, f"{tag} replica failed {mm['term']}"
            print(f"REPLICA_OK {tag} baseline={mm['term']:.4f}")
        med=np.median(eqs,axis=0); y=weekly_log(med); x=bench_wk[cost]
        store[cost]=(eqs,y,rr)
        reg_line(tag,f"FULL cost={cost:.4f} matched_bench median_curve",ols(y,x))
        print(f"EXCESSWK{tag} cost={cost:.4f} diff_mean_wk={(y-x).mean():.5f} diff_t={tstat(y-x):.3f} "
              f"frac_y_gt_x={(y>x).mean():.4f} (descriptive)")
    eqs,y,_=store[0.005]; x=bench_wk[0.005]
    # segments + years (primary 0.5%, median curve)
    reg_line(tag,"SEG1_2021_23 cost=0.0050",ols(y[wk_yr<=2023],x[wk_yr<=2023]))
    reg_line(tag,"SEG2_2024_26 cost=0.0050",ols(y[wk_yr>=2024],x[wk_yr>=2024]))
    for yr in range(2021,2027):
        sel=wk_yr==yr
        reg_line(tag,f"Y{yr} cost=0.0050 (small_n~52wk)",ols(y[sel],x[sel]))
    # up/down bench weeks, full sample
    reg_line(tag,"BENCH_UP_WK cost=0.0050",ols(y[x>0],x[x>0]))
    reg_line(tag,"BENCH_DN_WK cost=0.0050",ols(y[x<=0],x[x<=0]))
    print(f"CAPTURE{tag} up_mean_y={y[x>0].mean():.5f} up_mean_x={x[x>0].mean():.5f} "
          f"dn_mean_y={y[x<=0].mean():.5f} dn_mean_x={x[x<=0].mean():.5f} n_up={int((x>0).sum())} n_dn={int((x<=0).sum())}")
    for lab,sel in (("FULL",np.ones(len(y),bool)),("SEG1",wk_yr<=2023),("SEG2",wk_yr>=2024)):
        r=ols(y[sel],x[sel]); mkt=r['beta']*r['xmean']
        print(f"DECOMP{tag} {lab} ymean_wk={r['ymean']:.5f} alpha_wk={r['alpha']:.5f} beta_xmean_wk={mkt:.5f} "
              f"mkt_share_of_ymean={(mkt/r['ymean'] if r['ymean']!=0 else float('nan')):.4f}")
    # per-seed full-sample distribution
    rs=[ols(weekly_log(q),x) for q in eqs]
    for kk in ("alpha","beta","corr","r2"):
        v=np.array([r[kk] for r in rs])
        print(f"SEEDREG{tag} {kk} med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} "
              f"min={v.min():.4f} max={v.max():.4f} nseeds=30")
    # rolling 52w beta/corr on median curve (descriptive range)
    rb=np.array([ols(y[i:i+52],x[i:i+52])['beta'] for i in range(len(y)-51)])
    rc=np.array([ols(y[i:i+52],x[i:i+52])['corr'] for i in range(len(y)-51)])
    print(f"ROLL52{tag} nwin={len(rb)} beta_med={np.median(rb):.4f} beta_p10={np.percentile(rb,10):.4f} "
          f"beta_p90={np.percentile(rb,90):.4f} beta_min={rb.min():.4f} beta_max={rb.max():.4f} "
          f"corr_med={np.median(rc):.4f} corr_p10={np.percentile(rc,10):.4f} corr_p90={np.percentile(rc,90):.4f} "
          f"(overlapping windows, not independent)")
    if is548:
        rr=store[0.005][2]
        # exposed flag per seed per weekly return: holding interval [en,ex] (abs day idx) overlaps
        # trading days (prev week-end, curr week-end] i.e. abs idx in (s+wk_endk[i], s+wk_endk[i+1]]
        exp_seed=np.zeros((30,len(y)),bool)
        for si,r_ in enumerate(rr):
            for en,ex in r_[2]:
                for i in range(len(y)):
                    lo=s+wk_endk[i]; hi=s+wk_endk[i+1]
                    if en<=hi and ex>lo:
                        exp_seed[si,i]=True
        n_exp_seed=exp_seed.sum(1)
        print(f"EXPO548 exposed_weeks_per_seed med={np.median(n_exp_seed):.0f} min={n_exp_seed.min()} max={n_exp_seed.max()} "
              f"of {len(y)} idle_share_med={1-np.median(n_exp_seed)/len(y):.4f}")
        for thr in (1,15,30):
            sel=exp_seed.sum(0)>=thr
            print(f"EXPO548 thr_seeds>={thr} n_weeks={int(sel.sum())} share={sel.mean():.4f}")
            if thr==15:
                reg_line(tag,"EXPOSED_ONLY_maj15 cost=0.0050 median_curve",ols(y[sel],x[sel]))
                reg_line(tag,"IDLE_ONLY_maj15 cost=0.0050 median_curve",ols(y[~sel],x[~sel]))
                for yr in range(2021,2027):
                    sely=sel&(wk_yr==yr)
                    reg_line(tag,f"EXPOSED_Y{yr} cost=0.0050 (very_small_n)",ols(y[sely],x[sely]))
                reg_line(tag,"EXPOSED_SEG1_2021_23 cost=0.0050",ols(y[sel&(wk_yr<=2023)],x[sel&(wk_yr<=2023)]))
                reg_line(tag,"EXPOSED_SEG2_2024_26 cost=0.0050",ols(y[sel&(wk_yr>=2024)],x[sel&(wk_yr>=2024)]))
        sel=exp_seed.sum(0)>=15; r=ols(y[sel],x[sel]); mkt=r['beta']*r['xmean']
        print(f"DECOMP548 EXPOSED_ONLY ymean_wk={r['ymean']:.5f} alpha_wk={r['alpha']:.5f} beta_xmean_wk={mkt:.5f} "
              f"mkt_share_of_ymean={mkt/r['ymean']:.4f} bench_mean_exposed_wk={x[sel].mean():.5f} bench_mean_idle_wk={x[~sel].mean():.5f}")
        # per-seed exposed-only
        rs_e=[ols(weekly_log(eqs[si])[exp_seed[si]],x[exp_seed[si]]) for si in range(30)]
        for kk in ("alpha","beta","corr","r2"):
            v=np.array([r[kk] for r in rs_e])
            print(f"SEEDREG548_EXPOSED {kk} med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} "
                  f"min={v.min():.4f} max={v.max():.4f} nseeds=30")
        print(f"NOTE548 primary weekly series includes idle-cash weeks (y~0): beta/corr mechanically shrunk; "
              f"exposed-only is the selection-relevant sensitivity but n small and weeks selected on signal timing")
cand_report("62",run62,2.7307,is548=False)
cand_report("548",run548,1.9259,is548=True)
print("NOTE median curve is pointwise median of 30 seeds, not a tradable path; per-seed SEEDREG alongside")
print("NOTE alpha annualised = alpha_wk*52 (log approx); OLS t descriptive only (autocorr/non-normal/in-sample rules)")
print("NOTE bench is daily-EW rebalanced full exposure; candidates have idle cash/slot occupancy<1, beta mixes exposure and selection")
print("formal_pass=0 (beta/corr audit only; frozen paper-only candidates unchanged)")
