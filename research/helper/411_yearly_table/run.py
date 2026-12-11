#!/usr/bin/env python3
"""411/412 unified candidates. MODE set below.
Candidates (all paper, v2 panel, entry window 2021-01-04..2026-11-30, 2026 partial):
 A W4_hold1: 399/396 frozen. t-1 LU>=9.5%, no LU t-2, main, valid t-1, PIT non-ST t-1,
   close>=3, rp60(t-1)<=0.5, entry t open/prevclose in [0.96,0.97], exit en+1 close
   (defer no-price/sealed-LD), single-stock sequential 1wan 100-share lot fill, 5000 paired draws seed399000.
 B W4_hold2: same, exit en+2 close. NON-OOS: hold chosen after seeing 399 full-sample; label everywhere.
 C pool62_exec: 403 clean T+1. Signal s: elig(main incl delisted,PIT non-ST,listed>=120,Cf>=3,
   no |R|>25% 60d) & r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2; gate EW level>20dMA at s close;
   entry t=s+1 close (traded & not sealed LU), hold10 close sell (sealed LD/susp defer), 8 slots, seeds0..29.
   NOTE legacy 62 anchor 2.535含348同日错位不可执行, NOT used here.
 D pool403_finNP: C + latest fin pubDate<=s netProfit>=0 (missing kept; 403 coverage100% on candidates).
Costs 0.25/0.5/1% round-trip. Yearly: standalone (entries in year, reset1) AND continuous
(year-end/prior year-end of full daily curve, 0.5%). Drawdown: daily curve 0.5% (W4 MTM gross
while holding, cost at exit; pool MTM), episode peak->trough->first recovery to peak; unrecovered censored.
No new search/refit; inherited in-sample selection (W4,62,hold2,fin filter) not erased by this table."""
import os,sys,hashlib,math,time,datetime as dt
try:
    import pyarrow  # noqa
except Exception:
    v=os.path.expanduser("~/workspace/expert-lane-B/venv/bin/python")
    if os.path.exists(v) and not os.environ.get("_REEXEC411"):
        os.environ["_REEXEC411"]="1"; os.execv(v,[v]+sys.argv)
import numpy as np, pandas as pd
MODE=os.environ.get("MODE","411")  # item 411
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
COSTS=np.array([0.0025,0.005,0.01]); CLAB=["0.25%","0.5%","1%"]; NSIM=5000
FILES=[f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz",f"{W}/data/fin_bs.parquet"]
for f in FILES: print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=True); O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]; T,N=C.shape
bs=np.load(FILES[1],allow_pickle=True); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); di={x:i for i,x in enumerate(days)}; yrs=np.array([int(x[:4]) for x in days])
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0); Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R); valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
S=di["2021-01-04"]; E=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} WINDOW {days[S]}..{days[E]} ({E-S+1}d) MODE={MODE}")
# EW bench unified: main&traded&~bad daily mean (403 calibre)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
ew_curve=np.cumprod(1+mret[S:E+1]); ew_curve=ew_curve/ (np.cumprod(1+mret)[S-1] if S>0 else 1)
# ---- W4 ----
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy().copy(); L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy().copy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
stages=dict.fromkeys(["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band"],0); sig={}
for t in range(max(2,S),E):
    a=LU[t-1]; stages["lu_prev"]+=int(a.sum()); a=a&~LU[t-2]; stages["no_lu_prev2"]+=int(a.sum())
    a=a&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3); stages["main_valid_nonST_price3"]+=int(a.sum())
    a=a&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5); stages["rp60_le05"]+=int(a.sum())
    cand=np.where(a)[0]
    if len(cand):
        op=O[t,cand]/Cf[t-1,cand]; keep=cand[(op>=0.96)&(op<=0.97)]; stages["open_band"]+=int(len(keep))
        if len(keep): sig[t]=keep.astype(int)
print("FUNNEL_W4 "+" ".join(f"{k}={v}" for k,v in stages.items())+f" signal_days={len(sig)} signals={sum(len(v) for v in sig.values())} by_year="+
      str({y:sum(len(sig[t]) for t in sig if yrs[t]==y) for y in range(2021,2027)}))
def prep(hold):
    out={}
    for en,idx in sig.items():
        x=np.full(len(idx),en+hold,dtype=int)
        for _ in range(T):
            xc=np.minimum(x,T-1); badx=(x<T)&(~np.isfinite(C[xc,idx])|(valid[xc,idx]&(R[xc,idx]<=-0.095)))
            if not badx.any(): break
            x=np.where(badx,x+1,x)
        ok=(x<T)&np.isfinite(C[np.minimum(x,T-1),idx])&(x>en); xc=np.minimum(x,T-1)
        r=np.where(ok,C[xc,idx]/O[en,idx]-1,0.0); p=O[en,idx]
        sh=np.where(np.isfinite(p)&(p>0),(10000.0//(np.where(p>0,p,np.nan)*100))*100,0)
        f=np.where(sh>0,sh*p/10000.0,0.0); out[en]=(x,r,f,ok)
    return out
PREP={h:prep(h) for h in (1,2)}
rng=np.random.default_rng(399000); DRAW={t:rng.integers(len(sig[t]),size=NSIM) for t in sorted(sig)}
def sim_w4(hold,a,b):
    free=np.full(NSIM,a,dtype=int); eq=np.ones((NSIM,3)); peak=np.ones((NSIM,3)); mdd=np.zeros((NSIM,3)); ntr=np.zeros(NSIM,int)
    for en in range(a,b):
        if en not in sig: continue
        x,r,f,ok=PREP[hold][en]; j=DRAW[en]; active=(en>=free)&ok[j]
        if not active.any(): continue
        free=np.where(active,x[j]+1,free); rec=active&(f[j]>0)
        if rec.any():
            fac=np.where(rec[:,None],1+f[j][:,None]*(r[j][:,None]-COSTS[None,:]),1.0)
            eq*=fac; peak=np.maximum(peak,eq); mdd=np.minimum(mdd,eq/peak-1); ntr+=rec
    return dict(fin=eq,mdd=mdd,ntr=ntr)
def curve_w4(hold):
    eq=np.ones(NSIM); free=np.full(NSIM,S,dtype=int); active=np.zeros(NSIM,bool)
    idx=np.zeros(NSIM,int); en0=np.zeros(NSIM,int); fill=np.zeros(NSIM); exitd=np.full(NSIM,-1,int)
    cur=np.ones((NSIM,E-S+1))
    for t in range(S,E+1):
        ex=active&(exitd==t)
        if ex.any():
            r=C[t,idx[ex]]/O[en0[ex],idx[ex]]-1; eq[ex]*=1+fill[ex]*(r-0.005); active[ex]=False
        if t<E and t in sig:
            x,r,f,ok=PREP[hold][t]; j=DRAW[t]; take=(t>=free)&ok[j]&(f[j]>0)&~active
            if take.any():
                cand=sig[t][j]; idx[take]=cand[take]; en0[take]=t; fill[take]=f[j][take]
                exitd[take]=x[j][take]; free[take]=x[j][take]+1; active[take]=True
        mark=np.ones(NSIM)
        if active.any():
            ii=idx[active]; mark[active]=1+fill[active]*(np.where(np.isfinite(C[t,ii]),C[t,ii],Cf[t,ii])/O[en0[active],ii]-1)
        cur[:,t-S]=eq*mark
    return cur
# ---- pool ----
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2); off60=Cf/hi60-1
nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P=np.full_like(x,np.nan)
    for t in range(T):
        ix=np.where(el[t])[0]
        if len(ix)<300: continue
        o=np.argsort(np.argsort(x[t,ix])); P[t,ix]=(o+0.5)/len(ix)
    return P
pr20,pamt,poff=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(pr20>0.6)&(pamt<=0.2)&(poff<=0.2)
P=np.cumprod(1+Rc,axis=0); lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
print(f"FUNNEL_POOL main={int(main.sum())}/{N} elig_stockdays={int(elig[S:E].sum())} cold_mask={int(mask[S:E].sum())} "
      f"isST_stockdays={int((ISST[S:E]&main).sum())} clean_gate_open={int(above[S-1:E-1].sum())}/{E-S}")
fin=pd.read_parquet(FILES[2]); fin["code2"]=fin.code.str.replace(".","",regex=False)
cidx={s:i for i,s in enumerate(syms)}; fin=fin[fin.code2.isin(cidx)].copy()
print(f"FIN shape={fin.shape} pub {fin.pubDate.min()}..{fin.pubDate.max()} codes={fin.code2.nunique()} panel_no_fin={N-fin.code2.nunique()}")
def fin_grid(field):
    g=fin.sort_values(["pubDate","statDate"]).groupby(["code2","pubDate"],as_index=False).tail(1)
    val=np.full((T,N),np.nan); known=np.zeros((T,N),bool)
    for code,gg in g.groupby("code2"):
        j=cidx[code]; pos=np.searchsorted(days,gg.pubDate.astype(str).str[:10].values,side="left")
        ev=np.full(T,np.nan)
        for p,v in zip(pos,pd.to_numeric(gg[field],errors="coerce").values.astype(float)):
            if p<T and np.isfinite(v): ev[p]=v
        ix=np.where(np.isfinite(ev),np.arange(T),0); np.maximum.accumulate(ix,out=ix)
        val[:,j]=ev[ix]; known[:,j]=np.isfinite(ev[ix])
    return val,known
NP,KN=fin_grid("netProfit"); mask_fin=mask&~(KN&(NP<0))
def cand_count(cand):
    n=nd=0
    for t in range(S,E):
        if not above[t-1]: continue
        c=int((cand[t-1]&traded[t]&~luS[t]).sum()); n+=c; nd+=c>0
    return n,nd
for lab,cand in (("pool62_exec",mask),("pool403_finNP",mask_fin)):
    n,nd=cand_count(cand); print(f"FUNNEL_POOL_CAND {lab} cand_gateopen={n} cand_days={nd}")
def run_pool(cand,start=S,end=E,nsim=30):
    cold=[None]*T
    for t in range(start,end):
        ix=np.where(cand[t-1]&traded[t]&~luS[t])[0]
        if len(ix): cold[t]=ix
    gate=np.zeros(T,bool); gate[1:]=above[:-1]
    finv=np.zeros((nsim,3)); mdd=np.zeros((nsim,3)); ntr=np.zeros(nsim); curves=[]; occ=np.zeros((nsim,end-start+1))
    for k in range(nsim):
        rngc=np.random.default_rng(k); cap=np.full((8,3),1.0/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        eq=np.zeros((end-start+1,3)); tl=0
        for t in range(start,end+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-COSTS); hold[j]=-1; tl+=1
            if t<end and gate[t] and cold[t] is not None:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[int(i) for i in cold[t] if i not in held]
                    if cl:
                        pick=list(rngc.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
            vv=cap.copy()
            for j in range(8):
                if hold[j]>=0: vv[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=vv.sum(0); occ[k,t-start]=sum(1 for h in hold if h>=0)
        finv[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=tl; curves.append(eq)
    return dict(fin=finv,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ)
CANDS=[("W4_hold1","w4",1),("W4_hold2_nonOOS","w4",2),("pool62_exec","pool",mask),("pool403_finNP","pool",mask_fin)]
def q(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
def run_cand(kind,arg,a,b):
    return sim_w4(arg,a,b) if kind=="w4" else run_pool(arg,start=a,end=b)
full={}; curves={}
for name,kind,arg in CANDS:
    o=run_cand(kind,arg,S,E); full[name]=o
    curves[name]=curve_w4(arg) if kind=="w4" else o["curves"][:,:,1]
    extra=f" occ_mean={o['occ'].mean():.2f}" if kind=="pool" else ""
    print(f"FULL {name} ntr_med={np.median(o['ntr']):.0f} "+" ".join(f"fin{CLAB[i]} {q(o['fin'][:,i])} share>1={np.mean(o['fin'][:,i]>1):.3f}" for i in range(3))
          +f" MDD05 {q(o['mdd'][:,1])}{extra}",flush=True)
pk=np.maximum.accumulate(ew_curve); print(f"BENCH_EW fin={ew_curve[-1]:.4f} mdd={(ew_curve/pk-1).min():.4f}")
# weekly t vs EW: seed-mean weekly log returns
dd=days[S:E+1]
def weekly(cur):  # cur (nsim,ndays) -> mean weekly logret
    lr=np.diff(np.log(np.maximum(cur,1e-12)),axis=1); out={}
    for i,x in enumerate(dd[1:]):
        k=dt.date.fromisoformat(x).isocalendar()[:2]; out.setdefault(k,[]).append(i)
    return np.array([lr[:,v].mean(0).sum() for k,v in sorted(out.items())]),sorted(out)
ew_wk,keys=weekly(ew_curve[None,:])
for name,_,_ in CANDS:
    w,_=weekly(curves[name]); diff=w-ew_wk
    tstat=diff.mean()/(diff.std(ddof=1)/math.sqrt(len(diff)))
    print(f"WEEKLY {name} weeks={len(diff)} mean_diff={diff.mean():+.5f} t_vs_EW={tstat:.2f}")
# segments + rolling + yearly standalone
segs=[("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")]
rolls=[("2021-01-04","2022-12-30"),("2022-01-04","2023-12-29"),("2023-01-03","2024-12-31"),("2024-01-02","2025-12-31"),("2025-01-02","2026-11-30")]
def ab(a,b): return di[next(x for x in days if x>=a)],max(i for i,x in enumerate(days) if x<=b)
for lab,a,b in segs:
    s0,e0=ab(a,b)
    for name,kind,arg in CANDS:
        o=run_cand(kind,arg,s0,e0)
        print(f"SEGMENT {lab} {name} ntr_med={np.median(o['ntr']):.0f} fin0.5% {q(o['fin'][:,1])} MDD05med={np.median(o['mdd'][:,1]):.4f}",flush=True)
for a,b in rolls:
    s0,e0=ab(a,b)
    for name,kind,arg in CANDS:
        o=run_cand(kind,arg,s0,e0)
        print(f"ROLL2Y {days[s0]}..{days[e0]} {name} fin0.5% {q(o['fin'][:,1])} MDD05med={np.median(o['mdd'][:,1]):.4f}",flush=True)
# yearly standalone + continuous
year_end_idx={}
for y in range(2021,2027):
    ix=[i-S for i in range(S,E+1) if yrs[i]==y]; year_end_idx[y]=(ix[0],ix[-1])
for y in range(2021,2027):
    s0,e0=ab(f"{y}-01-01",f"{y}-12-31" if y<2026 else "2026-11-30")
    for name,kind,arg in CANDS:
        o=run_cand(kind,arg,s0,e0)
        cur=curves[name]; i0,i1=year_end_idx[y]; prev=cur[:,i0-1] if i0>0 else np.ones(cur.shape[0])
        cont=cur[:,i1]/prev
        print(f"YEAR {y} {name} standalone_ntr_med={np.median(o['ntr']):.0f} standalone_fin0.5% {q(o['fin'][:,1])} share>1={np.mean(o['fin'][:,1]>1):.3f} "
              f"standalone_fin0.25%med={np.median(o['fin'][:,0]):.4f} standalone_fin1%med={np.median(o['fin'][:,2]):.4f} "
              f"cont_factor0.5% {q(cont)} cont_share>1={np.mean(cont>1):.3f}",flush=True)
    # EW year
    i0,i1=year_end_idx[y]; prev=ew_curve[i0-1] if i0>0 else 1.0
    print(f"YEAR {y} BENCH_EW cont_factor={ew_curve[i1]/prev:.4f}")
# ---- drawdown episodes ----
def episodes(eq):
    peak=np.maximum.accumulate(eq); uw=eq<peak*(1-1e-12); eps=[]; t=0; n=len(eq)
    while t<n:
        if not uw[t]: t+=1; continue
        a=t
        while t<n and uw[t]: t+=1
        b=t-1; rec=t if t<n else None  # first day back at/above peak
        peak_idx=a-1 if a>0 else 0; trough=a+int(np.argmin(eq[a:b+1]))
        eps.append(dict(peak=peak_idx,trough=trough,rec=rec,depth=eq[trough]/peak[peak_idx]-1,
                        dur=(rec-peak_idx) if rec is not None else None,cens_dur=(n-1-peak_idx),
                        to_trough=trough-peak_idx,recov=(rec-trough) if rec is not None else None))
    return eps
def dd_report(name,cur):
    nsim=cur.shape[0]; maxdepth=[]; maxdur=[]; maxcens=0; maxtotrough=[]; maxrecov=[]
    pooled=[]; longest=[]; uwfrac=[]; enddd=[]
    for k in range(nsim):
        eq=cur[k]; eps=episodes(eq); peak=np.maximum.accumulate(eq)
        uwfrac.append(np.mean(eq<peak*(1-1e-12))); enddd.append(eq[-1]/peak[-1]-1)
        longest.append(max([(e["dur"] if e["dur"] is not None else e["cens_dur"]) for e in eps],default=0))
        if eps:
            e=min(eps,key=lambda z:z["depth"]); maxdepth.append(e["depth"]); maxtotrough.append(e["to_trough"])
            if e["dur"] is None: maxcens+=1
            else: maxdur.append(e["dur"]); maxrecov.append(e["recov"])
            pooled += [e for e in eps if e["depth"]<=-0.05]
    def qs(v,fmt="{:.0f}"):
        v=np.array(v,float)
        return f"med={fmt.format(np.median(v))} p10={fmt.format(np.percentile(v,10))} p90={fmt.format(np.percentile(v,90))} max={fmt.format(v.max())}" if len(v) else "n=0"
    rec_d=[e["dur"] for e in pooled if e["dur"] is not None]; rec_r=[e["recov"] for e in pooled if e["recov"] is not None]
    print(f"DD {name} nsim={nsim} maxDDdepth {qs(maxdepth,'{:.4f}')} maxDD_peak_to_recov_days(recovered) {qs(maxdur)} "
          f"maxDD_unrecovered_share={maxcens/nsim:.3f} maxDD_to_trough_days {qs(maxtotrough)} maxDD_trough_to_recov_days {qs(maxrecov)}")
    print(f"DD {name} episodes_ge5pct_per_sim_med={len(pooled)/nsim:.1f} pooled_n={len(pooled)} pooled_depth {qs([e['depth'] for e in pooled],'{:.4f}')} "
          f"pooled_dur_recovered {qs(rec_d)} pooled_recov {qs(rec_r)} pooled_unrecovered_share={(len(pooled)-len(rec_d))/max(len(pooled),1):.3f} "
          f"longest_underwater_days {qs(longest)} uw_day_frac {qs(uwfrac,'{:.3f}')} endDD {qs(enddd,'{:.4f}')} share_at_peak_end={np.mean(np.array(enddd)>-1e-9):.3f}")
    # worst episode timing on median-depth sim
    k=int(np.argsort(maxdepth)[len(maxdepth)//2]); e=min(episodes(cur[k]),key=lambda z:z["depth"])
    print(f"DD_MEDSIM {name} sim={k} peak={dd[e['peak']]} trough={dd[e['trough']]} recov={dd[e['rec']] if e['rec'] is not None else 'UNRECOVERED'} depth={e['depth']:.4f} dur={e['dur']}")
for name,_,_ in CANDS: dd_report(name,curves[name])
dd_report("BENCH_EW",ew_curve[None,:])
print("TRIALS 4 candidates x3 costs=12 cells + segments/roll2y/yearly/dd same 4 (no search/refit this item); "
      "inherited selection: W4/62 full-sample, hold2 chosen post-399 (non-OOS), finNP post-403; W4 5000 draws vs pool 30 seeds asymmetry noted")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE 2026 partial to 2026-11-30; auction fill/slippage, close slippage, fin intraday/restatement 未核实; paper only, no orders.")
