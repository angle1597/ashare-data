"""637 float-mcap quintiles of gate-open cold events (626 panel caliber). Paper only."""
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

# ---- 637 appended: float-market-cap quintiles of gate-open cold events ----
# Panel/elig/mask/gate/cand_cold/exit_idx verbatim from 626 (619 caliber).
# Float mcap = raw close Cf[s] * liqaShare, liqaShare from fin_bs.csv.gz, latest
# pubDate <= signal day s (point-in-time by publication date, NOT statDate).
# Quintile = within-day percentile among elig[s] with valid mcap>0 (Q1 smallest).
# Event return gross=P[exit]/P[t]-1 (t entry close, exit t+10 deferred, 626 caliber).
FIN=f"{W}/data/fin_bs.csv.gz"
print(f"MANIFEST {FIN} sha256={hashlib.sha256(open(FIN,'rb').read()).hexdigest()} bytes={os.path.getsize(FIN)}",flush=True)
fin=pd.read_csv(FIN,usecols=["code","pubDate","liqaShare"])
fin=fin.dropna(subset=["liqaShare"]); fin=fin[fin.liqaShare>0]
fin["pubDate"]=fin.pubDate.astype(str).str[:10]
print(f"FIN rows={len(fin)} codes={fin.code.nunique()} pubDate {fin.pubDate.min()}..{fin.pubDate.max()}")
sym2j={s:j for j,s in enumerate(syms)}
day_arr=np.array(days)
day_ord=np.array([_dt.date.fromisoformat(x).toordinal() for x in days])
liqa=np.full((T,N),np.nan); age=np.full((T,N),-1,dtype=int)
for code,g in fin.groupby("code"):
    sym=code.replace(".","")
    if sym not in sym2j: continue
    j=sym2j[sym]; g=g.sort_values("pubDate")
    # last record per pubDate wins
    g=g.drop_duplicates("pubDate",keep="last")
    pos=np.searchsorted(day_arr,g.pubDate.values,side="right")-1
    # value becomes known on first panel day >= pubDate
    start=np.searchsorted(day_arr,g.pubDate.values,side="left")
    for k in range(len(g)):
        a=start[k]; b=start[k+1] if k+1<len(g) else T
        if a>=T: break
        liqa[a:b,j]=g.liqaShare.values[k]
        pub=_dt.date.fromisoformat(g.pubDate.values[k]).toordinal()
        age[a:min(b,T),j]=day_ord[a:min(b,T)]-pub
mcap=Cf*liqa
elig_m=elig&np.isfinite(mcap)&(mcap>0)
pm=pct(mcap,elig_m)
print(f"MCAP elig_coverage={elig_m.sum()}/{elig.sum()}={elig_m.sum()/elig.sum()*100:.2f}%")

ev_t=[];ev_j=[];ev_g=[]
for t in range(1,T-1):
    if not gate_open_entry[t]: continue
    idx=np.where(cand_cold[t])[0]
    if len(idx):
        ev_t += [t]*len(idx); ev_j += list(idx)
        ev_g += list(P[exit_idx[t,idx],idx]/P[t,idx]-1.0)
ev_t=np.array(ev_t);ev_j=np.array(ev_j);ev_g=np.array(ev_g);ev_s=ev_t-1
print(f"REPRO637 gate_open_cold_events={len(ev_g)} net_mean@0.5%={(ev_g.mean()-0.005)*100:+.3f}% net_med={(np.median(ev_g)-0.005)*100:+.3f}% win={(ev_g-0.005>0).mean()*100:.1f}% (626 ref n=7923 mean+0.104% med-0.230% win48.6%)")
assert len(ev_g)==7923 and abs((ev_g.mean()-0.005)*100-0.104)<0.0005
ev_mcap=mcap[ev_s,ev_j]; ev_pm=pm[ev_s,ev_j]; ev_age=age[ev_s,ev_j]
ok=np.isfinite(ev_pm)&np.isfinite(ev_mcap)&(ev_mcap>0)
print(f"COVER637 events_with_mcap={ok.sum()}/{len(ev_g)}={ok.mean()*100:.2f}% missing={int((~ok).sum())} "
      f"liqa_age_days median={np.median(ev_age[ok]):.0f} p90={np.quantile(ev_age[ok],.9):.0f} max={ev_age[ok].max()} share_age_gt400d={(ev_age[ok]>400).mean()*100:.2f}%")
# proxy cross-check only (amt20 is turnover proxy, NOT mcap)
ev_amt=amt20[ev_s,ev_j]
print(f"PROXY637 corr_log_mcap_log_amt20={np.corrcoef(np.log(ev_mcap[ok]),np.log(ev_amt[ok]))[0,1]:.3f} (amt20=turnover proxy, not used as mcap)")
Q=np.full(len(ev_g),0); Q[ok]=np.minimum(5,(ev_pm[ok]*5).astype(int)+1)
years=np.array([int(days[t][:4]) for t in ev_t])
weeks=np.array([f"{_dt.date.fromisoformat(days[t]).isocalendar()[0]}-{_dt.date.fromisoformat(days[t]).isocalendar()[1]:02d}" for t in ev_t])
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>1 and x.std(ddof=1)>0 else float("nan")
def cluster_t(vals,keys):
    df=pd.DataFrame({"v":vals,"k":keys}); m=df.groupby("k").v.mean().values
    return tstat(m),len(m)
def welch(a,b):
    return float((a.mean()-b.mean())/np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b)))
for q in [0,1,2,3,4,5]:
    m=ok if q==0 else (Q==q)
    g=ev_g[m]; net=g-0.005
    dt,nd=cluster_t(net,ev_t[m]); wt,nw=cluster_t(net,weeks[m])
    print(f"Q637 {'ALL' if q==0 else 'Q'+str(q)} n={m.sum()} share={m.sum()/ok.sum()*100:.1f}% mcap_median_yi={np.median(ev_mcap[m])/1e8:.1f} "
          f"mcap_p10_yi={np.quantile(ev_mcap[m],.1)/1e8:.1f} mcap_p90_yi={np.quantile(ev_mcap[m],.9)/1e8:.1f} "
          f"gross_mean={g.mean()*100:+.3f}% net_mean@0.25%={(g.mean()-0.0025)*100:+.3f}% net_mean@0.5%={net.mean()*100:+.3f}% net_mean@1%={(g.mean()-0.01)*100:+.3f}% "
          f"net_median@0.5%={np.median(net)*100:+.3f}% net_p10={np.quantile(net,.1)*100:+.2f}% net_p90={np.quantile(net,.9)*100:+.2f}% win@0.5%={(net>0).mean()*100:.1f}% "
          f"t_event={tstat(net):+.3f} t_daily={dt:+.3f}(days={nd}) t_weekly={wt:+.3f}(weeks={nw}) worst={net.min()*100:+.2f}% best={net.max()*100:+.2f}%")
q1=ev_g[Q==1]-0.005; q5=ev_g[Q==5]-0.005; rest=ev_g[ok&(Q>1)]-0.005
print(f"DIFF637 Q1-Q5 net_mean_diff={(q1.mean()-q5.mean())*100:+.3f}pp welch_t={welch(q1,q5):+.3f} Q1-rest diff={(q1.mean()-rest.mean())*100:+.3f}pp welch_t={welch(q1,rest):+.3f} "
      f"spearman_pm_gross={pd.Series(ev_pm[ok]).corr(pd.Series(ev_g[ok]),method='spearman'):+.3f}")
for lab,ym in [("2021-23",(years>=2021)&(years<=2023)),("2024-26",(years>=2024)&(years<=2026)),("2018-20",years<=2020)]:
    parts=[]
    for q in [0,1,2,3,4,5]:
        m=(ok if q==0 else Q==q)&ym; net=ev_g[m]-0.005
        parts.append(f"{'ALL' if q==0 else 'Q'+str(q)} n={m.sum()} net_mean={net.mean()*100:+.3f}% t_event={tstat(net):+.2f}")
    print(f"SEG637 {lab} "+" | ".join(parts))
for y in range(2018,2027):
    parts=[]
    for q in [0,1,2,3,4,5]:
        m=(ok if q==0 else Q==q)&(years==y); net=ev_g[m]-0.005
        parts.append(f"{'ALL' if q==0 else 'Q'+str(q)} n={m.sum()} {net.mean()*100:+.3f}%" if m.sum() else f"{'Q'+str(q)} n=0")
    print(f"YEAR637 {y} net_mean@0.5% "+" | ".join(parts))
print("\nTRIALS 1 frozen cold rule x 5 pre-defined mcap quintiles (within-day elig percentile, no cut scan) x 3 costs; 0 new filters, 0 selection")
print("NOTE mcap=Cf[s]*liqaShare(latest pubDate<=s); liqaShare source fin_bs.csv.gz unverified against exchange filings, stale-age reported above; "
      "Cf is raw close (matches bs close_bs spot check, unverified in-script); event t naive (overlapping 10d holds, same-day clustering) - daily/weekly cluster t also reported, no HAC/multiple-testing correction; "
      "survivorship/delisted unverified; extra slippage/impact unverified. Paper only.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
