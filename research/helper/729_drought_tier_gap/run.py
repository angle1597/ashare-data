"""714 drought 2025 balance cost-tier flip: 709 balance 2021/2025 at 0.25% 0.8857/0.7481 vs 0.5% 0.7738/0.9573, three-cost per-segment pos/neg and nine-year ranks, shift-asymmetry mechanism, descriptive only, 0 new params. Base 709 drought 2025-vs-2021 isolated-point composition: 704 balance 2025 0.9573 (n=3) vs 2021 runner-up 0.7738 (n=4), per-segment pos/neg sums, count-vs-magnitude decomposition, LOSO/sign-flip/cost-shift, descriptive only, 0 new params. Base 704 drought balance-ratio by year: 699 2025 balance 0.9573, yearly pos/neg sums, balance vs cancellation, permutation position, judge 2025 isolated point vs recent-segment trend, descriptive only, 0 new params. Base 699 drought offset-rate vs segment-count: 694 yearly thin n=1-4, cancellation median other-years 0.1261; n vs cancellation/pos-neg magnitudes, arithmetic constraints (n=1 identically 0, n>=2 upper bound 1, same-sign 0, cancellation=2*min(pos,|neg|)/gross) + exact sign-flip enumeration + size-preserving permutation/bootstrap (seed699), judge whether high cancellation is small-n arithmetic necessity, descriptive only, 0 new params. Base 694 drought offset-rate by year: 689 2025 thin cancellation 0.9782 vs every other year thin segments pos/neg sums and cancellation, judge 2025 special vs thin norm, descriptive only, 0 new params. Base 689: drought 2025 thin-3 segment-vs-market: mean seg-minus-mkt10 +0.047pp vs per-seg -0.404/+3.285/-2.741pp, judge cancellation vs per-segment fit (gross/net, mean|diff|, RMS, LOSO, cost sensitivity, placement vs frozen thin21/thick15/all36), descriptive only, 0 new params. 684 drought 2025 thin-no-thick composition (base 679): per-segment cand/market-state/streak-length for the 3 thin 2025 segs (excess +2.068pp, thick 0), judge whether a no-comparator year can read as reversal evidence, descriptive only, 0 new params. 679 drought era-reversal yearly split (base 674/669): 2024/2025/2026 thin-vs-thick segment counts/excess, descriptive only, 0 new params. 674 drought thin-vs-thick regime (base 669). 669 drought first-batch candidate-count strata (1 / 2-3 / >=4); descriptive only. Base: 664 worst-2; base construction from 659/654. Original: 659 per-segment decomposition of 654 day-equal diff; construction from 654 post-drought first batch (descriptive only): after each ended zero-holding
streak in 649 (37 streaks seed0 post-first-buy; 36 ended, 1 ongoing at panel end 2026-12-08 excluded), the cold-pool gate-open events on the first
re-entry day (first day npos>0 again; by construction gate open with candidates)
vs all remaining gate-open cold events. Construction verbatim from 649/626
(cold mask/gate/cand_cold/exit_idx, daily new buys<=2, 5% NAV, seed0 simulate to
recover the exact npos path). NOTE 649: zero-day set is NOT seed-constant
(200 seeds 580-591 days, Jaccard vs seed0 median 0.9847); this item uses the
seed0 day set (581 full / 452 post-first-buy / 37 streaks) exactly as 649's
regime statistics did. Primary = first re-entry day only; sensitivities
(first 3 / first 5 entry days, streak>=10d vs <10d, seed0 actually-bought
subset) are descriptive, counted below. No rule derived, paper only."""
import os, hashlib, time
import numpy as np, pandas as pd
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
# ---- construction verbatim from 649_run.py (=626) ----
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
cand_list=[np.where(cand_cold[t])[0] if gate_open_entry[t] else np.array([],dtype=int) for t in range(T)]

# ---- event table: all gate-open cold events, entry t in [1,T-1), exit +10d deferred ----
ev_t=[]; ev_s=[]; ev_g=[]
for t in range(1,T-1):
    if gate_open_entry[t] and len(cand_list[t]):
        idx=cand_list[t]
        ev_t.append(np.full(len(idx),t)); ev_s.append(idx)
        ev_g.append(P[exit_idx[t,idx],idx]/P[t,idx]-1.0)
ev_t=np.concatenate(ev_t); ev_s=np.concatenate(ev_s); ev_g=np.concatenate(ev_g)
print(f"REPRO649 gate_open_cold_events={len(ev_g)} net_mean@0.5%={(ev_g.mean()-0.005)*100:+.3f}% "
      f"net_med={(np.median(ev_g)-0.005)*100:+.3f}% win={(ev_g-0.005>0).mean()*100:.1f}% (649 ref n=7923 mean+0.104% med-0.230% win48.6%)")
assert len(ev_g)==7923 and abs((ev_g.mean()-0.005)*100-0.104)<0.0005

# ---- seed0 simulate verbatim from 649 (3 costs) to recover npos path + bought picks ----
COSTS=(0.0025,0.005,0.01); N_DAY=2; POS_FRAC=1.0/(N_DAY*10); COSTA=np.array(COSTS)
def simulate(pools, seed):
    rng=np.random.default_rng(seed)
    cash=np.ones(len(COSTS))
    psym=[]; pent=[]; pext=[]; pbasis=[]; buys=[]
    nav=np.ones((len(COSTS),T)); npos=np.zeros(T,dtype=int)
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
                for s in picks:
                    size=np.minimum(POS_FRAC*nav_now(t),cash); size=np.where(size>1e-12,size,0.0)
                    if size.max()>0:
                        cash=cash-size; psym.append(int(s)); pent.append(t)
                        pext.append(int(exit_idx[t,s])); pbasis.append(size); buys.append((t,int(s)))
        npos[t]=len(psym); nav[:,t]=nav_now(t)
    return nav,npos,buys
nav0,npos0,buys0=simulate(cand_list,0)
first_buy=int(np.where(npos0>0)[0][0])
zero_full=int((npos0==0).sum()); zero_post=int((npos0[first_buy:]==0).sum())
print(f"SEED0 first_buy={days[first_buy]} zero_full={zero_full} zero_post_first_buy={zero_post} "
      f"terminal@0.5%={nav0[1,-1]:.4f} buys={len(buys0)} (649 seed0 ref zero 581/452)")
assert zero_full==581 and zero_post==452 and days[first_buy]=="2018-07-16"

# ---- 37 zero streaks post-first-buy (seed0) and re-entry days ----
streaks=[]; t=first_buy
while t<T:
    if npos0[t]==0:
        a=t
        while t<T and npos0[t]==0: t+=1
        streaks.append((a,t-1))  # inclusive; re-entry day = t
    else:
        t+=1
lens=np.array([b-a+1 for a,b in streaks])
print(f"STREAKS n={len(streaks)} len_median={np.median(lens):.0f} len_p90={np.quantile(lens,.9):.0f} len_max={lens.max()} "
      f"ge10d={int((lens>=10).sum())} days_ge10d={int(lens[lens>=10].sum())} (649 ref 37/10/26/43, ge10 19段362天)")
assert len(streaks)==37 and lens.max()==43 and int((lens>=10).sum())==19
for i,(a,b) in enumerate(streaks):
    print(f"STREAK_RAW {i+1} {days[a]}..{days[b]} len={b-a+1} next_day={days[b+1] if b+1<T else 'PANEL_END'}")
ended=[(a,b) for a,b in streaks if b+1<T]
ongoing=[(a,b) for a,b in streaks if b+1>=T]
print(f"STREAK_ENDED n={len(ended)} ongoing_at_panel_end={len(ongoing)} "
      f"{[(days[a],days[b]) for a,b in ongoing]} (ongoing streak has no re-entry day yet, excluded from first-batch)")
streaks_all=streaks; streaks=ended; lens=np.array([b-a+1 for a,b in streaks])
reentry=np.array([b+1 for a,b in streaks])
assert all(r<T-1 and gate_open_entry[r] and len(cand_list[r])>0 and npos0[r]>0 for r in reentry), "re-entry must be gate-open candidate day"
lastzero_gate_closed=sum(1 for a,b in streaks if not gate_open_entry[b])
print(f"REENTRY all {len(reentry)} days gate_open_with_candidates=True; last_zero_day gate_closed={lastzero_gate_closed} "
      f"gate_open_no_candidates={len(streaks)-lastzero_gate_closed}; reentry_candidates per day "
      f"min={min(len(cand_list[r]) for r in reentry)} median={np.median([len(cand_list[r]) for r in reentry]):.0f} "
      f"max={max(len(cand_list[r]) for r in reentry)}")
cand_days=np.array([t for t in range(1,T-1) if len(cand_list[t])])
print(f"CAND_DAYS n={len(cand_days)} candidates_per_day median={np.median([len(cand_list[t]) for t in cand_days]):.0f} "
      f"mean={np.mean([len(cand_list[t]) for t in cand_days]):.1f}; non_reentry_cand_days={len(cand_days)-len(reentry)} "
      f"median={np.median([len(cand_list[t]) for t in cand_days if t not in set(reentry.tolist())]):.0f}")

# ---- stats helpers ----
def welch_t(x,y):
    if len(x)<2 or len(y)<2: return float('nan')
    return float((x.mean()-y.mean())/np.sqrt(x.var(ddof=1)/len(x)+y.var(ddof=1)/len(y)))
def day_means(sel):
    tt=ev_t[sel]; gg=ev_g[sel]
    return np.array([gg[tt==u].mean() for u in np.unique(tt)])
def report(label, sel):
    """sel: boolean over events = 'first batch'; rest = complement."""
    f,r=ev_g[sel],ev_g[~sel]
    fd,rd=day_means(sel),day_means(~sel)
    out=[]
    for c in COSTS:
        out.append(f"net@{c*100:.2f}% first{(f.mean()-c)*100:+.3f}% rest{(r.mean()-c)*100:+.3f}% diff{(f.mean()-r.mean())*100:+.3f}pp")
    print(f"CMP {label} n_first={len(f)} days_first={len(np.unique(ev_t[sel]))} n_rest={len(r)} days_rest={len(np.unique(ev_t[~sel]))} | "
          + " | ".join(out)
          + f" | net_med@0.5% first{(np.median(f)-0.005)*100:+.3f}% rest{(np.median(r)-0.005)*100:+.3f}%"
          + f" win@0.5% first{(f-0.005>0).mean()*100:.1f}% rest{(r-0.005>0).mean()*100:.1f}%"
          + f" sd_first{f.std(ddof=1)*100:.2f}% sd_rest{r.std(ddof=1)*100:.2f}%"
          + f" welch_t_events={welch_t(f,r):+.2f} day_equal_net@0.5% first{(fd.mean()-0.005)*100:+.3f}% rest{(rd.mean()-0.005)*100:+.3f}%"
          + f" day_equal_diff{(fd.mean()-rd.mean())*100:+.3f}pp welch_t_days={welch_t(fd,rd):+.2f} cand_per_day first{len(f)/len(fd):.2f} rest{len(r)/len(rd):.2f}")
    return f,r

# ---- 664: worst-2 segment event composition (descriptive only, 0 new params) ----
sel1=np.isin(ev_t,reentry)
report("REPRO654_PRIMARY_first_reentry_day",sel1)
fd=day_means(sel1); rd=day_means(~sel1)
assert len(fd)==36 and len(rd)==1042
first_net=(fd.mean()-0.005)*100; rest_net=(rd.mean()-0.005)*100; diff=(fd.mean()-rd.mean())*100
print(f"REPRO659_DAYEQUAL first_net@0.5%={first_net:+.3f}% rest_net@0.5%={rest_net:+.3f}% diff={diff:+.3f}pp welch_t_days={welch_t(fd,rd):+.2f} (659 ref -0.051/+0.695/-0.746, t-0.87)")
assert abs(diff-(-0.746))<0.001 and abs(first_net-(-0.051))<0.001 and abs(rest_net-0.695)<0.001
seg_net=(fd-0.005)*100; bench=rest_net; excess=seg_net-bench; contrib=excess/36
order=np.argsort(excess)
worst2=order[:2]
w2_contrib=contrib[worst2].sum(); w2_share=w2_contrib/diff*100
print(f"REPRO659_WORST2 idx={[int(i+1) for i in worst2]} reentry={[days[reentry[i]] for i in worst2]} seg_net={[round(float(seg_net[i]),3) for i in worst2]} contrib_sum={w2_contrib:+.4f}pp share_of_net_diff={w2_share:.1f}% diff_ex_worst2={(excess.sum()-excess[worst2].sum())/34:+.3f}pp (659 ref 2018-09-25/-11.920 + 2020-02-18/-11.047, -0.6766pp, 90.7%, ex -0.074pp)")
assert [days[reentry[i]] for i in worst2]==["2018-09-25","2020-02-18"]
assert abs(w2_share-90.7)<0.05 and abs(w2_contrib-(-0.6766))<0.0005


# ---- 674: thin (cand<=3) vs thick (cand>=4) market-regime distributions ----
# Regime fields from the SAME equal-weight series already in this script (649/669):
#   mret[t] = mean Rc[t] over main-board traded non-bad stocks; lvl=cumprod(1+mret);
#   ma20 = 20d rolling mean of lvl; gate uses above[t-1]=(lvl>ma20)[t-1].
# No trend20/vol field existed in 669 script, so defined here on that same series,
# measured at pre=t-1 (known before entry close t, no lookahead):
#   lvl_vs_ma20 = lvl[pre]/ma20[pre]-1 ; trend20 = lvl[pre]/lvl[pre-20]-1 ;
#   vol20 = sd(mret[pre-19:pre+1], ddof=1) (daily, %).
# Holding-period (contemporaneous, NOT known at entry, descriptive only):
#   hold10 = lvl[t+10]/lvl[t]-1 ; hold_vol10 = sd(mret[t+1:t+11]) ;
#   hold_min10 = min(lvl[t:t+11])/lvl[t]-1.
cand_n=np.array([int((ev_t==r).sum()) for r in reentry])
assert cand_n.sum()==158 and len(cand_n)==36
assert all(cand_n[i]==len(cand_list[reentry[i]]) for i in range(36))
thin=cand_n<=3; thick=~thin
assert int(thin.sum())==21 and int(thick.sum())==15
print(f"ANCHOR669 thin_le3 n={int(thin.sum())} excess_mean={excess[thin].mean():+.3f}pp neg={int((excess[thin]<0).sum())}/{int(thin.sum())} worst={excess[thin].min():+.3f}pp | thick_ge4 n={int(thick.sum())} excess_mean={excess[thick].mean():+.3f}pp neg={int((excess[thick]<0).sum())}/{int(thick.sum())} worst={excess[thick].min():+.3f}pp (669 ref thin21 -2.157pp, thick15 +1.229pp)")
assert abs(excess[thin].mean()-(-2.157))<0.001 and abs(excess[thick].mean()-1.229)<0.001
n_trunc=sum(1 for i in range(36) if reentry[i]+10>=T)
print(f"HOLD10_TRUNC segments_with_t+10_beyond_panel={n_trunc} (last reentry {days[reentry[-1]]}, panel end {days[-1]}; hold10/hold_min10 truncated to panel end, same truncation as event exit)")
def regime(i):
    t=int(reentry[i]); pre=t-1
    return dict(
        lvl_ma=(lvl[pre]/ma20[pre]-1)*100,
        trend20=(lvl[pre]/lvl[pre-20]-1)*100,
        vol20=np.std(mret[pre-19:pre+1],ddof=1)*100,
        hold10=(lvl[min(t+10,T-1)]/lvl[t]-1)*100,
        hold_vol10=np.std(mret[t+1:t+11],ddof=1)*100,
        hold_min10=(lvl[t:min(t+11,T)].min()/lvl[t]-1)*100,
        streak=float(streaks[i][1]-streaks[i][0]+1),
    )
REG={k:np.array([regime(i)[k] for i in range(36)]) for k in
     ("lvl_ma","trend20","vol20","hold10","hold_vol10","hold_min10","streak")}
assert (REG["lvl_ma"]>0).all(), "gate: lvl>ma20 at t-1 for all re-entry days"
print("SEGREG idx reentry cand grp seg_net@0.5% excess_pp lvl_vs_ma20% trend20% vol20_daily% hold10_mkt% hold_vol10% hold_min10% streak_len")
for i in range(36):
    print(f"SEGREG {i+1} {days[reentry[i]]} cand={cand_n[i]} grp={'thin' if thin[i] else 'thick'} seg_net={seg_net[i]:+.3f}% excess={excess[i]:+.3f}pp "
          f"lvl_ma={REG['lvl_ma'][i]:+.3f}% trend20={REG['trend20'][i]:+.3f}% vol20={REG['vol20'][i]:.3f}% "
          f"hold10={REG['hold10'][i]:+.3f}% hold_vol10={REG['hold_vol10'][i]:.3f}% hold_min10={REG['hold_min10'][i]:+.3f}% streak={int(REG['streak'][i])}")
def dist(label,x,unit="%"):
    a,b=x[thin],x[thick]
    q=lambda v,p: np.quantile(v,p)
    print(f"DIST {label} thin21 mean={a.mean():+.3f}{unit} median={np.median(a):+.3f}{unit} p25={q(a,.25):+.3f} p75={q(a,.75):+.3f} min={a.min():+.3f} max={a.max():+.3f} sd={a.std(ddof=1):.3f} | "
          f"thick15 mean={b.mean():+.3f}{unit} median={np.median(b):+.3f}{unit} p25={q(b,.25):+.3f} p75={q(b,.75):+.3f} min={b.min():+.3f} max={b.max():+.3f} sd={b.std(ddof=1):.3f} | "
          f"diff_mean_thin_minus_thick={a.mean()-b.mean():+.3f}pp welch_t_naive={welch_t(a,b):+.2f}")
dist("excess_pp",excess,"pp"); dist("seg_net@0.5%",seg_net)
print("\n-- entry-known regime (t-1) --")
for k in ("lvl_ma","trend20","vol20","streak"): dist(k,REG[k], "%" if k!="streak" else "d")
print(f"SHARE trend20<0 thin={int((REG['trend20'][thin]<0).sum())}/21 ({(REG['trend20'][thin]<0).mean()*100:.1f}%) thick={int((REG['trend20'][thick]<0).sum())}/15 ({(REG['trend20'][thick]<0).mean()*100:.1f}%) | lvl_vs_ma20>0 thin={int((REG['lvl_ma'][thin]>0).sum())}/21 thick={int((REG['lvl_ma'][thick]>0).sum())}/15 (gate-implied)")
print("\n-- holding-period contemporaneous market (not known at entry) --")
for k in ("hold10","hold_vol10","hold_min10"): dist(k,REG[k])
print(f"SHARE hold10<0 thin={int((REG['hold10'][thin]<0).sum())}/21 ({(REG['hold10'][thin]<0).mean()*100:.1f}%) thick={int((REG['hold10'][thick]<0).sum())}/15 ({(REG['hold10'][thick]<0).mean()*100:.1f}%)")
# market-adjusted segment net (seg_net minus contemporaneous 10d equal-weight)
mkt_adj=seg_net-REG["hold10"]
for lab,m in (("thin21",thin),("thick15",thick),("all36",np.ones(36,bool))):
    print(f"MKTADJ {lab} seg_net_mean@0.5%={seg_net[m].mean():+.3f}% hold10_mkt_mean={REG['hold10'][m].mean():+.3f}% seg_minus_mkt10_mean={mkt_adj[m].mean():+.3f}pp seg_minus_mkt10_median={np.median(mkt_adj[m]):+.3f}pp neg_mktadj={int((mkt_adj[m]<0).sum())}/{int(m.sum())} worst_mktadj={mkt_adj[m].min():+.3f}pp")
for lab,m in (("thin21",thin),("thick15",thick)):
    sn=seg_net[m]
    print(f"COST3 {lab} seg_net_mean@0.25%={sn.mean()+0.25:+.3f}% @0.5%={sn.mean():+.3f}% @1%={sn.mean()-0.5:+.3f}% excess_mean={excess[m].mean():+.3f}pp (excess cost-invariant vs same-cost rest bench)")
# worst-5 left tail regime vs rest
w5=np.zeros(36,bool); w5[order[:5]]=True
print(f"\nWORST5 {[days[reentry[i]] for i in order[:5]]} cand={[int(cand_n[i]) for i in order[:5]]} all_thin={bool(thin[order[:5]].all())}")
for k in ("lvl_ma","trend20","vol20","hold10","hold_vol10","hold_min10","streak"):
    x=REG[k]
    print(f"WORST5_VS_REST {k} worst5_mean={x[w5].mean():+.3f} worst5_median={np.median(x[w5]):+.3f} rest31_mean={x[~w5].mean():+.3f} rest31_median={np.median(x[~w5]):+.3f} diff_mean={x[w5].mean()-x[~w5].mean():+.3f}")
# correlations with excess: overall / within thin / within thick (descriptive)
for k in ("lvl_ma","trend20","vol20","hold10","hold_vol10","streak"):
    x=REG[k]
    sp=lambda a,b: pd.Series(a).corr(pd.Series(b),method="spearman")
    print(f"CORR excess_vs_{k} pearson_all={np.corrcoef(x,excess)[0,1]:+.3f} spearman_all={sp(x,excess):+.3f} pearson_thin={np.corrcoef(x[thin],excess[thin])[0,1]:+.3f} pearson_thick={np.corrcoef(x[thick],excess[thick])[0,1]:+.3f} (descriptive n=36/21/15)")
print(f"CORR cand_n_vs_regime " + " ".join(f"{k}={np.corrcoef(cand_n,REG[k])[0,1]:+.3f}" for k in ("lvl_ma","trend20","vol20","hold10","streak")) + " (pearson descriptive)")
# descriptive OLS: does thin dummy survive regime controls? (1 model family, no search)
def ols(label,cols,names):
    X=np.column_stack([np.ones(36)]+cols); y=excess
    beta,*_=np.linalg.lstsq(X,y,rcond=None); resid=y-X@beta
    dof=36-X.shape[1]; s2=(resid@resid)/dof
    se=np.sqrt(np.diag(s2*np.linalg.inv(X.T@X)))
    r2=1-(resid@resid)/((y-y.mean())@(y-y.mean()))
    print(f"OLS {label} R2={r2:.3f} " + " ".join(f"{n}={b:+.3f}(t_naive={b/s:+.2f})" for n,b,s in zip(["const"]+names,beta,se)))
    return beta
ols("excess~thin",[thin.astype(float)],["thin"])
_b=ols("excess~thin+trend20+vol20+lvl_ma",[thin.astype(float),REG["trend20"],REG["vol20"],REG["lvl_ma"]],["thin","trend20_pp","vol20_pp","lvl_ma_pp"])
print(f"ANCHOR674 thin_coef_controlled={_b[1]:+.3f} (674 ref -3.425)")
assert abs(_b[1]-(-3.425))<0.001
ols("excess~thin+hold10",[thin.astype(float),REG["hold10"]],["thin","hold10_pp"])
ols("excess~trend20+vol20+lvl_ma(no_thin)",[REG["trend20"],REG["vol20"],REG["lvl_ma"]],["trend20_pp","vol20_pp","lvl_ma_pp"])
# era composition + period/year excess (P2 inheritance check, recomputed)
years=np.array([int(days[r][:4]) for r in reentry])
for lab,lo,hi in (("2018-20",2018,2020),("2021-23",2021,2023),("2024-26",2024,2026)):
    m=(years>=lo)&(years<=hi)
    print(f"ERA {lab} n={int(m.sum())} thin={int((m&thin).sum())} thick={int((m&thick).sum())} excess_mean={excess[m].mean():+.3f}pp thin_excess={excess[m&thin].mean() if (m&thin).any() else float('nan'):+.3f}pp thick_excess={excess[m&thick].mean() if (m&thick).any() else float('nan'):+.3f}pp trend20_mean={REG['trend20'][m].mean():+.3f}% vol20_mean={REG['vol20'][m].mean():.3f}% hold10_mean={REG['hold10'][m].mean():+.3f}%")
print("YEARLY " + " ".join(f"{y}:n{int((years==y).sum())}/thin{int(((years==y)&thin).sum())}/ex{excess[years==y].mean():+.3f}pp" for y in sorted(set(years.tolist()))))

# ---- 679: 2024-26 era reversal split by year (descriptive, 0 new params) ----
print("\n-- 679 yearly thin/thick (all years; focus 2024-26) --")
print(f"FUNNEL panel_T{T}_N{N} -> gate_open_cold_events{len(ev_g)} -> seed0_ended_streaks36 -> thin21/thick15 -> era2024-26_n11_thin7_thick4 -> 2024_n5/2025_n3/2026_n3(panel_to_{days[-1]},2026_incomplete)")
def grp_stats(m):
    if int(m.sum())==0: return "n=0 excess=NA seg_net=NA neg=NA"
    return (f"n={int(m.sum())} excess_mean={excess[m].mean():+.3f}pp excess_median={np.median(excess[m]):+.3f}pp "
            f"seg_net@0.5%_mean={seg_net[m].mean():+.3f}% neg_excess={int((excess[m]<0).sum())}/{int(m.sum())} "
            f"excess_min={excess[m].min():+.3f} excess_max={excess[m].max():+.3f} cand={cand_n[m].tolist()}")
for y in sorted(set(years.tolist())):
    my=years==y
    d = excess[my&thin].mean()-excess[my&thick].mean() if (my&thin).any() and (my&thick).any() else float('nan')
    print(f"YEAR679 {y}{' (incomplete, panel to '+days[-1]+')' if y==2026 else ''} all_n={int(my.sum())} excess_mean={excess[my].mean():+.3f}pp | thin {grp_stats(my&thin)} | thick {grp_stats(my&thick)} | diff_thin_minus_thick={d:+.3f}pp" if d==d else
          f"YEAR679 {y} all_n={int(my.sum())} excess_mean={excess[my].mean():+.3f}pp | thin {grp_stats(my&thin)} | thick {grp_stats(my&thick)} | diff_thin_minus_thick=NA_no_thick_or_no_thin")
    for i in np.where(my)[0]:
        if y>=2024:
            print(f"SEG679 {y} idx={i+1} reentry={days[reentry[i]]} cand={cand_n[i]} grp={'thin' if thin[i] else 'thick'} seg_net@0.5%={seg_net[i]:+.3f}% excess={excess[i]:+.3f}pp")
era=(years>=2024)&(years<=2026)
print(f"ERA679 2024-26 thin {grp_stats(era&thin)} | thick {grp_stats(era&thick)} | diff={excess[era&thin].mean()-excess[era&thick].mean():+.3f}pp (674 ref thin7 +1.295 thick4 -0.370)")
assert int((era&thin).sum())==7 and int((era&thick).sum())==4
assert abs(excess[era&thin].mean()-1.295)<0.001 and abs(excess[era&thick].mean()-(-0.370))<0.001
# contribution of each year to era thin/thick sums + leave-one-year-out era diff
for y in (2024,2025,2026):
    my=years==y
    print(f"CONTRIB679 {y} thin_excess_sum={excess[my&thin].sum():+.3f}pp (era thin sum {excess[era&thin].sum():+.3f}) thick_excess_sum={excess[my&thick].sum() if (my&thick).any() else 0:+.3f}pp (era thick sum {excess[era&thick].sum():+.3f})")
    keep=era&(years!=y)
    d=excess[keep&thin].mean()-excess[keep&thick].mean() if (keep&thin).any() and (keep&thick).any() else float('nan')
    print(f"LOYO679 era_excl_{y} n={int(keep.sum())} thin_n={int((keep&thin).sum())} thin_excess={excess[keep&thin].mean():+.3f}pp thick_n={int((keep&thick).sum())} thick_excess={excess[keep&thick].mean():+.3f}pp diff_thin_minus_thick={d:+.3f}pp")
# sign consistency summary (counts only, no test/rule)
signs=[]
for y in (2024,2025,2026):
    my=years==y
    if (my&thin).any() and (my&thick).any():
        signs.append((y, float(excess[my&thin].mean()-excess[my&thick].mean())))
    else:
        signs.append((y, None))
print(f"SIGN679 yearly_diff_thin_minus_thick {signs} (None=no comparator group that year)")
for lab,m in (("thin2024-26",era&thin),("thick2024-26",era&thick)):
    sn=seg_net[m]
    print(f"COST3_679 {lab} seg_net_mean@0.25%={sn.mean()+0.25:+.3f}% @0.5%={sn.mean():+.3f}% @1%={sn.mean()-0.5:+.3f}% excess_mean={excess[m].mean():+.3f}pp")

# ---- 684: 2025 thin-3 composition, no thick comparator (descriptive, 0 new params) ----
print("\n-- 684 2025 thin segments composition (thick n=0) --")
m25=(years==2025)
idx25=np.where(m25)[0]
assert len(idx25)==3 and int((m25&thin).sum())==3 and int((m25&thick).sum())==0
assert abs(excess[m25].mean()-2.068)<0.001 and cand_n[idx25].tolist()==[3,2,2]
print(f"FUNNEL684 panel_T{T}_N{N} -> gate_open_cold_events{len(ev_g)} -> seed0_ended_streaks36 -> thin21/thick15 -> 2025_n3_thin3_thick0 (no comparator)")
print(f"ANCHOR679_2025 thin_n=3 excess_mean={excess[m25].mean():+.3f}pp excess_median={np.median(excess[m25]):+.3f}pp seg_net@0.5%_mean={seg_net[m25].mean():+.3f}% neg={int((excess[m25]<0).sum())}/3 cand={cand_n[idx25].tolist()} thick_n=0 diff_thin_minus_thick=NA")
for i in idx25:
    a,b=streaks[i]; t=int(reentry[i])
    sel=ev_t==t
    cand_syms=[syms[s] for s in ev_s[sel]]
    cand_net=[round(float((g-0.005)*100),3) for g in ev_g[sel]]
    print(f"SEG684 idx={i+1} streak={days[a]}..{days[b]} streak_len={b-a+1}d reentry={days[t]} cand_n={cand_n[i]} grp=thin "
          f"seg_net@0.25%={seg_net[i]+0.25:+.3f}% @0.5%={seg_net[i]:+.3f}% @1%={seg_net[i]-0.5:+.3f}% excess={excess[i]:+.3f}pp "
          f"lvl_vs_ma20={REG['lvl_ma'][i]:+.3f}% trend20={REG['trend20'][i]:+.3f}% vol20_daily={REG['vol20'][i]:.3f}% "
          f"hold10_mkt={REG['hold10'][i]:+.3f}% hold_vol10={REG['hold_vol10'][i]:.3f}% hold_min10={REG['hold_min10'][i]:+.3f}% "
          f"seg_minus_mkt10={seg_net[i]-REG['hold10'][i]:+.3f}pp cand_syms={cand_syms} cand_net@0.5%={cand_net}")
# 2025-3 aggregate composition vs frozen thin21/thick15 regime means (placement only, no test)
for k in ("lvl_ma","trend20","vol20","hold10","hold_vol10","hold_min10","streak"):
    x=REG[k]; unit="d" if k=="streak" else "%"
    print(f"AGG684 {k} y2025thin3 mean={x[idx25].mean():+.3f}{unit} median={np.median(x[idx25]):+.3f}{unit} min={x[idx25].min():+.3f} max={x[idx25].max():+.3f} | "
          f"thin21_mean={x[thin].mean():+.3f}{unit} thick15_mean={x[thick].mean():+.3f}{unit} all36_mean={x.mean():+.3f}{unit} | "
          f"diff_vs_thin21={x[idx25].mean()-x[thin].mean():+.3f} diff_vs_thick15={x[idx25].mean()-x[thick].mean():+.3f}")
print(f"AGG684 cand_n y2025thin3 mean={cand_n[idx25].mean():.3f} total_candidates={int(cand_n[idx25].sum())} streak_len_total={int(REG['streak'][idx25].sum())}d streak_len_list={[int(REG['streak'][i]) for i in idx25]}")
print(f"SIGN684 trend20<0 {int((REG['trend20'][idx25]<0).sum())}/3 hold10_mkt<0 {int((REG['hold10'][idx25]<0).sum())}/3 hold10_mkt>0 {int((REG['hold10'][idx25]>0).sum())}/3 excess>0 {int((excess[idx25]>0).sum())}/3 seg_minus_mkt10>0 {int(((seg_net-REG['hold10'])[idx25]>0).sum())}/3")
print(f"MKTADJ684 y2025thin3 seg_net_mean@0.5%={seg_net[idx25].mean():+.3f}% hold10_mkt_mean={REG['hold10'][idx25].mean():+.3f}% seg_minus_mkt10_mean={(seg_net-REG['hold10'])[idx25].mean():+.3f}pp seg_minus_mkt10_median={np.median((seg_net-REG['hold10'])[idx25]):+.3f}pp")
# within-year concentration + leave-one-segment-out (descriptive sensitivity, all 3 printed)
print(f"CONC684 excess_sum={excess[idx25].sum():+.3f}pp pos_sum={excess[idx25][excess[idx25]>0].sum():+.3f}pp neg_sum={excess[idx25][excess[idx25]<0].sum():+.3f}pp "
      f"max_seg_share_of_pos_sum={excess[idx25].max()/excess[idx25][excess[idx25]>0].sum()*100:.1f}% era2024-26_thin_sum_share={excess[idx25].sum()/excess[era&thin].sum()*100:.1f}% (era thin sum {excess[era&thin].sum():+.3f}pp)")
for i in idx25:
    keep=np.array([j for j in idx25 if j!=i])
    print(f"LOSO684 excl_idx={i+1}_{days[reentry[i]]} remaining_n=2 excess_mean={excess[keep].mean():+.3f}pp seg_net@0.5%_mean={seg_net[keep].mean():+.3f}%")
for lab,m in (("thin2025",m25&thin),):
    sn=seg_net[m]
    print(f"COST3_684 {lab} seg_net_mean@0.25%={sn.mean()+0.25:+.3f}% @0.5%={sn.mean():+.3f}% @1%={sn.mean()-0.5:+.3f}% excess_mean={excess[m].mean():+.3f}pp thick2025_n=0")
print("JUDGE684_INPUT diff_thin_minus_thick_2025=NA_no_thick_segment; excess_benchmark=rest_day_equal_+0.695%@0.5%_not_thick_segments; reversal_claim_requires_same_year_thin_vs_thick_or_pre-stated_cross-year_model_none_here")

# ---- 689: 2025 thin-3 seg-vs-market: cancellation or per-segment fit? (descriptive, 0 new params) ----
print("\n-- 689 2025 thin-3 seg-minus-mkt10 cancellation vs fit --")
d25=(seg_net-REG["hold10"])[idx25]  # @0.5% cost, pp
assert np.allclose(np.round(d25,3),[-0.404,3.285,-2.741]) and abs(d25.mean()-0.047)<0.001
print(f"FUNNEL689 panel_T{T}_N{N} -> gate_open_cold_events{len(ev_g)} -> seed0_ended_streaks36 -> thin21/thick15 -> 2025_thin3 -> seg_minus_mkt10_3values")
for j,i in enumerate(idx25):
    t=int(reentry[i]); sel=ev_t==t
    offs=[int(exit_idx[t,s]-t) for s in ev_s[sel]]
    print(f"SEG689 idx={i+1} reentry={days[t]} cand_n={cand_n[i]} seg_net@0.5%={seg_net[i]:+.3f}% hold10_mkt={REG['hold10'][i]:+.3f}% seg_minus_mkt10={d25[j]:+.3f}pp abs={abs(d25[j]):.3f}pp exit_offsets_days={offs} (hold10 fixed t+10; offset>10 means deferred exit, window mismatch)")
pos=d25[d25>0].sum(); neg=d25[d25<0].sum(); gross=np.abs(d25).sum(); net=d25.sum()
print(f"CANCEL689 pos_sum={pos:+.3f}pp neg_sum={neg:+.3f}pp net_sum={net:+.3f}pp mean={d25.mean():+.3f}pp gross_abs_sum={gross:.3f}pp mean_abs={np.abs(d25).mean():.3f}pp median_abs={np.median(np.abs(d25)):.3f}pp max_abs={np.abs(d25).max():.3f}pp rms={np.sqrt((d25**2).mean()):.3f}pp sd_sample={d25.std(ddof=1):.3f}pp range={d25.max()-d25.min():.3f}pp cancellation_ratio=1-|net|/gross={1-abs(net)/gross:.4f} net_over_gross={abs(net)/gross:.4f} sign_pos={int((d25>0).sum())}/3 sign_neg={int((d25<0).sum())}/3")
print(f"SCALE689 seg_net_sd={seg_net[idx25].std(ddof=1):.3f}pp hold10_sd={REG['hold10'][idx25].std(ddof=1):.3f}pp diff_sd={d25.std(ddof=1):.3f}pp mean_abs_over_mean_abs_hold10={np.abs(d25).mean()/np.abs(REG['hold10'][idx25]).mean():.3f} pearson_seg_vs_mkt_n3={np.corrcoef(seg_net[idx25],REG['hold10'][idx25])[0,1]:+.3f} (n=3, descriptive only, no inference)")
for i in idx25:
    keep=np.array([j for j in idx25 if j!=i]); dk=(seg_net-REG["hold10"])[keep]
    print(f"LOSO689 excl_idx={i+1}_{days[reentry[i]]} remaining_n=2 seg_minus_mkt10_mean={dk.mean():+.3f}pp values={[round(float(x),3) for x in dk]}")
# cost sensitivity: market leg carries no cost, so 'equality' moves 1:1 with assumed cost
for c,lab in ((0.0,"gross0%"),(0.25,"0.25%"),(0.5,"0.5%"),(1.0,"1%")):
    dc=d25+(0.5-c)
    print(f"COST689 cost={lab} seg_minus_mkt10={[round(float(x),3) for x in dc]} mean={dc.mean():+.3f}pp mean_abs={np.abs(dc).mean():.3f}pp cancellation_ratio={1-abs(dc.sum())/np.abs(dc).sum():.4f}")
# placement vs frozen groups (same seg_minus_mkt10 definition, all 36 segments)
adj_all=seg_net-REG["hold10"]
for lab,m in (("thin21",thin),("thick15",thick),("all36",np.ones(36,bool)),("thin_excl2025_18",thin&~m25)):
    a=adj_all[m]
    print(f"PLACE689 {lab} n={int(m.sum())} mean={a.mean():+.3f}pp median={np.median(a):+.3f}pp mean_abs={np.abs(a).mean():.3f}pp median_abs={np.median(np.abs(a)):.3f}pp rms={np.sqrt((a**2).mean()):.3f}pp sd_sample={a.std(ddof=1):.3f}pp share_abs_le_0.404pp={(np.abs(a)<=abs(d25[0])).mean()*100:.1f}% share_abs_ge_2.741pp={(np.abs(a)>=abs(d25[2])).mean()*100:.1f}%")
for j,i in enumerate(idx25):
    print(f"RANK689 idx={i+1} abs_diff={abs(d25[j]):.3f}pp pctile_of_abs_in_all36={(np.abs(adj_all)<=abs(d25[j])).mean()*100:.1f}% pctile_of_abs_in_thin21={(np.abs(adj_all[thin])<=abs(d25[j])).mean()*100:.1f}% (higher=more off-market)")
# candidate-level dispersion inside the 3 segments (7 candidates, same market leg per segment)
cd=[]
for j,i in enumerate(idx25):
    t=int(reentry[i]); sel=ev_t==t
    cd.extend(((ev_g[sel]-0.005)*100-REG["hold10"][i]).tolist())
cd=np.array(cd)
print(f"CAND689 n_candidates={len(cd)} cand_minus_mkt10={[round(float(x),3) for x in cd]} cand_weighted_mean={cd.mean():+.3f}pp mean_abs={np.abs(cd).mean():.3f}pp sd_sample={cd.std(ddof=1):.3f}pp pos={int((cd>0).sum())}/{len(cd)} (cand-weighted mean differs from seg-equal mean {d25.mean():+.3f}pp because cand_n=[3,2,2])")
# identity: excess vs rest-bench decomposes into market-vs-bench plus seg-vs-market
print(f"IDENT689 excess_mean={excess[idx25].mean():+.3f}pp = (hold10_mean-bench) {REG['hold10'][idx25].mean()-bench:+.3f}pp + seg_minus_mkt10_mean {d25.mean():+.3f}pp (bench rest_day_equal +0.695%@0.5%)")
print("JUDGE689_INPUT per_segment_fit_requires_each_abs_diff_small; only_idx31_abs0.404_small, idx32_abs3.285_idx33_abs2.741_large_opposite_signs; mean_near_zero_is_arithmetic_cancellation_not_fit")

# ---- 694: cancellation ratio by year, thin segments only (descriptive, 0 new params) ----
print("\n-- 694 thin-segment seg-minus-mkt10 cancellation by year (@0.5%, same definition as 689) --")
adj694=seg_net-REG["hold10"]
print(f"FUNNEL694 panel_T{T}_N{N} -> gate_open_cold_events{len(ev_g)} -> seed0_ended_streaks36 -> thin21 -> by_year_2018-2026 (2026 incomplete, panel to {days[-1]}; year = reentry year)")
def cancel_stats(label, idx):
    d=adj694[idx]; pos=d[d>0].sum(); neg=d[d<0].sum(); net=d.sum(); gross=np.abs(d).sum()
    cr=1-abs(net)/gross if gross>0 else float('nan')
    print(f"CANCEL694 {label} n={len(idx)} idx={[int(i+1) for i in idx]} reentry={[days[reentry[i]] for i in idx]} cand={[int(cand_n[i]) for i in idx]} "
          f"seg_minus_mkt10_pp={[round(float(x),3) for x in d]} pos_n={int((d>0).sum())} neg_n={int((d<0).sum())} zero_n={int((d==0).sum())} "
          f"pos_sum={pos:+.3f}pp neg_sum={neg:+.3f}pp net_sum={net:+.3f}pp mean={d.mean():+.3f}pp gross_abs_sum={gross:.3f}pp mean_abs={np.abs(d).mean():.3f}pp "
          f"cancellation_ratio={cr:.4f} net_over_gross={abs(net)/gross if gross>0 else float('nan'):.4f}")
    return cr
crs={}
for y in sorted(set(years.tolist())):
    idx=np.where((years==y)&thin)[0]
    crs[y]=cancel_stats(f"year{y}{'_(incomplete)' if y==2026 else ''}_thin", idx)
assert abs(crs[2025]-0.9782)<0.00005, crs[2025]
cancel_stats("pooled_thin21_all_years", np.where(thin)[0])
cancel_stats("pooled_thin_excl2025_18", np.where(thin&(years!=2025))[0])
for lab,lo,hi in (("era2018-20_thin",2018,2020),("era2021-23_thin",2021,2023),("era2024-26_thin",2024,2026)):
    cancel_stats(lab, np.where(thin&(years>=lo)&(years<=hi))[0])
# placement of 2025 among yearly values (counts only; n=1 year is 0 by construction)
others={y:c for y,c in crs.items() if y!=2025}
others_ge2={y:c for y,c in others.items() if int(((years==y)&thin).sum())>=2}
print(f"PLACE694 yearly_cancellation={ {y:round(float(c),4) for y,c in crs.items()} }")
print(f"PLACE694 2025=0.9782 rank_desc_all9y={1+sum(c>crs[2025] for c in others.values())}/9 rank_desc_years_with_thin_n>=2={1+sum(c>crs[2025] for c in others_ge2.values())}/{len(others_ge2)+1} "
      f"other_years_median={np.median(list(others.values())):.4f} other_years_n>=2_median={np.median(list(others_ge2.values())):.4f} other_years_max={max(others.values()):.4f}@{max(others,key=others.get)} "
      f"years_same_sign_only_cancellation0={[y for y,c in crs.items() if c==0]}")

for c,lab in ((0.25,"0.25%"),(1.0,"1%")):
    dc={}
    for y in sorted(set(years.tolist())):
        d=adj694[(years==y)&thin]+(0.5-c); dc[y]=1-abs(d.sum())/np.abs(d).sum()
    dpool=adj694[thin]+(0.5-c)
    print(f"COST694 cost={lab} yearly_cancellation={ {y:round(float(v),4) for y,v in dc.items()} } pooled_thin21_cancellation={1-abs(dpool.sum())/np.abs(dpool).sum():.4f} pooled_mean={dpool.mean():+.3f}pp (market leg no cost, seg leg shifts 1:1)")
print("NOTE694 cancellation is mechanically 0 when all segments same sign (incl. any n=1 year) and rises with sign-mixing+balance; yearly thin n=1..4, so ratio is a small-n arithmetic descriptor, not a stable parameter; 2026 incomplete and last segment hold10 truncated at panel end.")
print("JUDGE694_INPUT compare 2025 cancellation vs other years and pooled thin; descriptive only, no rule")



# ---- 699: cancellation vs segment count n (descriptive, 0 new params; sim seed699) ----
print("\n-- 699 thin cancellation vs segment-count n (@0.5%, 694 definition) --")
assert abs(crs[2025]-0.9782)<0.00005 and abs(np.median(list(others.values()))-0.1261)<0.00005
assert [y for y,c in crs.items() if c==0]==[2019,2022,2024,2026]
yn699={y:int(((years==y)&thin).sum()) for y in sorted(crs)}
print(f"REPRO694 2025_cancel={crs[2025]:.4f} rank1/9 other8_median={np.median(list(others.values())):.4f} zero_years={[y for y,c in crs.items() if c==0]} yearly_n={yn699}")
rows699=[]
for y in sorted(crs):
    d=adj694[(years==y)&thin]; pos=d[d>0].sum(); neg=d[d<0].sum(); gross=np.abs(d).sum()
    bal=min(pos,abs(neg))/max(pos,abs(neg)) if max(pos,abs(neg))>0 else 0.0
    ident=2*min(pos,abs(neg))/gross if gross>0 else 0.0
    assert abs(ident-crs[y])<1e-12
    rows699.append(dict(y=y,n=len(d),c=crs[y],pos=pos,neg=neg,gross=gross,mean_abs=gross/len(d),bal=bal,pos_n=int((d>0).sum()),neg_n=int((d<0).sum())))
    print(f"NSEG699 year{y} n={len(d)} pos_n={int((d>0).sum())} neg_n={int((d<0).sum())} pos_sum={pos:+.3f}pp neg_sum={neg:+.3f}pp gross={gross:.3f}pp mean_abs={gross/len(d):.3f}pp balance_min_over_max={bal:.4f} cancellation={crs[y]:.4f} ident_2min_over_gross={ident:.4f}")
for n in sorted(set(r["n"] for r in rows699)):
    g=[r for r in rows699 if r["n"]==n]; cs=np.array([r["c"] for r in g])
    print(f"GROUP699 n={n} years={[r['y'] for r in g]} cancellations={[round(r['c'],4) for r in g]} mean={cs.mean():.4f} median={np.median(cs):.4f} max={cs.max():.4f} pos_sum_range=[{min(r['pos'] for r in g):+.3f},{max(r['pos'] for r in g):+.3f}]pp neg_sum_range=[{min(r['neg'] for r in g):+.3f},{max(r['neg'] for r in g):+.3f}]pp gross_median={np.median([r['gross'] for r in g]):.3f}pp mean_abs_median={np.median([r['mean_abs'] for r in g]):.3f}pp balance_median={np.median([r['bal'] for r in g]):.4f}")
for lab,g in (("n<=2",[r for r in rows699 if r["n"]<=2]),("n>=3",[r for r in rows699 if r["n"]>=3]),("n=2_only",[r for r in rows699 if r["n"]==2])):
    cs=np.array([r["c"] for r in g])
    print(f"GROUP699 {lab} n_years={len(g)} years={[r['y'] for r in g]} cancellation_mean={cs.mean():.4f} median={np.median(cs):.4f} max={cs.max():.4f} zero_years={int((cs==0).sum())}/{len(g)} gross_median={np.median([r['gross'] for r in g]):.3f}pp mean_abs_median={np.median([r['mean_abs'] for r in g]):.3f}pp")
ns=np.array([r["n"] for r in rows699],float); cs=np.array([r["c"] for r in rows699])
sp=lambda a,b: pd.Series(a).corr(pd.Series(b),method="spearman")
for lab,mask in (("all9y",np.ones(9,bool)),("excl_n1_2022",ns>=2),("excl_2025",np.array([r["y"]!=2025 for r in rows699]))):
    print(f"CORR699 {lab} n_years={int(mask.sum())} pearson_n_vs_cancel={np.corrcoef(ns[mask],cs[mask])[0,1]:+.3f} spearman={sp(ns[mask],cs[mask]):+.3f} pearson_n_vs_gross={np.corrcoef(ns[mask],[r['gross'] for r in np.array(rows699)[mask]])[0,1]:+.3f} pearson_n_vs_mean_abs={np.corrcoef(ns[mask],[r['mean_abs'] for r in np.array(rows699)[mask]])[0,1]:+.3f} pearson_n_vs_balance={np.corrcoef(ns[mask],[r['bal'] for r in np.array(rows699)[mask]])[0,1]:+.3f} (descriptive, <=9 yearly points)")
print("ARITH699 cancellation=1-|pos+neg|/(pos+|neg|)=2*min(pos,|neg|)/gross in [0,1]; n=1 => min=0 => cancellation identically 0; any n all-same-sign => 0; any n>=2 upper bound=1 (attained iff pos=|neg|>0, no n-dependent bound below 1 for n>=2); balance r=min/max => cancellation=2r/(1+r), so cancel>=0.9782 requires r>=0.9573, >=0.8725 requires r>=0.7738, >=0.8 requires r>=0.6667")
for n in (1,2,3,4,8,21):
    print(f"ARITH699 fair_coin_signs n={n} P_all_same_sign_cancel0={2**(1-n) if n>=1 else 0:.4f} P_mixed_signs_cancel_gt0={1-2**(1-n):.4f} (sign mixing is necessary not sufficient: magnitude balance also required)")
# exact sign-flip enumeration keeping each year's magnitudes
import itertools
for y in sorted(crs):
    mag=np.abs(adj694[(years==y)&thin]); vals=[]
    for signs in itertools.product([1,-1],repeat=len(mag)):
        d=mag*np.array(signs); vals.append(1-abs(d.sum())/np.abs(d).sum())
    vals=np.array(vals)
    print(f"SIGNFLIP699 year{y} n={len(mag)} patterns={len(vals)} cancel_median={np.median(vals):.4f} mean={vals.mean():.4f} max={vals.max():.4f} P_cancel0={np.mean(vals==0):.4f} P_ge_observed{ crs[y]:.4f}={np.mean(vals>=crs[y]-1e-12):.4f} P_ge_0.8={np.mean(vals>=0.8):.4f} P_ge_0.9782rounded={np.mean(vals>=0.97815):.4f}")
# size-preserving permutation of pooled thin21 values into the 9 year sizes
pool=adj694[thin].copy(); sizes=[int(((years==y)&thin).sum()) for y in sorted(crs)]
rng=np.random.default_rng(699); REPS=20000
perm_max=np.empty(REPS); perm_n87=np.empty(REPS); perm_corr=np.empty(REPS); perm_by_n={n:[] for n in (1,2,3,4)}; perm_med=np.empty(REPS)
for rep in range(REPS):
    perm=rng.permutation(pool); k=0; vals=[]
    for s in sizes:
        d=perm[k:k+s]; k+=s; v=1-abs(d.sum())/np.abs(d).sum(); vals.append(v); perm_by_n[s].append(v)
    vals=np.array(vals); perm_max[rep]=vals.max(); perm_n87[rep]=(vals>=0.87245).sum(); perm_med[rep]=np.median(vals); perm_corr[rep]=np.corrcoef(sizes,vals)[0,1]
obs_max=max(crs.values()); obs_n87=sum(c>=0.87245 for c in crs.values())
print(f"PERM699 reps={REPS} seed=699 sizes={sizes} pooled_thin21_permuted_into_years obs_max={obs_max:.4f} perm_max_median={np.median(perm_max):.4f} perm_max_p90={np.quantile(perm_max,.9):.4f} P_perm_max_ge_obs={np.mean(perm_max>=obs_max):.4f} P_perm_max_ge_0.8725rounded={np.mean(perm_max>=0.87245):.4f} obs_years_ge_0.8725={obs_n87} P_perm_years_ge_0.8725rounded_ge_obs={np.mean(perm_n87>=obs_n87):.4f} obs_corr_n_cancel={np.corrcoef(sizes,cs)[0,1]:+.3f} perm_corr_median={np.nanmedian(perm_corr):+.3f} perm_corr_p90={np.nanquantile(perm_corr,.9):+.3f} perm_corr_nan={int(np.isnan(perm_corr).sum())} P_perm_corr_ge_obs={np.mean(perm_corr>=np.corrcoef(sizes,cs)[0,1]):.4f} obs_median_cancel={np.median(cs):.4f} perm_median_of_median={np.median(perm_med):.4f} P_perm_median_ge_obs={np.mean(perm_med>=np.median(cs)):.4f}")
for n in (1,2,3,4):
    v=np.array(perm_by_n[n])
    print(f"PERM699_BY_N n={n} draws={len(v)} cancel_mean={v.mean():.4f} median={np.median(v):.4f} p75={np.quantile(v,.75):.4f} p90={np.quantile(v,.9):.4f} p99={np.quantile(v,.99):.4f} P_cancel0={np.mean(v==0):.4f} P_ge_0.8={np.mean(v>=0.8):.4f} P_ge_0.8725rounded={np.mean(v>=0.87245):.4f} P_ge_0.9782rounded={np.mean(v>=0.97815):.4f}")
# bootstrap with replacement from thin21, n=1..4 plus larger-n contrast 8/21 (same pool)
rng2=np.random.default_rng(699)
for n in (1,2,3,4,8,21):
    draws=rng2.choice(pool,size=(REPS,n),replace=True)
    v=1-np.abs(draws.sum(axis=1))/np.abs(draws).sum(axis=1)
    print(f"BOOT699 n={n} reps={REPS} seed=699 resample_thin21_with_replacement cancel_mean={v.mean():.4f} median={np.median(v):.4f} p90={np.quantile(v,.9):.4f} P_cancel0={np.mean(v==0):.4f} P_ge_0.8={np.mean(v>=0.8):.4f} P_ge_0.9782rounded={np.mean(v>=0.97815):.4f}")
print("JUDGE699_INPUT high cancellation requires mixed signs AND near-equal pos/|neg| sums (balance r>=0.957 for 0.9782); small n widens dispersion (0 is common, near-1 attainable at any n>=2) but does not force high values; compare observed by-n groups vs perm/boot medians and tail probabilities above; descriptive only, no rule")



# ---- 704: balance ratio by year, permutation position, isolated vs recent trend (descriptive, 0 new params; perm seed699 same sequence as 699) ----
print("\n-- 704 thin balance ratio by year vs cancellation, permutation position (@0.5%, 699 definition) --")
bal704={r["y"]:r["bal"] for r in rows699}
assert abs(bal704[2025]-0.9573)<0.00005 and abs(crs[2025]-0.9782)<0.00005
print(f"REPRO699 2025_balance={bal704[2025]:.4f} 2025_cancel={crs[2025]:.4f} yearly_balance={ {y:round(float(bal704[y]),4) for y in sorted(bal704)} } yearly_cancel={ {y:round(float(crs[y]),4) for y in sorted(crs)} }")
for r in rows699:
    y=r["y"]; rank_b=1+sum(v>r["bal"] for v in bal704.values()); rank_c=1+sum(v>crs[y] for v in crs.values())
    print(f"BAL704 year{y} n={r['n']} pos_n={r['pos_n']} neg_n={r['neg_n']} pos_sum={r['pos']:+.3f}pp neg_sum={r['neg']:+.3f}pp gross={r['gross']:.3f}pp balance={r['bal']:.4f} cancellation={crs[y]:.4f} check_2r_over_1pr={2*r['bal']/(1+r['bal']) if r['bal']>0 else 0.0:.4f} rank_balance={rank_b}/9 rank_cancel={rank_c}/9")
ys704=np.array(sorted(bal704),float); bs704=np.array([bal704[int(y)] for y in ys704]); cs704=np.array([crs[int(y)] for y in ys704])
print(f"IDENT704 cancellation=2*balance/(1+balance) strictly increasing in balance on [0,1] => yearly ranks identical; pearson_balance_vs_cancel={np.corrcoef(bs704,cs704)[0,1]:+.3f} spearman={sp(bs704,cs704):+.3f} (deterministic transform, not independent evidence)")
srt704=sorted(bal704.items(),key=lambda kv:-kv[1])
print(f"PLACE704 balance_desc={[(y,round(float(v),4)) for y,v in srt704]} gap_2025_minus_2nd={srt704[0][1]-srt704[1][1]:.4f} ratio_2025_over_2nd={srt704[0][1]/srt704[1][1]:.3f} other8_median={np.median([v for y,v in bal704.items() if y!=2025]):.4f} other8_mean={np.mean([v for y,v in bal704.items() if y!=2025]):.4f} zero_balance_years={[y for y,v in bal704.items() if v==0]} mixed_sign_years={[r['y'] for r in rows699 if r['pos_n']>0 and r['neg_n']>0]}")
for lab,mask in (("all9y_2018-26",np.ones(9,bool)),("excl2026_incomplete_2018-25",ys704<=2025),("excl2025",ys704!=2025),("2021-25", (ys704>=2021)&(ys704<=2025)),("2023-25",(ys704>=2023)&(ys704<=2025))):
    print(f"TREND704 {lab} n_years={int(mask.sum())} balance_mean={bs704[mask].mean():.4f} median={np.median(bs704[mask]):.4f} pearson_year_vs_balance={np.corrcoef(ys704[mask],bs704[mask])[0,1]:+.3f} spearman={sp(ys704[mask],bs704[mask]):+.3f} pearson_year_vs_cancel={np.corrcoef(ys704[mask],cs704[mask])[0,1]:+.3f} (descriptive, <=9 yearly points)")
print(f"SEQ704 balance_by_year={[round(float(v),4) for v in bs704]} diffs={[round(float(v),4) for v in np.diff(bs704)]} neighbours_2024={bal704[2024]:.4f} 2025={bal704[2025]:.4f} 2026incomplete={bal704[2026]:.4f} jump_2024to2025={bal704[2025]-bal704[2024]:+.4f} drop_2025to2026={bal704[2026]-bal704[2025]:+.4f}")
for lab,years_lab in (("2018-20",[2018,2019,2020]),("2021-23",[2021,2022,2023]),("2024-26",[2024,2025,2026]),("2023-25",[2023,2024,2025]),("2024-25",[2024,2025]),("2025-26",[2025,2026]),("2018-25",list(range(2018,2026)))):
    idx=[i for i,y in enumerate(sorted(bal704)) if y in years_lab]
    d=adj694[thin & np.isin(years,years_lab)]; pos=d[d>0].sum(); neg=d[d<0].sum()
    pb=min(pos,abs(neg))/max(pos,abs(neg)) if max(pos,abs(neg))>0 else 0.0
    print(f"ERA704 {lab} yearly_balance_mean={bs704[idx].mean():.4f} median={np.median(bs704[idx]):.4f} max={bs704[idx].max():.4f} yearly_cancel_mean={cs704[idx].mean():.4f} | pooled_segments_n={len(d)} pos_sum={pos:+.3f}pp neg_sum={neg:+.3f}pp pooled_balance={pb:.4f} pooled_cancel={1-abs(d.sum())/np.abs(d).sum():.4f} (pooled n larger, not comparable in level to yearly)")
for end in range(2020,2027):
    idx=[i for i,y in enumerate(sorted(bal704)) if end-2<=y<=end]
    print(f"ROLL3_704 window{end-2}-{end} yearly_balance_mean={bs704[idx].mean():.4f} median={np.median(bs704[idx]):.4f} max={bs704[idx].max():.4f} values={[round(float(bs704[i]),4) for i in idx]}")
# permutation: same pool/sizes/reps/seed as 699 => same permutation sequence; now record balance
rng704=np.random.default_rng(699); REPS704=20000
perm_bal=np.empty((REPS704,9)); perm_can704=np.empty((REPS704,9))
for rep in range(REPS704):
    perm=rng704.permutation(pool); k=0
    for j,s in enumerate(sizes):
        d=perm[k:k+s]; k+=s; pos=d[d>0].sum(); neg=d[d<0].sum()
        perm_bal[rep,j]=min(pos,abs(neg))/max(pos,abs(neg)) if max(pos,abs(neg))>0 else 0.0
        perm_can704[rep,j]=1-abs(d.sum())/np.abs(d).sum()
pmax_can=np.mean(perm_can704.max(axis=1)>=crs[2025])
assert round(float(pmax_can),4)==0.0580, pmax_can
print(f"REPRO699_PERM P_perm_9y_max_cancel_ge_0.9782={pmax_can:.4f} perm_max_cancel_median={np.median(perm_can704.max(axis=1)):.4f} (699: 0.0580 / 0.8972)")
pb_max=perm_bal.max(axis=1)
print(f"PERM704 reps={REPS704} seed=699 sizes={sizes} obs_max_balance={bs704.max():.4f} perm_9y_max_balance_median={np.median(pb_max):.4f} p75={np.quantile(pb_max,.75):.4f} p90={np.quantile(pb_max,.9):.4f} p95={np.quantile(pb_max,.95):.4f} P_perm_max_ge_obs2025={np.mean(pb_max>=bs704.max()):.4f} P_perm_max_ge_2nd2021_{srt704[1][1]:.4f}={np.mean(pb_max>=srt704[1][1]):.4f} obs_years_balance_ge_0.7738={int((bs704>=0.77375).sum())} P_perm_years_ge_0.7738_ge_obs={np.mean((perm_bal>=0.77375).sum(axis=1)>=(bs704>=0.77375).sum()):.4f} P_perm_argmax_at_2025slot={np.mean(np.argmax(perm_bal,axis=1)==7):.4f} P_perm_argmax_at_n3slot={np.mean(np.isin(np.argmax(perm_bal,axis=1),[5,7])):.4f}")
for j,r in enumerate(rows699):
    v=perm_bal[:,j]
    print(f"PERM704_POS year{r['y']} n={r['n']} obs_balance={r['bal']:.4f} perm_slot_median={np.median(v):.4f} p90={np.quantile(v,.9):.4f} P_perm_ge_obs={np.mean(v>=r['bal']):.4f} perm_pctile_of_obs={np.mean(v<r['bal'])*100:.1f}")
for n in (1,2,3,4):
    cols=[j for j,s in enumerate(sizes) if s==n]; v=perm_bal[:,cols].ravel()
    print(f"PERM704_BY_N n={n} draws={len(v)} balance_mean={v.mean():.4f} median={np.median(v):.4f} p75={np.quantile(v,.75):.4f} p90={np.quantile(v,.9):.4f} p99={np.quantile(v,.99):.4f} P_balance0={np.mean(v==0):.4f} P_ge_0.7738rounded={np.mean(v>=0.77375):.4f} P_ge_0.9573rounded={np.mean(v>=0.95725):.4f}")
# trend statistics under same permutation (year slots fixed, values exchangeable)
obs_corr_yb=np.corrcoef(ys704,bs704)[0,1]
perm_corr_yb=np.array([np.corrcoef(ys704,perm_bal[i])[0,1] for i in range(REPS704)])
for lab,cols in (("2024-26_slots",[6,7,8]),("2023-25_slots",[5,6,7]),("2021-23_slots",[3,4,5]),("2018-20_slots",[0,1,2])):
    obs_m=bs704[cols].mean(); pm=perm_bal[:,cols].mean(axis=1)
    print(f"PERM704_TREND {lab} obs_yearly_balance_mean={obs_m:.4f} perm_mean_median={np.median(pm):.4f} perm_p90={np.quantile(pm,.9):.4f} P_perm_ge_obs={np.mean(pm>=obs_m):.4f}")
print(f"PERM704_TREND year_vs_balance obs_pearson={obs_corr_yb:+.3f} perm_median={np.nanmedian(perm_corr_yb):+.3f} perm_p90={np.nanquantile(perm_corr_yb,.9):+.3f} P_perm_ge_obs={np.mean(perm_corr_yb>=obs_corr_yb):.4f} obs_excl2025_pearson={np.corrcoef(ys704[ys704!=2025],bs704[ys704!=2025])[0,1]:+.3f}")
# leave-one-year-out influence on recent-era mean / trend (descriptive)
for y in (2021,2023,2024,2025,2026):
    m=ys704!=y
    print(f"LOO704 excl{y} balance_mean_rest={bs704[m].mean():.4f} median_rest={np.median(bs704[m]):.4f} max_rest={bs704[m].max():.4f} pearson_year_vs_balance_rest={np.corrcoef(ys704[m],bs704[m])[0,1]:+.3f}")
print("JUDGE704_INPUT compare 2025 balance vs neighbours/era means/rolling3/permutation slot and max distributions above; balance and cancellation are one deterministic transform, not two evidences; descriptive only, no rule")



# ---- 709: 2025 isolated-point composition vs 2021 runner-up (descriptive, 0 new params) ----
print("\n-- 709 drought 2025 vs 2021 thin-segment composition: segment count or single-segment magnitude (@0.5%, 704 definition) --")
assert abs(bal704[2025]-0.9573)<0.00005 and abs(bal704[2021]-0.7738)<0.00005
print(f"REPRO704 balance2025={bal704[2025]:.4f} balance2021={bal704[2021]:.4f} gap={bal704[2025]-bal704[2021]:.4f} ratio={bal704[2025]/bal704[2021]:.3f} cancel2025={crs[2025]:.4f} cancel2021={crs[2021]:.4f}")
def bal_of(d):
    p=d[d>0].sum(); n=d[d<0].sum()
    return (min(p,abs(n))/max(p,abs(n)) if max(p,abs(n))>0 else 0.0), p, n
comp709={}
for y in (2021,2025):
    idx=np.where((years==y)&thin)[0]; d=adj694[idx]; b,p,n=bal_of(d)
    comp709[y]=(idx,d)
    shares=np.abs(d)/np.abs(d).sum()
    print(f"COMP709 year{y} n={len(idx)} pos_n={int((d>0).sum())} neg_n={int((d<0).sum())} pos_sum={p:+.3f}pp neg_sum={n:+.3f}pp net={d.sum():+.3f}pp gross={np.abs(d).sum():.3f}pp "
          f"mean_abs={np.abs(d).mean():.3f}pp median_abs={np.median(np.abs(d)):.3f}pp max_abs={np.abs(d).max():.3f}pp min_abs={np.abs(d).min():.3f}pp sd_sample={d.std(ddof=1):.3f}pp range={d.max()-d.min():.3f}pp "
          f"balance={b:.4f} cancellation={1-abs(d.sum())/np.abs(d).sum():.4f} abs_net_over_gross={abs(d.sum())/np.abs(d).sum():.4f} abs_gap_pos_vs_neg={abs(p-abs(n)):.3f}pp "
          f"mean_pos_seg={p/max(int((d>0).sum()),1):+.3f}pp mean_neg_seg_mag={abs(n)/max(int((d<0).sum()),1):.3f}pp mean_pos_over_mean_negmag={(p/max(int((d>0).sum()),1))/(abs(n)/max(int((d<0).sum()),1)):.3f} "
          f"count_ratio_pos_over_neg={int((d>0).sum())/max(int((d<0).sum()),1):.3f} max_seg_share_gross={shares.max()*100:.1f}% top2_share_gross={np.sort(shares)[-2:].sum()*100:.1f}% hhi_abs_shares={(shares**2).sum():.3f} "
          f"max_pos_share_pos_sum={(d[d>0].max()/p*100 if p>0 else 0):.1f}% max_neg_share_neg_sum={(abs(d[d<0].min())/abs(n)*100 if n<0 else 0):.1f}% cand_list={[int(cand_n[i]) for i in idx]} cand_total={int(cand_n[idx].sum())}")
    for i,v in zip(idx,d):
        side_sum=p if v>0 else abs(n)
        print(f"SEG709 year{y} idx={i+1} reentry={days[reentry[i]]} cand={cand_n[i]} seg_net@0.5%={seg_net[i]:+.3f}% hold10_mkt={REG['hold10'][i]:+.3f}% seg_minus_mkt10={v:+.3f}pp abs={abs(v):.3f}pp share_gross={abs(v)/np.abs(d).sum()*100:.1f}% share_own_side_sum={abs(v)/side_sum*100:.1f}% streak={int(REG['streak'][i])}d")
# identity: pos_sum=pos_n*mean_pos, |neg_sum|=neg_n*mean_negmag; balance is scale-free
for y in (2021,2025):
    idx,d=comp709[y]; b,p,n=bal_of(d)
    print(f"IDENT709 year{y} pos_sum={int((d>0).sum())}x{p/int((d>0).sum()):.3f}={p:+.3f}pp |neg_sum|={int((d<0).sum())}x{abs(n)/int((d<0).sum()):.3f}={abs(n):.3f}pp min_side={'neg' if abs(n)<p else 'pos'} balance={b:.4f} "
          f"(scaling all {y} diffs by any positive constant leaves balance unchanged; gross level alone cannot create balance)")
d21=comp709[2021][1]; d25b=comp709[2025][1]
print(f"RATIO709 2025_over_2021 n={len(d25b)}/{len(d21)} gross={np.abs(d25b).sum()/np.abs(d21).sum():.3f} mean_abs={np.abs(d25b).mean()/np.abs(d21).mean():.3f} pos_sum={d25b[d25b>0].sum()/d21[d21>0].sum():.3f} abs_neg_sum={abs(d25b[d25b<0].sum())/abs(d21[d21<0].sum()):.3f} abs_net={abs(d25b.sum())/abs(d21.sum()):.3f} max_abs={np.abs(d25b).max()/np.abs(d21).max():.3f}")
# leave-one-segment-out balance (all printed)
for y in (2021,2025):
    idx,d=comp709[y]; vals=[]
    for j,i in enumerate(idx):
        keep=np.delete(d,j); b,p,n=bal_of(keep); vals.append(b)
        print(f"LOSO709 year{y} excl_idx={i+1}_{days[reentry[i]]} excl_diff={d[j]:+.3f}pp remaining_n={len(keep)} pos_sum={p:+.3f}pp neg_sum={n:+.3f}pp balance={b:.4f}")
    print(f"LOSO709_SUM year{y} balance_full={bal_of(d)[0]:.4f} loso_min={min(vals):.4f} loso_max={max(vals):.4f} loso_range={max(vals)-min(vals):.4f} loso_values={[round(float(v),4) for v in vals]}")
# exact sign-flip enumeration on each year's own magnitudes (partition balance)
for y in (2021,2025):
    idx,d=comp709[y]; mag=np.abs(d); vals=[]
    for signs in itertools.product([1,-1],repeat=len(mag)):
        vals.append(bal_of(mag*np.array(signs))[0])
    vals=np.array(vals); b=bal_of(d)[0]
    print(f"SIGNFLIP709 year{y} n={len(mag)} patterns={len(vals)} magnitudes={[round(float(x),3) for x in mag]} balance_median={np.median(vals):.4f} mean={vals.mean():.4f} max_partition_balance={vals.max():.4f} obs_balance={b:.4f} P_ge_obs={np.mean(vals>=b-1e-12):.4f} P_balance0={np.mean(vals==0):.4f} (mirror patterns counted; magnitudes fixed, signs hypothetical)")
# cost sensitivity of balance both years (market leg no cost, diff shifts 1:1; 0.25/0.5/1% frozen)
for c in (0.25,0.5,1.0):
    out=[]
    for y in (2021,2025):
        d=comp709[y][1]+(0.5-c); b,p,n=bal_of(d)
        out.append(f"year{y} diffs={[round(float(x),3) for x in d]} pos_sum={p:+.3f}pp neg_sum={n:+.3f}pp balance={b:.4f} cancellation={1-abs(d.sum())/np.abs(d).sum():.4f}")
    print(f"COST709 cost={c}% " + " | ".join(out))
# arithmetic distance to the other year's balance (single-side scaling, descriptive counterfactual)
b25,p25,n25=bal_of(d25b); b21,p21,n21=bal_of(d21)
print(f"DIST709 2025_balance_down_to_2021_{b21:.4f}: if_only_pos_seg_grows pos_sum_needed={abs(n25)/b21:.3f}pp (now {p25:.3f}, +{abs(n25)/b21-p25:.3f}pp/{(abs(n25)/b21/p25-1)*100:.1f}%); if_only_abs_neg_sum_shrinks needed={b21*p25:.3f}pp (now {abs(n25):.3f}, -{abs(n25)-b21*p25:.3f}pp/{(1-b21*p25/abs(n25))*100:.1f}%)")
print(f"DIST709 2021_balance_up_to_2025_{b25:.4f}: if_only_pos_sum_grows pos_sum_needed={b25*abs(n21):.3f}pp (now {p21:.3f}, +{b25*abs(n21)-p21:.3f}pp/{(b25*abs(n21)/p21-1)*100:.1f}%); if_only_abs_neg_sum_shrinks needed={p21/b25:.3f}pp (now {abs(n21):.3f}, -{abs(n21)-p21/b25:.3f}pp/{(1-p21/b25/abs(n21))*100:.1f}%)")
# segment-count channel: reuse 704 same-seed permutation balance by n / slots (no new sim)
for n in (3,4):
    cols=[j for j,s in enumerate(sizes) if s==n]; v=perm_bal[:,cols].ravel()
    print(f"COUNT709 perm_by_n n={n} draws={len(v)} balance_median={np.median(v):.4f} mean={v.mean():.4f} p90={np.quantile(v,.9):.4f} P_ge_0.7738rounded={np.mean(v>=0.77375):.4f} P_ge_0.9573rounded={np.mean(v>=0.95725):.4f} P_balance0={np.mean(v==0):.4f} (704 same-seed20000保段数置换, thin21 pool)")
print(f"COUNT709 slots 2025_n3_obs={b25:.4f} P_perm_slot_ge_obs={np.mean(perm_bal[:,7]>=b25):.4f} perm_slot_median={np.median(perm_bal[:,7]):.4f} | 2021_n4_obs={b21:.4f} P_perm_slot_ge_obs={np.mean(perm_bal[:,3]>=b21):.4f} perm_slot_median={np.median(perm_bal[:,3]):.4f}")
print("JUDGE709_INPUT count channel: n=3 vs n=4 permutation medians/tails above; magnitude channel: pos/neg sums, mean-per-segment by side, abs gap/gross, LOSO, sign-flip max partition, cost-shift balance; descriptive only, no rule")


print(f"\nTOTAL36 excess_mean={excess.mean():+.3f}pp seg_net_mean={seg_net.mean():+.3f}% neg_excess={int((excess<0).sum())}/36")
print("\nTRIALS709 1 descriptive 2025-vs-2021 composition extension of frozen 704 (per-segment pos/neg decomposition, LOSO, exact sign-flip on own magnitudes, frozen 0.25/0.5/1% cost-shift balance, arithmetic distance, reuse of 704 same-seed permutation by-n/slot; all printed); 0 new parameter cells, 0 scan, 0 new filters/rules.")
print("\nTRIALS704 1 descriptive balance-by-year extension of frozen 699 (yearly balance/cancel identity, era/rolling3 means, same-seed 20000 size-preserving permutation balance positions, trend-vs-permutation, leave-one-year-out; all printed); 0 new parameter cells, 0 scan, 0 new filters/rules.")
print("\nTRIALS 1 descriptive n-vs-cancellation extension of frozen 694 yearly thin cancellation (by-n groups, correlations, arithmetic identities, exact sign-flip enumeration, 20000 size-preserving permutations + 20000 bootstraps per n, seed699, all printed); 0 new parameter cells, 0 parameter scan, 0 new filters/rules; inherited 694/689 decomposition and OLS specs printed in full above.")
print("NOTE seed0 streaks only (other seeds 未核实); regime = main-board equal-weight lvl/mret from 649/669 script, trend20/vol20 defined in header on same series; hold10 contemporaneous not entry-known; t naive no HAC/multiplicity; cost flat, slippage/delisted 未核实; descriptive only, no rule, paper only.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")


# ---- 714: 2025 balance cost-tier flip (descriptive, 0 new params; appended only) ----
print("\n-- 714 drought 2025 balance cost-tier flip: three-cost pos/neg, nine-year ranks, shift asymmetry --")
def bal714(d):
    pp=d[d>0].sum(); nn=d[d<0].sum(); gr=np.abs(d).sum()
    bal=min(pp,abs(nn))/max(pp,abs(nn)) if max(pp,abs(nn))>0 else 0.0
    can=1-abs(d.sum())/gr if gr>0 else 0.0
    return bal,pp,nn,gr,can
costs714=(0.25,0.5,1.0)
# anchors from 709 COST709 (2021/2025)
anch714={(0.25,2021):0.8857,(0.25,2025):0.7481,(0.5,2021):0.7738,(0.5,2025):0.9573,(1.0,2021):0.5855,(1.0,2025):0.6719}
tab714={}
for c in costs714:
    for y in (2021,2025):
        d=comp709[y][1]+(0.5-c); bal,pp,nn,gr,can=bal714(d); tab714[(c,y)]=(d,bal,pp,nn,gr,can)
        assert round(float(bal),4)==anch714[(c,y)], (c,y,bal)
        print(f"COST714 cost={c:.2f}% year{y} n={len(d)} pos_n={int((d>0).sum())} neg_n={int((d<0).sum())} diffs={[round(float(x),3) for x in d]} pos_sum={pp:+.3f}pp neg_sum={nn:+.3f}pp net={d.sum():+.3f}pp gross={gr:.3f}pp balance={bal:.4f} cancellation={can:.4f} small_side={'pos' if pp<abs(nn) else 'neg'} abs_gap={abs(pp-abs(nn)):.3f}pp abs_gap_over_gross={abs(d.sum())/gr*100:.2f}%")
    b21=tab714[(c,2021)][1]; b25=tab714[(c,2025)][1]
    print(f"COST714_CMP cost={c:.2f}% balance2021={b21:.4f} balance2025={b25:.4f} diff2025_minus2021={b25-b21:+.4f} leader={2025 if b25>b21 else 2021} cancel2021={tab714[(c,2021)][5]:.4f} cancel2025={tab714[(c,2025)][5]:.4f}")
print("REPRO709 anchors balance2021/2025 @0.25%=0.8857/0.7481 @0.5%=0.7738/0.9573 @1.0%=0.5855/0.6719 all asserted")
# nine-year yearly balance at each cost (thin segments, same definition)
years714=sorted(set(int(y) for y in years[thin]))
bal714_by={}
for c in costs714:
    row={}
    for y in years714:
        d=adj694[(years==y)&thin]+(0.5-c); row[y]=(d,)+bal714(d)
    bal714_by[c]=row
    srt=sorted(row.items(),key=lambda kv:-kv[1][1])
    rank={y:1+sum(v[1]>row[y][1] for v in row.values()) for y in years714}
    print(f"RANK714 cost={c:.2f}% balance_desc={[(y,round(float(v[1]),4)) for y,v in srt]} rank2025={rank[2025]}/9 rank2021={rank[2021]}/9 leader={srt[0][0]}")
    for y in years714:
        d,bal,pp,nn,gr,can=row[y]
        print(f"YEAR714 cost={c:.2f}% year{y} n={len(d)} pos_n={int((d>0).sum())} neg_n={int((d<0).sum())} diffs={[round(float(x),3) for x in d]} pos_sum={pp:+.3f}pp neg_sum={nn:+.3f}pp net={d.sum():+.3f}pp gross={gr:.3f}pp balance={bal:.4f} cancellation={can:.4f} rank={rank[y]}/9")
# shift mechanism relative to 0.5%: delta added to every segment diff; market leg no cost
for c in (0.25,1.0):
    delta=0.5-c
    for y in (2021,2025):
        d0=comp709[y][1]; d1=d0+delta
        b0,p0,n0,g0,can0=bal714(d0); b1,p1,n1,g1,can1=bal714(d1)
        flips=[(int(comp709[y][0][j]+1),days[reentry[comp709[y][0][j]]],round(float(d0[j]),3),round(float(d1[j]),3)) for j in range(len(d0)) if (d0[j]>0)!=(d1[j]>0)]
        print(f"MECH714 cost0.50->{c:.2f}% delta_per_seg={delta:+.2f}pp year{y} n={len(d0)} pos_n@0.5={int((d0>0).sum())} neg_n@0.5={int((d0<0).sum())} net {d0.sum():+.3f}->{d1.sum():+.3f}pp (change {d1.sum()-d0.sum():+.3f}=n*delta {len(d0)*delta:+.3f}) gross {g0:.3f}->{g1:.3f}pp (change {g1-g0:+.3f}=(pos_n-neg_n)*delta {(int((d0>0).sum())-int((d0<0).sum()))*delta:+.3f} if no sign flip) pos_sum {p0:+.3f}->{p1:+.3f}pp neg_sum {n0:+.3f}->{n1:+.3f}pp balance {b0:.4f}->{b1:.4f} ({b1-b0:+.4f}) small_side@0.5={'pos' if p0<abs(n0) else 'neg'} sign_flips={flips}")
# any sign flips anywhere in thin21 across the three tiers (vs 0.5% base)
for c in (0.25,1.0):
    delta=0.5-c; idx=np.where(thin)[0]; d0=adj694[idx]; d1=d0+delta
    flips=[(int(i+1),int(years[i]),days[reentry[i]],round(float(a),3),round(float(b),3)) for i,a,b in zip(idx,d0,d1) if (a>0)!=(b>0)]
    print(f"FLIP714 cost0.50->{c:.2f}% thin21_sign_flips={len(flips)} {flips}")
# arithmetic crossing between 2021 and 2025 balance as cost varies (bisection on shift s=0.5-cost, descriptive root, no selection)
def bal_shift714(y,s):
    return bal714(comp709[y][1]+s)[0]
lo,hi=0.0,0.25
assert bal_shift714(2025,lo)>bal_shift714(2021,lo) and bal_shift714(2025,hi)<bal_shift714(2021,hi)
for _ in range(80):
    mid=(lo+hi)/2
    if bal_shift714(2025,mid)>bal_shift714(2021,mid): lo=mid
    else: hi=mid
s_cross=(lo+hi)/2
print(f"CROSS714 shift_s={s_cross:+.4f}pp cost={0.5-s_cross:.4f}% balance2021={bal_shift714(2021,s_cross):.4f} balance2025={bal_shift714(2025,s_cross):.4f} (between 0.25% and 0.5% tiers; arithmetic root of frozen diffs, not a chosen parameter)")
print("JUDGE714_INPUT leader by tier and nine-year ranks above; mechanism = common per-segment shift moves net by n*delta and gross by (pos_n-neg_n)*delta absent sign flips, helping the year whose net moves toward zero / small side grows, hurting the year whose net moves away / small side shrinks; descriptive only, no rule")
print("\nTRIALS714 1 descriptive cost-tier flip extension of frozen 709 (three frozen 0.25/0.5/1% tiers, 2021/2025 pos/neg decomposition, nine-year balance ranks per tier, shift-asymmetry/sign-flip accounting, arithmetic crossing root; all printed); 0 new parameter cells, 0 scan for selection, 0 new filters/rules.")
print("NOTE714 seed0 thin segments only (other seeds 未核实); cost is flat round-trip rate, market leg no cost, segment diff shifts 1:1 with cost; 2026 incomplete year in nine-year ranks; slippage/delisted 未核实; descriptive only, no rule, paper only.")
print(f"Elapsed714 {time.time()-t0:.0f}s"); print("DONE714")


# ---- 719: nine-year balance-vs-cost curves and leader cost-intervals (descriptive scan, appended only) ----
# Question: 714 found the 2021/2025 balance crossing at cost 0.3587%. Here every
# thin year 2018-2026 gets its balance(cost) curve (segment diffs shift by
# s=0.5-cost, market leg no cost, same definition as 704/709/714) and the cost
# intervals where each year is the nine-year leader, to judge whether the
# leader-interval width of the 2025 isolated point is itself special.
# Predeclared descriptive grid (no selection, all values printed): cost from
# -3.00% to +3.00% step 0.01% = 601 grid points x 9 years = 5409 balance
# evaluations. Negative costs and costs >1% are arithmetic extension only
# (not realistic tiers); clipped widths on [0,1]% and [0.25,1]% are reported
# separately. Leader boundaries between adjacent grid points are refined by
# bisection on balance_A-balance_B (count printed). Peak cost per year is the
# analytic net=0 root cost*=0.5+net@0.5/n (balance=1 there iff n>=2 and both
# signs present); it is a frozen-diff arithmetic root, not a chosen parameter.
print("\n-- 719 nine-year balance-vs-cost curves and leader cost-intervals --")
assert round(float(0.5-s_cross),4)==0.3587, 0.5-s_cross
print(f"REPRO714 cross_cost={0.5-s_cross:.4f}% shift_s={s_cross:+.4f}pp balance2021={bal_shift714(2021,s_cross):.4f} balance2025={bal_shift714(2025,s_cross):.4f} (714 ref 0.3587% / 0.8354 / 0.8354)")
diff719={y:adj694[(years==y)&thin] for y in years714}
assert sum(len(v) for v in diff719.values())==21
def bal719(y,cost):
    return bal714(diff719[y]+(0.5-cost))[0]
# anchors: tiers 0.25/0.5/1% must reproduce 714 nine-year table exactly (rounded)
for c in costs714:
    for y in years714:
        assert round(float(bal719(y,c)),4)==round(float(bal714_by[c][y][1]),4), (c,y)
print("REPRO714 nine-year balance @0.25/0.5/1% all 27 cells asserted vs YEAR714")
# per-year peak (analytic) and curve values on a coarse print grid
peak719={}
for y in years714:
    d=diff719[y]; n=len(d); net=d.sum()
    if n>=2:
        cstar=0.5+net/n; dstar=d+(0.5-cstar)
        peak719[y]=cstar
        print(f"PEAK719 year{y} n={n} net@0.5={net:+.3f}pp peak_cost={cstar:+.4f}% balance@peak={bal719(y,cstar):.4f} gross@peak={np.abs(dstar).sum():.3f}pp mean_abs@peak={np.abs(dstar).mean():.3f}pp pos_n@peak={int((dstar>0).sum())} neg_n@peak={int((dstar<0).sum())} balance@0.25={bal719(y,0.25):.4f} @0.5={bal719(y,0.5):.4f} @1={bal719(y,1.0):.4f}")
    else:
        peak719[y]=None
        print(f"PEAK719 year{y} n={n} net@0.5={net:+.3f}pp peak_cost=NA_n1_balance_identically_0 balance@0.25={bal719(y,0.25):.4f} @0.5={bal719(y,0.5):.4f} @1={bal719(y,1.0):.4f}")
coarse719=[-3.0,-2.5,-2.0,-1.5,-1.0,-0.5,0.0,0.25,0.5,1.0,1.5,2.0,2.5,3.0]
print("CURVE719 costs_pct=" + ",".join(f"{c:+.2f}" for c in coarse719))
for y in years714:
    print(f"CURVE719 year{y} n={len(diff719[y])} balance=" + ",".join(f"{bal719(y,c):.4f}" for c in coarse719))
# full descriptive grid scan: leader at every grid point
grid719=np.round(np.arange(-3.0,3.0+0.005,0.01),2)
assert len(grid719)==601
bal_grid719={y:np.array([bal719(y,float(c)) for c in grid719]) for y in years714}
leader719=[]
for j in range(len(grid719)):
    leader719.append(max(years714,key=lambda y:bal_grid719[y][j]))
# contiguous leader intervals on the grid, boundaries refined by bisection
intervals719=[]; n_bisect719=0
start719=0
for j in range(1,len(grid719)+1):
    if j==len(grid719) or leader719[j]!=leader719[start719]:
        y_lead=leader719[start719]
        lo=float(grid719[start719]); hi=float(grid719[j-1])
        lo_cens=(start719==0); hi_cens=(j==len(grid719))
        if not lo_cens:
            y_prev=leader719[start719-1]; a=float(grid719[start719-1]); b=lo
            assert bal719(y_prev,a)>=bal719(y_lead,a) and bal719(y_lead,b)>=bal719(y_prev,b)
            for _ in range(80):
                m=(a+b)/2
                if bal719(y_lead,m)>=bal719(y_prev,m): b=m
                else: a=m
            lo=(a+b)/2; n_bisect719+=1
        if not hi_cens:
            y_next=leader719[j]; a=hi; b=float(grid719[j])
            assert bal719(y_lead,a)>=bal719(y_next,a) and bal719(y_next,b)>=bal719(y_lead,b)
            for _ in range(80):
                m=(a+b)/2
                if bal719(y_lead,m)>=bal719(y_next,m): a=m
                else: b=m
            hi=(a+b)/2; n_bisect719+=1
        intervals719.append(dict(year=y_lead,lo=lo,hi=hi,width=hi-lo,lo_cens=lo_cens,hi_cens=hi_cens))
        start719=j
for iv in intervals719:
    print(f"LEADER719 year{iv['year']} cost_interval=[{iv['lo']:+.4f}%,{iv['hi']:+.4f}%] width={iv['width']:.4f}pp_cost lo_censored_at_grid_edge={iv['lo_cens']} hi_censored_at_grid_edge={iv['hi_cens']} peak_cost={peak719[iv['year']]:+.4f}% contains_own_peak={bool(iv['lo']<=peak719[iv['year']]<=iv['hi'])}" if peak719[iv['year']] is not None else
          f"LEADER719 year{iv['year']} cost_interval=[{iv['lo']:+.4f}%,{iv['hi']:+.4f}%] width={iv['width']:.4f}pp_cost lo_censored_at_grid_edge={iv['lo_cens']} hi_censored_at_grid_edge={iv['hi_cens']} peak_cost=NA")
# the 2021->2025 boundary must reproduce the 714 crossing
bnd719=[iv for iv in intervals719 if iv['year']==2025]
assert len(bnd719)==1 and round(float(bnd719[0]['lo']),4)==0.3587, bnd719
print(f"REPRO714 leader_boundary_2021_to_2025={bnd719[0]['lo']:.4f}% (714 CROSS714 0.3587%)")
# peak-interval width per year (contiguous leader interval containing own peak,
# closed inside the grid only), plus total leader width in grid and clipped widths
closed_peak719={}
for y in years714:
    tot=sum(iv['width'] for iv in intervals719 if iv['year']==y)
    pk=[iv for iv in intervals719 if iv['year']==y and peak719[y] is not None and iv['lo']<=peak719[y]<=iv['hi'] and not iv['lo_cens'] and not iv['hi_cens']]
    if pk: closed_peak719[y]=pk[0]['width']
    clip01=sum(max(0.0,min(iv['hi'],1.0)-max(iv['lo'],0.0)) for iv in intervals719 if iv['year']==y)
    clipq=sum(max(0.0,min(iv['hi'],1.0)-max(iv['lo'],0.25)) for iv in intervals719 if iv['year']==y)
    # curve width where balance>=0.8 on the same grid (neighbour-free, grid approx)
    w80=float((bal_grid719[y]>=0.8).sum())*0.01
    print(f"WIDTH719 year{y} n={len(diff719[y])} peak_cost={peak719[y]:+.4f}% peak_interval_width={pk[0]['width']:.4f}pp_cost total_leader_width_in_grid={tot:.4f} clipped_width_[0,1]%={clip01:.4f} clipped_width_[0.25,1]%={clipq:.4f} grid_width_balance_ge_0.8={w80:.2f}pp_cost" if pk else
          f"WIDTH719 year{y} n={len(diff719[y])} peak_cost={peak719[y] if peak719[y] is None else round(float(peak719[y]),4)} peak_interval_width=NA_peak_outside_grid_or_n1 total_leader_width_in_grid={tot:.4f} clipped_width_[0,1]%={clip01:.4f} clipped_width_[0.25,1]%={clipq:.4f} grid_width_balance_ge_0.8={w80:.2f}pp_cost")
w25=closed_peak719[2025]
others_w719={y:w for y,w in closed_peak719.items() if y!=2025}
rank_w719=1+sum(w>w25 for w in others_w719.values())
print(f"COMPARE719 closed_peak_interval_widths={ {y:round(float(w),4) for y,w in sorted(closed_peak719.items())} } width2025={w25:.4f} rank_desc={rank_w719}/{len(closed_peak719)} median_all={np.median(list(closed_peak719.values())):.4f} median_others={np.median(list(others_w719.values())):.4f} min={min(closed_peak719.values()):.4f}@{min(closed_peak719,key=closed_peak719.get)} max={max(closed_peak719.values()):.4f}@{max(closed_peak719,key=closed_peak719.get)}")
print("JUDGE719_INPUT compare width2025 vs other closed peak-interval widths, clipped [0,1]/[0.25,1] widths, peak_cost location vs 0.5% tier, and balance>=0.8 curve widths above; every n>=2 year reaches balance=1 at its own peak cost and leads around it, so a leader interval per se is generic arithmetic; descriptive only, no rule")
print(f"\nTRIALS719 1 descriptive cost-curve/leader-interval extension of frozen 714 (predeclared grid cost -3.00..+3.00% step 0.01% = 601 points x 9 years = 5409 balance evaluations, {n_bisect719} leader-boundary bisections, analytic peak roots, clipped widths; all printed); 0 parameter selection (leader per cost is the definition being described, no cost chosen for use), 0 new filters/rules. Negative/>1% costs are arithmetic extension only.")
print("NOTE719 seed0 thin segments only (other seeds 未核实); cost flat round-trip, market leg no cost, segment diff shifts 1:1 with cost; 2026 incomplete year; 2019/2020 peak costs outside grid (peak-interval width NA, not zero); grid-edge intervals censored as flagged; slippage/delisted 未核实; descriptive only, no rule, paper only.")
print(f"Elapsed719 {time.time()-t0:.0f}s"); print("DONE719")


# ---- 724: nine-year peak-cost distance to the three cost tiers (descriptive, appended only) ----
# Question: 719 peak costs 2025 +0.5468% (near 0.5% tier) and 2021 +0.0237%
# (near 0). For every thin year, distance from peak cost to each frozen tier
# 0.25/0.5/1.0% (signed peak-minus-tier and absolute), nearest-tier distance
# and its rank across years, plus 0% as a labelled reference (not a tier),
# to judge whether tier-sticking is specific to the 2025 isolated point.
# Descriptive scan count: 8 years with a peak (2022 n=1, peak NA) x 3 tiers
# = 24 distances, +8 zero-reference distances; all printed, 0 new params,
# no distance threshold chosen, no rule.
print("\n-- 724 nine-year peak-cost distance to tiers 0.25/0.5/1.0% (+0% reference) --")
anch724={2018:1.3762,2019:-5.7417,2020:-5.1985,2021:0.0237,2023:-1.1852,2024:-2.4188,2025:0.5468,2026:1.5950}
for y,v in anch724.items():
    assert round(float(peak719[y]),4)==v, (y,peak719[y])
assert peak719[2022] is None
print(f"REPRO719 peak_costs={ {y:round(float(peak719[y]),4) if peak719[y] is not None else None for y in years714} } (719 PEAK719, all asserted; 2022 n=1 NA)")
tiers724=(0.25,0.5,1.0)
rows724={}
for y in years714:
    d=diff719[y]; n=len(d)
    if peak719[y] is None:
        print(f"DIST724 year{y} n={n} peak_cost=NA_n1_balance_identically_0 distances=NA")
        continue
    pk=float(peak719[y]); dstar=d+(0.5-pk); mean_abs=float(np.abs(dstar).mean())
    signed={c:pk-c for c in tiers724}; nearest=min(tiers724,key=lambda c:abs(pk-c))
    rows724[y]=dict(n=n,peak=pk,signed=signed,nearest_tier=nearest,nearest_dist=abs(pk-nearest),
                    zero_dist=abs(pk-0.0),mean_abs=mean_abs,
                    bal={c:bal719(y,c) for c in tiers724})
    print(f"DIST724 year{y} n={n} peak_cost={pk:+.4f}% signed_peak_minus_tier_pp=" +
          ",".join(f"@{c:.2f}%:{signed[c]:+.4f}" for c in tiers724) +
          f" abs_dist_pp=" + ",".join(f"@{c:.2f}%:{abs(signed[c]):.4f}" for c in tiers724) +
          f" nearest_tier={nearest:.2f}% nearest_dist={abs(pk-nearest):.4f}pp_cost dist_to_0pct_ref={abs(pk):.4f}pp_cost"
          f" mean_abs_at_peak={mean_abs:.3f}pp nearest_dist_over_mean_abs={abs(pk-nearest)/mean_abs:.4f}"
          f" balance@tiers=" + ",".join(f"{c:.2f}%:{bal719(y,c):.4f}" for c in tiers724) +
          f" balance@nearest_tier={bal719(y,nearest):.4f}")
# rank of nearest-tier distance across the 8 peak years (ascending = closest to a tier)
srt724=sorted(rows724.items(),key=lambda kv:kv[1]["nearest_dist"])
print(f"RANK724 nearest_tier_dist_asc={[(y,round(r['nearest_tier'],2),round(float(r['nearest_dist']),4)) for y,r in srt724]}")
for rank,(y,r) in enumerate(srt724,1):
    print(f"RANK724 year{y} nearest_tier={r['nearest_tier']:.2f}% nearest_dist={r['nearest_dist']:.4f}pp_cost rank_asc={rank}/8 "
          f"ratio_to_closest={r['nearest_dist']/srt724[0][1]['nearest_dist']:.3f} balance@nearest_tier={r['bal'][r['nearest_tier']]:.4f}")
nd724=np.array([r["nearest_dist"] for r in rows724.values()])
print(f"SUM724 nearest_dist_8y min={nd724.min():.4f}@{srt724[0][0]} second={srt724[1][1]['nearest_dist']:.4f}@{srt724[1][0]} "
      f"gap_second_minus_min={srt724[1][1]['nearest_dist']-nd724.min():.4f}pp_cost ratio_second_over_min={srt724[1][1]['nearest_dist']/nd724.min():.3f} "
      f"median={np.median(nd724):.4f} mean={nd724.mean():.4f} max={nd724.max():.4f}@{srt724[-1][0]} "
      f"years_nearest_dist_le_2025={int((nd724<=rows724[2025]['nearest_dist']+1e-12).sum())}/8")
# per-tier closest year (each tier has a nearest year by construction)
for c in tiers724+(0.0,):
    lab=f"{c:.2f}%" + ("_ref_not_a_tier" if c==0.0 else "")
    order=sorted(rows724.items(),key=lambda kv:abs(kv[1]["peak"]-c))
    print(f"TIER724 tier={lab} closest_year={order[0][0]} dist={abs(order[0][1]['peak']-c):.4f}pp_cost peak={order[0][1]['peak']:+.4f}% "
          f"second_year={order[1][0]} dist={abs(order[1][1]['peak']-c):.4f}pp_cost ratio_second_over_closest={abs(order[1][1]['peak']-c)/abs(order[0][1]['peak']-c):.3f} "
          f"all_dist_asc={[(y,round(float(abs(r['peak']-c)),4)) for y,r in order]}")
# zero-reference ranking (2021 sticking to 0 vs 2025 sticking to 0.5 tier)
srtz724=sorted(rows724.items(),key=lambda kv:kv[1]["zero_dist"])
print(f"ZERO724 dist_to_0pct_ref_asc={[(y,round(float(r['zero_dist']),4)) for y,r in srtz724]} "
      f"2021_dist={rows724[2021]['zero_dist']:.4f} 2025_nearest_tier_dist={rows724[2025]['nearest_dist']:.4f} "
      f"ratio_2025nearest_over_2021zero={rows724[2025]['nearest_dist']/rows724[2021]['zero_dist']:.3f}")
# scale-normalised sticking: nearest distance relative to segment magnitude at peak
srtn724=sorted(rows724.items(),key=lambda kv:kv[1]["nearest_dist"]/kv[1]["mean_abs"])
print(f"NORM724 nearest_dist_over_mean_abs_at_peak_asc={[(y,round(float(r['nearest_dist']/r['mean_abs']),4)) for y,r in srtn724]} "
      f"(same pp distance moves balance less when mean|seg-mkt| at peak is larger; descriptive ratio only)")
# balance consequence: max tier balance per year vs nearest distance (descriptive pairs)
for y,r in sorted(rows724.items()):
    cmax=max(tiers724,key=lambda c:r["bal"][c])
    print(f"PAIR724 year{y} nearest_dist={r['nearest_dist']:.4f}pp_cost nearest_tier={r['nearest_tier']:.2f}% "
          f"max_balance_tier={cmax:.2f}% max_balance={r['bal'][cmax]:.4f} balance@0.5%={r['bal'][0.5]:.4f}")
print("JUDGE724_INPUT 2025 nearest-tier distance and rank vs other 7 peak years, per-tier closest years, 2021 zero-reference distance, and scale-normalised distances above; nearest-tier closeness is a position coincidence of a frozen-diff arithmetic root vs frozen tiers, descriptive only, no rule")
print("\nTRIALS724 1 descriptive peak-distance extension of frozen 719 (8 peak years x 3 frozen tiers 0.25/0.5/1.0% = 24 signed/absolute distances + 8 zero-reference distances, nearest-tier ranks, per-tier closest years, mean-abs-normalised ratios; all printed); 0 new parameter cells, 0 threshold chosen, 0 new filters/rules.")
print("NOTE724 seed0 thin segments only (other seeds 未核实); 2022 n=1 peak NA (not zero distance); 2019/2020 peaks at negative costs are arithmetic roots, distances to tiers correspondingly large; 2026 incomplete year; 0% is a reference point, not a cost tier used in 714/719; slippage/delisted 未核实; descriptive only, no rule, paper only.")
print(f"Elapsed724 {time.time()-t0:.0f}s"); print("DONE724")


# ---- 729: per-tier nearest-year isolation ratio (descriptive, appended only) ----
# Question: 724 per-tier nearest distances 0.25% tier 0.2263 (2021),
# 0.5% tier 0.0468 (2025), 1% tier 0.3762 (2018). For each tier, ratio of
# second-nearest-year distance to nearest-year distance; is the 0.5% tier's
# 10.187x the most isolated of the three tiers? Descriptive only, 0 new
# params, no threshold, no rule. 0% reference excluded (not a tier, 724).
print("\n-- 729 per-tier nearest vs second-nearest distance ratio --")
anch729={0.25:(2021,0.2263),0.5:(2025,0.0468),1.0:(2018,0.3762)}
iso729={}
for c in tiers724:
    order=sorted(rows724.items(),key=lambda kv:abs(kv[1]["peak"]-c))
    (y1,r1),(y2,r2)=order[0],order[1]
    d1,d2=abs(r1["peak"]-c),abs(r2["peak"]-c)
    assert y1==anch729[c][0] and round(float(d1),4)==anch729[c][1], (c,y1,d1)
    iso729[c]=dict(y1=y1,d1=d1,y2=y2,d2=d2,ratio=d2/d1,gap=d2-d1,order=order)
    print(f"TIER729 tier={c:.2f}% nearest_year={y1} nearest_dist={d1:.4f}pp_cost peak={r1['peak']:+.4f}% "
          f"second_year={y2} second_dist={d2:.4f}pp_cost peak2={r2['peak']:+.4f}% "
          f"ratio_second_over_nearest={d2/d1:.3f} gap_second_minus_nearest={d2-d1:.4f}pp_cost "
          f"all_dist_asc={[(y,round(float(abs(r['peak']-c)),4)) for y,r in order]}")
assert round(float(iso729[0.5]["ratio"]),3)==10.187, iso729[0.5]["ratio"]
rank729=sorted(iso729.items(),key=lambda kv:-kv[1]["ratio"])
print(f"RANK729 isolation_ratio_desc={[(c,round(float(v['ratio']),3)) for c,v in rank729]} "
      f"most_isolated_tier={rank729[0][0]:.2f}% ratio={rank729[0][1]['ratio']:.3f} "
      f"ratio_over_second_tier={rank729[0][1]['ratio']/rank729[1][1]['ratio']:.3f} "
      f"ratio_over_third_tier={rank729[0][1]['ratio']/rank729[2][1]['ratio']:.3f}")
gaprank729=sorted(iso729.items(),key=lambda kv:-kv[1]["gap"])
print(f"GAP729 abs_gap_desc={[(c,round(float(v['gap']),4)) for c,v in gaprank729]} "
      f"largest_gap_tier={gaprank729[0][0]:.2f}% gap={gaprank729[0][1]['gap']:.4f}pp_cost "
      f"gap_over_second_tier={gaprank729[0][1]['gap']/gaprank729[1][1]['gap']:.3f} "
      f"(ratio isolation is partly denominator-driven: 0.5% tier nearest_dist 0.0468 is smallest of three; abs gap printed as cross-check)")
print("JUDGE729_INPUT per-tier nearest/second distances, ratios and abs gaps above; scope is the three frozen tiers only (0% reference excluded, its 724 ratio was 23.059); isolation of a frozen arithmetic root vs frozen tiers, descriptive only, no rule")
print("\nTRIALS729 1 descriptive per-tier isolation extension of frozen 724/719 (3 frozen tiers x 8 peak years = 24 distances already in 724, nearest/second/ratio/gap per tier; all printed); 0 new parameter cells, 0 threshold chosen, 0 new filters/rules.")
print("NOTE729 seed0 thin segments only (other seeds 未核实); 2022 n=1 peak NA excluded; 2026 incomplete year; 0% is a reference point not a tier and excluded from the three-tier ranking; slippage/delisted 未核实; descriptive only, no rule, paper only.")
print(f"Elapsed729 {time.time()-t0:.0f}s"); print("DONE729")
