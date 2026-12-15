#!/usr/bin/env python3
"""4551 548 exclusive-week drop-then-yearly robustness audit (continuation of 4537).
4537 verbatim through GRADIENT_VERDICT (asserts merged24 resid 0.00928,
drop6 0.00272/tail0.3170, drop8 0.00050/tail0.4657); then for preset
k=0/1/2/4/6/8 remaining merged exclusive weeks, per calendar year
(week-end year 2021-2026) n/odd/even/bench/expected/resid mean+sum/
shares/median/frac_pos/t, seg1 2021-2023 vs seg2 2024-2026, dropped-by-year,
overlap-25wk yearly control. Ex-post drop, descriptive only.
Observation only, formal_pass=0.
--- original 4537 docstring below ---
4537 548 merged exclusive-week drop-gradient audit (continuation of 4532).
4532 verbatim through MERGED_VERDICT (asserts merged24 residual_bench
0.00928, drop4 0.00474/tail0.1946); then extend same merged24 ranking
to drop strongest k=0/1/2/4/6/8, recompute residual_bench, perm tail
(B=20000 seed4537 fresh per subset), odd/even remaining resid-sum shares.
Ex-post drop tails not valid p-values. Observation only, formal_pass=0.
--- original 4532 docstring below ---
4532 548 merged exclusive-week magnitude audit (continuation of 4527).
4527 verbatim through DROP_VERDICT (asserts odd_only resid 0.01028 /
even_only 0.00684); then merge odd_only 17wk + even_only 7wk = 24wk
(disjoint), rank by per-week residual_bench contribution, drop strongest
k=0/1/2/4, recompute residual_bench mean/sum share/sign, remaining
odd/even composition and month-stratified permutation tail (B=20000,
seed 4532 fresh per subset, same vectorised design). Ex-post drop tails
are not valid p-values. Observation only, formal_pass=0.
--- original 4527 docstring below ---
4527 548 exclusive-week strongest-drop magnitude audit (continuation of 4522).
4522 verbatim through LOO_VERDICT; then rank exclusive weeks by per-week
residual_bench contribution (x-exp_wk), drop strongest 1 and 2 weeks
(even_only 7wk, odd_only 17wk), recompute residual_bench mean/sum share/
sign and month-stratified permutation tail (B=20000, seed 4527 fresh per
subset, same vectorised design). Question: after removing strongest two,
does even magnitude remain or only sign? Observation only, formal_pass=0.
--- original 4522 docstring below ---
4522 548 exclusive-week leave-one-out audit (continuation of 4517).
4517 verbatim through GROUP_VERDICT (asserts incl. odd_only residual_bench
0.01028 / even_only 0.00684); then leave-one-out: drop each even-only week
(7) and each odd-only week (17) in turn, recompute residual_bench
(month-matched, as 4517) and month-stratified permutation tail of the
remaining weeks' bench mean (B=20000, seed 4522 fresh per subset,
vectorised without-replacement draws, same design as 4517 GROUP_PERM).
Question: does exclusive-week same-direction sign rely on a single week?
Observation only, formal_pass=0, no re-splitting, no threshold scan.
--- original 4517 docstring below ---
4517 548 residual split-half non-overlapping exposed-week audit (continuation of 4513).
4513 verbatim through HALF_VERDICT (asserts incl. 548 baseline 1.9259,
HALF_OVERLAP both=25 odd_only=17 even_only=7, residual_bench odd=0.00709
even=0.00534); then odd-only 17wk / even-only 7wk / overlap 25wk groups:
bench mean/median, month-matched expected (all-week same month-of-year bench
mean, as 4513), residual_bench=actual-expected, residual_mkt=beta_half*
residual_bench, share=residual_mkt/group ymean of that half (seed-median NAV
weekly log return, as HALF_REG; overlap shown under both halves' beta/y),
plus month-stratified permutation tail for exclusive-week actual bench mean
(B=20000, seed 4517 fresh per exclusive group). Observation only,
formal_pass=0, no re-splitting, no threshold scan.
--- original 4513 docstring below ---
4513 548 exposed-week residual-timing split-half audit (continuation of 4508).
Full-sample part is 4508 verbatim (asserts: mechanical 10.19pp / residual
36.84pp / month-stratified perm tail 2.88%); then events split by stock-code
last digit odd/even, each half reruns the frozen 548 engine (30 seeds,
exposed >=15/30) and recomputes month-matched mechanical/residual market
terms + month-stratified permutation tail (B=20000, seed 4513 fresh per half).
Observation only, formal_pass=0, no re-splitting.
--- original 4508 docstring below ---
Question: exposed-week bench mean +0.858%/wk vs idle -0.055%/wk, market term
beta*xmean = 47.0% of exposed ymean (beta=0.817). Is that a mechanical
disclosure-calendar effect (Q1->Apr, H1->Jul/Aug, Q3->Oct pubDates) or
signal timing within the calendar?
Reuse 4504 exactly: 4494 PIT EW bench (gross 1.3380/0.5% 1.2434 assert),
548 engine (pubDate+1 open -> t+4 close, sequential, idle cash, 30 seeds,
costs 0.25/0.5/1%), exposed weeks >=15/30 seeds held (44wk), weekly log
returns on ISO week-end NAV, median curve. Assert beta=0.8170/share=0.4704.
New audit only (trials_new=0, no rule search):
 (1) bench weekly distribution exposed vs idle vs all;
 (2) event calendar: stat month (3/6/9) x pub month x entry month;
     exposed weeks by week-end month vs all weeks in same month;
     exposed weeks by overlapping buyable-event report type;
 (3) month-matched counterfactual: expected bench mean if exposed weeks
     only inherited month-of-year seasonality (weighted all-week month means);
 (4) same year-month peer weeks (non-exposed) paired comparison;
 (5) shift placebo (+/-1,2,4,8,26,52 wk) and permutation placebos
     (unconstrained / month-stratified / year-stratified / year-month-stratified);
 (6) generic disclosure-season weeks (week-end Apr/Aug/Oct) bench mean.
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
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=0 (calendar/timing audit on frozen 548, no new rule search)")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
s=days.index(next(x for x in days if x>='2021-01-04')); e=max(i for i,x in enumerate(days) if x<='2026-11-30')
t23=max(i for i,x in enumerate(days) if x<='2023-12-31'); L_=e-s+1
print(f"WINDOW {days[s]}..{days[e]} days={L_} seg_split={days[t23]} universe=mainboard PIT_isST incl_delisted_in_panel")
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
yr_end={yr:max(i for i,x in enumerate(days) if x<=f'{yr}-12-31') for yr in range(2021,2026)}; yr_end[2026]=e
def metrics(eqs):
    dd=float(np.median([np.min(q/np.maximum.accumulate(q)-1) for q in eqs]))
    seg1=float(np.median(eqs[:,t23-s])); seg2=float(np.median(eqs[:,-1]/eqs[:,t23-s]))
    yrf={}; prev=np.ones(eqs.shape[0])
    for yr in range(2021,2027):
        cur=eqs[:,yr_end[yr]-s]; yrf[yr]=float(np.median(cur/prev)); prev=cur
    return dict(term=float(np.median(eqs[:,-1])),p10=float(np.percentile(eqs[:,-1],10)),
                p90=float(np.percentile(eqs[:,-1],90)),dd=dd,seg1=seg1,seg2=seg2,yrf=yrf)

# ---------- PIT equal-weight benchmark (4473/4494 canonical, as 4504) ----------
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
    print(f"BENCH rate={rate:.4f} term={b[-1]:.4f} dd={np.min(b/np.maximum.accumulate(b)-1):.4f} seg1={b[t23-s]:.4f} seg2={b[-1]/b[t23-s]:.4f}")
assert abs(bench[0.0][-1]-1.3380)<0.00005 and abs(bench[0.005][-1]-1.2434)<0.00005
print(f"REPLICA_OK bench gross={bench[0.0][-1]:.4f} cost05={bench[0.005][-1]:.4f}")

# ---------- 548 baseline with report-type metadata (4504 engine) ----------
fin=pd.read_csv(W/"18w-work/data/fin_bs.csv.gz",dtype={'code':str})
fin=fin.dropna(subset=['epsTTM','pubDate','statDate'])
fin['statDate']=pd.to_datetime(fin.statDate); fin['pubDate']=pd.to_datetime(fin.pubDate)
fin=fin.sort_values(['code','statDate','pubDate']).drop_duplicates(subset=['code','statDate'],keep='first')
fin['eps_prev']=fin.groupby('code').epsTTM.shift(1)
m=fin[(fin.statDate.dt.month.isin([3,6,9]))&(fin.epsTTM>0)&(fin.eps_prev<0)].copy()
m['code6']=m.code.str[-6:]; m['pub']=m.pubDate.dt.strftime('%Y-%m-%d')
m['stat_m']=m.statDate.dt.month; m['pub_m']=m.pubDate.dt.month
allr=m[['code6','pub','stat_m','pub_m']].sort_values(['code6','pub'])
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
for c,sd,sm,pm in zip(allr.code6,allr.pub,allr.stat_m,allr.pub_m):
    dd=datetime.date.fromisoformat(sd)
    if c not in last or (dd-last[c]).days>180: keep.append((c,sd,int(sm),int(pm))); last[c]=dd
sig=np.zeros((T,N),bool); meta={}   # (entry_t, stock_i) -> (stat_m, pub_m, pub)
for code,sd,sm,pm in keep:
    bi=bisect.bisect_right(days,sd)
    if bi<T and code in code_idx:
        sig[bi,code_idx[code]]=True; meta[(bi,code_idx[code])]=(sm,pm,sd)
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
        sm,pm,pub=meta.get((t,int(i)),(0,0,''))
        lst.append(dict(en=t,ex=int(ex_all[i]),i=int(i),o=float(o),f=float(sh*o/CAP),
                        r=float(C[ex_all[i],i]/o-1),stat_m=sm,pub_m=pm,pub=pub))
    if lst: by[t]=lst
events=[tr for t in sorted(by) for tr in by[t]]
print(f"EVENTS548 total={len(events)} days={len(by)}")
def run548(seed,cost,by_=None):
    by_=by if by_ is None else by_
    rng=np.random.default_rng(seed); taken=[]; free=-1
    for t in sorted(by_):
        if t<=free: continue
        tr=by_[t][int(rng.integers(len(by_[t])))]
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

# ---------- weekly structure / OLS (as 4504) ----------
wk_keys=[]; wk_endk=[]; seen={}
for k,t in enumerate(range(s,e+1)):
    key=datetime.date.fromisoformat(days[t]).isocalendar()[:2]
    if key not in seen: seen[key]=len(wk_keys); wk_keys.append(key); wk_endk.append(k)
    else: wk_endk[seen[key]]=k
wk_endk=np.array(wk_endk); wk_end_dates=[days[s+k] for k in wk_endk]
wk_yr=np.array([int(x[:4]) for x in wk_end_dates[1:]])
wk_mo=np.array([int(x[5:7]) for x in wk_end_dates[1:]])          # month of week-end date
wk_ym=np.array([x[:7] for x in wk_end_dates[1:]])
print(f"WEEKS n_nav={len(wk_endk)} n_ret={len(wk_endk)-1} first_end={wk_end_dates[0]} last_end={wk_end_dates[-1]} "
      f"per_year="+" ".join(f"y{yr}:{int((wk_yr==yr).sum())}" for yr in range(2021,2027)))
def weekly_log(nav): return np.diff(np.log(nav[wk_endk]))
def ols(y,x):
    y=np.asarray(y,float); x=np.asarray(x,float); n=len(y)
    X=np.column_stack([np.ones(n),x]); coef,_,_,_=np.linalg.lstsq(X,y,rcond=None)
    resid=y-X@coef; s2=float(resid@resid/(n-2)); se=np.sqrt(np.diag(s2*np.linalg.inv(X.T@X)))
    corr=float(np.corrcoef(x,y)[0,1])
    return dict(n=n,alpha=float(coef[0]),beta=float(coef[1]),corr=corr,r2=corr**2,
                t_alpha=float(coef[0]/se[0]),t_beta=float(coef[1]/se[1]),
                ymean=float(y.mean()),xmean=float(x.mean()),yvol=float(y.std(ddof=1)),xvol=float(x.std(ddof=1)))
bench_wk={rate:weekly_log(b) for rate,b in bench.items()}
store={}
for cost in (0.0025,0.005,0.01):
    rr=[run548(sd,cost) for sd in range(30)]
    eqs=np.array([x[0] for x in rr]); mm=metrics(eqs); legs=[x[1] for x in rr]
    yrf=" ".join(f"y{yr}={mm['yrf'][yr]:.4f}" for yr in range(2021,2027))
    print(f"CAND548 cost={cost:.4f} term={mm['term']:.4f} p10={mm['p10']:.4f} p90={mm['p90']:.4f} dd_med={mm['dd']:.4f} "
          f"seg1={mm['seg1']:.4f} seg2={mm['seg2']:.4f} legs_med={np.median(legs):.0f} {yrf}")
    if cost==0.005:
        assert abs(mm['term']-1.9259)<0.00005, f"548 replica failed {mm['term']}"
        print(f"REPLICA_OK 548 baseline={mm['term']:.4f}")
    store[cost]=(eqs,weekly_log(np.median(eqs,axis=0)),rr)
eqs,y,rr=store[0.005]; x=bench_wk[0.005]
exp_seed=np.zeros((30,len(y)),bool)
for si,r_ in enumerate(rr):
    for en,ex in r_[2]:
        for i in range(len(y)):
            if en<=s+wk_endk[i+1] and ex>s+wk_endk[i]: exp_seed[si,i]=True
expo=exp_seed.sum(0)>=15; idle=~expo
r_exp=ols(y[expo],x[expo]); mkt=r_exp['beta']*r_exp['xmean']; share=mkt/r_exp['ymean']
print(f"EXPO548 exposed={int(expo.sum())} idle={int(idle.sum())} of {len(y)} per_seed_med={np.median(exp_seed.sum(1)):.0f}")
print(f"REG548 EXPOSED_ONLY n={r_exp['n']} alpha_wk={r_exp['alpha']:.5f} t_alpha={r_exp['t_alpha']:.2f} beta={r_exp['beta']:.4f} "
      f"t_beta={r_exp['t_beta']:.2f} corr={r_exp['corr']:.4f} R2={r_exp['r2']:.4f} ymean_wk={r_exp['ymean']:.5f} xmean_wk={r_exp['xmean']:.5f}")
print(f"DECOMP548 EXPOSED_ONLY ymean_wk={r_exp['ymean']:.5f} alpha_wk={r_exp['alpha']:.5f} beta_xmean_wk={mkt:.5f} "
      f"mkt_share_of_ymean={share:.4f} bench_mean_exposed_wk={x[expo].mean():.5f} bench_mean_idle_wk={x[idle].mean():.5f}")
assert abs(r_exp['beta']-0.8170)<0.00005 and abs(share-0.4704)<0.00005, "4504 exposed replica failed"
print("REPLICA_OK 4504 exposed beta=0.8170 mkt_share=0.4704")

# ---------- (1) bench weekly distribution ----------
def dist(tag,v):
    print(f"DIST {tag} n={len(v)} mean={v.mean():.5f} median={np.median(v):.5f} p10={np.percentile(v,10):.5f} "
          f"p25={np.percentile(v,25):.5f} p75={np.percentile(v,75):.5f} p90={np.percentile(v,90):.5f} "
          f"frac_pos={(v>0).mean():.4f} vol={v.std(ddof=1):.4f} mean_t={tstat(v):.2f} sum={v.sum():.4f}")
dist("bench_exposed",x[expo]); dist("bench_idle",x[idle]); dist("bench_all",x)
dist("y_exposed",y[expo])
# Welch diff exposed vs idle (descriptive; weeks not independent of calendar)
a,b=x[expo],x[idle]
welch=(a.mean()-b.mean())/np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
print(f"DIST bench_exposed_minus_idle mean_diff={a.mean()-b.mean():.5f} welch_t={welch:.2f} (descriptive)")

# ---------- (2) event calendar ----------
TYP={3:'Q1_stat3',6:'H1_stat6',9:'Q3_stat9'}
for sm in (3,6,9):
    ev=[tr for tr in events if tr['stat_m']==sm]
    pubc={}; enc={}
    for tr in ev:
        pubc[tr['pub_m']]=pubc.get(tr['pub_m'],0)+1
        em=int(days[tr['en']][5:7]); enc[em]=enc.get(em,0)+1
    print(f"EVENTCAL {TYP[sm]} n_events={len(ev)} share={len(ev)/len(events):.4f} entry_days={len(set(tr['en'] for tr in ev))} "
          f"pub_months={dict(sorted(pubc.items()))} entry_months={dict(sorted(enc.items()))} "
          f"entry_years={dict(sorted({int(days[tr['en']][:4]):sum(1 for u in ev if int(days[u['en']][:4])==int(days[tr['en']][:4])) for tr in ev}.items()))}")
_enc={}
for tr in events:
    _em=int(days[tr['en']][5:7]); _enc[_em]=_enc.get(_em,0)+1
print(f"EVENTCAL all n={len(events)} entry_months={dict(sorted(_enc.items()))}")
# exposed weeks by week-end month vs all/idle weeks same month
for mo in range(1,13):
    sel_all=wk_mo==mo; sel_e=expo&sel_all; sel_i=idle&sel_all
    print(f"WEEKCAL month={mo:02d} exposed_n={int(sel_e.sum())} exposed_bench_mean={x[sel_e].mean() if sel_e.any() else float('nan'):.5f} "
          f"exposed_bench_median={np.median(x[sel_e]) if sel_e.any() else float('nan'):.5f} exposed_y_mean={y[sel_e].mean() if sel_e.any() else float('nan'):.5f} "
          f"all_n={int(sel_all.sum())} all_bench_mean={x[sel_all].mean():.5f} all_bench_median={np.median(x[sel_all]):.5f} "
          f"idle_n={int(sel_i.sum())} idle_bench_mean={x[sel_i].mean() if sel_i.any() else float('nan'):.5f}")
for mo in range(1,13):
    sel_e=expo&(wk_mo==mo)
    if sel_e.any():
        print(f"CONTRIB month={mo:02d} exposed_n={int(sel_e.sum())} bench_sum={x[sel_e].sum():.4f} share_of_exposed_bench_sum={x[sel_e].sum()/x[expo].sum():.4f} y_sum={y[sel_e].sum():.4f}")
# exposed weeks by overlapping buyable-event report type (all 153, not seed-taken)
wk_types=[]
for i in range(len(y)):
    lo,hi=s+wk_endk[i],s+wk_endk[i+1]
    wk_types.append(set(tr['stat_m'] for tr in events if tr['en']<=hi and tr['ex']>lo))
for lab,sel in [('Q1_only',np.array([t=={3} for t in wk_types])),
                ('H1_only',np.array([t=={6} for t in wk_types])),
                ('Q3_only',np.array([t=={9} for t in wk_types])),
                ('mixed',np.array([len(t)>1 for t in wk_types])),
                ('none',np.array([len(t)==0 for t in wk_types]))]:
    se=expo&sel
    print(f"WEEKTYPE {lab} exposed_n={int(se.sum())} bench_mean={x[se].mean() if se.any() else float('nan'):.5f} "
          f"bench_median={np.median(x[se]) if se.any() else float('nan'):.5f} y_mean={y[se].mean() if se.any() else float('nan'):.5f} "
          f"all_weeks_with_type_n={int(sel.sum())} all_bench_mean={x[sel].mean() if sel.any() else float('nan'):.5f}")
# per-event holding-window bench log return (prior close -> exit close) by type
bnav=bench[0.005]
for sm in (3,6,9,0):
    ev=events if sm==0 else [tr for tr in events if tr['stat_m']==sm]
    hb=np.array([np.log(bnav[min(tr['ex']-s,L_-1)]/bnav[max(tr['en']-s-1,0)]) for tr in ev])
    hs=np.array([tr['r'] for tr in ev])
    print(f"EVENTHOLD {'all' if sm==0 else TYP[sm]} n={len(ev)} bench_hold_log_mean={hb.mean():.5f} median={np.median(hb):.5f} "
          f"frac_pos={(hb>0).mean():.4f} stock_r_mean={hs.mean():.5f} stock_r_median={np.median(hs):.5f} (events overlap/cluster, descriptive)")

# ---------- (3) month-matched counterfactual ----------
mo_mean={mo:x[wk_mo==mo].mean() for mo in range(1,13)}
exp_counts={mo:int((expo&(wk_mo==mo)).sum()) for mo in range(1,13)}
expected=sum(exp_counts[mo]*mo_mean[mo] for mo in range(1,13))/expo.sum()
print(f"MONTHMATCH exposed_month_counts={ {mo:c for mo,c in exp_counts.items() if c} }")
print(f"MONTHMATCH bench_mean_exposed_actual={x[expo].mean():.5f} month_matched_expected={expected:.5f} "
      f"residual={x[expo].mean()-expected:.5f} bench_mean_all={x.mean():.5f} bench_mean_idle={x[idle].mean():.5f}")
print(f"MONTHMATCH decomp ymean={r_exp['ymean']:.5f} alpha={r_exp['alpha']:.5f} beta={r_exp['beta']:.4f} "
      f"mkt_actual={mkt:.5f} share_actual={share:.4f} mkt_monthmatched={r_exp['beta']*expected:.5f} "
      f"share_monthmatched={r_exp['beta']*expected/r_exp['ymean']:.4f} "
      f"mkt_residual={r_exp['beta']*(x[expo].mean()-expected):.5f} share_residual={r_exp['beta']*(x[expo].mean()-expected)/r_exp['ymean']:.4f}")
# year-matched analogue (exposed year mix only)
yr_mean={yr:x[wk_yr==yr].mean() for yr in range(2021,2027)}
exp_yr={yr:int((expo&(wk_yr==yr)).sum()) for yr in range(2021,2027)}
expected_yr=sum(exp_yr[yr]*yr_mean[yr] for yr in yr_mean)/expo.sum()
print(f"YEARMATCH exposed_year_counts={exp_yr} year_matched_expected={expected_yr:.5f} residual={x[expo].mean()-expected_yr:.5f}")

# ---------- (4) same year-month peers ----------
peer_means=[]; diffs=[]; n_ym=0; n_no_peer=0
for i in np.where(expo)[0]:
    peers=np.where(idle&(wk_ym==wk_ym[i]))[0]
    if len(peers)==0: n_no_peer+=1; continue
    peer_means.append(x[peers].mean()); diffs.append(x[i]-x[peers].mean())
peer_means=np.array(peer_means); diffs=np.array(diffs)
yms=sorted(set(wk_ym[expo]))
print(f"YMPEER exposed_yearmonths={len(yms)} {yms}")
print(f"YMPEER n_paired={len(diffs)} n_no_peer={n_no_peer} exposed_mean_paired={x[expo][:len(diffs)].mean() if n_no_peer==0 else float('nan'):.5f} "
      f"peer_mean_avg={peer_means.mean():.5f} diff_mean={diffs.mean():.5f} diff_median={np.median(diffs):.5f} "
      f"frac_diff_pos={(diffs>0).mean():.4f} paired_t={tstat(diffs):.2f} (descriptive, shared peers)")

# ---------- (5) shift + permutation placebos ----------
idx=np.where(expo)[0]
for sh in (-52,-26,-8,-4,-2,-1,1,2,4,8,26,52):
    j=idx+sh; ok=(j>=0)&(j<len(x)); j=j[ok]
    print(f"SHIFT {sh:+d}wk n={len(j)} bench_mean={x[j].mean():.5f} bench_median={np.median(x[j]):.5f} frac_pos={(x[j]>0).mean():.4f}")
rng=np.random.default_rng(4508); B=20000; actual=x[expo].mean()
def perm_report(tag,draws):
    draws=np.array(draws)
    print(f"PERM {tag} B={len(draws)} mean={draws.mean():.5f} p50={np.percentile(draws,50):.5f} p90={np.percentile(draws,90):.5f} "
          f"p95={np.percentile(draws,95):.5f} p99={np.percentile(draws,99):.5f} frac_ge_actual={(draws>=actual).mean():.4f} actual={actual:.5f}")
perm_report("unconstrained_44of302",[x[rng.choice(len(x),int(expo.sum()),replace=False)].mean() for _ in range(B)])
def stratified(keys):
    groups={}
    for k in sorted(set(keys)): groups[k]=np.where(keys==k)[0]
    need={k:int((expo&(keys==k)).sum()) for k in groups}
    out=[]
    for _ in range(B):
        sel=np.concatenate([rng.choice(groups[k],need[k],replace=False) for k in groups if need[k]>0])
        out.append(x[sel].mean())
    return out
perm_report("month_stratified",stratified(wk_mo))
perm_report("year_stratified",stratified(wk_yr))
perm_report("yearmonth_stratified",stratified(wk_ym))

# ---------- (6) generic disclosure season ----------
for lab,mos in [('AprAugOct',(4,8,10)),('AprJulAugOct',(4,7,8,10)),('other_months',tuple(mo for mo in range(1,13) if mo not in (4,8,10)))]:
    sel=np.isin(wk_mo,mos)
    print(f"SEASON {lab} months={mos} n_weeks={int(sel.sum())} bench_mean={x[sel].mean():.5f} bench_median={np.median(x[sel]):.5f} "
          f"frac_pos={(x[sel]>0).mean():.4f} exposed_n={int((expo&sel).sum())} exposed_share_of_44={(expo&sel).sum()/expo.sum():.4f} "
          f"exposed_bench_mean={x[expo&sel].mean() if (expo&sel).any() else float('nan'):.5f} idle_bench_mean={x[idle&sel].mean() if (idle&sel).any() else float('nan'):.5f}")

# ---------- (7) 4513 split-half by event stock-code last digit odd/even ----------
# Full-sample reconciliation asserts (4508): mechanical/residual shares + perm tail.
# perm tail value is printed above (month_stratified, rng seed 4508 sequence as 4508);
# shares asserted here from the same variables.
assert abs(r_exp['beta']*expected/r_exp['ymean']-0.1019)<0.0005, "4508 mechanical share replica failed"
assert abs(r_exp['beta']*(x[expo].mean()-expected)/r_exp['ymean']-0.3684)<0.0005, "4508 residual share replica failed"
print(f"REPLICA_OK 4508 mechanical_pp={r_exp['beta']*expected/r_exp['ymean']*100:.2f} residual_pp={r_exp['beta']*(x[expo].mean()-expected)/r_exp['ymean']*100:.2f} (perm tail month_stratified printed above, target 0.0288)")
def audit_half(label,parity):
    by_h={t:[tr for tr in lst if int(syms[tr['i']][-1])%2==parity] for t,lst in by.items()}
    by_h={t:lst for t,lst in by_h.items() if lst}
    ev_h=[tr for t in sorted(by_h) for tr in by_h[t]]
    print(f"HALF {label} parity={parity} events={len(ev_h)} entry_days={len(by_h)} codes={len(set(tr['i'] for tr in ev_h))}")
    out={}
    for cost in (0.0025,0.005,0.01):
        rr_h=[run548(sd,cost,by_h) for sd in range(30)]
        eqs_h=np.array([z[0] for z in rr_h]); mm_h=metrics(eqs_h); legs_h=[z[1] for z in rr_h]
        yrf_h=" ".join(f"y{yr}={mm_h['yrf'][yr]:.4f}" for yr in range(2021,2027))
        print(f"HALF548 {label} cost={cost:.4f} term={mm_h['term']:.4f} p10={mm_h['p10']:.4f} p90={mm_h['p90']:.4f} dd_med={mm_h['dd']:.4f} "
              f"seg1={mm_h['seg1']:.4f} seg2={mm_h['seg2']:.4f} legs_med={np.median(legs_h):.0f} {yrf_h}")
        if cost==0.005: out.update(eqs=eqs_h,rr=rr_h,mm=mm_h)
    y_h=weekly_log(np.median(out['eqs'],axis=0))
    exp_h=np.zeros((30,len(y_h)),bool)
    for si,r_ in enumerate(out['rr']):
        for en,ex in r_[2]:
            for i in range(len(y_h)):
                if en<=s+wk_endk[i+1] and ex>s+wk_endk[i]: exp_h[si,i]=True
    expo_h=exp_h.sum(0)>=15
    r_h=ols(y_h[expo_h],x[expo_h])
    exp_counts_h={mo:int((expo_h&(wk_mo==mo)).sum()) for mo in range(1,13)}
    expected_h=sum(exp_counts_h[mo]*mo_mean[mo] for mo in range(1,13))/expo_h.sum()
    resid_bench=x[expo_h].mean()-expected_h
    mech=r_h['beta']*expected_h; resid_mkt=r_h['beta']*resid_bench
    print(f"HALF_EXPO {label} exposed={int(expo_h.sum())} idle={int((~expo_h).sum())} of {len(y_h)} per_seed_med={np.median(exp_h.sum(1)):.0f} "
          f"month_counts={ {mo:c for mo,c in exp_counts_h.items() if c} } year_counts={ {yr:int((expo_h&(wk_yr==yr)).sum()) for yr in range(2021,2027)} }")
    print(f"HALF_REG {label} n={r_h['n']} alpha_wk={r_h['alpha']:.5f} t_alpha={r_h['t_alpha']:.2f} beta={r_h['beta']:.4f} t_beta={r_h['t_beta']:.2f} "
          f"corr={r_h['corr']:.4f} R2={r_h['r2']:.4f} ymean_wk={r_h['ymean']:.5f} xmean_wk={r_h['xmean']:.5f} bench_idle_mean={x[~expo_h].mean():.5f}")
    print(f"HALF_DECOMP {label} bench_exposed_mean={x[expo_h].mean():.5f} month_matched_expected={expected_h:.5f} residual_bench={resid_bench:.5f} "
          f"mkt_actual={r_h['beta']*r_h['xmean']:.5f} share_actual={r_h['beta']*r_h['xmean']/r_h['ymean']:.4f} "
          f"mkt_mechanical={mech:.5f} share_mechanical={mech/r_h['ymean']:.4f} mkt_residual={resid_mkt:.5f} share_residual={resid_mkt/r_h['ymean']:.4f}")
    # month-stratified permutation, fresh seed 4513 per half, B=20000 (same design as 4508)
    rng_h=np.random.default_rng(4513); B_h=20000; actual_h=x[expo_h].mean()
    groups={k:np.where(wk_mo==k)[0] for k in sorted(set(wk_mo))}
    need={k:int((expo_h&(wk_mo==k)).sum()) for k in groups}
    draws=np.array([x[np.concatenate([rng_h.choice(groups[k],need[k],replace=False) for k in groups if need[k]>0])].mean() for _ in range(B_h)])
    tail=float((draws>=actual_h).mean())
    print(f"HALF_PERM {label} month_stratified B={B_h} seed=4513 mean={draws.mean():.5f} p50={np.percentile(draws,50):.5f} p90={np.percentile(draws,90):.5f} "
          f"p95={np.percentile(draws,95):.5f} p99={np.percentile(draws,99):.5f} frac_ge_actual={tail:.4f} actual={actual_h:.5f}")
    out.update(expo=expo_h,reg=r_h,expected=expected_h,resid_bench=resid_bench,mech=mech,resid_mkt=resid_mkt,tail=tail,n_events=len(ev_h),y=y_h)
    return out
odd=audit_half("odd",1); even=audit_half("even",0)
assert odd['n_events']+even['n_events']==len(events), "split event count mismatch"
print(f"HALF_OVERLAP exposed_both={int((odd['expo']&even['expo']).sum())} odd_only={int((odd['expo']&~even['expo']).sum())} even_only={int((even['expo']&~odd['expo']).sum())} full_exposed={int(expo.sum())}")
same_resid = (odd['resid_bench']>0)==(even['resid_bench']>0)
same_mkt = (odd['resid_mkt']>0)==(even['resid_mkt']>0)
print(f"HALF_VERDICT residual_bench odd={odd['resid_bench']:.5f} even={even['resid_bench']:.5f} same_direction={int(same_resid)} "
      f"residual_mkt odd={odd['resid_mkt']:.5f} even={even['resid_mkt']:.5f} same_direction_mkt={int(same_mkt)} "
      f"share_residual odd={odd['resid_mkt']/odd['reg']['ymean']:.4f} even={even['resid_mkt']/even['reg']['ymean']:.4f} "
      f"perm_tail odd={odd['tail']:.4f} even={even['tail']:.4f} formal_pass=0")
# ---------- (8) 4517 non-overlapping exposed-week groups ----------
# Replica gate first: 548 baseline asserted above (1.9259); overlap + half residuals here.
assert int((odd['expo']&even['expo']).sum())==25 and int((odd['expo']&~even['expo']).sum())==17 and int((even['expo']&~odd['expo']).sum())==7, "4513 HALF_OVERLAP replica failed"
assert abs(odd['resid_bench']-0.00709)<0.00001 and abs(even['resid_bench']-0.00534)<0.00001, "4513 residual_bench replica failed"
print(f"REPLICA_OK 4517 baseline548=1.9259 HALF_OVERLAP exposed_both=25 odd_only=17 even_only=7 residual_bench odd={odd['resid_bench']:.5f} even={even['resid_bench']:.5f}")
exp_wk=np.array([mo_mean[int(mo)] for mo in wk_mo])   # per-week month-matched expected bench
def group_audit(tag,sel,half_name,half):
    beta=half['reg']['beta']; y_h=half['y']
    actual=float(x[sel].mean()); expected_g=float(exp_wk[sel].mean()); resid=actual-expected_g
    resid_wk=x[sel]-exp_wk[sel]; ymean=float(y_h[sel].mean()); resid_mkt=beta*resid
    print(f"GROUP {tag} half={half_name} n={int(sel.sum())} month_counts={ {mo:int((sel&(wk_mo==mo)).sum()) for mo in range(1,13) if (sel&(wk_mo==mo)).any()} } "
          f"year_counts={ {yr:int((sel&(wk_yr==yr)).sum()) for yr in range(2021,2027) if (sel&(wk_yr==yr)).any()} }")
    print(f"GROUP_BENCH {tag} half={half_name} bench_mean={actual:.5f} bench_median={np.median(x[sel]):.5f} bench_frac_pos={(x[sel]>0).mean():.4f} "
          f"month_matched_expected={expected_g:.5f} expected_median={np.median(exp_wk[sel]):.5f} residual_bench={resid:.5f} "
          f"residual_median={np.median(resid_wk):.5f} residual_frac_pos={(resid_wk>0).mean():.4f} residual_t_descriptive={tstat(resid_wk):.2f}")
    print(f"GROUP_MKT {tag} half={half_name} beta={beta:.4f} ymean_group={ymean:.5f} ymedian_group={np.median(y_h[sel]):.5f} "
          f"residual_mkt={resid_mkt:.5f} share_of_group_ymean={resid_mkt/ymean if ymean!=0 else float('nan'):.4f} "
          f"share_of_half_exposed_ymean={resid_mkt/half['reg']['ymean']:.4f} half_exposed_ymean={half['reg']['ymean']:.5f} "
          f"mech_mkt={beta*expected_g:.5f} share_mech_of_group_ymean={beta*expected_g/ymean if ymean!=0 else float('nan'):.4f}")
    print(f"GROUP_WEEKS {tag} week_ends={[wk_end_dates[i+1] for i in np.where(sel)[0]]}")
    return dict(n=int(sel.sum()),actual=actual,expected=expected_g,resid=resid,resid_mkt=resid_mkt,ymean=ymean)
odd_only=odd['expo']&~even['expo']; even_only=even['expo']&~odd['expo']; both=odd['expo']&even['expo']
g_oo=group_audit("odd_only",odd_only,"odd",odd)
g_eo=group_audit("even_only",even_only,"even",even)
g_bo=group_audit("overlap",both,"odd",odd)
g_be=group_audit("overlap",both,"even",even)
# Decomposition identity: half residual_bench = week-weighted mean of exclusive + overlap.
for half_name,half,g_only,g_both in [("odd",odd,g_oo,g_bo),("even",even,g_eo,g_be)]:
    recon=(g_only['n']*g_only['resid']+g_both['n']*g_both['resid'])/(g_only['n']+g_both['n'])
    assert abs(recon-half['resid_bench'])<1e-12, f"{half_name} residual decomposition identity failed"
    tot=(g_only['n']+g_both['n'])*half['resid_bench']
    print(f"GROUP_DECOMP {half_name} half_residual_bench={half['resid_bench']:.5f} recon={recon:.5f} "
          f"exclusive_resid_sum={g_only['n']*g_only['resid']:.5f} overlap_resid_sum={g_both['n']*g_both['resid']:.5f} "
          f"exclusive_share_of_half_resid_sum={g_only['n']*g_only['resid']/tot:.4f} overlap_share_of_half_resid_sum={g_both['n']*g_both['resid']/tot:.4f}")
# Month-stratified permutation tail for exclusive-week actual bench mean (B=20000, seed 4517 fresh per group).
for tag,sel in [("odd_only",odd_only),("even_only",even_only)]:
    rng_g=np.random.default_rng(4517); B_g=20000; actual_g=float(x[sel].mean())
    groups={k:np.where(wk_mo==k)[0] for k in sorted(set(wk_mo))}
    need={k:int((sel&(wk_mo==k)).sum()) for k in groups}
    draws=np.array([x[np.concatenate([rng_g.choice(groups[k],need[k],replace=False) for k in groups if need[k]>0])].mean() for _ in range(B_g)])
    print(f"GROUP_PERM {tag} month_stratified B={B_g} seed=4517 mean={draws.mean():.5f} p50={np.percentile(draws,50):.5f} p90={np.percentile(draws,90):.5f} "
          f"p95={np.percentile(draws,95):.5f} p99={np.percentile(draws,99):.5f} frac_ge_actual={float((draws>=actual_g).mean()):.4f} actual={actual_g:.5f}")
same_exclusive=int((g_oo['resid']>0)==(g_eo['resid']>0))
print(f"GROUP_VERDICT residual_bench odd_only={g_oo['resid']:.5f} even_only={g_eo['resid']:.5f} overlap={g_bo['resid']:.5f} "
      f"exclusive_same_direction={same_exclusive} residual_mkt odd_only={g_oo['resid_mkt']:.5f} even_only={g_eo['resid_mkt']:.5f} "
      f"overlap_odd_beta={g_bo['resid_mkt']:.5f} overlap_even_beta={g_be['resid_mkt']:.5f} formal_pass=0")
# ---------- (9) 4522 leave-one-out on exclusive weeks ----------
assert abs(g_oo['resid']-0.01028)<0.00001 and abs(g_eo['resid']-0.00684)<0.00001, "4517 exclusive residual replica failed"
print(f"REPLICA_OK 4522 odd_only_residual_bench={g_oo['resid']:.5f} even_only_residual_bench={g_eo['resid']:.5f} (4517 GROUP_PERM tails odd_only=0.0476 even_only=0.2420 seed=4517 printed above)")
def perm_tail_vec(sel,seed=4522,B=20000):
    # Month-stratified without-replacement permutation of bench mean, same
    # design as 4517 GROUP_PERM; vectorised via random-key argpartition.
    rng=np.random.default_rng(seed); n=int(sel.sum()); total=np.zeros(B)
    for mo in range(1,13):
        need=int((sel&(wk_mo==mo)).sum())
        if need==0: continue
        pool=np.where(wk_mo==mo)[0]
        keys=rng.random((B,len(pool)))
        idx=np.argpartition(keys,need-1,axis=1)[:,:need]
        total+=x[pool[idx]].sum(1)
    draws=total/n; actual=float(x[sel].mean())
    return dict(tail=float((draws>=actual).mean()),mean=float(draws.mean()),
                p50=float(np.percentile(draws,50)),p90=float(np.percentile(draws,90)),
                p95=float(np.percentile(draws,95)),p99=float(np.percentile(draws,99)),actual=actual)
def loo_audit(tag,sel,g):
    idxs=np.where(sel)[0]; n=len(idxs)
    base=perm_tail_vec(sel)
    print(f"LOO_BASE {tag} n={n} bench_mean={g['actual']:.5f} month_matched_expected={g['expected']:.5f} residual_bench={g['resid']:.5f} "
          f"perm_tail_seed4522={base['tail']:.4f} perm_mean={base['mean']:.5f} perm_p95={base['p95']:.5f} B=20000")
    rows=[]
    for i in idxs:
        sel2=sel.copy(); sel2[i]=False
        resid_wk=x[sel2]-exp_wk[sel2]; resid=float(resid_wk.mean())
        bench_mean=float(x[sel2].mean()); expected2=float(exp_wk[sel2].mean())
        removed_resid=float(x[i]-exp_wk[i])
        pt=perm_tail_vec(sel2)
        row=dict(week=wk_end_dates[i+1],month=int(wk_mo[i]),removed_bench=float(x[i]),
                 removed_expected=float(exp_wk[i]),removed_resid=removed_resid,
                 removed_share_of_resid_sum=removed_resid/(g['resid']*n),
                 n_loo=n-1,bench_mean=bench_mean,expected=expected2,resid=resid,
                 delta_resid=resid-g['resid'],resid_median=float(np.median(resid_wk)),
                 resid_frac_pos=float((resid_wk>0).mean()),resid_t=tstat(resid_wk),
                 tail=pt['tail'],perm_mean=pt['mean'],perm_p95=pt['p95'])
        rows.append(row)
        print(f"LOO {tag} drop_week={row['week']} drop_month={row['month']:02d} removed_bench={row['removed_bench']:.5f} "
              f"removed_expected={row['removed_expected']:.5f} removed_resid={removed_resid:.5f} "
              f"removed_share_of_group_resid_sum={row['removed_share_of_resid_sum']:.4f} "
              f"n_loo={n-1} bench_mean_loo={bench_mean:.5f} expected_loo={expected2:.5f} residual_bench_loo={resid:.5f} "
              f"delta_resid={row['delta_resid']:.5f} resid_median_loo={row['resid_median']:.5f} "
              f"resid_frac_pos_loo={row['resid_frac_pos']:.4f} resid_t_loo={row['resid_t']:.2f} "
              f"perm_tail_loo={pt['tail']:.4f} perm_mean_loo={pt['mean']:.5f} perm_p95_loo={pt['p95']:.5f} B=20000 seed=4522")
    resids=np.array([r['resid'] for r in rows]); tails=np.array([r['tail'] for r in rows])
    imin=int(np.argmin(resids)); imax=int(np.argmax(resids))
    print(f"LOO_SUMMARY {tag} n_drop={n} full_residual_bench={g['resid']:.5f} loo_resid_min={resids.min():.5f} "
          f"loo_resid_min_drop_week={rows[imin]['week']} loo_resid_median={np.median(resids):.5f} loo_resid_max={resids.max():.5f} "
          f"loo_resid_max_drop_week={rows[imax]['week']} n_loo_resid_pos={int((resids>0).sum())}/{n} "
          f"full_perm_tail_seed4522={base['tail']:.4f} loo_tail_min={tails.min():.4f} loo_tail_median={np.median(tails):.4f} "
          f"loo_tail_max={tails.max():.4f} loo_tail_max_drop_week={rows[int(np.argmax(tails))]['week']} "
          f"n_loo_tail_lt_0.05={int((tails<0.05).sum())}/{n} n_loo_tail_lt_0.10={int((tails<0.10).sum())}/{n}")
    return rows,base
even_rows,even_base=loo_audit("even_only",even_only,g_eo)
odd_rows,odd_base=loo_audit("odd_only",odd_only,g_oo)
even_resids=np.array([r['resid'] for r in even_rows]); odd_resids=np.array([r['resid'] for r in odd_rows])
even_tails=np.array([r['tail'] for r in even_rows]); odd_tails=np.array([r['tail'] for r in odd_rows])
print(f"LOO_VERDICT even_only full_resid={g_eo['resid']:.5f} loo_resid_range=[{even_resids.min():.5f},{even_resids.max():.5f}] "
      f"n_pos={int((even_resids>0).sum())}/7 loo_tail_range=[{even_tails.min():.4f},{even_tails.max():.4f}] "
      f"odd_only full_resid={g_oo['resid']:.5f} loo_resid_range=[{odd_resids.min():.5f},{odd_resids.max():.5f}] "
      f"n_pos={int((odd_resids>0).sum())}/17 loo_tail_range=[{odd_tails.min():.4f},{odd_tails.max():.4f}] "
      f"single_week_sign_flip_even={int((even_resids<=0).any())} single_week_sign_flip_odd={int((odd_resids<=0).any())} formal_pass=0")
# ---------- (10) 4527 drop strongest 1/2 by residual contribution ----------
def drop_audit(tag,sel,g):
    idxs=np.where(sel)[0]; n=len(idxs)
    resid_wk_all=x[idxs]-exp_wk[idxs]
    order=np.argsort(-resid_wk_all)  # strongest first
    print(f"DROP_RANK {tag} n={n} full_residual_bench={g['resid']:.5f} full_resid_sum={resid_wk_all.sum():.5f} full_bench_mean={g['actual']:.5f}")
    for rank,o in enumerate(order,1):
        i=idxs[o]
        print(f"DROP_RANK {tag} rank={rank} week={wk_end_dates[i+1]} month={int(wk_mo[i]):02d} bench={x[i]:.5f} expected={exp_wk[i]:.5f} resid_contrib={resid_wk_all[o]:.5f} share_of_resid_sum={resid_wk_all[o]/resid_wk_all.sum():.4f} cum_share_top{rank}={resid_wk_all[order[:rank]].sum()/resid_wk_all.sum():.4f}")
    out={}
    for k in (0,1,2):
        drop=set(idxs[order[:k]].tolist())
        sel2=sel.copy()
        for i in drop: sel2[i]=False
        rw=x[sel2]-exp_wk[sel2]; resid=float(rw.mean()); rsum=float(rw.sum())
        pt=perm_tail_vec(sel2,seed=4527,B=20000)
        dropped=[wk_end_dates[i+1] for i in idxs[order[:k]]]
        dropped_resid=float(resid_wk_all[order[:k]].sum()) if k else 0.0
        print(f"DROP {tag} drop_k={k} dropped_weeks={dropped} dropped_resid_sum={dropped_resid:.5f} dropped_share_of_full_resid_sum={dropped_resid/resid_wk_all.sum():.4f} "
              f"n_remain={int(sel2.sum())} bench_mean_remain={float(x[sel2].mean()):.5f} expected_remain={float(exp_wk[sel2].mean()):.5f} "
              f"residual_bench_remain={resid:.5f} resid_sum_remain={rsum:.5f} resid_sum_share_of_full={rsum/resid_wk_all.sum():.4f} "
              f"resid_mean_ratio_vs_full={resid/g['resid']:.4f} sign={int(np.sign(resid))} resid_median_remain={float(np.median(rw)):.5f} "
              f"resid_frac_pos_remain={float((rw>0).mean()):.4f} resid_t_remain={tstat(rw):.2f} "
              f"perm_tail={pt['tail']:.4f} perm_mean={pt['mean']:.5f} perm_p50={pt['p50']:.5f} perm_p90={pt['p90']:.5f} perm_p95={pt['p95']:.5f} perm_p99={pt['p99']:.5f} B=20000 seed=4527")
        out[k]=dict(resid=resid,rsum=rsum,tail=pt['tail'],n=int(sel2.sum()),
                    sum_share=rsum/resid_wk_all.sum(),mean_ratio=resid/g['resid'],dropped=dropped)
    return out
even_drop=drop_audit("even_only",even_only,g_eo)
odd_drop=drop_audit("odd_only",odd_only,g_oo)
for tag,g,dr in [("even_only",g_eo,even_drop),("odd_only",g_oo,odd_drop)]:
    print(f"DROP_SUMMARY {tag} full_resid={g['resid']:.5f} drop1_resid={dr[1]['resid']:.5f} drop1_mean_ratio={dr[1]['mean_ratio']:.4f} drop1_sum_share={dr[1]['sum_share']:.4f} drop1_tail={dr[1]['tail']:.4f} "
          f"drop2_resid={dr[2]['resid']:.5f} drop2_mean_ratio={dr[2]['mean_ratio']:.4f} drop2_sum_share={dr[2]['sum_share']:.4f} drop2_tail={dr[2]['tail']:.4f} drop2_sign={int(np.sign(dr[2]['resid']))} drop2_n={dr[2]['n']}")
print(f"DROP_VERDICT even_drop2_resid={even_drop[2]['resid']:.5f} even_drop2_mean_ratio={even_drop[2]['mean_ratio']:.4f} even_drop2_sum_share={even_drop[2]['sum_share']:.4f} even_drop2_tail={even_drop[2]['tail']:.4f} "
      f"odd_drop2_resid={odd_drop[2]['resid']:.5f} odd_drop2_mean_ratio={odd_drop[2]['mean_ratio']:.4f} odd_drop2_sum_share={odd_drop[2]['sum_share']:.4f} odd_drop2_tail={odd_drop[2]['tail']:.4f} formal_pass=0")
# ---------- (11) 4532 merged exclusive weeks (odd_only 17 + even_only 7 = 24) ----------
assert abs(g_oo['resid']-0.01028)<0.00001 and abs(g_eo['resid']-0.00684)<0.00001, "4527 exclusive residual replica failed"
assert int(odd_only.sum())==17 and int(even_only.sum())==7 and not (odd_only&even_only).any()
merged=odd_only|even_only
assert int(merged.sum())==24
print(f"REPLICA_OK 4532 odd_only_residual_bench={g_oo['resid']:.5f} even_only_residual_bench={g_eo['resid']:.5f} merged_n=24 disjoint=1")
m_idx=np.where(merged)[0]; m_rw=x[m_idx]-exp_wk[m_idx]
m_full_resid=float(m_rw.mean()); m_full_sum=float(m_rw.sum())
# identity: merged resid = week-weighted mean of the two exclusive resids
recon=(17*g_oo['resid']+7*g_eo['resid'])/24
assert abs(recon-m_full_resid)<1e-12
half_of={int(i):("odd" if odd_only[i] else "even") for i in m_idx}
print(f"MERGED_BASE n=24 odd_n=17 even_n=7 bench_mean={float(x[merged].mean()):.5f} expected={float(exp_wk[merged].mean()):.5f} "
      f"residual_bench={m_full_resid:.5f} resid_sum={m_full_sum:.5f} recon_weighted={recon:.5f} "
      f"odd_resid_sum={17*g_oo['resid']:.5f} odd_share_of_merged_sum={17*g_oo['resid']/m_full_sum:.4f} "
      f"even_resid_sum={7*g_eo['resid']:.5f} even_share_of_merged_sum={7*g_eo['resid']/m_full_sum:.4f} "
      f"resid_median={float(np.median(m_rw)):.5f} resid_frac_pos={float((m_rw>0).mean()):.4f} resid_t={tstat(m_rw):.2f}")
m_order=np.argsort(-m_rw)
for rank,o in enumerate(m_order,1):
    i=m_idx[o]
    print(f"MERGED_RANK rank={rank} week={wk_end_dates[i+1]} half={half_of[int(i)]} month={int(wk_mo[i]):02d} bench={x[i]:.5f} expected={exp_wk[i]:.5f} "
          f"resid_contrib={m_rw[o]:.5f} share_of_resid_sum={m_rw[o]/m_full_sum:.4f} cum_share_top{rank}={m_rw[m_order[:rank]].sum()/m_full_sum:.4f}")
m_out={}
for k in (0,1,2,4):
    drop_idx=m_idx[m_order[:k]]
    sel2=merged.copy()
    for i in drop_idx: sel2[i]=False
    rw=x[sel2]-exp_wk[sel2]; resid=float(rw.mean()); rsum=float(rw.sum())
    pt=perm_tail_vec(sel2,seed=4532,B=20000)
    dropped=[wk_end_dates[i+1] for i in drop_idx]
    dropped_halves=[half_of[int(i)] for i in drop_idx]
    dropped_resid=float(m_rw[m_order[:k]].sum()) if k else 0.0
    n_odd_rem=int((sel2&odd_only).sum()); n_even_rem=int((sel2&even_only).sum())
    resid_odd_rem=float((x[sel2&odd_only]-exp_wk[sel2&odd_only]).mean()) if n_odd_rem else float('nan')
    resid_even_rem=float((x[sel2&even_only]-exp_wk[sel2&even_only]).mean()) if n_even_rem else float('nan')
    print(f"MERGED_DROP drop_k={k} dropped_weeks={dropped} dropped_halves={dropped_halves} "
          f"dropped_resid_sum={dropped_resid:.5f} dropped_share_of_full_resid_sum={dropped_resid/m_full_sum:.4f} "
          f"n_remain={int(sel2.sum())} n_odd_remain={n_odd_rem} n_even_remain={n_even_rem} "
          f"bench_mean_remain={float(x[sel2].mean()):.5f} expected_remain={float(exp_wk[sel2].mean()):.5f} "
          f"residual_bench_remain={resid:.5f} resid_sum_remain={rsum:.5f} resid_sum_share_of_full={rsum/m_full_sum:.4f} "
          f"resid_mean_ratio_vs_full={resid/m_full_resid:.4f} sign={int(np.sign(resid))} "
          f"resid_odd_remain={resid_odd_rem:.5f} resid_even_remain={resid_even_rem:.5f} "
          f"resid_median_remain={float(np.median(rw)):.5f} resid_frac_pos_remain={float((rw>0).mean()):.4f} resid_t_remain={tstat(rw):.2f} "
          f"perm_tail={pt['tail']:.4f} perm_mean={pt['mean']:.5f} perm_p50={pt['p50']:.5f} perm_p90={pt['p90']:.5f} perm_p95={pt['p95']:.5f} perm_p99={pt['p99']:.5f} B=20000 seed=4532")
    m_out[k]=dict(resid=resid,rsum=rsum,tail=pt['tail'],n=int(sel2.sum()),
                  sum_share=rsum/m_full_sum,mean_ratio=resid/m_full_resid,dropped=dropped,
                  n_odd=n_odd_rem,n_even=n_even_rem,resid_odd=resid_odd_rem,resid_even=resid_even_rem)
print(f"MERGED_VERDICT full_resid={m_full_resid:.5f} full_tail={m_out[0]['tail']:.4f} "
      f"drop1_resid={m_out[1]['resid']:.5f} drop1_mean_ratio={m_out[1]['mean_ratio']:.4f} drop1_sum_share={m_out[1]['sum_share']:.4f} drop1_tail={m_out[1]['tail']:.4f} "
      f"drop2_resid={m_out[2]['resid']:.5f} drop2_mean_ratio={m_out[2]['mean_ratio']:.4f} drop2_sum_share={m_out[2]['sum_share']:.4f} drop2_tail={m_out[2]['tail']:.4f} drop2_n={m_out[2]['n']} "
      f"drop4_resid={m_out[4]['resid']:.5f} drop4_mean_ratio={m_out[4]['mean_ratio']:.4f} drop4_sum_share={m_out[4]['sum_share']:.4f} drop4_tail={m_out[4]['tail']:.4f} drop4_n={m_out[4]['n']} "
      f"drop4_n_odd={m_out[4]['n_odd']} drop4_n_even={m_out[4]['n_even']} formal_pass=0")

# ---------- (12) 4537 gradient extension k=0/1/2/4/6/8 ----------
assert abs(m_full_resid-0.00928)<0.00001, "4532 merged residual replica failed"
assert abs(m_out[4]['resid']-0.00474)<0.00001 and abs(m_out[4]['tail']-0.1946)<0.00005
print(f"REPLICA_OK 4537 merged24_residual_bench={m_full_resid:.5f} drop4_resid={m_out[4]['resid']:.5f} drop4_tail={m_out[4]['tail']:.4f} odd_share={17*g_oo['resid']/m_full_sum:.4f} even_share={7*g_eo['resid']/m_full_sum:.4f}")
g_out={}
for k in (0,1,2,4,6,8):
    drop_idx=m_idx[m_order[:k]]
    sel2=merged.copy()
    for i in drop_idx: sel2[i]=False
    rw=x[sel2]-exp_wk[sel2]; resid=float(rw.mean()); rsum=float(rw.sum())
    pt=perm_tail_vec(sel2,seed=4537,B=20000)
    dropped=[wk_end_dates[i+1] for i in drop_idx]
    dropped_halves=[half_of[int(i)] for i in drop_idx]
    dropped_resid=float(m_rw[m_order[:k]].sum()) if k else 0.0
    n_odd_rem=int((sel2&odd_only).sum()); n_even_rem=int((sel2&even_only).sum())
    odd_rw=x[sel2&odd_only]-exp_wk[sel2&odd_only]; even_rw=x[sel2&even_only]-exp_wk[sel2&even_only]
    odd_sum=float(odd_rw.sum()); even_sum=float(even_rw.sum())
    assert abs(odd_sum+even_sum-rsum)<1e-12
    # shares of remaining sum (can exceed [0,1] if one half negative; report raw)
    odd_share_rem=odd_sum/rsum if rsum!=0 else float('nan')
    even_share_rem=even_sum/rsum if rsum!=0 else float('nan')
    print(f"GRADIENT_DROP drop_k={k} dropped_weeks={dropped} dropped_halves={dropped_halves} "
          f"dropped_n_odd={dropped_halves.count('odd')} dropped_n_even={dropped_halves.count('even')} "
          f"dropped_resid_sum={dropped_resid:.5f} dropped_share_of_full_resid_sum={dropped_resid/m_full_sum:.4f} "
          f"n_remain={int(sel2.sum())} n_odd_remain={n_odd_rem} n_even_remain={n_even_rem} "
          f"bench_mean_remain={float(x[sel2].mean()):.5f} expected_remain={float(exp_wk[sel2].mean()):.5f} "
          f"residual_bench_remain={resid:.5f} resid_sum_remain={rsum:.5f} resid_sum_share_of_full={rsum/m_full_sum:.4f} "
          f"resid_mean_ratio_vs_full={resid/m_full_resid:.4f} sign={int(np.sign(resid))} "
          f"odd_resid_sum_remain={odd_sum:.5f} even_resid_sum_remain={even_sum:.5f} "
          f"odd_share_of_remain_sum={odd_share_rem:.4f} even_share_of_remain_sum={even_share_rem:.4f} "
          f"odd_share_of_full_sum={odd_sum/m_full_sum:.4f} even_share_of_full_sum={even_sum/m_full_sum:.4f} "
          f"resid_odd_remain={float(odd_rw.mean()):.5f} resid_even_remain={float(even_rw.mean()):.5f} "
          f"resid_median_remain={float(np.median(rw)):.5f} resid_frac_pos_remain={float((rw>0).mean()):.4f} resid_t_remain={tstat(rw):.2f} "
          f"perm_tail={pt['tail']:.4f} perm_mean={pt['mean']:.5f} perm_p50={pt['p50']:.5f} perm_p90={pt['p90']:.5f} perm_p95={pt['p95']:.5f} perm_p99={pt['p99']:.5f} B=20000 seed=4537")
    g_out[k]=dict(resid=resid,rsum=rsum,tail=pt['tail'],n=int(sel2.sum()),n_odd=n_odd_rem,n_even=n_even_rem,
                  sum_share=rsum/m_full_sum,mean_ratio=resid/m_full_resid,odd_share_rem=odd_share_rem,even_share_rem=even_share_rem,
                  odd_sum=odd_sum,even_sum=even_sum,dropped=dropped,dropped_halves=dropped_halves,
                  median=float(np.median(rw)),frac_pos=float((rw>0).mean()),t=tstat(rw))
# descriptive decay landmarks along pre-set grid only (no threshold scan / no rescue)
def first_k(pred):
    for k in (0,1,2,4,6,8):
        if pred(g_out[k]): return k
    return -1
print(f"GRADIENT_LANDMARKS mean_ratio_below_0p5_first_k={first_k(lambda d:d['mean_ratio']<0.5)} "
      f"sum_share_below_0p25_first_k={first_k(lambda d:d['sum_share']<0.25)} "
      f"sum_share_below_0p10_first_k={first_k(lambda d:d['sum_share']<0.10)} "
      f"resid_sign_nonpos_first_k={first_k(lambda d:d['resid']<=0)} "
      f"perm_tail_above_0p25_first_k={first_k(lambda d:d['tail']>0.25)} "
      f"perm_tail_above_0p40_first_k={first_k(lambda d:d['tail']>0.40)} "
      f"even_share_remain_above_0p5_first_k={first_k(lambda d:d['even_share_rem']>0.5)}")
print(f"GRADIENT_VERDICT full_resid={g_out[0]['resid']:.5f} full_tail4537={g_out[0]['tail']:.4f} "
      f"drop4_resid={g_out[4]['resid']:.5f} drop4_mean_ratio={g_out[4]['mean_ratio']:.4f} drop4_sum_share={g_out[4]['sum_share']:.4f} drop4_tail={g_out[4]['tail']:.4f} drop4_odd_share_rem={g_out[4]['odd_share_rem']:.4f} drop4_even_share_rem={g_out[4]['even_share_rem']:.4f} "
      f"drop6_resid={g_out[6]['resid']:.5f} drop6_mean_ratio={g_out[6]['mean_ratio']:.4f} drop6_sum_share={g_out[6]['sum_share']:.4f} drop6_tail={g_out[6]['tail']:.4f} drop6_n={g_out[6]['n']} drop6_n_odd={g_out[6]['n_odd']} drop6_n_even={g_out[6]['n_even']} drop6_odd_share_rem={g_out[6]['odd_share_rem']:.4f} drop6_even_share_rem={g_out[6]['even_share_rem']:.4f} "
      f"drop8_resid={g_out[8]['resid']:.5f} drop8_mean_ratio={g_out[8]['mean_ratio']:.4f} drop8_sum_share={g_out[8]['sum_share']:.4f} drop8_tail={g_out[8]['tail']:.4f} drop8_n={g_out[8]['n']} drop8_n_odd={g_out[8]['n_odd']} drop8_n_even={g_out[8]['n_even']} drop8_odd_share_rem={g_out[8]['odd_share_rem']:.4f} drop8_even_share_rem={g_out[8]['even_share_rem']:.4f} formal_pass=0")

# ---------- (13) 4551 yearly robustness after exclusive-week drop ----------
assert abs(g_out[0]['resid']-0.00928)<0.00001 and abs(g_out[6]['resid']-0.00272)<0.00001
assert abs(g_out[6]['tail']-0.3170)<0.00005 and abs(g_out[8]['resid']-0.00050)<0.00001
assert abs(g_out[8]['tail']-0.4657)<0.00005
print(f"REPLICA_OK 4551 merged24_resid={g_out[0]['resid']:.5f} drop6_resid={g_out[6]['resid']:.5f} drop6_tail={g_out[6]['tail']:.4f} drop8_resid={g_out[8]['resid']:.5f} drop8_tail={g_out[8]['tail']:.4f}")
print(f"FUNNEL4551 merged_exclusive24 odd17 even7 overlap_control25 years=2021-2026 grid_k=0,1,2,4,6,8 seg1=2021-2023 seg2=2024-2026 resid=bench_minus_month_matched_expected")
def year_stats(sel):
    out={}
    for yr in range(2021,2027):
        s=sel&(wk_yr==yr); n=int(s.sum())
        if n==0:
            out[yr]=dict(n=0,n_odd=0,n_even=0,bench=float('nan'),exp=float('nan'),resid=float('nan'),rsum=0.0,median=float('nan'),frac_pos=float('nan'),t=float('nan'))
        else:
            rw=x[s]-exp_wk[s]
            out[yr]=dict(n=n,n_odd=int((s&odd_only).sum()),n_even=int((s&even_only).sum()),
                         bench=float(x[s].mean()),exp=float(exp_wk[s].mean()),resid=float(rw.mean()),
                         rsum=float(rw.sum()),median=float(np.median(rw)),frac_pos=float((rw>0).mean()),t=tstat(rw))
    return out
y_out={}
for k in (0,1,2,4,6,8):
    drop_idx=m_idx[m_order[:k]]
    sel2=merged.copy()
    for i in drop_idx: sel2[i]=False
    rw_all=x[sel2]-exp_wk[sel2]; rsum=float(rw_all.sum()); resid=float(rw_all.mean())
    assert abs(resid-g_out[k]['resid'])<1e-12 and abs(rsum-g_out[k]['rsum'])<1e-12
    ys=year_stats(sel2)
    assert sum(v['n'] for v in ys.values())==int(sel2.sum())
    assert abs(sum(v['rsum'] for v in ys.values())-rsum)<1e-12
    # dropped weeks by year (ex-post strongest, same ranking as 4537)
    drop_by={}
    for i in drop_idx:
        yr=int(wk_yr[i]); drop_by.setdefault(yr,[]).append(wk_end_dates[i+1])
    print(f"YEAR_DROPBY drop_k={k} dropped_by_year={ {yr:drop_by[yr] for yr in sorted(drop_by)} }")
    for yr in range(2021,2027):
        v=ys[yr]
        share_rem=v['rsum']/rsum if rsum!=0 else float('nan')
        print(f"YEAR drop_k={k} year={yr} n={v['n']} n_odd={v['n_odd']} n_even={v['n_even']} "
              f"bench_mean={v['bench']:.5f} expected={v['exp']:.5f} resid_mean={v['resid']:.5f} resid_sum={v['rsum']:.5f} "
              f"share_of_remain_sum={share_rem:.4f} share_of_full24_sum={v['rsum']/m_full_sum:.4f} "
              f"resid_median={v['median']:.5f} resid_frac_pos={v['frac_pos']:.4f} resid_t={v['t']:.2f}")
    present=[yr for yr in range(2021,2027) if ys[yr]['n']>0]
    pos_years=[yr for yr in present if ys[yr]['resid']>0]
    neg_years=[yr for yr in present if ys[yr]['resid']<=0]
    # top year by resid_sum (raw; share meaningless if remain sum near zero, flagged in report)
    top_yr=max(present,key=lambda yr:ys[yr]['rsum']); bot_yr=min(present,key=lambda yr:ys[yr]['rsum'])
    segs={}
    for tag,years in [("seg1_2021_2023",(2021,2022,2023)),("seg2_2024_2026",(2024,2025,2026))]:
        s=sel2&np.isin(wk_yr,list(years)); n=int(s.sum()); rw=x[s]-exp_wk[s] if n else np.array([])
        segs[tag]=dict(n=n,resid=float(rw.mean()) if n else float('nan'),rsum=float(rw.sum()) if n else 0.0,
                       t=tstat(rw) if n else float('nan'),frac_pos=float((rw>0).mean()) if n else float('nan'))
    print(f"YEAR_SUMMARY drop_k={k} n_remain={int(sel2.sum())} resid={resid:.5f} resid_sum={rsum:.5f} "
          f"years_present={present} n_years_present={len(present)} pos_years={pos_years} n_pos_years={len(pos_years)} neg_years={neg_years} "
          f"top_year={top_yr} top_year_resid_sum={ys[top_yr]['rsum']:.5f} top_year_share_remain={ys[top_yr]['rsum']/rsum if rsum!=0 else float('nan'):.4f} top_year_n={ys[top_yr]['n']} "
          f"bottom_year={bot_yr} bottom_year_resid_sum={ys[bot_yr]['rsum']:.5f} "
          f"seg1_n={segs['seg1_2021_2023']['n']} seg1_resid={segs['seg1_2021_2023']['resid']:.5f} seg1_sum={segs['seg1_2021_2023']['rsum']:.5f} seg1_t={segs['seg1_2021_2023']['t']:.2f} seg1_frac_pos={segs['seg1_2021_2023']['frac_pos']:.4f} "
          f"seg2_n={segs['seg2_2024_2026']['n']} seg2_resid={segs['seg2_2024_2026']['resid']:.5f} seg2_sum={segs['seg2_2024_2026']['rsum']:.5f} seg2_t={segs['seg2_2024_2026']['t']:.2f} seg2_frac_pos={segs['seg2_2024_2026']['frac_pos']:.4f}")
    y_out[k]=dict(ys=ys,present=present,pos=pos_years,neg=neg_years,top_yr=top_yr,bot_yr=bot_yr,segs=segs,resid=resid,rsum=rsum)
# control: overlap 25wk (both halves exposed) yearly, same month-matched resid definition, no drop
print(f"FUNNEL4551 control overlap_n={int(both.sum())} (no drop; not part of merged24)")
c_ys=year_stats(both); c_rsum=float((x[both]-exp_wk[both]).sum())
for yr in range(2021,2027):
    v=c_ys[yr]
    print(f"YEAR_CONTROL group=overlap25 year={yr} n={v['n']} bench_mean={v['bench']:.5f} expected={v['exp']:.5f} "
          f"resid_mean={v['resid']:.5f} resid_sum={v['rsum']:.5f} share_of_overlap_sum={v['rsum']/c_rsum if c_rsum!=0 else float('nan'):.4f} "
          f"resid_median={v['median']:.5f} resid_frac_pos={v['frac_pos']:.4f} resid_t={v['t']:.2f}")
c_present=[yr for yr in range(2021,2027) if c_ys[yr]['n']>0]
c_pos=[yr for yr in c_present if c_ys[yr]['resid']>0]
print(f"YEAR_CONTROL_SUMMARY group=overlap25 n={int(both.sum())} resid={float((x[both]-exp_wk[both]).mean()):.5f} resid_sum={c_rsum:.5f} years_present={c_present} pos_years={c_pos} n_pos_years={len(c_pos)}")
def yv(k):
    d=y_out[k]; s=d['segs']
    return (f"drop{k}_resid={d['resid']:.5f} drop{k}_n_pos_years={len(d['pos'])}/{len(d['present'])} drop{k}_pos_years={d['pos']} "
            f"drop{k}_top_year={d['top_yr']} drop{k}_top_share_rem={d['ys'][d['top_yr']]['rsum']/d['rsum'] if d['rsum']!=0 else float('nan'):.4f} "
            f"drop{k}_seg1_resid={s['seg1_2021_2023']['resid']:.5f} drop{k}_seg1_n={s['seg1_2021_2023']['n']} "
            f"drop{k}_seg2_resid={s['seg2_2024_2026']['resid']:.5f} drop{k}_seg2_n={s['seg2_2024_2026']['n']}")
print(f"YEAR_VERDICT {yv(0)} {yv(4)} {yv(6)} {yv(8)} overlap_resid={float((x[both]-exp_wk[both]).mean()):.5f} overlap_n_pos_years={len(c_pos)}/{len(c_present)} formal_pass=0")
print("NOTE year = calendar year of week-end trading day; holding windows can cross year/month")
print("NOTE drop strongest = ex-post ranking by per-week residual contribution (4537); descriptive concentration audit, not a tradable rule, post-drop yearly means/t are not valid inference")
print("NOTE per-year cells tiny (merged24 over 6 years, fewer after drop); resid_t nan when n<=2 by tstat definition; shares of remain sum leave [0,1] when remain sum near/crosses zero or a year sum is negative")
print("NOTE control overlap25 yearly uses same month-matched expected; it is not dropped and not part of merged24")
print("formal_pass=0 (exclusive-week drop-then-yearly audit only; frozen paper-only 548 unchanged, observation only, no upgrade)")
