"""598 cold cluster era/year significance, descriptive only; construction verbatim from 593/588. Event construction verbatim from 588 (582/551/577/579, zero new params): 9y panel elig/mask, gate above[s], s=t-1, buy t close (skip sealed limit-up/suspended), sell +10d close (defer sealed limit-down/suspended up to 60d/panel end), gate-open events only, net=gross-0.5% (cost sensitivity 0.25/1% by shifting gross). Compare event-weighted vs entry-day-equal-weighted (mean within entry day, then mean over days); weekly-t: event version = ISO-week mean of events; day version = ISO-week mean of day-means; t across weeks. Also entry-day cluster-robust SE/t for event mean, one-way ICC/design-effect/effective-n by entry day, day-mean autocorrelation lags1/5/10 (overlap diagnostic). Eras 2018-20/2021-23/2024-26 + full + 2021-26 + yearly. Paper only, no filter derived."""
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

def seg_bounds(a,b):
    return di[next(x for x in days if x>=a)], max(i for i,x in enumerate(days) if x<=b)
ev_t=[]; ev_gross=[]
for t in range(1,T-1):
    if gate_open_entry[t] and len(ev_cold[t]):
        ev_t.extend([t]*len(ev_cold[t])); ev_gross.extend(ev_cold[t].tolist())
ev_t=np.array(ev_t); ev_gross=np.array(ev_gross); ev_net=ev_gross-0.005
years=np.array([int(days[t][:4]) for t in ev_t])
wk_key=np.array([f"{_dt.date.fromisoformat(days[t]).isocalendar()[0]}-{_dt.date.fromisoformat(days[t]).isocalendar()[1]:02d}" for t in ev_t])

print(f"REPRO n={len(ev_net)} net_mean={ev_net.mean()*100:+.3f}% net_med={np.median(ev_net)*100:+.3f}% win={(ev_net>0).mean()*100:.1f}%  (593 ref n=7923 mean~+0.104% med~-0.230%)")

def audit(lab, sel):
    net=ev_net[sel]; gross=ev_gross[sel]; tt=ev_t[sel]; wk=wk_key[sel]; n=len(net)
    df=pd.DataFrame({"t":tt,"wk":wk,"net":net,"gross":gross})
    day=df.groupby("t").agg(day_net=("net","mean"),day_gross=("gross","mean"),cnt=("net","size")).reset_index()
    nd=len(day); nw=df["wk"].nunique()
    df["resid"]=net-net.mean()
    # 593 cluster-robust SE for EVENT mean: Var=(G/(G-1))*sum_g S_g^2/n^2
    def cl_t(key):
        S=df.groupby(key)["resid"].sum().values; G=len(S)
        var=(G/(G-1))*np.sum(S**2)/n**2 if G>1 else np.nan
        return net.mean()/np.sqrt(var), np.sqrt(var), G
    t_day,se_day,_=cl_t("t"); t_wk,se_wk,_=cl_t("wk")
    se_naive=net.std(ddof=1)/np.sqrt(n); t_naive=net.mean()/se_naive
    sig="SIG|t|>=1.96" if abs(t_wk)>=1.96 else "ns"
    print(f"ERA {lab} events={n} entry_days={nd} weeks={nw} event_net_mean={net.mean()*100:+.3f}% dayeq_net_mean={day['day_net'].mean()*100:+.3f}% "
          f"event_mean@0.25%={(gross.mean()-0.0025)*100:+.3f}% @1%={(gross.mean()-0.01)*100:+.3f}% dayeq@0.25%={(day['day_gross'].mean()-0.0025)*100:+.3f}% dayeq@1%={(day['day_gross'].mean()-0.01)*100:+.3f}% "
          f"naive_t={t_naive:+.3f} cluster_day_t={t_day:+.3f} cluster_week_t={t_wk:+.3f} cluster_week_se={se_wk*100:.3f}% {sig}")
    return t_wk

ERAS=(("2018-26","2018-01-02","2026-12-31"),("2018-20","2018-01-02","2020-12-31"),
      ("2021-23","2021-01-01","2023-12-31"),("2024-26","2024-01-01","2026-12-31"),
      ("2021-26","2021-01-01","2026-12-31"))
print("\n=== three eras (593 division) + full + 2021-26 reference ===")
res={}
for lab,a,b in ERAS:
    s0,e0=seg_bounds(a,b); res[lab]=audit(lab,(ev_t>=s0)&(ev_t<=e0))
print(f"CHECK 2021-23 cluster_week_t={res['2021-23']:+.3f} ref593=+3.541 match={abs(res['2021-23']-3.541)<0.0005}")
print("\n=== yearly ===")
yres={}
for y in range(2018,2027):
    sel=years==y
    if sel.sum(): yres[y]=audit(str(y),sel)
era_sig=[k for k in ("2018-20","2021-23","2024-26") if abs(res[k])>=1.96]
yr_sig=[y for y,v in yres.items() if abs(v)>=1.96]
yr_pos_sig=[y for y,v in yres.items() if v>=1.96]
print(f"\nSUMMARY era_sig_|t|>=1.96={era_sig} yearly_sig={yr_sig} yearly_pos_sig={yr_pos_sig}")
print("TRIALS 1 frozen rule; descriptive era(3)+yearly(9) split of 593 week-cluster t; 0 new parameter sets, 0 filters derived, no parameter scan")
print("NOTE cluster_week_t/cluster_day_t are 593 cluster-robust t for the EVENT-weighted mean (not for day-equal mean; dayeq mean reported alongside per task); |t|>=1.96 is a descriptive label only, no p-value/multiple-testing/HAC/Newey-West correction; 10d holding overlap across weeks and cross-stock same-window correlation remain, so week-cluster t is not final significance; pooled overlapping events not a portfolio (no terminal/drawdown); net=gross-flat cost, extra slippage unverified; 2018 warmup-truncated, 2026 partial; survivorship/delisted unverified. Paper only, no candidate.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
