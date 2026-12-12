"""664 worst-2 segment event composition; base construction from 659/654. Original: 659 per-segment decomposition of 654 day-equal diff; construction from 654 post-drought first batch (descriptive only): after each ended zero-holding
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

# market-state helpers from existing fields: mret (main-board EW daily ret), lvl, ma20, above/gate
def cumret(a,b):  # mret[a..b] inclusive compounded, % ; empty -> nan
    if b<a: return float('nan')
    return float((np.prod(1+mret[a:b+1])-1)*100)
def vol20(t):  # std of mret over 20d ending t inclusive, %
    return float(np.std(mret[max(0,t-19):t+1],ddof=1)*100)
# context: market 10d holding return for all 36 reentry days (entry close -> t+10 close, lvl)
mkt_hold_all=np.array([(lvl[min(r+10,T-1)]/lvl[r]-1)*100 for r in reentry])
print(f"MKT_CONTEXT36 reentry_mkt_hold10d% q0={np.quantile(mkt_hold_all,0):+.3f} q25={np.quantile(mkt_hold_all,.25):+.3f} q50={np.quantile(mkt_hold_all,.5):+.3f} q75={np.quantile(mkt_hold_all,.75):+.3f} q100={np.quantile(mkt_hold_all,1):+.3f} mean={mkt_hold_all.mean():+.3f} neg={int((mkt_hold_all<0).sum())}/36")
# ranks of worst2 within 36 (1=lowest)
for i in worst2:
    rank=int((mkt_hold_all<mkt_hold_all[i]).sum())+1
    print(f"MKT_RANK seg_idx={i+1} reentry={days[reentry[i]]} mkt_hold10d={mkt_hold_all[i]:+.3f}% rank_low_to_high={rank}/36")

pooled=[]
for rank,i in enumerate(worst2):
    a,b=streaks[i]; r=int(reentry[i])
    sel=np.where(ev_t==r)[0]
    nets=(ev_g[sel]-0.005)*100
    pooled.append(nets)
    print(f"\nSEG_WORST{rank+1} idx={i+1} streak={days[a]}..{days[b]} len={b-a+1} reentry_entry={days[r]} signal_day={days[r-1]} n_cand={len(sel)} seg_net@0.5%={seg_net[i]:+.3f}% excess_vs_rest={excess[i]:+.3f}pp contrib={contrib[i]:+.4f}pp")
    for c in COSTS:
        print(f"  COST seg_net@{c*100:.2f}%={(ev_g[sel].mean()-c)*100:+.3f}%")
    # per-event rows sorted ascending net
    for j in sel[np.argsort(ev_g[sel])]:
        s=int(ev_s[j]); ex=int(exit_idx[r,s]); g=float(ev_g[j])
        print(f"  EVENT code={syms[s]} entry={days[r]} exit={days[ex]} hold_td={ex-r} defer_td={ex-(r+10)} entry_close={Cf[r,s]:.3f} exit_close={Cf[ex,s]:.3f} gross={g*100:+.3f}% net@0.25%={(g-0.0025)*100:+.3f}% net@0.5%={(g-0.005)*100:+.3f}% net@1%={(g-0.01)*100:+.3f}% contrib_to_seg_mean={(g-0.005)*100/len(sel):+.3f}pp mkt_hold_same_window={(lvl[ex]/lvl[r]-1)*100:+.3f}% excess_vs_mkt={(g-0.005)*100-(lvl[ex]/lvl[r]-1)*100:+.3f}pp sig_r20={r20[r-1,s]*100:+.2f}% sig_off60={off60[r-1,s]*100:+.2f}% sig_pr={pr[r-1,s]:.3f} sig_po={po[r-1,s]:.3f} sig_pa={pa[r-1,s]:.3f}")
    neg=nets<0; worst=float(nets.min()); neg_sum=float(nets[neg].sum()) if neg.any() else 0.0
    ex_worst = float(np.delete(nets,np.argmin(nets)).mean()) if len(nets)>1 else float('nan')
    print(f"  CONC n={len(nets)} neg={int(neg.sum())}/{len(nets)} ({neg.mean()*100:.1f}%) pos={int((nets>0).sum())} mean={nets.mean():+.3f}% median={np.median(nets):+.3f}% min={nets.min():+.3f}% max={nets.max():+.3f}% sd={(nets.std(ddof=1) if len(nets)>1 else float('nan')):.3f}% range={nets.max()-nets.min():.3f}pp")
    print(f"  CONC worst1={worst:+.3f}% worst1_share_of_seg_sum={(worst/nets.sum()*100 if nets.sum()!=0 else float('nan')):.1f}% worst1_share_of_neg_sum={(worst/neg_sum*100 if neg_sum!=0 else float('nan')):.1f}% worst1_contrib_to_mean={worst/len(nets):+.3f}pp mean_ex_worst1={ex_worst:+.3f}% excess_ex_worst1_vs_rest={(ex_worst-bench):+.3f}pp")
    if len(nets)>1:
        srt=np.sort(nets)
        print(f"  CONC sorted_nets%={[round(float(x),3) for x in srt]} worst2_share_of_neg_sum={srt[:2].sum()/neg_sum*100:.1f}% mean_ex_worst2={(srt[2:].mean() if len(srt)>2 else float('nan')):+.3f}%")
    # market state: signal/entry/holding
    up_frac=float((Rc[r,main&traded[r]]>0).mean()*100)
    print(f"  MKT signal={days[r-1]} entry={days[r]} gate_open_entry={bool(gate_open_entry[r])} above_ma20_signal={bool(above[r-1])} trend_lvl_over_ma20_signal={(lvl[r-1]/ma20[r-1]-1)*100:+.3f}% trend_entry={(lvl[r]/ma20[r]-1)*100:+.3f}% mret_signal={mret[r-1]*100:+.3f}% mret_entry={mret[r]*100:+.3f}%")
    print(f"  MKT prior_cum_to_signal 5d={cumret(r-5,r-1):+.3f}% 10d={cumret(r-10,r-1):+.3f}% 20d={cumret(r-20,r-1):+.3f}% vol20_to_signal={vol20(r-1):.3f}% vol20_to_entry={vol20(r):.3f}%")
    ex_max=int(max(exit_idx[r,int(ev_s[j])] for j in sel))
    print(f"  MKT hold entry_to_t+10={cumret(r+1,min(r+10,T-1)):+.3f}% entry_to_max_exit({days[ex_max]})={cumret(r+1,ex_max):+.3f}% hold_neg_days={int((mret[r+1:ex_max+1]<0).sum())}/{ex_max-r} hold_min_day={mret[r+1:ex_max+1].min()*100:+.3f}% on {days[r+1+int(np.argmin(mret[r+1:ex_max+1]))]} hold_vol={np.std(mret[r+1:ex_max+1],ddof=1)*100:.3f}% seg_net_minus_mkt_hold10d={seg_net[i]-cumret(r+1,min(r+10,T-1)):+.3f}pp")
    print(f"  MKT breadth_entry up_frac_main={up_frac:.1f}% limit_up_main={int((luS[r]&main).sum())} limit_down_main={int((dnS[r]&main).sum())} traded_main={int((traded[r]&main).sum())} elig={int(elig[r].sum())} cand={len(cand_list[r])}")
    print(f"  MKT daily_mret_hold% " + " ".join(f"{days[t]}:{mret[t]*100:+.2f}" for t in range(r+1,ex_max+1)))

pool=np.concatenate(pooled)
print(f"\nPOOLED_WORST2 n_events={len(pool)} neg={int((pool<0).sum())}/{len(pool)} ({(pool<0).mean()*100:.1f}%) event_mean@0.5%={pool.mean():+.3f}% median={np.median(pool):+.3f}% min={pool.min():+.3f}% max={pool.max():+.3f}% sorted%={[round(float(x),3) for x in np.sort(pool)]}")
for c,lab in [(0.0025,'0.25'),(0.005,'0.5'),(0.01,'1')]:
    print(f"POOLED_COST event_mean@{lab}%={pool.mean()+(0.005-c)*100:+.3f}% day_equal_seg_mean@{lab}%={seg_net[worst2].mean()+(0.005-c)*100:+.3f}%")
print(f"POOLED worst1_share_of_neg_sum={pool.min()/pool[pool<0].sum()*100:.1f}% mean_ex_worst1_event={np.delete(pool,np.argmin(pool)).mean():+.3f}%")
print("\nTRIALS 1 descriptive drill-down of frozen 659 worst-2 segments; 0 new parameter cells, 0 parameter scan, 0 new filters/rules; market windows 5/10/20d and vol20 reuse existing ma20/hold horizons, descriptive only.")
print("NOTE event codes are backtest signals, not holdings; seed0 streaks only (other seeds 未核实); cost flat round-trip, slippage/delisted 未核实; descriptive only, no rule, paper only.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
