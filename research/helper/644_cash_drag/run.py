"""644 cash-drag decomposition of frozen 626 portfolio: yearly cash share/idle days + full-investment & no-cap counterfactuals. Construction verbatim from 619/625/626; see appended section. Paper only."""
import os, hashlib, time, datetime as _dt
import numpy as np, pandas as pd
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(FILES[1],allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL9Y T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"):
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
pr,pa,po=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(pr>0.6)&(po<=0.2)&(pa<=0.2)
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
di={x:i for i,x in enumerate(days)}
exit_idx=np.full((T,N),T-1,dtype=int); ok_exit=traded&~dnS
for t in range(T-11,-1,-1):
    e=t+10; ex=np.full(N,e); bad_e=~ok_exit[e]
    for k in range(e+1,min(e+61,T)):
        fix=bad_e&ok_exit[k]; ex=np.where(fix,k,ex); bad_e=bad_e&~ok_exit[k]
        if not bad_e.any(): break
    exit_idx[t]=ex
cand_cold=np.zeros_like(mask)
cand_cold[1:]=mask[:-1]&traded[1:]&~luS[1:]
ev_cold=[np.array([]) for _ in range(T)]
for t in range(1,T-1):
    idx=np.where(cand_cold[t])[0]
    if len(idx): ev_cold[t]=P[exit_idx[t,idx],idx]/P[t,idx]-1.0
gate_open_entry=np.zeros(T,bool); gate_open_entry[1:]=above[:-1]


# ---- 644 appended: cash-drag decomposition of the frozen 626 portfolio ----
# Baseline = 626 verbatim (daily new buys <=2, pos 5% NAV, pooled cash, 200 seeds,
#   3 costs same picks). No new parameter, no rule change, no scan.
# Counterfactuals are fixed accounting diagnostics, NOT candidate rules:
#  CF-FULL : same trades/timing, each day's NAV return grossed up by previous-day
#            invested share 1/(1-cashshare[t-1]) (0 if fully cash). I.e. same basket
#            scaled to 100% invested daily; isolates pure cash drag, at the price of
#            concentration/leverage the 5% sizing does not allow. Not tradable as-is.
#  CF-NOCAP: daily cap 2 removed, buy ALL available gate-open cold candidates that
#            day (random order, excl. held) at same 5% NAV, same pooled-cash hard
#            constraint. Tests whether the daily cap (vs candidate supply) binds.
# Idle/cash decomposition by year and by day-state (gate/candidate supply).
ev_n=sum(int(cand_cold[t].sum()) for t in range(1,T-1) if gate_open_entry[t])
ev_g=np.concatenate([P[exit_idx[t,np.where(cand_cold[t])[0]],np.where(cand_cold[t])[0]]/P[t,np.where(cand_cold[t])[0]]-1.0
                     for t in range(1,T-1) if gate_open_entry[t] and cand_cold[t].any()])
print(f"REPRO644 gate_open_cold_events={ev_n} net_mean@0.5%={(ev_g.mean()-0.005)*100:+.3f}% net_med={(np.median(ev_g)-0.005)*100:+.3f}% win={(ev_g-0.005>0).mean()*100:.1f}% (626 ref n=7923 mean+0.104% med-0.230% win48.6%)",flush=True)
assert ev_n==7923 and abs((ev_g.mean()-0.005)*100-0.104)<0.0005
cand_list=[np.where(cand_cold[t])[0] if gate_open_entry[t] else np.array([],dtype=int) for t in range(T)]
rand_pool=main&traded&(~ISST)&(Cf>=3)&(~luS)
rand_list=[np.where(rand_pool[t])[0] if gate_open_entry[t] else np.array([],dtype=int) for t in range(T)]
# deterministic supply funnel over entry days t=1..T-2 (626 funnel range)
entry_ts=list(range(1,T-1))
gate_days=sum(1 for t in entry_ts if gate_open_entry[t])
cand_days=sum(1 for t in entry_ts if len(cand_list[t]))
cand_counts=np.array([len(cand_list[t]) for t in entry_ts if len(cand_list[t])])
state=np.full(T,"other",dtype=object)  # day-state for cash conditioning
for t in entry_ts:
    if not gate_open_entry[t]: state[t]="gate_closed"
    elif len(cand_list[t])==0: state[t]="gate_open_no_cand"
    elif len(cand_list[t])<=2: state[t]="cand_le2"
    else: state[t]="cand_gt2"
def max_streak(flags):
    best=cur=0
    for f in flags:
        cur=cur+1 if f else 0; best=max(best,cur)
    return best
print(f"FUNNEL644 entry_days={len(entry_ts)} gate_open={gate_days} gate_closed={len(entry_ts)-gate_days} "
      f"cand_days={cand_days} gate_open_no_cand={gate_days-cand_days} cand_le2_days={int((cand_counts<=2).sum())} "
      f"cand_gt2_days={int((cand_counts>2).sum())} cand_per_day median={np.median(cand_counts):.0f} p10={np.quantile(cand_counts,.1):.0f} "
      f"p90={np.quantile(cand_counts,.9):.0f} max={cand_counts.max()} cand_events={ev_n} "
      f"max_trades_under_cap2={2*cand_days} longest_gate_closed_streak={max_streak([not gate_open_entry[t] for t in entry_ts])} "
      f"longest_no_cand_streak={max_streak([len(cand_list[t])==0 for t in entry_ts])}",flush=True)

COSTS=(0.0025,0.005,0.01); SEEDS=200; N_DAY=2; POS_FRAC=1.0/(N_DAY*10)
def simulate(pools, seed, cap=N_DAY):
    rng=np.random.default_rng(seed)
    cash=np.ones(len(COSTS)); pos=[]
    nav=np.ones((len(COSTS),T)); trades=0; npos=np.zeros(T); cashshare=np.zeros((len(COSTS),T))
    capped_days=0; cash_short_picks=0; buy_days=0
    buys=np.zeros(T); capped_flag=np.zeros(T,bool); avail_n=np.zeros(T)
    for t in range(T):
        keep=[]
        for sym,ent,ext,basis in pos:
            if ext==t:
                gross=P[t,sym]/P[ent,sym]-1.0
                cash=cash+basis*(1.0+gross-np.array(COSTS))
            else: keep.append([sym,ent,ext,basis])
        pos=keep
        if t<T-1 and len(pools[t]):
            held={p[0] for p in pos}
            avail=np.array([s for s in pools[t] if s not in held],dtype=int)
            avail_n[t]=len(avail)
            if len(avail):
                if cap is not None and len(avail)>cap: capped_days+=1; capped_flag[t]=True
                k=len(avail) if cap is None else min(cap,len(avail))
                picks=rng.choice(avail,size=k,replace=False)
                bought=False
                for s in picks:
                    nav_now=cash.copy()
                    for sym,ent,ext,basis in pos: nav_now=nav_now+basis*P[t,sym]/P[ent,sym]
                    size=np.minimum(POS_FRAC*nav_now,cash); size=np.where(size>1e-12,size,0.0)
                    if (size<=0).any(): cash_short_picks+=1
                    if size.max()>0:
                        cash=cash-size; pos.append([int(s),t,int(exit_idx[t,s]),size]); trades+=1; buys[t]+=1; bought=True
                if bought: buy_days+=1
        npos[t]=len(pos)
        v=cash.copy()
        for sym,ent,ext,basis in pos: v=v+basis*P[t,sym]/P[ent,sym]
        nav[:,t]=v; cashshare[:,t]=np.where(v>0,cash/np.maximum(v,1e-12),0.0)
    return nav,trades,npos,cashshare,capped_days,cash_short_picks,buy_days,buys,capped_flag,avail_n

def maxdd(x):
    peak=np.maximum.accumulate(x); return float(np.min(x/peak-1.0))
def seg_slice(a,b):
    i0=next(i for i,x in enumerate(days) if x>=a); i1=max(i for i,x in enumerate(days) if x<=b)
    return i0,i1
def seg_stats(nav,a,b):
    i0,i1=seg_slice(a,b); base=nav[i0-1] if i0>0 else 1.0
    x=np.concatenate([[base],nav[i0:i1+1]])/base
    return float(x[-1]),maxdd(x)
seen={}
for i,x in enumerate(days): seen[f"{_dt.date.fromisoformat(x).isocalendar()[0]}-{_dt.date.fromisoformat(x).isocalendar()[1]:02d}"]=i
wk_last=np.array(sorted(seen.values()))
def weekly_t(nav):
    w=nav[wk_last]; r=w[1:]/w[:-1]-1.0
    return float(r.mean()/(r.std(ddof=1)/np.sqrt(len(r)))),r
def qs(x): return np.quantile(x,[.10,.50,.90])
def grossup(nav,cashshare):
    inv=1.0-cashshare[:-1]; r=nav[1:]/nav[:-1]-1.0
    rf=np.where(inv>1e-9,r/np.maximum(inv,1e-9),0.0)
    return np.concatenate([[1.0],np.cumprod(1.0+rf)])

def run_variant(pools,cap,label):
    navs=np.zeros((SEEDS,len(COSTS),T)); fulls=np.zeros_like(navs)
    cashs=np.zeros((SEEDS,len(COSTS),T)); nposs=np.zeros((SEEDS,T))
    tr=np.zeros(SEEDS); capd=np.zeros(SEEDS); shortp=np.zeros(SEEDS); buyd=np.zeros(SEEDS)
    buys_all=np.zeros((SEEDS,T)); capped_all=np.zeros((SEEDS,T),bool); avail_all=np.zeros((SEEDS,T))
    for sd in range(SEEDS):
        nav,trades,npos,cashshare,capped,short,buy,buys,capped_flag,avail_n=simulate(pools,sd,cap=cap)
        navs[sd]=nav; cashs[sd]=cashshare; nposs[sd]=npos; tr[sd]=trades
        capd[sd]=capped; shortp[sd]=short; buyd[sd]=buy
        buys_all[sd]=buys; capped_all[sd]=capped_flag; avail_all[sd]=avail_n
        for ci in range(len(COSTS)): fulls[sd,ci]=grossup(nav[ci],cashshare[ci])
    print(f"VARIANT644 {label} done trades_median={np.median(tr):.0f}",flush=True)
    return dict(navs=navs,fulls=fulls,cashs=cashs,nposs=nposs,tr=tr,capd=capd,shortp=shortp,
                buyd=buyd,buys=buys_all,capped=capped_all,avail=avail_all)

base=run_variant(cand_list,N_DAY,"BASE626_cap2")
nocap=run_variant(cand_list,None,"CF_NOCAP_all_candidates_5pct")
# verify baseline reproduces 626 (0.5% terminal median 1.4197, cash 63.6%, trades 1576)
bterm_med=float(np.median(base['navs'][:,1,-1])); bcash_med=float(np.median(base['cashs'][:,1].mean(axis=1)))*100
print(f"REPRO644_BASE cost=0.50% terminal_median={bterm_med:.4f} (626 ref 1.4197) avg_cash_median={bcash_med:.1f}% (626 ref 63.6%) "
      f"trades_median={np.median(base['tr']):.0f} (626 ref 1576) buy_days_median={np.median(base['buyd']):.0f} (626 ref 906) "
      f"capped_days_median={np.median(base['capd']):.0f} (626 ref 491) cash_short_median={np.median(base['shortp']):.0f} (626 ref 0)",flush=True)
assert abs(bterm_med-1.4197)<0.001 and abs(bcash_med-63.6)<0.15

def report_variant(v,label):
    for ci,c in enumerate(COSTS):
        for kind,key in (("actual","navs"),("CF_FULL_grossup","fulls")):
            if label!="BASE" and kind!="actual": continue
            arr=v[key][:,ci]; term=arr[:,-1]
            dd=np.array([maxdd(arr[s]) for s in range(SEEDS)])
            s1=np.array([seg_stats(arr[s],"2021-01-01","2023-12-31") for s in range(SEEDS)])
            s2=np.array([seg_stats(arr[s],"2024-01-01","2026-12-31") for s in range(SEEDS)])
            wt=np.array([weekly_t(arr[s])[0] for s in range(SEEDS)])
            print(f"PORT644 {label} {kind} cost={c*100:.2f}% seeds={SEEDS} terminal p10={qs(term)[0]:.4f} median={qs(term)[1]:.4f} p90={qs(term)[2]:.4f} "
                  f"maxDD p10={qs(dd)[0]*100:.1f}% median={qs(dd)[1]*100:.1f}% p90={qs(dd)[2]*100:.1f}% "
                  f"seg2021-23_term_median={np.median(s1[:,0]):.4f} seg2021-23_DD_median={np.median(s1[:,1])*100:.1f}% "
                  f"seg2024-26_term_median={np.median(s2[:,0]):.4f} seg2024-26_DD_median={np.median(s2[:,1])*100:.1f}% "
                  f"weekly_t_median={np.median(wt):+.3f} weekly_t_p10={qs(wt)[0]:+.3f} weekly_t_p90={qs(wt)[2]:+.3f} weeks={len(wk_last)-1} "
                  f"avg_cash_share_median={np.median(v['cashs'][:,ci].mean(axis=1))*100:.1f}%",flush=True)
report_variant(base,"BASE")
report_variant(nocap,"CF_NOCAP")
# cash-drag gap per seed (same seed/cost): full minus base, ratio, log gap
for ci,c in enumerate(COSTS):
    bt=base['navs'][:,ci,-1]; ft=base['fulls'][:,ci,-1]; nt=nocap['navs'][:,ci,-1]
    print(f"GAP644 cost={c*100:.2f}% CF_FULL_minus_BASE terminal_diff p10={qs(ft-bt)[0]:+.4f} median={qs(ft-bt)[1]:+.4f} p90={qs(ft-bt)[2]:+.4f} "
          f"ratio_median={np.median(ft/bt):.4f} log_gap_median={np.median(np.log(ft)-np.log(bt)):+.4f} "
          f"CF_NOCAP_minus_BASE diff p10={qs(nt-bt)[0]:+.4f} median={qs(nt-bt)[1]:+.4f} p90={qs(nt-bt)[2]:+.4f} "
          f"nocap_cash_median={np.median(nocap['cashs'][:,ci].mean(axis=1))*100:.1f}% base_cash_median={np.median(base['cashs'][:,ci].mean(axis=1))*100:.1f}%",flush=True)
# occupancy / idle decomposition, overall (0.5% cash)
for v,label in ((base,"BASE"),(nocap,"CF_NOCAP")):
    cs=v['cashs'][:,1]; np_ =v['nposs']
    zero=np.array([(np_[s]==0).sum() for s in range(SEEDS)],float)
    c90=np.array([(cs[s]>0.90).sum() for s in range(SEEDS)],float)
    c50=np.array([(cs[s]>0.50).sum() for s in range(SEEDS)],float)
    nobuy=np.array([(v['buys'][s]==0).sum() for s in range(SEEDS)],float)
    streak=np.array([max_streak(np_[s]==0) for s in range(SEEDS)],float)
    print(f"OCC644 {label} trades_median={np.median(v['tr']):.0f} p10={qs(v['tr'])[0]:.0f} p90={qs(v['tr'])[2]:.0f} "
          f"buy_days_median={np.median(v['buyd']):.0f} avg_positions_median={np.median(np_.mean(axis=1)):.2f} "
          f"max_positions_median={np.median(np_.max(axis=1)):.0f} avg_cash_median={np.median(cs.mean(axis=1))*100:.1f}% "
          f"avg_invested_median={100-np.median(cs.mean(axis=1))*100:.1f}% zero_pos_days_median={np.median(zero):.0f} "
          f"cash_gt90_days_median={np.median(c90):.0f} cash_gt50_days_median={np.median(c50):.0f} "
          f"no_buy_days_median={np.median(nobuy):.0f} longest_zero_pos_streak_median={np.median(streak):.0f} "
          f"capped_days_median={np.median(v['capd']):.0f} cash_short_picks_median={np.median(v['shortp']):.0f} "
          f"panel_days={T}",flush=True)
# cash share conditional on day-state (base, 0.5%, median over seeds of within-state mean)
for st in ("gate_closed","gate_open_no_cand","cand_le2","cand_gt2"):
    idx=np.where(state==st)[0]
    vals=np.array([base['cashs'][s,1,idx].mean() for s in range(SEEDS)])
    posvals=np.array([base['nposs'][s,idx].mean() for s in range(SEEDS)])
    print(f"STATE644 BASE {st} days={len(idx)} avg_cash_median={np.median(vals)*100:.1f}% avg_positions_median={np.median(posvals):.2f}",flush=True)
# avail-after-held-exclusion vs cap (base): how often cap actually binds / supply short
av=base['avail'][:,entry_ts]
print(f"AVAIL644 BASE entry_days={len(entry_ts)} avail_gt2_days_median={np.median((av>2).sum(axis=1)):.0f} "
      f"avail_1to2_days_median={np.median(((av>=1)&(av<=2)).sum(axis=1)):.0f} avail_0_days_median={np.median((av==0).sum(axis=1)):.0f} "
      f"trades_taken_share_of_cand_events_median={np.median(base['tr'])/ev_n*100:.1f}% "
      f"nocap_trades_share_median={np.median(nocap['tr'])/ev_n*100:.1f}%",flush=True)
# yearly decomposition (0.5%): cash, idle, supply, base/full/nocap year terminal medians
years=np.array([int(x[:4]) for x in days])
for y in range(2018,2027):
    idx=np.where(years==y)[0]; eidx=[t for t in idx if 1<=t<T-1]
    cs=base['cashs'][:,1]; ncs=nocap['cashs'][:,1]
    def yterm(arr): return np.median([seg_stats(arr[s],f"{y}-01-01",f"{y}-12-31")[0] for s in range(SEEDS)])
    def ydd(arr): return np.median([seg_stats(arr[s],f"{y}-01-01",f"{y}-12-31")[1] for s in range(SEEDS)])
    print(f"YEAR644 {y} days={len(idx)} gate_open_entry_days={sum(1 for t in eidx if gate_open_entry[t])} "
          f"cand_days={sum(1 for t in eidx if len(cand_list[t]))} cand_events={sum(len(cand_list[t]) for t in eidx)} "
          f"buy_days_median={np.median((base['buys'][:,idx]>0).sum(axis=1)):.0f} capped_days_median={np.median(base['capped'][:,idx].sum(axis=1)):.0f} "
          f"trades_median={np.median(base['buys'][:,idx].sum(axis=1)):.0f} avg_cash_median={np.median(cs[:,idx].mean(axis=1))*100:.1f}% "
          f"avg_positions_median={np.median(base['nposs'][:,idx].mean(axis=1)):.2f} "
          f"zero_pos_days_median={np.median((base['nposs'][:,idx]==0).sum(axis=1)):.0f} "
          f"cash_gt90_days_median={np.median((cs[:,idx]>0.90).sum(axis=1)):.0f} "
          f"cash_gt50_days_median={np.median((cs[:,idx]>0.50).sum(axis=1)):.0f} "
          f"no_buy_days_median={np.median((base['buys'][:,idx]==0).sum(axis=1)):.0f} "
          f"base_term_median={yterm(base['navs'][:,1]):.4f} base_DD_median={ydd(base['navs'][:,1])*100:.1f}% "
          f"CF_FULL_term_median={yterm(base['fulls'][:,1]):.4f} CF_NOCAP_term_median={yterm(nocap['navs'][:,1]):.4f} "
          f"nocap_avg_cash_median={np.median(ncs[:,idx].mean(axis=1))*100:.1f}% nocap_trades_median={np.median(nocap['buys'][:,idx].sum(axis=1)):.0f}",flush=True)
# controls: main-board EW + random same-machine (626 caliber, cap2/5%/same gate, 0.5%)
ew_term=float(lvl[-1]/lvl[0]); ew_dd=maxdd(lvl/lvl[0])
ew_s1=seg_stats(lvl/lvl[0],"2021-01-01","2023-12-31"); ew_s2=seg_stats(lvl/lvl[0],"2024-01-01","2026-12-31")
ew_wt,ew_wr=weekly_t(lvl/lvl[0])
print(f"CONTROL644 mainboard_equal_weight terminal={ew_term:.4f} maxDD={ew_dd*100:.1f}% seg2021-23={ew_s1[0]:.4f}/DD{ew_s1[1]*100:.1f}% "
      f"seg2024-26={ew_s2[0]:.4f}/DD{ew_s2[1]*100:.1f}% weekly_t={ew_wt:+.3f} (lvl from 619 mret, no cost, fully invested)",flush=True)
rand=run_variant(rand_list,N_DAY,"RANDOM_cap2_control")
rterm=rand['navs'][:,1,-1]; rdd=np.array([maxdd(rand['navs'][s,1]) for s in range(SEEDS)])
print(f"CONTROL644 random_dailyCap2 cost=0.50% seeds={SEEDS} terminal p10={qs(rterm)[0]:.4f} median={qs(rterm)[1]:.4f} p90={qs(rterm)[2]:.4f} "
      f"maxDD_median={np.median(rdd)*100:.1f}% trades_median={np.median(rand['tr']):.0f} avg_cash_median={np.median(rand['cashs'][:,1].mean(axis=1))*100:.1f}%",flush=True)
for label,arr,ref in (("BASE_vs_EW",base['navs'][:,1],None),("BASE_vs_random",base['navs'][:,1],rand['navs'][:,1]),
                      ("CF_NOCAP_vs_EW",nocap['navs'][:,1],None),("CF_FULL_vs_EW",base['fulls'][:,1],None)):
    diffs=[]
    for s in range(SEEDS):
        _,wr=weekly_t(arr[s]); rr=ew_wr if ref is None else weekly_t(ref[s])[1]
        d=wr-rr; diffs.append(d.mean()/(d.std(ddof=1)/np.sqrt(len(d))))
    print(f"DIFF644 cost=0.50% weekly_diff_{label}_t_median={np.median(diffs):+.3f} p10={qs(np.array(diffs))[0]:+.3f} p90={qs(np.array(diffs))[2]:+.3f}",flush=True)
print("\nTRIALS 1 frozen 626 rule (cap2/5% pre-fixed, 0 scan, 0 new filters) x 200 seeds x 3 costs + 2 fixed accounting counterfactuals (CF-FULL grossup same trades; CF-NOCAP cap removed same 5%/cash) + random same-machine control 200 seeds; counterfactuals are diagnostics, not selectable rules")
print("NOTE CF-FULL grosses daily return by prev-day invested share: same basket scaled to 100%, implies concentration/leverage beyond 5% sizing and grosses exit costs too, not directly tradable; CF-NOCAP buys all avail candidates at 5% under pooled-cash constraint, order random when cash binds; cash idle 0% return; cost flat round-trip at exit, extra slippage/impact unverified; survivorship/delisted unverified; weekly t overlapping-hold NAV, no HAC/multiple-testing correction. Paper only.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
