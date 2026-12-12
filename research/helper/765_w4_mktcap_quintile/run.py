#!/usr/bin/env python3
"""765 W4 by float-market-cap quintile (paper only).
W4 (task def): signal day t limit-up (close ret>=9.5%), no limit-up in prior
2 days (t-1,t-2), rp60<=0.5, non-ST PIT, price>=3, main board; entry t+1 open
if open/close_t in [0.96,0.97] (low open 3-4%); exit entry+1 close, deferred
past suspension/limit-down close (T+1 executable).
daily_bs.parquet schema (footer): date,code,open,high,low,close,preclose,
volume,amount,turn,tradestatus,isST,pctChg -- NO market-cap/share field.
Proxy (labelled): float MV = close_t * liqaShare, liqaShare PIT from
fin_bs.csv.gz (latest pubDate<=t). Quintile: percentile among all main-board
valid non-ST price>=3 stocks with finite proxy MV on signal day t
(full-market quintile, NOT signal-internal).
Cross-check proxy vs amount/(turn/100) from bs/turn aligned caches.
Window 2021-01-04..2026-11-30 (W4 original 6y). Trials: 1 frozen rule x
5 quintiles descriptive split, no parameter search.
"""
import os, gzip
import numpy as np, pandas as pd
from datetime import date
W=os.path.expanduser("~/workspace/18w-work"); DATA=W+"/data"
d=np.load(f"{DATA}/cache_full5_v2.npz"); O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape; didx={x:i for i,x in enumerate(days)}
bs=np.load(f"{W}/bs_aligned_v2.npz"); ISST=bs["isST"].astype(bool); AMT=bs["amt"].astype(float)
tn=np.load(f"{W}/turn_aligned_v2.npz"); TURN=tn["turn"].astype(float)
assert list(bs["days"])==days and list(bs["syms"])==syms and list(tn["days"])==days
print(f"PANEL765 shape={C.shape} days={days[0]}..{days[-1]} syms={N}")
print("SCHEMA765 daily_bs cols=date,code,open,high,low,close,preclose,volume,amount,turn,tradestatus,isST,pctChg mktcap_field=NONE proxy=close*liqaShare_PIT(fin_bs)")
s,e=didx["2021-01-04"],didx["2026-11-30"]
main=np.array([x[-6:][:3] in ("600","601","603","605","000","001","002","003") for x in syms])
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60)/(H60-L60)
# PIT liqaShare panel
fin=pd.read_csv(f"{DATA}/fin_bs.csv.gz",usecols=["code","pubDate","liqaShare","totalShare"])
fin=fin.dropna(subset=["liqaShare"]); fin["c"]=fin["code"].str.replace(".","",regex=False)
fin=fin.sort_values("pubDate")
sym_idx={x:i for i,x in enumerate(syms)}
LIQ=np.full((T,N),np.nan)
# forward-fill by pubDate: apply rows in pubDate order at first trading day >=pubDate
day_arr=np.array(days)
for pub,grp in fin.groupby("pubDate",sort=True):
    t=np.searchsorted(day_arr,str(pub)[:10])
    if t>=T: continue
    for c,v in zip(grp["c"],grp["liqaShare"]):
        i=sym_idx.get(c)
        if i is not None and v>0: LIQ[t,i]=v
for t in range(1,T):
    m=~np.isfinite(LIQ[t]); LIQ[t,m]=LIQ[t-1,m]
MV=Cf*LIQ  # float MV proxy
print(f"FIN765 rows={len(fin)} codes={fin['c'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} liq_coverage_window={np.isfinite(LIQ[s:e+1]).mean():.3f}")
def exit_defer(en,i,x):
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x if x<T and np.isfinite(C[x,i]) else None
trades=[]; funnel=dict(lu=0,no_lu2=0,rp=0,base=0,lowopen=0,exit_ok=0,mv_ok=0)
for t in range(s,e):  # signal day t, entry t+1<=e
    cand=np.where(LU[t]&main)[0]; funnel["lu"]+=len(cand)
    cand=np.array([i for i in cand if not LU[t-1,i] and not LU[t-2,i]],dtype=int); funnel["no_lu2"]+=len(cand)
    cand=np.array([i for i in cand if np.isfinite(rp60[t,i]) and rp60[t,i]<=0.5],dtype=int); funnel["rp"]+=len(cand)
    cand=np.array([i for i in cand if valid[t,i] and not ISST[t,i] and Cf[t,i]>=3],dtype=int); funnel["base"]+=len(cand)
    en=t+1
    cand=np.array([i for i in cand if np.isfinite(O[en,i]) and 0.96<=O[en,i]/Cf[t,i]<=0.97],dtype=int); funnel["lowopen"]+=len(cand)
    # full-market MV percentile on day t
    U=np.where(main&valid[t]&~ISST[t]&(Cf[t]>=3)&np.isfinite(MV[t]))[0]
    order={int(i):r for r,i in enumerate(U[np.argsort(MV[t,U])])}
    for i in cand:
        x=exit_defer(en,int(i),en+1)
        if x is None or x<=en: continue
        funnel["exit_ok"]+=1
        if not np.isfinite(MV[t,i]) or int(i) not in order: continue
        funnel["mv_ok"]+=1
        pct=(order[int(i)]+0.5)/len(U); q=min(4,int(pct*5))
        alt=AMT[t,i]/(TURN[t,i]/100) if TURN[t,i]>0 and AMT[t,i]>0 else np.nan
        trades.append(dict(t=t,en=en,ex=x,i=int(i),sym=syms[i],mv=MV[t,i],pct=pct,q=q,
                           gross=float(C[x,i]/O[en,i]-1),alt=alt,yr=int(days[en][:4]),
                           wk=days[en][:4]+"-W%02d"%date.fromisoformat(days[en]).isocalendar()[1]))
print("FUNNEL765 "+" ".join(f"{k}={v}" for k,v in funnel.items()))
tr=pd.DataFrame(trades); print(f"TRADES765 n={len(tr)} entry_days={tr.en.nunique()} weeks={tr.wk.nunique()} {days[tr.en.min()]}..{days[tr.en.max()]}")
# proxy cross-check
cc=tr.dropna(subset=["alt"]); cc=cc[cc.alt>0]
print(f"PROXY765 alt_amount_turn n={len(cc)} corr_log={np.corrcoef(np.log(cc.mv),np.log(cc.alt))[0,1]:.4f} median_ratio_mv_alt={np.median(cc.mv/cc.alt):.3f}")
def stats(g,label):
    if len(g)==0: print(f"Q765 {label} n=0"); return
    net=g.gross-0.005
    wk=g.assign(net=net).groupby("wk").net.mean()
    t_wk=wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk))) if len(wk)>1 and wk.std(ddof=1)>0 else np.nan
    day=g.assign(net=net).groupby("en").net.mean().sort_index()
    eq=np.cumprod(1+day.values); dd=np.min(eq/np.maximum.accumulate(eq)-1)
    seg={}
    for nm,msk in (("21-23",g.yr<=2023),("24-26",g.yr>=2024)):
        seg[nm]=(int(msk.sum()),float((g.gross[msk]-0.005).mean()) if msk.sum() else np.nan)
    print(f"Q765 {label} n={len(g)} mv_med_yi={g.mv.median()/1e8:.1f} pct_med={g.pct.median():.3f} "
          f"gross_mean={g.gross.mean()*100:+.3f}% net50_mean={net.mean()*100:+.3f}% net_med={net.median()*100:+.3f}% "
          f"win_net={(net>0).mean()*100:.1f}% weeks={len(wk)} wk_mean={wk.mean()*100:+.3f}% wk_t={t_wk:+.2f} "
          f"term_dayeq={eq[-1]:.3f}x maxdd_dayeq={dd*100:.1f}% entry_days={g.en.nunique()} "
          f"net25_mean={(g.gross.mean()-0.0025)*100:+.3f}% net100_mean={(g.gross.mean()-0.01)*100:+.3f}% "
          f"seg21-23_n={seg['21-23'][0]}_net={seg['21-23'][1]*100:+.3f}% seg24-26_n={seg['24-26'][0]}_net={seg['24-26'][1]*100:+.3f}%")
    yr=g.assign(net=net).groupby("yr").net.agg(["count","mean"])
    print("YEAR765 "+label+" "+" ".join(f"{int(y)}:n={int(r['count'])},{r['mean']*100:+.2f}%" for y,r in yr.iterrows()))
stats(tr,"ALL")
for q in range(5): stats(tr[tr.q==q],f"Q{q+1}")
# Q1-Q5 weekly diff (paired weeks where both present)
a=tr[tr.q==0].assign(net=lambda x:x.gross-0.005).groupby("wk").net.mean()
b=tr[tr.q==4].assign(net=lambda x:x.gross-0.005).groupby("wk").net.mean()
both=pd.concat([a,b],axis=1,join="inner").dropna(); diff=both.iloc[:,0]-both.iloc[:,1]
print(f"DIFF765 Q1-Q5 paired_weeks={len(both)} mean_diff={diff.mean()*100:+.3f}pp t={diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))) if len(diff)>1 else np.nan:+.2f}")
# monotonicity: spearman pct vs gross
from scipy.stats import spearmanr
print(f"SPEAR765 pct_vs_gross rho={spearmanr(tr.pct,tr.gross).statistic:+.3f} p={spearmanr(tr.pct,tr.gross).pvalue:.3f}")
print("NOTE765 float-MV proxy (close*PIT liqaShare), quintile=full main-board percentile on signal day; terminal=entry-day-equal-weight sequential compounding (overlapping same-day trades averaged, not single-stock lot sim); paper only")
print("DONE765")
