"""649 zero-holding regime (descriptive only): 626 cold-pool true portfolio (daily new buys<=2)
zero-position days vs holding days, market trend/vol state. Construction verbatim from
helper635_636/626_run.py; regime caliber from 635_run.py (trend20=lvl[s]/lvl[s-20]-1 bins
-5/0/5%, vol20 ann bins 15/25%, lvl=main-board EW). Anchors to reproduce: 626 terminal
median 1.4197, 644 avg cash 63.6%, zero-hold 587 days. Zero-day count checked across
200 seeds (random picks could in principle shift it via exit deferral / held exclusion).
Regime day alignment: state at signal day s=t-1 (same timing as gate_open_entry[t]=above[t-1],
635 caliber); mret is day-t market return. Scopes: FULL panel, POST_FIRST_BUY (seed0),
2021-2026. Paper only, no filter derived, no candidate claimed."""
import os, hashlib, time, datetime as _dt
import numpy as np, pandas as pd
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
# ---- construction verbatim from 626_run.py (619/625 caliber) ----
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
exit_idx=np.full((T,N),T-1,dtype=int); ok_exit=traded&~dnS
for t in range(T-11,-1,-1):
    e=t+10; ex=np.full(N,e); bad_e=~ok_exit[e]
    for k in range(e+1,min(e+61,T)):
        fix=bad_e&ok_exit[k]; ex=np.where(fix,k,ex); bad_e=bad_e&~ok_exit[k]
        if not bad_e.any(): break
    exit_idx[t]=ex
cand_cold=np.zeros_like(mask)
cand_cold[1:]=mask[:-1]&traded[1:]&~luS[1:]
gate_open_entry=np.zeros(T,bool); gate_open_entry[1:]=above[:-1]
ev_n=sum(int(cand_cold[t].sum()) for t in range(1,T-1) if gate_open_entry[t])
ev_g=np.concatenate([P[exit_idx[t,np.where(cand_cold[t])[0]],np.where(cand_cold[t])[0]]/P[t,np.where(cand_cold[t])[0]]-1.0
                     for t in range(1,T-1) if gate_open_entry[t] and cand_cold[t].any()])
print(f"REPRO626 gate_open_cold_events={ev_n} net_mean@0.5%={(ev_g.mean()-0.005)*100:+.3f}% net_med={(np.median(ev_g)-0.005)*100:+.3f}% win={(ev_g-0.005>0).mean()*100:.1f}% (619/625 ref n=7923 mean+0.104% med-0.230% win48.6%)")
assert ev_n==7923 and abs((ev_g.mean()-0.005)*100-0.104)<0.0005
cand_list=[np.where(cand_cold[t])[0] if gate_open_entry[t] else np.array([],dtype=int) for t in range(T)]
rand_pool=main&traded&(~ISST)&(Cf>=3)&(~luS)
rand_list=[np.where(rand_pool[t])[0] if gate_open_entry[t] else np.array([],dtype=int) for t in range(T)]
print(f"FUNNEL649 gate_open_entry_days[1:T-1]={int(gate_open_entry[1:T-1].sum())} days_with_candidates={sum(1 for t in range(1,T-1) if len(cand_list[t]))} "
      f"first_candidate_day={days[next(t for t in range(T) if len(cand_list[t]))]} last_candidate_day={days[max(t for t in range(T) if len(cand_list[t]))]}")

# ---- regime series, 635 caliber ----
trend20=np.full(T,np.nan); trend20[20:]=lvl[20:]/lvl[:-20]-1
vol20=np.full(T,np.nan)
for t in range(20,T): vol20[t]=mret[t-19:t+1].std(ddof=1)*np.sqrt(252)
print(f"REGIME_SERIES trend20_valid={int(np.isfinite(trend20).sum())} vol20_median={np.nanmedian(vol20)*100:.2f}% lvl_terminal={lvl[-1]/lvl[0]:.4f}")

# ---- 626 simulate, same rules/rng calls; vectorized NAV bookkeeping only ----
COSTS=(0.0025,0.005,0.01); SEEDS=200; N_DAY=2; POS_FRAC=1.0/(N_DAY*10)
COSTA=np.array(COSTS)
def simulate(pools, seed):
    rng=np.random.default_rng(seed)
    cash=np.ones(len(COSTS))
    psym=[]; pent=[]; pext=[]; pbasis=[]  # basis: list of (3,) arrays
    nav=np.ones((len(COSTS),T)); trades=0; npos=np.zeros(T,dtype=int)
    cashshare=np.zeros((len(COSTS),T)); buy_days=0
    def nav_now(t):
        v=cash.copy()
        if psym:
            sa=np.array(psym); ea=np.array(pent)
            v=v+(np.array(pbasis)*(P[t,sa]/P[ea,sa])[:,None]).sum(axis=0)
        return v
    for t in range(T):
        if psym:
            keep=[i for i in range(len(psym)) if pext[i]!=t]
            for i in range(len(psym)):
                if pext[i]==t:
                    gross=P[t,psym[i]]/P[pent[i],psym[i]]-1.0
                    cash=cash+pbasis[i]*(1.0+gross-COSTA)
            psym=[psym[i] for i in keep]; pent=[pent[i] for i in keep]
            pext=[pext[i] for i in keep]; pbasis=[pbasis[i] for i in keep]
        if t<T-1 and len(pools[t]):
            held=set(psym)
            avail=np.array([s for s in pools[t] if s not in held],dtype=int)
            if len(avail):
                k=min(N_DAY,len(avail)); picks=rng.choice(avail,size=k,replace=False)
                bought=False
                for s in picks:
                    size=np.minimum(POS_FRAC*nav_now(t),cash); size=np.where(size>1e-12,size,0.0)
                    if size.max()>0:
                        cash=cash-size; psym.append(int(s)); pent.append(t)
                        pext.append(int(exit_idx[t,s])); pbasis.append(size); trades+=1; bought=True
                if bought: buy_days+=1
        npos[t]=len(psym)
        v=nav_now(t); nav[:,t]=v
        cashshare[:,t]=np.where(v>0,cash/np.maximum(v,1e-12),0.0)
    return nav,trades,npos,cashshare,buy_days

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

navs=np.zeros((SEEDS,len(COSTS),T)); tr=np.zeros(SEEDS); buyd=np.zeros(SEEDS)
avgcash=np.zeros((SEEDS,len(COSTS))); zero_cnt=np.zeros(SEEDS,dtype=int)
zero_sets=[]; npos_all=np.zeros((SEEDS,T),dtype=np.int16)
for sd in range(SEEDS):
    nav,trades,npos,cashshare,buy=simulate(cand_list,sd)
    navs[sd]=nav; tr[sd]=trades; buyd[sd]=buy
    avgcash[sd]=cashshare.mean(axis=1)
    zero_cnt[sd]=int((npos==0).sum()); zero_sets.append(set(np.where(npos==0)[0].tolist()))
    npos_all[sd]=npos
for ci,c in enumerate(COSTS):
    term=navs[:,ci,-1]; dd=np.array([maxdd(navs[s,ci]) for s in range(SEEDS)])
    s1=np.array([seg_stats(navs[s,ci],"2021-01-01","2023-12-31") for s in range(SEEDS)])
    s2=np.array([seg_stats(navs[s,ci],"2024-01-01","2026-12-31") for s in range(SEEDS)])
    wt=np.array([weekly_t(navs[s,ci])[0] for s in range(SEEDS)])
    print(f"PORT649(=626) Nday={N_DAY} posfrac={POS_FRAC*100:.1f}% cost={c*100:.2f}% seeds={SEEDS} terminal p10={qs(term)[0]:.4f} median={qs(term)[1]:.4f} p90={qs(term)[2]:.4f} "
          f"maxDD p10={qs(dd)[0]*100:.1f}% median={qs(dd)[1]*100:.1f}% p90={qs(dd)[2]*100:.1f}% "
          f"seg2021-23_term_median={np.median(s1[:,0]):.4f} seg2021-23_DD_median={np.median(s1[:,1])*100:.1f}% "
          f"seg2024-26_term_median={np.median(s2[:,0]):.4f} seg2024-26_DD_median={np.median(s2[:,1])*100:.1f}% "
          f"weekly_t_median={np.median(wt):+.3f} weeks={len(wk_last)-1} "
          f"avg_cash_share_median={np.median(avgcash[:,ci])*100:.1f}% avg_cash_share_mean={avgcash[:,ci].mean()*100:.1f}%")
print(f"ANCHOR terminal_median@0.5%={np.median(navs[:,1,-1]):.4f} (626 ref 1.4197) avg_cash@0.5% median={np.median(avgcash[:,1])*100:.1f}% mean={avgcash[:,1].mean()*100:.1f}% (644 ref 63.6%) "
      f"trades_median={np.median(tr):.0f} buy_days_median={np.median(buyd):.0f} buy_days_min={buyd.min():.0f} buy_days_max={buyd.max():.0f}")
for y in range(2018,2027):
    yy=np.array([seg_stats(navs[s,1],f"{y}-01-01",f"{y}-12-31") for s in range(SEEDS)])
    print(f"YEAR649 {y} cost=0.50% term_median={np.median(yy[:,0]):.4f} term_p10={qs(yy[:,0])[0]:.4f} term_p90={qs(yy[:,0])[2]:.4f} DD_median={np.median(yy[:,1])*100:.1f}%")
# controls (626 caliber) for P2 diff-t
ew=lvl/lvl[0]; ew_wt,ew_wr=weekly_t(ew)
ew_s1=seg_stats(ew,"2021-01-01","2023-12-31"); ew_s2=seg_stats(ew,"2024-01-01","2026-12-31")
print(f"CONTROL649 mainboard_EW terminal={ew[-1]:.4f} maxDD={maxdd(ew)*100:.1f}% seg2021-23={ew_s1[0]:.4f}/DD{ew_s1[1]*100:.1f}% seg2024-26={ew_s2[0]:.4f}/DD{ew_s2[1]*100:.1f}% weekly_t={ew_wt:+.3f}")
rnavs=np.zeros((SEEDS,len(COSTS),T))
for sd in range(SEEDS):
    rnavs[sd]=simulate(rand_list,sd)[0]
rterm=rnavs[:,1,-1]
print(f"CONTROL649 random_dailyCap2 cost=0.50% terminal p10={qs(rterm)[0]:.4f} median={qs(rterm)[1]:.4f} p90={qs(rterm)[2]:.4f} "
      f"maxDD_median={np.median([maxdd(rnavs[s,1]) for s in range(SEEDS)])*100:.1f}%")
for label,ref in (("EW",None),("random_dailyCap2",rnavs)):
    diffs=[]
    for s in range(SEEDS):
        _,wr=weekly_t(navs[s,1]); rr=ew_wr if ref is None else weekly_t(ref[s,1])[1]
        dd_=wr-rr; diffs.append(dd_.mean()/(dd_.std(ddof=1)/np.sqrt(len(dd_))))
    print(f"DIFF649 cost=0.50% weekly_diff_vs_{label}_t_median={np.median(diffs):+.3f} p10={qs(np.array(diffs))[0]:+.3f} p90={qs(np.array(diffs))[2]:+.3f}")
for y0 in range(2018,2025):
    rr=np.array([seg_stats(navs[s,1],f"{y0}-01-01",f"{y0+2}-12-31")[0] for s in range(SEEDS)])
    print(f"ROLL3Y649 {y0}-{y0+2} cost=0.50% term_median={np.median(rr):.4f} term_p10={qs(rr)[0]:.4f} (descriptive, no fitting => no true OOS)")

# ---- zero-hold day count: seed constancy + scope diagnosis vs 587 ----
years_arr=np.array([int(x[:4]) for x in days])
first_buy0=int(np.where(npos_all[0]>0)[0][0])
print(f"\nZERO_SEEDS seeds={SEEDS} zero_days min={zero_cnt.min()} p10={qs(zero_cnt.astype(float))[0]:.0f} median={np.median(zero_cnt):.0f} p90={qs(zero_cnt.astype(float))[2]:.0f} max={zero_cnt.max()} "
      f"distinct_counts={sorted(set(zero_cnt.tolist()))} (644 ref 587)")
jac=[len(z&zero_sets[0])/len(z|zero_sets[0]) for z in zero_sets[1:]]
inter=set.intersection(*zero_sets); union=set.union(*zero_sets)
print(f"ZERO_SETS seed0={len(zero_sets[0])} intersection_all_seeds={len(inter)} union_all_seeds={len(union)} jaccard_vs_seed0 min={min(jac):.4f} median={np.median(jac):.4f}")
def zero_in(mask_days):
    return np.array([int(((npos_all[s]==0)&mask_days).sum()) for s in range(SEEDS)])
scopes={
 "FULL_T":np.ones(T,bool),
 "T_excl_first_last":np.array([0<t<T-1 for t in range(T)]),
 "POST_FIRST_BUY_seed0":np.arange(T)>=first_buy0,
 "2021-2026":years_arr>=2021,
 "2021-2026_excl_last":(years_arr>=2021)&(np.arange(T)<T-1),
 "2018-2020":years_arr<=2020,
}
for lab,mk in scopes.items():
    z=zero_in(mk)
    print(f"ZERO_SCOPE {lab} days={int(mk.sum())} zero_seed0={z[0]} zero_median={np.median(z):.0f} zero_min={z.min()} zero_max={z.max()} zero_share_seed0={z[0]/mk.sum()*100:.1f}%")
print(f"FIRST_BUY seed0 {days[first_buy0]} idx={first_buy0} zero_before_first_buy={first_buy0} (warmup: elig nhist>=120 + gate/candidate wait)")
# yearly zero (seed0 + seed range)
for y in range(2018,2027):
    mk=years_arr==y; z=zero_in(mk)
    print(f"ZERO_YEAR {y} days={int(mk.sum())} zero_seed0={z[0]} zero_min={z.min()} zero_max={z.max()} zero_share_seed0={z[0]/mk.sum()*100:.1f}%")
# streaks (seed0, post-first-buy)
def streaks(zmask):
    out=[]; cur=0
    for v in zmask:
        if v: cur+=1
        elif cur: out.append(cur); cur=0
    if cur: out.append(cur)
    return np.array(out)
st=streaks((npos_all[0]==0)[first_buy0:])
print(f"ZERO_STREAKS seed0 post_first_buy n_streaks={len(st)} len_median={np.median(st):.0f} len_p90={qs(st.astype(float))[2]:.0f} len_max={st.max()} streaks_ge10d={int((st>=10).sum())} days_in_streaks_ge10d={int(st[st>=10].sum())}")
# cause decomposition of zero days (seed0): that day's gate / candidates
z0=np.where(npos_all[0]==0)[0]
for lab,sel in [("FULL",z0),("POST_FIRST_BUY",z0[z0>=first_buy0]),("2021-2026",z0[years_arr[z0]>=2021])]:
    g=gate_open_entry[sel]; nc=np.array([len(cand_list[t]) for t in sel])
    print(f"ZERO_CAUSE {lab} n={len(sel)} gate_closed={int((~g).sum())} ({(~g).mean()*100:.1f}%) gate_open_no_candidates={int((g&(nc==0)).sum())} gate_open_with_candidates={int((g&(nc>0)).sum())}")

# ---- regime: zero vs holding (seed0 day set; state at s=t-1, mret at t) ----
def regime_stats(scope_lab, mk):
    idx=np.where(mk)[0]
    for lab,sel in [("ZERO",idx[npos_all[0][idx]==0]),("HOLD",idx[npos_all[0][idx]>0])]:
        s=sel-1; valid=s>=20
        tr_=trend20[s[valid]]; vo=vol20[s[valid]]
        tb=[(tr_<=-0.05),((tr_>-0.05)&(tr_<=0)),((tr_>0)&(tr_<=0.05)),(tr_>0.05)]
        vb=[(vo<0.15),((vo>=0.15)&(vo<=0.25)),(vo>0.25)]
        print(f"REGIME {scope_lab} {lab} n={len(sel)} share_of_scope={len(sel)/len(idx)*100:.1f}% state_valid_n={int(valid.sum())} "
              f"gate_open_share={gate_open_entry[sel].mean()*100:.1f}% "
              f"trend_bins[<= -5,-5..0,0..5,>5]%="+" ".join(f"{b.mean()*100:.1f}" for b in tb)+
              f" trend20_mean={tr_.mean()*100:+.2f}% trend20_med={np.median(tr_)*100:+.2f}% "
              f"vol_bins[<15,15-25,>25]%="+" ".join(f"{b.mean()*100:.1f}" for b in vb)+
              f" vol20_mean={vo.mean()*100:.1f}% vol20_med={np.median(vo)*100:.1f}% "
              f"mret_t_mean={mret[sel].mean()*100:+.3f}% mret_t_med={np.median(mret[sel])*100:+.3f}% "
              f"mret_t_pos_share={(mret[sel]>0).mean()*100:.1f}% avg_npos={npos_all[0][sel].mean():.2f}")
regime_stats("FULL",np.ones(T,bool))
regime_stats("POST_FIRST_BUY",np.arange(T)>=first_buy0)
regime_stats("2021-2026",years_arr>=2021)
# sensitivity: state at s=t instead of t-1 (POST_FIRST_BUY only)
idx=np.where(np.arange(T)>=first_buy0)[0]
for lab,sel in [("ZERO",idx[npos_all[0][idx]==0]),("HOLD",idx[npos_all[0][idx]>0])]:
    tr_=trend20[sel]; vo=vol20[sel]; ok=np.isfinite(tr_)
    tr_,vo=tr_[ok],vo[ok]
    tb=[(tr_<=-0.05),((tr_>-0.05)&(tr_<=0)),((tr_>0)&(tr_<=0.05)),(tr_>0.05)]
    vb=[(vo<0.15),((vo>=0.15)&(vo<=0.25)),(vo>0.25)]
    print(f"REGIME_SENS_s_eq_t POST_FIRST_BUY {lab} n={len(sel)} trend_bins%="+" ".join(f"{b.mean()*100:.1f}" for b in tb)+
          f" vol_bins%="+" ".join(f"{b.mean()*100:.1f}" for b in vb)+f" trend20_med={np.median(tr_)*100:+.2f}% vol20_med={np.median(vo)*100:.1f}%")
# market return cumulated over zero vs hold days (descriptive accounting, seed0 post-first-buy)
selz=idx[npos_all[0][idx]==0]; selh=idx[npos_all[0][idx]>0]
print(f"MRET_CUM POST_FIRST_BUY zero_days_prod={np.prod(1+mret[selz]):.4f} hold_days_prod={np.prod(1+mret[selh]):.4f} all_prod={np.prod(1+mret[idx]):.4f} (EW mret accounting only, not portfolio NAV)")
print("\nTRIALS 1 frozen 626 rule x 200 seeds x 3 costs (reproduction) + 1 descriptive zero-vs-hold regime split (trend 4 bins x vol 3 bins pre-fixed in 635, 0 new filters, 0 parameter scan)")
print("NOTE zero-hold defined as npos==0 at day close after exits+buys (626 bookkeeping); regime day set = seed0, seed dispersion reported above; state at s=t-1 (gate timing), sensitivity s=t reported; warmup zero days before first buy are construction artifact (nhist>=120), split out; overlapping holds, weekly t no HAC/multiple-testing correction; survivorship/delisted unverified (未核实); cost flat round-trip at exit, extra slippage unverified. Paper only, descriptive, no candidate claimed.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
