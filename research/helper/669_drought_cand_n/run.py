"""669 drought first-batch candidate-count strata (1 / 2-3 / >=4); descriptive only. Base: 664 worst-2; base construction from 659/654. Original: 659 per-segment decomposition of 654 day-equal diff; construction from 654 post-drought first batch (descriptive only): after each ended zero-holding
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


# ---- 669: strata by first-batch candidate count (descriptive only, 0 new params) ----
# candidate count = gate-open cold candidates on re-entry day = events that day
cand_n=np.array([int((ev_t==r).sum()) for r in reentry])
assert cand_n.sum()==158 and len(cand_n)==36
# sanity vs cand_list
assert all(cand_n[i]==len(cand_list[reentry[i]]) for i in range(36))
print(f"CAND_N36 min={cand_n.min()} median={np.median(cand_n):.1f} mean={cand_n.mean():.2f} max={cand_n.max()} sum={cand_n.sum()} dist=" + ",".join(f"{k}:{int((cand_n==k).sum())}" for k in sorted(set(cand_n.tolist()))))
print("SEG_ALL idx reentry cand_n seg_net@0.5% excess_pp contrib_pp streak_len")
for i in range(36):
    a,b=streaks[i]
    print(f"SEG {i+1} {days[reentry[i]]} cand={cand_n[i]} seg_net={seg_net[i]:+.3f}% excess={excess[i]:+.3f}pp contrib={contrib[i]:+.4f}pp streak_len={b-a+1}")
strata=[("1",cand_n==1),("2-3",(cand_n>=2)&(cand_n<=3)),(">=4",cand_n>=4)]
print(f"\nTOTAL36 excess_mean={excess.mean():+.3f}pp (=diff {diff:+.3f}) seg_net_mean={seg_net.mean():+.3f}% neg_excess={int((excess<0).sum())}/36 ({(excess<0).mean()*100:.1f}%) neg_segnet={int((seg_net<0).sum())}/36 worst_excess={excess.min():+.3f}pp on {days[reentry[int(np.argmin(excess))]]} cand={cand_n[int(np.argmin(excess))]}")
for lab,m in strata:
    idx=np.where(m)[0]; ex=excess[m]; sn=seg_net[m]
    wi=idx[int(np.argmin(ex))]
    # costs: seg net shifts by cost diff; excess vs rest bench also shifts equally for both? rest bench at same cost shifts same, so excess cost-invariant. Report seg_net at 3 costs.
    print(f"STRATUM cand={lab} n_seg={len(idx)} share_seg={len(idx)/36*100:.1f}% n_cand_total={int(cand_n[m].sum())} cand_range={cand_n[m].min()}-{cand_n[m].max()} "
          f"seg_net_mean@0.25%={sn.mean()+0.25:+.3f}% @0.5%={sn.mean():+.3f}% @1%={sn.mean()-0.5:+.3f}% seg_net_median@0.5%={np.median(sn):+.3f}% "
          f"excess_mean={ex.mean():+.3f}pp excess_median={np.median(ex):+.3f}pp excess_sd={(ex.std(ddof=1) if len(ex)>1 else float('nan')):.3f}pp "
          f"neg_excess={int((ex<0).sum())}/{len(idx)} ({(ex<0).mean()*100:.1f}%) neg_segnet={int((sn<0).sum())}/{len(idx)} ({(sn<0).mean()*100:.1f}%) "
          f"worst_seg={days[reentry[wi]]} cand={cand_n[wi]} seg_net={seg_net[wi]:+.3f}% excess={excess[wi]:+.3f}pp "
          f"best_seg={days[reentry[idx[int(np.argmax(ex))]]]} cand={cand_n[idx[int(np.argmax(ex))]]} excess={ex.max():+.3f}pp "
          f"contrib_to_diff={contrib[m].sum():+.4f}pp share_of_net_diff={(contrib[m].sum()/diff*100 if diff!=0 else float('nan')):.1f}%")
    # left tail: worst 2 / worst 5 overall membership
    for k in (2,5,10):
        w=set(order[:k].tolist())
        print(f"  TAIL cand={lab} in_worst{k}={len(w & set(idx.tolist()))}/{k} (stratum share {len(idx)/36*100:.1f}%)")
    # excess ex-worst-in-stratum
    if len(idx)>1:
        ex2=np.delete(ex,np.argmin(ex))
        print(f"  EX_WORST cand={lab} excess_mean_ex_worst={ex2.mean():+.3f}pp n={len(ex2)}")
    print(f"  MEMBERS cand={lab}: " + "; ".join(f"{days[reentry[i]]}(n={cand_n[i]},ex={excess[i]:+.2f})" for i in idx))
# thin combined 1-3 vs >=4 for description (same strata, no new cut search)
for lab,m in [("1-3thin",cand_n<=3),(">=4",cand_n>=4)]:
    ex=excess[m]
    print(f"COMBINED {lab} n_seg={int(m.sum())} excess_mean={ex.mean():+.3f}pp neg_excess={int((ex<0).sum())}/{int(m.sum())} ({(ex<0).mean()*100:.1f}%) worst={ex.min():+.3f}pp contrib={contrib[m].sum():+.4f}pp")
# correlation descriptive
print(f"CORR cand_n_vs_excess pearson={np.corrcoef(cand_n,excess)[0,1]:+.3f} spearman={pd.Series(cand_n).corr(pd.Series(excess),method='spearman'):+.3f} (descriptive, n=36, no inference)")
print("\nTRIALS 1 descriptive stratification of frozen 36 segments by pre-specified candidate-count bins 1/2-3/>=4; 0 new parameter cells, 0 parameter scan, 0 new filters/rules.")
print("NOTE seed0 streaks only (other seeds 未核实); excess vs rest day-equal bench +0.695% @0.5% (cost-invariant as bench shifts equally); cost flat, slippage/delisted 未核实; descriptive only, no rule, paper only.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
