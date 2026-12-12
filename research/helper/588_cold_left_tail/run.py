"""588 cold left-tail audit, descriptive only. Event construction verbatim from 582 (551/577/579, zero new params): 9y panel elig/mask, gate above[s], s=t-1, buy t close (skip sealed limit-up/suspended), sell +10d close (defer sealed limit-down/suspended up to 60d/panel end), gate-open events only, net=gross-0.5%. Left tail: per-window k=round(frac*n) worst events (1%/5%, same rounding as 582); share dual: bot_sum/net_sum (582-symmetric, meaningless if net sum near 0/negative) and bot_sum/neg_sum (neg_sum=sum of all negative-net events). Ex-worst-5%: rest mean/win/weekly-t; weekly-t = entry ISO-week means, t=mean/(std/sqrt(n_weeks)), recomputed after removal. Eras 2018-20/2021-23/2024-26 plus full/2021-26/yearly. Full-period worst-event era/year composition for drawdown-source description. Paper only."""
import os, hashlib, time
import numpy as np, pandas as pd
from scipy import stats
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

def seg_bounds(a,b):
    return di[next(x for x in days if x>=a)], max(i for i,x in enumerate(days) if x<=b)
ev_t=[]; ev_net=[]
for t in range(1,T-1):
    if gate_open_entry[t] and len(ev_cold[t]):
        ev_t.extend([t]*len(ev_cold[t])); ev_net.extend((ev_cold[t]-0.005).tolist())
ev_t=np.array(ev_t); ev_net=np.array(ev_net)
years=np.array([int(days[t][:4]) for t in ev_t])
import datetime as _dt
wk_key=np.array([f"{_dt.date.fromisoformat(days[t]).isocalendar()[0]}-{_dt.date.fromisoformat(days[t]).isocalendar()[1]:02d}" for t in ev_t])
def weekly_t(net, keys):
    df=pd.DataFrame({"k":keys,"v":net}).groupby("k")["v"].mean()
    if len(df)<3: return len(df), np.nan, np.nan
    m=df.mean(); sd=df.std(ddof=1)
    return len(df), m, (m/(sd/np.sqrt(len(df))) if sd>0 else np.nan)
def audit(lab, sel):
    net=ev_net[sel]; keys=wk_key[sel]; n=len(net)
    srt=np.sort(net); tot=net.sum(); neg=net[net<0].sum()
    p1,p5,p10=np.percentile(net,(1,5,10))
    nw,wm,wt=weekly_t(net,keys)
    print(f"LEFT {lab} n={n} net_mean={net.mean()*100:+.3f}% net_med={np.median(net)*100:+.3f}% "
          f"win={(net>0).mean()*100:.1f}% std={net.std(ddof=1)*100:.2f}% min={net.min()*100:+.2f}% "
          f"p1={p1*100:+.3f}% p5={p5*100:+.3f}% p10={p10*100:+.3f}% net_sum={tot:.4f} neg_sum={neg:.4f} "
          f"neg_frac={(net<0).mean()*100:.1f}% hit<-10%={(net<-0.10).mean()*100:.2f}% hit<-20%={(net<-0.20).mean()*100:.2f}%")
    print(f"WEEKT {lab} weeks={nw} week_mean={wm*100:+.3f}% week_t={wt:+.3f}")
    for frac in (0.01,0.05):
        k=max(1,int(round(frac*n))); bot=srt[:k]; rest=srt[k:]
        print(f"BOT{int(frac*100)} {lab} k={k} bot_mean(ES)={bot.mean()*100:+.3f}% bot_max={bot.max()*100:+.3f}% "
              f"bot_min={bot.min()*100:+.3f}% bot_sum={bot.sum():.4f} "
              f"share_of_net_sum={bot.sum()/tot if tot!=0 else np.nan:.4f} "
              f"share_of_neg_sum={bot.sum()/neg if neg!=0 else np.nan:.4f} "
              f"drag_on_mean_pp={bot.sum()/n*100:+.3f} rest_mean={rest.mean()*100:+.3f}%")
    k5=max(1,int(round(0.05*n)))
    order=np.argsort(net); keep=np.ones(n,bool); keep[order[:k5]]=False
    rnet=net[keep]; nw2,wm2,wt2=weekly_t(rnet,keys[keep])
    print(f"EXBOT5 {lab} k_removed={k5} n_rest={len(rnet)} rest_mean={rnet.mean()*100:+.3f}% "
          f"rest_med={np.median(rnet)*100:+.3f}% rest_win={(rnet>0).mean()*100:.1f}% "
          f"rest_std={rnet.std(ddof=1)*100:.2f}% weeks={nw2} week_mean={wm2*100:+.3f}% week_t={wt2:+.3f} "
          f"mean_lift_pp={(rnet.mean()-net.mean())*100:+.3f}")
ERAS=(("2018-26","2018-01-02","2026-12-31"),("2018-20","2018-01-02","2020-12-31"),
      ("2021-23","2021-01-01","2023-12-31"),("2024-26","2024-01-01","2026-12-31"),
      ("2021-26","2021-01-01","2026-12-31"))
print("\n=== left-tail audit: full+3eras+2021-26 ===")
for lab,a,b in ERAS:
    s0,e0=seg_bounds(a,b)
    audit(lab,(ev_t>=s0)&(ev_t<=e0))
print("\n=== yearly ===")
for y in range(2018,2027):
    sel=years==y
    if sel.sum(): audit(str(y),sel)
print("\n=== full-period worst5%/1% composition ===")
for frac in (0.05,0.01):
    k=max(1,int(round(frac*len(ev_net))))
    idx=np.argsort(ev_net)[:k]
    print(f"COMPOSE bot{int(frac*100)}% k={k} bot_mean={ev_net[idx].mean()*100:+.3f}% bot_max={ev_net[idx].max()*100:+.3f}%")
    for lab,a,b in ERAS[1:4]:
        s0,e0=seg_bounds(a,b); m=(ev_t[idx]>=s0)&(ev_t[idx]<=e0)
        base=((ev_t>=s0)&(ev_t<=e0)).mean()
        print(f"COMPOSE bot{int(frac*100)}% era {lab} count={int(m.sum())} share_of_bot={m.mean()*100:.1f}% era_share_of_all_events={base*100:.1f}% bot_mean_in_era={(ev_net[idx][m].mean()*100 if m.any() else float('nan')):+.3f}%")
    for y in range(2018,2027):
        m=years[idx]==y
        if m.sum(): print(f"COMPOSE bot{int(frac*100)}% year {y} count={int(m.sum())} share_of_bot={m.mean()*100:.1f}%")
    u,c=np.unique(ev_t[idx],return_counts=True)
    print(f"COMPOSE bot{int(frac*100)}% entry_days_with_bot={len(u)} max_bot_same_entry_day={c.max()} top5_entry_days="+
          ",".join(f"{days[u[i]]}:{c[i]}" for i in np.argsort(-c)[:5]))
print("\nREF582 (task-given) n=7923 p5=-13.831% bot5_mean=-18.264% top5_share=12.6125 rest95_mean=-1.275%")
print("TRIALS 1 frozen rule; descriptive left-tail 1%/5% x (full+3 eras+2021-26+9 years) + ex-bot5 mean/win/weekly-t; 0 new parameter sets, 0 filters derived")
print("NOTE event n=stock-days overlapping (10d holds), pooled-event not portfolio; weekly-t uses entry ISO-week means of overlapping events (autocorrelation not adjusted, descriptive only); share_of_net_sum unstable when net sum near 0/negative, share_of_neg_sum is the concentration measure; ex-bot5 is ex-post truncation, NOT an executable rule (worst events unknowable ex ante); net=gross-0.5% flat, extra slippage unverified; 2018 warmup-truncated, 2026 partial; survivorship/delisted unverified. Paper only, no candidate.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
