#!/usr/bin/env python3
"""54: auction flat/small-low gap + panic day + cold pool triple cross.
Primary (predeclared): panic T (main-board, traded, non-ST, R<=-9.5%, |R|<=25%
count>=50, same as item12); cold D at T close (62: r20pct>0.6, amt20pct<=0.2,
off60pct<=0.2, elig main/traded/>=120d/price>=3/non-ST/no |R|>25% in 60d);
entry T+1 open only if auction gap open/prevclose-1 in [-2%,0] (daily open =
9:25 auction price proxy; auction volume/unmatched NOT in data -> unverified);
buy at open (gap known 9:25, T+1 executable), hold 10 trading days incl entry,
sell close, defer past sealed limit-down/non-traded (max+10). No market gate
(gate variant tested). Basket equal weight; terminal = sequential
non-overlapping full-capital events (item12 method), cash otherwise.
Baselines: panic+cold no-gap (item12 B h10 must reproduce 2.3411 @0.5%);
cold+gap daily is item13 (close-entry 2.807) - different engine, cited only.
Data: ~/workspace/18w-work v2 panel. Paper only, no orders.
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
W=os.path.expanduser("~/workspace/18w-work"); OUT=os.path.dirname(os.path.abspath(__file__))
COSTS=(0.0025,0.005,0.01)
d=np.load(f"{W}/data/cache_full5_v2.npz"); O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz"); ISST=bs["isST"].astype(bool)
assert list(bs["days"])==days and list(bs["syms"])==syms
T,N=C.shape
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"): hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
r20p,amtp,offp=pct(r20),pct(amt20),pct(off60)
cold=elig&(r20p>0.6)&(amtp<=0.2)&(offp<=0.2)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); above=lvl>pd.Series(lvl).rolling(20).mean().values
GAP=np.full_like(C,np.nan)
with np.errstate(all="ignore"):
    GAP[1:]=np.where(np.isfinite(O[1:])&(O[1:]>0)&(Cf[:-1]>0),O[1:]/Cf[:-1]-1,np.nan)
nDN=(main&traded&~ISST&(R<=-0.095)&~bad).sum(1)
s=days.index(next(x for x in days if x>="2021-01-04")); e=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"PANEL {T}x{N} {days[0]}..{days[-1]} window {days[s]}..{days[e]}")
print("AUCTION-DATA gap=daily open/prevclose (9:25 auction price proxy), candidate coverage computed below; auction volume/unmatched/5min: NOT in panel, unverified (item03 pilot 73 stocks only)")

def episodes_of(ts):
    eps,last=[],-10**9
    for t in ts:
        if t-last>10: eps.append(t)
        last=t
    return eps

def event(t,hold,band=(-0.02,0.0),entry_lag=1,entry_close=False,gate=False,pool="cold"):
    """band None=no gap filter; band=('comp',lo,hi)=complement. Returns dict/None."""
    en=t+entry_lag
    if en+hold-1>=T: return None
    if gate and not above[en]: return dict(n=0,gross=np.nan,entry=days[en],exit_idx=en,idx=[],gaps=[])
    base=np.where(cold[t] if pool=="cold" else elig[t])[0]
    keep,rets,exits,gaps=[],[],[],[]
    for i in base:
        if not traded[en,i] or not np.isfinite(O[en,i]) or O[en,i]<=0: continue
        if not entry_close and O[en,i]>=Cf[en-1,i]*1.095: continue
        g=GAP[en,i]
        if band is not None:
            if not np.isfinite(g): continue
            if band[0]=="comp":
                if band[1]<=g<=band[2]: continue
            elif not (band[0]<=g<=band[1]): continue
        ep=Cf[en,i] if entry_close else O[en,i]
        x=en+hold-1
        while x<min(en+hold+10,T-1) and (not traded[x,i] or dnS[x,i]): x+=1
        keep.append(int(i)); rets.append(float(Cf[x,i]/ep-1)); exits.append(int(x)); gaps.append(float(g))
    if not keep: return dict(n=0,gross=np.nan,entry=days[en],exit_idx=en,idx=[],gaps=[])
    return dict(n=len(keep),gross=float(np.mean(rets)),median_stock=float(np.median(rets)),
                win_stock=float(np.mean(np.array(rets)>0)),entry=days[en],
                exit=days[int(np.median(exits))],exit_idx=int(np.max(exits)),
                idx=keep,rets=rets,exits=exits,gaps=gaps,entry_t=en)

def run_cfg(ts,hold,**kw):
    eps=set(episodes_of(ts)); rows=[]
    for t in ts:
        r=event(t,hold,**kw)
        rows.append(dict(signal=days[t],t=int(t),episode=t in eps,nDN=int(nDN[t]),
            n=0 if r is None else r["n"],gross=np.nan if r is None else r["gross"],
            entry="" if r is None or "entry" not in r else r["entry"],
            exit="" if r is None or "exit" not in r else r.get("exit",""),
            exit_idx=-1 if r is None else r["exit_idx"],
            gap_mean=np.nan if r is None or not r.get("gaps") else float(np.mean(r["gaps"]))))
    return pd.DataFrame(rows)

def tstat(x):
    x=np.array([v for v in x if np.isfinite(v)],float)
    if len(x)<3: return dict(n=len(x),mean=None if not len(x) else round(float(x.mean()),4),t=None,p=None)
    tt,pp=stats.ttest_1samp(x,0)
    return dict(n=len(x),mean=round(float(x.mean()),4),median=round(float(np.median(x)),4),
        p10=round(float(np.percentile(x,10)),4),p90=round(float(np.percentile(x,90)),4),
        win=round(float((x>0).mean()),3),t=round(float(tt),2),p=round(float(pp),4))

def sequential(df,cost,t_lo=None,t_hi=None,lag=1):
    sub=df.dropna(subset=["gross"]).sort_values("t")
    if t_lo is not None: sub=sub[sub.t>=t_lo]
    if t_hi is not None: sub=sub[sub.t<=t_hi]
    cap,free,taken=1.0,-1,[]
    for _,r in sub.iterrows():
        if int(r.t)+lag<=free: continue
        net=r.gross-cost; cap*=1+net; free=int(r.exit_idx)
        taken.append((r.signal,r.entry,r.exit,int(r.n),float(r.gross),float(net),cap))
    return cap,taken

def summarize(df,lag=1):
    ep=df[df.episode]; out=dict(basket_n_median=float(df.n.median()),basket_n_mean=round(float(df.n.mean()),3),
        empty=int((df.n==0).sum()),n_events=len(df),episode_gross=tstat(ep.gross),all_gross=tstat(df.gross),costs={})
    for c in COSTS:
        cap,taken=sequential(df,c,lag=lag)
        cap1,_=sequential(df,c,t_hi=days.index("2023-12-29"),lag=lag)
        cap2,_=sequential(df,c,t_lo=days.index("2024-01-02"),lag=lag)
        caps=np.array([1.0]+[x[6] for x in taken]); pk=np.maximum.accumulate(caps)
        out["costs"][str(c)]=dict(terminal=round(float(cap),4),n_seq=len(taken),
            mdd_event_steps=round(float((caps/pk-1).min()),4) if taken else None,
            seg_2021_23=round(float(cap1),4),seg_2024_26=round(float(cap2),4),
            episode_net=tstat(ep.gross-c))
    yr={}
    for y in range(2021,2027):
        lo=days.index(next(x for x in days if x>=f"{y}-01-01")); hi=max(i for i,x in enumerate(days) if x<=f"{y}-12-31")
        cap_y,tk=sequential(df,0.005,lo,hi,lag=lag); sub_y=df[df.signal.str[:4]==str(y)]
        yr[str(y)]=dict(n_panic=int(len(sub_y)),n_seq=len(tk),terminal_05=round(float(cap_y),4),
            nonempty=int((sub_y.n>0).sum()))
    out["yearly_05"]=yr
    bes=None
    for c_ in np.arange(0,0.0501,0.0005):
        if sequential(df,float(c_),lag=lag)[0]<=1.0: bes=round(float(c_),4); break
    out["breakeven_seq_scan"]=bes; out["breakeven_episode_mean"]=out["episode_gross"]["mean"]
    _,taken=sequential(df,0.005,lag=lag)
    if taken:
        logs=np.array([np.log1p(x[5]) for x in taken]); order=np.argsort(logs)[::-1]; tot=logs.sum()
        out["concentration"]=dict(top3=[taken[i][0] for i in order[:3]],
            top3_share_log=round(float(logs[order[:3]].sum()/tot),4) if tot>0 else None,
            terminal_drop_top3=round(float(np.exp(tot-logs[order[:3]].sum())),4),
            worst=dict(signal=taken[int(np.argmin(logs))][0],net=round(float(taken[int(np.argmin(logs))][5]),4)),
            best=dict(signal=taken[int(np.argmax(logs))][0],net=round(float(taken[int(np.argmax(logs))][5]),4)))
    return out

panic=[t for t in range(s,e) if nDN[t]>=50]; eps=episodes_of(panic)
print(f"PANIC days>=50: {len(panic)} episodes(gap>10): {len(eps)} by_year={pd.Series([days[t][:4] for t in panic]).value_counts().sort_index().to_dict()}")
# funnel primary
f=dict(panic_days=len(panic),episodes=len(eps))
cold_n=[]; gap_n=[]; gap_fin=0; cold_tot=0
for t in panic:
    idx=np.where(cold[t])[0]; cold_n.append(len(idx)); cold_tot+=len(idx)
    en=t+1; g=GAP[en,idx]; gap_fin+=int(np.isfinite(g).sum())
    gap_n.append(int(((g>=-0.02)&(g<=0)&traded[en,idx]&(O[en,idx]<Cf[t,idx]*1.095)).sum()))
f.update(cold_cand_total=int(cold_tot),cold_per_panic_med=float(np.median(cold_n)),
  cold_empty_days=int(sum(1 for x in cold_n if x==0)),gap_finite_share=round(gap_fin/max(cold_tot,1),4),
  triple_cand_total=int(sum(gap_n)),triple_per_panic_med=float(np.median(gap_n)),
  triple_empty_days=int(sum(1 for x in gap_n if x==0)),
  triple_nonempty_days=int(sum(1 for x in gap_n if x>0)),
  gate_above_entry_days=int(sum(1 for t in panic if above[t+1])))
print(f"FUNNEL {f}")

RES=dict(funnel=f,configs={}); trials=0
def add(name,df,lag=1):
    global trials; trials+=1
    sm=summarize(df,lag=lag); RES["configs"][name]=sm
    print(f"CFG {name}: basket_med={sm['basket_n_median']} empty={sm['empty']}/{sm['n_events']} "
          f"ep_gross={sm['episode_gross']} seq025={sm['costs']['0.0025']['terminal']} "
          f"seq05={sm['costs']['0.005']['terminal']} n_seq={sm['costs']['0.005']['n_seq']} "
          f"seq10={sm['costs']['0.01']['terminal']} seg05={sm['costs']['0.005']['seg_2021_23']}/{sm['costs']['0.005']['seg_2024_26']} "
          f"mdd_ev={sm['costs']['0.005']['mdd_event_steps']} be_seq={sm['breakeven_seq_scan']}")
    return df

# baseline alignment: panic+cold no gap
base10=add("BASE_panic_cold_nogap_h10",run_cfg(panic,10,band=None))
base5=add("BASE_panic_cold_nogap_h5",run_cfg(panic,5,band=None))
print(f"ALIGN item12 B h10 seq05 expected 2.3411 got {RES['configs']['BASE_panic_cold_nogap_h10']['costs']['0.005']['terminal']}; B h5 expected 1.1837 got {RES['configs']['BASE_panic_cold_nogap_h5']['costs']['0.005']['terminal']}")
# primary + holds
prim={}
for h in (3,5,10,20):
    prim[h]=add(f"PRIMARY_triple_gap[-2,0]_h{h}",run_cfg(panic,h,band=(-0.02,0.0)))
# gap bands at h10/h5
for nm,bd in [("[-1,0]",(-0.01,0.0)),("[-3,0]",(-0.03,0.0)),("[-2,+1]",(-0.02,0.01)),
              ("comp_outside[-2,0]",("comp",-0.02,0.0)),("highopen(0,10]",(0.000001,0.10)),
              ("deeplow[-10,-2)",(-0.10,-0.020001))]:
    add(f"triple_gap{nm}_h10",run_cfg(panic,10,band=bd))
    add(f"triple_gap{nm}_h5",run_cfg(panic,5,band=bd))
# panic thresholds primary band
for thr in (30,40,60,80):
    ts=[t for t in range(s,e) if nDN[t]>=thr]
    print(f"THR {thr}: panic_days={len(ts)} episodes={len(episodes_of(ts))}")
    add(f"triple_thr{thr}_h10",run_cfg(ts,10,band=(-0.02,0.0)))
    add(f"triple_thr{thr}_h5",run_cfg(ts,5,band=(-0.02,0.0)))
# variants
add("triple_gate_h10",run_cfg(panic,10,band=(-0.02,0.0),gate=True))
add("triple_entry_close_h10",run_cfg(panic,10,band=(-0.02,0.0),entry_close=True))
add("triple_entry_T2open_h10",run_cfg(panic,10,band=(-0.02,0.0),entry_lag=2),lag=2)
add("panic_elig_gap[-2,0]_h10_nocold",run_cfg(panic,10,band=(-0.02,0.0),pool="elig"))
# paired episode diffs primary h10/h5 vs base, vs complement
def paired(a,b):
    j=pd.concat([a.set_index("t").gross,b.set_index("t").gross],axis=1,join="inner").dropna()
    return tstat((j.iloc[:,0]-j.iloc[:,1]).values)
comp10=run_cfg(panic,10,band=("comp",-0.02,0.0))
for h,base in ((10,base10),(5,base5)):
    p=prim[h][prim[h].episode]; bb=base[base.episode]
    print(f"PAIRED episode triple-base h{h}: {paired(p,bb)}")
    RES[f"paired_triple_minus_base_h{h}"]=paired(p,bb)
print(f"PAIRED episode triple-complement h10: {paired(prim[10][prim[10].episode],comp10[comp10.episode])}")
RES["paired_triple_minus_comp_h10"]=paired(prim[10][prim[10].episode],comp10[comp10.episode])
# stock-level gap buckets within panic+cold (descriptive, clustered - no t)
rows=[]
for t in panic:
    for i in np.where(cold[t])[0]:
        en=t+1
        if not traded[en,i] or not np.isfinite(O[en,i]) or O[en,i]<=0 or O[en,i]>=Cf[t,i]*1.095: continue
        x=min(en+9,T-1)
        while x<min(en+20,T-1) and (not traded[x,i] or dnS[x,i]): x+=1
        rows.append((days[t],syms[i],float(GAP[en,i]),float(Cf[x,i]/O[en,i]-1)))
st=pd.DataFrame(rows,columns=["signal","sym","gap","fwd10_gross"]); st.to_csv(f"{OUT}/stock_trades.csv",index=False)
def bucket(g):
    return "<-5%" if g<-0.05 else "-5~-2%" if g<-0.02 else "-2~0%[FILTER]" if g<=0 else "0~2%" if g<=0.02 else ">2%"
st["bucket"]=st.gap.map(bucket)
bk=st.groupby("bucket").fwd10_gross.agg(["count","mean","median",lambda x:(x>0).mean()]).round(4)
print(f"STOCK-LEVEL panic+cold cand n={len(st)} (clustered by {st.signal.nunique()} panic days, descriptive only)\n{bk.to_string()}")
RES["stock_buckets"]={k:dict(n=int(v["count"]),mean=float(v["mean"]),median=float(v["median"])) for k,v in bk.iterrows()}
# controls: bench + nonpanic same triple + random-day
lv=np.cumprod(1+mret[s+1:e+1]); pk=np.maximum.accumulate(lv)
bench=dict(fin=round(float(lv[-1]),4),mdd=round(float((lv/pk-1).min()),4))
print(f"BENCH main-EW fin={bench['fin']} mdd={bench['mdd']}"); RES["bench"]=bench
nonpanic=[t for t in range(s,e-21) if nDN[t]<50]
ctrl=run_cfg(nonpanic,10,band=(-0.02,0.0))
cv=ctrl.gross.dropna().values; ep_mean=float(prim[10][prim[10].episode].gross.mean())
rng=np.random.default_rng(0); draws=np.array([rng.choice(cv,size=int(prim[10][prim[10].episode].gross.notna().sum()),replace=False).mean() for _ in range(1000)])
ctrl_res=dict(n_nonpanic_days=len(ctrl),nonempty=int(ctrl.gross.notna().sum()),mean_gross=round(float(cv.mean()),4),
  median_gross=round(float(np.median(cv)),4),panic_episode_mean=round(ep_mean,4),
  frac_random_ge_panic=round(float((draws>=ep_mean).mean()),4),
  random_p5=round(float(np.percentile(draws,5)),4),random_p95=round(float(np.percentile(draws,95)),4))
print(f"CONTROL nonpanic triple h10: {ctrl_res}"); RES["control_nonpanic"]=ctrl_res
# random-stock control: same panic entry days, random elig+gap stocks, basket size = triple n (min1), 200 draws episode-mean
rng=np.random.default_rng(1); ep_ts=[t for t in eps]; rand_means=[]
for _ in range(200):
    vals=[]
    for t in ep_ts:
        en=t+1; pool=np.where(elig[t]&traded[en]&(GAP[en]>=-0.02)&(GAP[en]<=0)&(O[en]<Cf[t]*1.095))[0]
        n_t=int(prim[10].set_index("t").loc[t,"n"]) if t in set(prim[10].t) else 0
        if len(pool)==0 or n_t==0: continue
        pick=rng.choice(pool,size=min(n_t,len(pool)),replace=False); rr=[]
        for i in pick:
            x=min(en+9,T-1)
            while x<min(en+20,T-1) and (not traded[x,i] or dnS[x,i]): x+=1
            rr.append(Cf[x,i]/O[en,i]-1)
        vals.append(np.mean(rr))
    rand_means.append(np.mean(vals))
rand_means=np.array(rand_means)
rs=dict(draws=200,mean=round(float(rand_means.mean()),4),p5=round(float(np.percentile(rand_means,5)),4),
  p95=round(float(np.percentile(rand_means,95)),4),frac_ge_panic_ep_mean=round(float((rand_means>=ep_mean).mean()),4))
print(f"CONTROL random-stock same-days/gap/size h10 episode-mean: {rs}"); RES["control_random_stock"]=rs
# weekly t primary h10/h5 vs bench (exit-day jump curve, item12 method)
def weekly_t(df,cost=0.005):
    cap,taken=sequential(df,cost); curve=np.ones(e-s+1); cur=1.0; jumps={}
    for sig,en,ex,n_,g,net,ca in taken:
        xi=days.index(ex); jumps[xi]=jumps.get(xi,1.0)*(1+net)
    for t in range(s,e+1):
        if t in jumps: cur*=jumps[t]
        curve[t-s]=cur
    lr=np.diff(np.log(np.maximum(curve,1e-12))); br=mret[s+1:e+1]; wk={}
    for i,dd in enumerate(days[s+1:e+1]):
        k=dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(k,[0.0,0.0]); wk[k][0]+=lr[i]; wk[k][1]+=br[i]
    keys=sorted(wk); a=np.array([wk[k][0] for k in keys]); b=np.array([wk[k][1] for k in keys])
    tt,pp=stats.ttest_rel(a,b); t0,p0=stats.ttest_1samp(a,0)
    return dict(n_weeks=len(keys),mean_wk=round(float(a.mean()),5),t_vs_zero=round(float(t0),2),
      mean_wk_excess=round(float(np.mean(a-b)),5),t_vs_bench=round(float(tt),2),p_vs_bench=round(float(pp),4),terminal=round(float(cap),4))
for h in (5,10):
    wt=weekly_t(prim[h]); print(f"WEEKLY-T primary h{h} 0.5%: {wt}"); RES[f"weekly_t_h{h}"]=wt
# daily MTM mdd primary h10/h5
def daily_mtm(df,hold,cost=0.005):
    sub=df.dropna(subset=["gross"]).sort_values("t"); taken_t,free=[],-1
    for _,r in sub.iterrows():
        if int(r.t)+1<=free: continue
        free=int(r.exit_idx); taken_t.append(int(r.t))
    curve=np.ones(e-s+1); cap_before=1.0; last=s
    for t in taken_t:
        r=event(t,hold,band=(-0.02,0.0)); en=t+1; idx=np.array(r["idx"]); exits=np.array(r["exits"])
        curve[last-s:en-s]=cap_before
        for tt in range(en,min(r["exit_idx"],e)+1):
            curve[tt-s]=cap_before*float(np.mean(Cf[np.minimum(tt,exits),idx]/O[en,idx]))
        cap_before*=1+r["gross"]-cost; last=min(r["exit_idx"],e)+1
    curve[last-s:]=cap_before
    pk=np.maximum.accumulate(curve); dd=curve/pk-1
    underwater=dd<-1e-9; longest=cur=0
    for u in underwater: cur=cur+1 if u else 0; longest=max(longest,cur)
    return dict(terminal=round(float(curve[-1]),4),mdd_daily=round(float(dd.min()),4),longest_underwater_days=int(longest))
for h in (5,10):
    dm=daily_mtm(prim[h],h); print(f"DAILY-MTM primary h{h} 0.5%: {dm}"); RES[f"daily_mtm_h{h}"]=dm
# rolling OOS: choose among 6 bands+none at h10 by prior-3y episode net mean, test next year
BANDS={"none":None,"[-1,0]":(-0.01,0.0),"[-2,0]":(-0.02,0.0),"[-3,0]":(-0.03,0.0),"[-2,+1]":(-0.02,0.01)}
roll={}; cum_roll=cum_fixed=1.0
for ty in (2024,2025,2026):
    tr=[t for t in panic if ty-3<=int(days[t][:4])<=ty-1]; te=[t for t in panic if int(days[t][:4])==ty]
    scores={}
    for nm,bd in BANDS.items():
        dftr=run_cfg(tr,10,band=bd); scores[nm]=round(float((dftr[dftr.episode].gross-0.005).mean()),4) if dftr[dftr.episode].gross.notna().any() else None
    pick=max([k for k,v in scores.items() if v is not None],key=lambda k:scores[k])
    cap_pick,_=sequential(run_cfg(te,10,band=BANDS[pick]),0.005)
    cap_fix,_=sequential(run_cfg(te,10,band=(-0.02,0.0)),0.005)
    cum_roll*=cap_pick; cum_fixed*=cap_fix
    roll[str(ty)]=dict(train_scores=scores,pick=pick,test_terminal=round(float(cap_pick),4),fixed_terminal=round(float(cap_fix),4),n_test_panic=len(te))
    print(f"ROLLING {ty}: train={scores} pick={pick} test={cap_pick:.4f} fixed[-2,0]={cap_fix:.4f}")
roll["cum_roll"]=round(float(cum_roll),4); roll["cum_fixed"]=round(float(cum_fixed),4)
print(f"ROLLING cum roll={roll['cum_roll']} fixed={roll['cum_fixed']}"); RES["rolling"]=roll
prim[10].to_csv(f"{OUT}/events_primary_h10.csv",index=False)
prim[5].to_csv(f"{OUT}/events_primary_h5.csv",index=False)
RES["trial_count"]=trials
print(f"TRIALS configs={trials} (each x3 costs reported, not selected) + rolling band choices 3y x5 bands + controls 1000/200 draws (not selection); historical project ~15000, t uncorrected")
json.dump(RES,open(f"{OUT}/results.json","w"),ensure_ascii=False,indent=1,default=str)
print("DONE")
