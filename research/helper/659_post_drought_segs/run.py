"""659 per-segment decomposition of 654 day-equal diff; construction from 654 post-drought first batch (descriptive only): after each ended zero-holding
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

# ---- 659: per-segment decomposition of 654 day-equal diff (descriptive only) ----
sel1=np.isin(ev_t,reentry)
report("REPRO654_PRIMARY_first_reentry_day",sel1)
fd=day_means(sel1); rd=day_means(~sel1)   # gross day means, reentry order preserved? day_means uses unique(ev_t) sorted = reentry sorted
assert len(fd)==36 and len(rd)==1042
first_net=(fd.mean()-0.005)*100; rest_net=(rd.mean()-0.005)*100; diff=(fd.mean()-rd.mean())*100
print(f"REPRO654_DAYEQUAL first_net@0.5%={first_net:+.3f}% rest_net@0.5%={rest_net:+.3f}% diff={diff:+.3f}pp welch_t_days={welch_t(fd,rd):+.2f} (654 ref -0.051/+0.695/-0.746, t-0.87)")
assert abs(diff-(-0.746))<0.001 and abs(first_net-(-0.051))<0.001 and abs(rest_net-0.695)<0.001, "654 day-equal diff NOT reproduced -> 未核实"
# per-segment: net day mean, excess vs rest day-equal benchmark, contribution to diff
seg_net=(fd-0.005)*100; bench=rest_net; excess=seg_net-bench; contrib=excess/len(fd)
print(f"BENCH rest_day_equal_net@0.5%={bench:+.3f}% ; excess_i=seg_net_i-bench ; diff=mean(excess)={excess.mean():+.3f}pp ; sum_contrib={contrib.sum():+.3f}pp")
print("SEG_TABLE idx streak_start streak_end len reentry n_cand seg_net@0.5% excess_vs_rest_pp contrib_pp cum_contrib_sorted_asc_pp")
order=np.argsort(excess); cum=np.cumsum(contrib[order])
cum_by_idx=np.empty(len(fd)); cum_by_idx[order]=cum
for i,((a,b),r) in enumerate(zip(streaks,reentry)):
    print(f"SEG {i+1} {days[a]} {days[b]} len={b-a+1} reentry={days[r]} n_cand={int((ev_t==r).sum())} seg_net={seg_net[i]:+.3f}% excess={excess[i]:+.3f}pp contrib={contrib[i]:+.4f}pp")
print("SEG_SORTED_ASC rank idx reentry seg_net excess contrib cum_contrib")
for rank,i in enumerate(order):
    print(f"SORT {rank+1} idx={i+1} reentry={days[reentry[i]]} seg_net={seg_net[i]:+.3f}% excess={excess[i]:+.3f}pp contrib={contrib[i]:+.4f}pp cum={cum[rank]:+.4f}pp")
neg=excess<0; pos=~neg
print(f"SIGN excess<0: {int(neg.sum())}/36 ({neg.mean()*100:.1f}%) excess>=0: {int(pos.sum())}/36 ; seg_net<0: {int((seg_net<0).sum())}/36 seg_net>0: {int((seg_net>0).sum())}/36")
print(f"DIST seg_net quantiles% " + " ".join(f"q{q}={np.quantile(seg_net,q/100):+.3f}" for q in (0,10,25,50,75,90,100)) + f" mean={seg_net.mean():+.3f} sd={seg_net.std(ddof=1):.3f}")
print(f"DIST excess quantiles pp " + " ".join(f"q{q}={np.quantile(excess,q/100):+.3f}" for q in (0,10,25,50,75,90,100)) + f" mean={excess.mean():+.3f} median={np.median(excess):+.3f}")
neg_sum=contrib[neg].sum(); pos_sum=contrib[pos].sum()
print(f"CONTRIB neg_segs_sum={neg_sum:+.4f}pp pos_segs_sum={pos_sum:+.4f}pp net={neg_sum+pos_sum:+.4f}pp")
for k in (1,2,3,5,10):
    w=contrib[order[:k]].sum()
    print(f"WORST{k} contrib_sum={w:+.4f}pp share_of_neg_sum={w/neg_sum*100:.1f}% share_of_net_diff={w/diff*100:.1f}% diff_ex_worst{k}={(excess.sum()-excess[order[:k]].sum())/(36-k):+.3f}pp (mean excess of remaining {36-k} segs vs same bench)")
    b=contrib[order[-k:]].sum()
    print(f"BEST{k} contrib_sum={b:+.4f}pp share_of_pos_sum={b/pos_sum*100:.1f}% diff_ex_best{k}={(excess.sum()-excess[order[-k:]].sum())/(36-k):+.3f}pp")
# leave-one-out range
loo=np.array([(excess.sum()-excess[i])/35 for i in range(36)])
print(f"LOO diff range [{loo.min():+.3f},{loo.max():+.3f}]pp ; LOO still negative {int((loo<0).sum())}/36")
# sign test (binomial, two-sided normal approx + exact via math.comb)
import math
n=36; k=int(neg.sum()); p_exact=sum(math.comb(n,j) for j in range(k,n+1))/2**n
print(f"SIGNTEST neg={k}/36 one-sided exact P(X>={k}|p=0.5)={p_exact:.4f} two-sided~{min(1,2*p_exact):.4f} (descriptive, segs not independent: overlapping 10d holds/eras)")
# by era / year / streak length: day-equal excess
ryears=np.array([int(days[r][:4]) for r in reentry])
for lab,mk in [("2018-2020",ryears<=2020),("2021-2023",(ryears>=2021)&(ryears<=2023)),("2024-2026",ryears>=2024),("streak_ge10d",lens>=10),("streak_lt10d",lens<10)]:
    print(f"GROUP {lab} segs={int(mk.sum())} seg_net_mean={seg_net[mk].mean():+.3f}% excess_mean={excess[mk].mean():+.3f}pp excess_median={np.median(excess[mk]):+.3f}pp neg={int((excess[mk]<0).sum())}/{int(mk.sum())} contrib_sum={contrib[mk].sum():+.4f}pp share_of_net_diff={contrib[mk].sum()/diff*100:.1f}%")
for y in range(2018,2027):
    mk=ryears==y
    if mk.sum(): print(f"YEAR {y} segs={int(mk.sum())} seg_net_mean={seg_net[mk].mean():+.3f}% excess_mean={excess[mk].mean():+.3f}pp neg={int((excess[mk]<0).sum())}/{int(mk.sum())} contrib_sum={contrib[mk].sum():+.4f}pp")
print("\nTRIALS 1 decomposition of frozen 654 primary (36 ended streaks, seed0); 0 parameter scan, 0 new filters/rules; worst/best-k and LOO are descriptive concentration checks counted here (k=1,2,3,5,10).")
print("NOTE bench = rest day-equal net (1042 days) fixed; excess sign vs bench differs from seg_net sign vs 0 because bench=+0.695%; streaks seed0 only (649: not seed-constant, other seeds 未核实); last reentry 2026-12-04 exit truncated at panel end; cost flat 0.5% round-trip, slippage/delisted 未核实; descriptive only, no rule, paper only.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
