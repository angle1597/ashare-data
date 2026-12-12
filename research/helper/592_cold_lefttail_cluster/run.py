"""592 cold 2024-04 left-tail cluster attribution, descriptive only, zero new params.
Event construction verbatim from 588 (582/551/577/579): 9y panel elig/mask, gate above[s],
s=t-1, buy t close (skip sealed limit-up/suspended), sell +10d close (defer sealed
limit-down/suspended up to 60d/panel end), gate-open events only, net=gross-0.5%.
Reproduce n=7923 / worst5% then top-5 entry days by worst5% count; per-day candidate
composition (fields available in panel: price/r20/off60/amt20 + their elig percentiles),
same-horizon main-board equal-weight 10d return (daily EW mret cumprod lvl[t+10]/lvl[t]-1,
main&traded&~bad, Rc clipped at |R|>25%->0; gross, no cost) and all-mainboard stock-level
10d distribution. Industry/market-cap: checked npz fields + bs_aligned + meta.csv columns
in-script; absent -> unverified, not fabricated. Paper only."""
import os, hashlib, time, datetime as _dt
import numpy as np, pandas as pd
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=False)
print(f"FIELDS cache_full5_9y.npz {list(d.files)}")
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(FILES[1],allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
print(f"FIELDS bs_aligned_9y.npz {list(bs.files)}")
for p in sorted(os.listdir(W)):
    if p.endswith(".npz"):
        dd=np.load(f"{W}/{p}",allow_pickle=False); print(f"FIELDS {p} {list(dd.files)}")
meta_head=open(f"{W}/data/meta.csv").readline().strip()
print(f"FIELDS data/meta.csv header={meta_head}")
print("INDUSTRY_MKTCAP industry field in npz/bs_aligned/meta: ABSENT; market-cap/shares field in npz/bs_aligned/meta: ABSENT -> unverified, not computed")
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
ev_cold=[np.array([]) for _ in range(T)]; ev_idx=[np.array([],dtype=int) for _ in range(T)]
for t in range(1,T-1):
    idx=np.where(cand_cold[t])[0]
    if len(idx):
        ev_idx[t]=idx; ev_cold[t]=P[exit_idx[t,idx],idx]/P[t,idx]-1.0
gate_open_entry=np.zeros(T,bool); gate_open_entry[1:]=above[:-1]

ev_t=[]; ev_net=[]; ev_sym=[]
for t in range(1,T-1):
    if gate_open_entry[t] and len(ev_cold[t]):
        ev_t.extend([t]*len(ev_cold[t])); ev_net.extend((ev_cold[t]-0.005).tolist()); ev_sym.extend(ev_idx[t].tolist())
ev_t=np.array(ev_t); ev_net=np.array(ev_net); ev_sym=np.array(ev_sym); ev_gross=ev_net+0.005
years=np.array([int(days[t][:4]) for t in ev_t])
wk_key=np.array([f"{_dt.date.fromisoformat(days[t]).isocalendar()[0]}-{_dt.date.fromisoformat(days[t]).isocalendar()[1]:02d}" for t in ev_t])
# EW 10d per entry day (fixed +10, gross)
ew10=np.full(T,np.nan); ew10[:T-10]=lvl[10:]/lvl[:T-10]-1
ev_ew=ew10[ev_t]
def weekly_t(net,keys):
    df=pd.DataFrame({"k":keys,"v":net}).groupby("k")["v"].mean()
    if len(df)<3: return len(df),np.nan,np.nan
    m=df.mean(); sd=df.std(ddof=1)
    return len(df),m,(m/(sd/np.sqrt(len(df))) if sd>0 else np.nan)
def seg_bounds(a,b):
    return di[next(x for x in days if x>=a)], max(i for i,x in enumerate(days) if x<=b)

# --- reproduce 588 ---
k5=max(1,int(round(0.05*len(ev_net)))); order=np.argsort(ev_net); bot_idx=order[:k5]
is_bot=np.zeros(len(ev_net),bool); is_bot[bot_idx]=True
print(f"\nREPRO n={len(ev_net)} (588:7923) p5={np.percentile(ev_net,5)*100:+.3f}% (588:-13.831%) "
      f"bot5_k={k5} bot5_mean={ev_net[bot_idx].mean()*100:+.3f}% (588:-18.264%) bot5_max={ev_net[bot_idx].max()*100:+.3f}% "
      f"net_mean={ev_net.mean()*100:+.3f}% net_med={np.median(ev_net)*100:+.3f}% win={(ev_net>0).mean()*100:.1f}%")
for lab,a,b in (("2018-20","2018-01-02","2020-12-31"),("2021-23","2021-01-01","2023-12-31"),("2024-26","2024-01-01","2026-12-31")):
    s0,e0=seg_bounds(a,b); m=(ev_t[bot_idx]>=s0)&(ev_t[bot_idx]<=e0)
    print(f"REPRO bot5 era {lab} count={int(m.sum())} share={m.mean()*100:.1f}%")
m24=years[bot_idx]==2024
print(f"REPRO bot5 year2024 count={int(m24.sum())} share={m24.mean()*100:.1f}% (588:279/70.5%)")
u,c=np.unique(ev_t[bot_idx],return_counts=True)
top5_days=[int(u[i]) for i in np.argsort(-c)[:5]]
print(f"REPRO bot5 entry_days={len(u)} max_same_day={c.max()} top5="+
      ",".join(f"{days[t]}:{int(c[list(u).index(t)])}" for t in top5_days)+
      f" top5_sum={int(sum(c[list(u).index(t)] for t in top5_days))} top5_share={sum(c[list(u).index(t)] for t in top5_days)/k5*100:.1f}% (588:224/56.6%)")

# --- P2 support: costs / segments / yearly / weekly / control ---
print("\n=== P2 support (event layer, descriptive) ===")
for cost in (0.0025,0.005,0.01):
    net=ev_gross-cost
    print(f"COST {cost*100:.2f}% n={len(net)} mean={net.mean()*100:+.3f}% med={np.median(net)*100:+.3f}% win={(net>0).mean()*100:.1f}% p10={np.percentile(net,10)*100:+.3f}% p90={np.percentile(net,90)*100:+.3f}%")
for lab,a,b in (("2021-23","2021-01-01","2023-12-31"),("2024-26","2024-01-01","2026-12-31")):
    s0,e0=seg_bounds(a,b); sel=(ev_t>=s0)&(ev_t<=e0)
    print(f"SEG {lab} n={int(sel.sum())} net_mean={ev_net[sel].mean()*100:+.3f}% net_med={np.median(ev_net[sel])*100:+.3f}% win={(ev_net[sel]>0).mean()*100:.1f}% bot5_in_seg={int((sel&is_bot).sum())}")
for y in range(2018,2027):
    sel=years==y
    if sel.sum(): print(f"YEAR {y} n={int(sel.sum())} net_mean={ev_net[sel].mean()*100:+.3f}% net_med={np.median(ev_net[sel])*100:+.3f}% win={(ev_net[sel]>0).mean()*100:.1f}% bot5={int((sel&is_bot).sum())}")
nw,wm,wt=weekly_t(ev_net,wk_key); print(f"WEEKT all weeks={nw} week_mean={wm*100:+.3f}% week_t={wt:+.3f}")
fin=np.isfinite(ev_ew); diff=ev_net[fin]-ev_ew[fin]
nw2,wm2,wt2=weekly_t(diff,wk_key[fin])
print(f"CONTROL n_finite_ew={int(fin.sum())}/{len(ev_net)} ew10_per_event mean={ev_ew[fin].mean()*100:+.3f}% med={np.median(ev_ew[fin])*100:+.3f}% diff_net_minus_ew mean={diff.mean()*100:+.3f}% med={np.median(diff)*100:+.3f}% weeks={nw2} week_diff_mean={wm2*100:+.3f}% week_diff_t={wt2:+.3f}")
print("PORTFOLIO terminal_median_p10_p90=NOT_RECOMPUTED_THIS_ITEM max_drawdown=NOT_RECOMPUTED_THIS_ITEM rolling_oos=NONE_zero_new_params_no_fitting")

# --- top5 days detail ---
print("\n=== top5 entry days ===")
bot_thresh=ev_net[bot_idx].max()
for t in top5_days:
    sel=ev_t==t; bsel=sel&is_bot; rsel=sel&~is_bot
    idx=ev_sym[sel]
    # all-mainboard stock-level fixed +10d (P ratio, clipped Rc), traded at t
    msel=np.where(main&traded[t])[0]
    mret10=P[t+10,msel]/P[t,msel]-1
    esel=np.where(elig[t])[0]; eret10=P[t+10,esel]/P[t,esel]-1
    ex=exit_idx[t,idx]
    print(f"DAY {days[t]} gate_prev_above={bool(above[t-1])} lvl_over_ma20_prev={(lvl[t-1]/ma20[t-1]-1)*100:+.2f}% "
          f"cand_n={int(sel.sum())} bot5_n={int(bsel.sum())} bot5_frac_of_cand={bsel.sum()/sel.sum()*100:.1f}% "
          f"cand_net_mean={ev_net[sel].mean()*100:+.3f}% cand_net_med={np.median(ev_net[sel])*100:+.3f}% cand_win={(ev_net[sel]>0).mean()*100:.1f}% "
          f"bot5_mean={ev_net[bsel].mean()*100:+.3f}% rest_n={int(rsel.sum())} rest_mean={(ev_net[rsel].mean()*100 if rsel.any() else float('nan')):+.3f}% rest_med={(np.median(ev_net[rsel])*100 if rsel.any() else float('nan')):+.3f}%")
    print(f"DAY {days[t]} ew10_gross={ew10[t]*100:+.3f}% cand_net_minus_ew={ (ev_net[sel].mean()-ew10[t])*100:+.3f}pp cand_gross_minus_ew={(ev_gross[sel].mean()-ew10[t])*100:+.3f}pp "
          f"exit_day_mode={days[int(pd.Series(ex).mode()[0])]} deferred_n={int((ex>t+10).sum())} exit_range={days[int(ex.min())]}..{days[int(ex.max())]}")
    print(f"DAY {days[t]} mainboard_stocks_n={len(msel)} stock10_mean={mret10.mean()*100:+.3f}% stock10_med={np.median(mret10)*100:+.3f}% stock10_p10={np.percentile(mret10,10)*100:+.3f}% "
          f"frac_stock10_below_bot_thresh={(mret10-0.005<=bot_thresh).mean()*100:.1f}% frac_stock10_lt_-10%={(mret10<-0.10).mean()*100:.1f}% frac_stock10_pos={(mret10>0).mean()*100:.1f}%")
    print(f"DAY {days[t]} elig_n={len(esel)} elig10_mean={eret10.mean()*100:+.3f}% elig10_med={np.median(eret10)*100:+.3f}% elig_frac_below_bot_thresh={(eret10-0.005<=bot_thresh).mean()*100:.1f}%")
    # composition: signal-day (t-1) features, cand vs bot vs elig
    s=t-1
    for nm,arr in (("price",Cf[s]),("r20",r20[s]),("off60",off60[s]),("amt20",amt20[s]),
                   ("pct_r20",pr[s]),("pct_off60",po[s]),("pct_amt20",pa[s])):
        print(f"COMP {days[t]} {nm} cand_med={np.nanmedian(arr[idx]):.4f} bot_med={np.nanmedian(arr[ev_sym[bsel]]):.4f} "
              f"rest_med={(np.nanmedian(arr[ev_sym[rsel]]) if rsel.any() else float('nan')):.4f} elig_med={np.nanmedian(arr[esel]):.4f}")
    print(f"COMP {days[t]} cand_prefix " + ",".join(f"{k}:{v}" for k,v in pd.Series([syms[i][-6:][:3] for i in idx]).value_counts().items()))

# pooled top5 vs rest-of-events, overlap
sel5=np.isin(ev_t,top5_days); b5=sel5&is_bot
print(f"\nPOOLED top5days cand_n={int(sel5.sum())} share_of_all_events={sel5.mean()*100:.2f}% bot5_n={int(b5.sum())} bot5_share={b5.sum()/k5*100:.1f}% "
      f"cand_net_mean={ev_net[sel5].mean()*100:+.3f}% cand_net_med={np.median(ev_net[sel5])*100:+.3f}% cand_win={(ev_net[sel5]>0).mean()*100:.1f}% "
      f"ew10_cand_weighted_mean={ev_ew[sel5].mean()*100:+.3f}% diff_pp={(ev_net[sel5].mean()-ev_ew[sel5].mean())*100:+.3f} "
      f"unique_cand_syms={len(np.unique(ev_sym[sel5]))} unique_bot_syms={len(np.unique(ev_sym[b5]))}")
rfin=(~sel5)&np.isfinite(ev_ew)
print(f"POOLED rest_events n={int((~sel5).sum())} net_mean={ev_net[~sel5].mean()*100:+.3f}% net_med={np.median(ev_net[~sel5])*100:+.3f}% win={(ev_net[~sel5]>0).mean()*100:.1f}% "
      f"ew10_mean_finite={ev_ew[rfin].mean()*100:+.3f}% diff_pp_finite={(ev_net[rfin].mean()-ev_ew[rfin].mean())*100:+.3f} bot5_n={int((~sel5&is_bot).sum())}")
afin=np.isfinite(ev_ew)
print(f"POOLED all_events n_finite={int(afin.sum())} ew10_mean={ev_ew[afin].mean()*100:+.3f}% diff_pp={(ev_net[afin].mean()-ev_ew[afin].mean())*100:+.3f}")
sets={days[t]:set(ev_sym[ev_t==t].tolist()) for t in top5_days}
ks=list(sets)
for i in range(len(ks)):
    for j in range(i+1,len(ks)):
        inter=len(sets[ks[i]]&sets[ks[j]]); union=len(sets[ks[i]]|sets[ks[j]])
        print(f"OVERLAP {ks[i]} vs {ks[j]} inter={inter} jaccard={inter/union:.3f}")
# how extreme are these EW10 among all gate-open entry days / all days
gate_days=np.where(gate_open_entry[:T-10])[0]
for t in top5_days:
    print(f"EW10_RANK {days[t]} ew10={ew10[t]*100:+.3f}% pct_among_gate_open_days={(ew10[gate_days]<ew10[t]).mean()*100:.1f} pct_among_all_days={(ew10[:T-10]<ew10[t]).mean()*100:.1f} gate_open_days={len(gate_days)}")
# candidate count context
cnt=pd.Series(ev_t).value_counts()
print(f"CANDCOUNT gate_open_entry_days_with_cand={len(cnt)} cand_per_day_mean={cnt.mean():.1f} med={cnt.median():.0f} p90={cnt.quantile(0.9):.0f} max={cnt.max()} max_day={days[int(cnt.idxmax())]}")
for t in top5_days:
    print(f"CANDCOUNT {days[t]} cand_n={int(cnt[t])} pct_among_cand_days={(cnt<cnt[t]).mean()*100:.1f}")
print("\nTRIALS 1 frozen rule; descriptive top5-day attribution (per-day cand/bot/EW/stock10/comp) + pooled/overlap/EW-rank; 0 new parameter sets, 0 filters derived")
print("NOTE EW10=fixed t close to t+10 close, daily-rebalanced main-board EW (main&traded&~bad, Rc |R|>25% clipped to 0) cumprod, gross no cost; candidate net includes 0.5% cost and deferred exits (sealed limit-down/suspended up to 60d) so diff mixes cost+deferral+selection; stock10/elig10 fixed +10 P-ratio gross; industry/market-cap fields absent in checked local npz/bs_aligned/meta -> unverified; overlapping events, top5 chosen ex post by bot5 count (selection on outcome, descriptive only); survivorship/delisted unverified. Paper only, no candidate.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
