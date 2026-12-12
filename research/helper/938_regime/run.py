#!/usr/bin/env python3
"""938 regime split: main-board EQW proxy (no index series locally, proxy
noted) trailing-20d return / 20d vol terciles x main lines W4 / cold62 /
panic. Regime at entry day t uses EQW data through t-1 only (ret20 =
lvl[t-1]/lvl[t-21]-1, vol20 = std of daily EQW ret t-20..t-1); tercile
cutoffs from full entry window = descriptive split only, NOT a filter.
Frozen rules: W4 821/766, cold62 425-clean (as in 931), panic = limit-down
>=50 next-day EQW hold 5d (item12 calibre; P1 frozen panic leg exact
calibre unverified locally). Zero new parameters. Paper only."""
import os, hashlib, datetime as dt
import numpy as np, pandas as pd
W = os.path.expanduser("~/workspace/18w-work")
FILES = [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"]
for f in FILES:
    print(f"INPUT {f} exists={os.path.exists(f)} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d = np.load(FILES[0], allow_pickle=True); O,C,H,L,V = (d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]; T,N=C.shape
bs=np.load(FILES[1],allow_pickle=True); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]}")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
S=days.index(next(x for x in days if x>="2021-01-04")); E=max(i for i,x in enumerate(days) if x<="2026-11-30")
yrs=np.array([int(x[:4]) for x in days]); COSTS=(0.0025,0.005,0.01)
def tstat(x):
    x=np.asarray(x,float); return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>1 and x.std(ddof=1)>0 else float('nan')

# ---- EQW proxy index ----
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mr=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mr)
def prod_seg(ret,lo,hi): return float(np.prod(1+ret[lo:hi]))
print(f"EQW_PROXY gross term={prod_seg(mr,S,E):.4f} seg21-23={prod_seg(mr,S,days.index('2024-01-02')):.4f} seg24-26={prod_seg(mr,days.index('2024-01-02'),E):.4f} "
      f"yr="+",".join(f"{y}:{prod_seg(mr,max(S,np.where(yrs==y)[0][0]),min(E,np.where(yrs==y)[0][-1]+1)):.4f}" for y in range(2021,2027)))
lv=np.cumprod(1+mr[S:E]); print(f"EQW_PROXY mdd={(lv/np.maximum.accumulate(lv)-1).min():.4f}")

# ---- regime variables (entry day t, data through t-1) ----
ret20=np.full(T,np.nan); vol20=np.full(T,np.nan)
for t in range(21,T):
    ret20[t]=lvl[t-1]/lvl[t-21]-1; vol20[t]=mr[t-20:t].std(ddof=1)
def tercile(x):
    q=np.nanpercentile(x[S:E],[100/3,200/3])
    g=np.full(T,-1); g[(x<=q[0])]=0; g[(x>q[0])&(x<=q[1])]=1; g[x>q[1]]=2
    return q,g
q_r,g_r=tercile(ret20); q_v,g_v=tercile(vol20)
for nm,x,q,g in (("RET20",ret20,q_r,g_r),("VOL20",vol20,q_v,g_v)):
    print(f"REGIME {nm} cut1={q[0]:.4f} cut2={q[1]:.4f} days_in_window="+",".join(str(int((g[S:E]==k).sum())) for k in range(3))+
          " grp_mean="+",".join(f"{np.nanmean(x[S:E][g[S:E]==k]):.4f}" for k in range(3)))
# EQW own next-day return by regime (context)
for nm,g in (("RET20",g_r),("VOL20",g_v)):
    for k in range(3):
        idx=[t for t in range(S,E) if g[t]==k]
        print(f"EQW_NEXT1D {nm} grp{k} n={len(idx)} mean={mr[idx].mean():.4f} t={tstat(mr[idx]):.2f}")

def regime_table(tag, entries):
    """entries: list of (entry_t, gross_ret). Print per tercile both dims, net of 0.5%."""
    for nm,g in (("RET20",g_r),("VOL20",g_v)):
        for k in range(3):
            r=np.array([x for t,x in entries if g[t]==k])
            if len(r)==0: print(f"{tag} {nm} grp{k} n=0"); continue
            print(f"{tag} {nm} grp{k} n={len(r)} gross_mean={r.mean():.4f} gross_med={np.median(r):.4f} win={np.mean(r>0):.4f} "
                  f"net05_mean={r.mean()-0.005:.4f} t_net05={tstat(r-0.005):.2f} sum_gross={r.sum():.4f}")
        lo=np.array([x for t,x in entries if g[t]==0]); hi=np.array([x for t,x in entries if g[t]==2])
        if len(lo)>1 and len(hi)>1:
            se=np.sqrt(lo.var(ddof=1)/len(lo)+hi.var(ddof=1)/len(hi))
            print(f"{tag} {nm} hi_minus_lo_mean={hi.mean()-lo.mean():.4f} welch_t={(hi.mean()-lo.mean())/se:.2f}")

# ---- W4 frozen ----
valid=np.isfinite(C)&~(np.abs(R)>0.25); LU=valid&(R>=0.095)
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60)/(H60-L60)
sig={}
for t in range(S+1,E):
    cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
    if len(cand):
        op=O[t,cand]/Cf[t-1,cand]; keep=cand[(op>=0.96)&(op<=0.97)]
        if len(keep): sig[t]=[int(i) for i in keep]
def exit_day(en,i):
    x=en+1
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x if x<T and np.isfinite(C[x,i]) else None
w4_ev=[(en,float(C[exit_day(en,i),i]/O[en,i]-1)) for en,idxs in sig.items() for i in idxs if exit_day(en,i)]
print(f"W4 signals={sum(len(v) for v in sig.values())} signal_days={len(sig)} events={len(w4_ev)} ev_gross_mean={np.mean([r for _,r in w4_ev]):.4f}")
regime_table("W4_EVENT", w4_ev)
def lot_frac(price):
    if not np.isfinite(price) or price<=0: return 0.0
    sh=int(10_000//(price*100))*100; return sh*price/10_000 if sh>0 else 0.0
def w4_run(cost):
    out=[]
    for sd in range(30):
        rng=np.random.default_rng(sd); tl=[]; free=S
        for en in sorted(sig):
            if en<free: continue
            idx=[i for i in sig[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i=int(rng.choice(idx)); x=exit_day(en,i)
            if x is None or x<=en: continue
            tl.append((en,x,i)); free=x+1
        trades=[]; free2=S
        for en,x,i in tl:
            if en<free2: continue
            f=lot_frac(O[en,i])
            if f<=0: continue
            r=C[x,i]/O[en,i]-1
            trades.append(dict(en=en,x=x,yr=int(yrs[en]),fac=float(1+f*(r-cost))))
            free2=x+1
        out.append(trades)
    return out
def dd_fac(facs):
    eq=peak=1.0; mm=0.0
    for f in facs: eq*=f; peak=max(peak,eq); mm=min(mm,eq/peak-1)
    return mm
for c in COSTS:
    runs=w4_run(c); terms=np.array([np.prod([t['fac'] for t in tr]) for tr in runs])
    dds=np.array([dd_fac([t['fac'] for t in tr]) for tr in runs])
    seg={nm:float(np.median([np.prod([t['fac'] for t in tr if m_(t['yr'])]) for tr in runs])) for nm,m_ in (("seg21-23",lambda y:y<=2023),("seg24-26",lambda y:y>=2024))}
    yr=" ".join(f"{y}:{float(np.median([np.prod([t['fac'] for t in tr if t['yr']==y]) for tr in runs])):.4f}" for y in range(2021,2027))
    print(f"W4 cost={c:.3%} med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} mdd_med={np.median(dds):.4f} "
          f"seg21-23={seg['seg21-23']:.4f} seg24-26={seg['seg24-26']:.4f} ntr_med={int(np.median([len(tr) for tr in runs]))} yr {yr}")
# W4 weekly t net 0.5%
wkd={}
for en,r in w4_ev:
    k=dt.date.fromisoformat(days[en]).isocalendar()[:2]; wkd.setdefault(k,[]).append(r-0.005)
wm=np.array([np.mean(v) for v in wkd.values()])
print(f"WEEKLY W4 weeks={len(wm)} mean_net={wm.mean():.4f} t={tstat(wm):.2f}")

# ---- cold62 frozen (425-clean as 931) ----
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20s=np.full_like(C,np.nan); r20s[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2); off60=Cf/hi60-1
nhist=np.cumsum(traded,0); P=np.cumprod(1+Rc,axis=0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20s)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); Pp[t,idx]=(o+0.5)/len(idx)
    return Pp
mask=elig&(pct(r20s,elig)>0.6)&(pct(amt20,elig)<=0.2)&(pct(off60,elig)<=0.2)
above=lvl>pd.Series(lvl).rolling(20).mean().values
def cold_run(start=S,end=E,K=8,Hd=10,nsim=30,collect=False):
    cold=[None]*T
    for t in range(start,end):
        idx=np.where(mask[t-1]&traded[t]&~luS[t])[0]
        if len(idx): cold[t]=idx
    gate=np.zeros(T,bool); gate[1:]=above[:-1]
    fin=np.zeros((nsim,3)); mdd=np.zeros((nsim,3)); ntr=np.zeros(nsim); curves=[]; entries=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((K,3),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((end-start+1,3)); tl=0
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(COSTS)); hold[j]=-1; tl+=1
                    if collect: entries.append((ent[j],float(r)))
            if t<end and gate[t] and cold[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[int(i) for i in cold[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            vv=cap.copy()
            for j in range(K):
                if hold[j]>=0: vv[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=vv.sum(0)
        fin[k]=eq[-1]; mdd[k]=(eq/np.maximum.accumulate(eq,0)-1).min(0); ntr[k]=tl; curves.append(eq)
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),entries=entries)
o=cold_run(collect=True)
print(f"COLD62 cand_stockdays={int(mask[S:E].sum())} pooled_trades_30seeds={len(o['entries'])}")
for ci,c in enumerate(COSTS):
    f=o['fin'][:,ci]
    print(f"COLD62 cost={c:.3%} med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")
regime_table("COLD62_TRADE_POOLED30", o['entries'])
# cold daily curve attribution (median seed curve, 0.5%): day t logret by regime of t
cur=o['curves'][:,:,1]; med_curve=np.median(cur,axis=0)
dlr=np.diff(np.log(np.maximum(med_curve,1e-12)))
for nm,g in (("RET20",g_r),("VOL20",g_v)):
    for k in range(3):
        vals=np.array([dlr[t-S] for t in range(S+1,E) if g[t]==k])
        print(f"COLD62_DAILY {nm} grp{k} n={len(vals)} mean_logret={vals.mean():.5f} sum_logret={vals.sum():.4f} t={tstat(vals):.2f}")
for nm,a,b in (("seg21-23","2021-01-04","2023-12-29"),("seg24-26","2024-01-02","2026-11-30")):
    s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
    oo=cold_run(start=s0,end=e0); f=oo['fin'][:,1]
    print(f"COLD62 {nm} cost=0.500% med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} mdd_med={np.median(oo['mdd'][:,1]):.4f}")
yr=[]
for y in range(2021,2027):
    s0=days.index(next(x for x in days if x>=f"{y}-01-01")); e0=max(i for i,x in enumerate(days) if x<=(f"{y}-12-31" if y<2026 else "2026-11-30"))
    oo=cold_run(start=s0,end=e0); yr.append(f"{y}:{np.median(oo['fin'][:,1]):.4f}")
print("COLD62 YEAR_STANDALONE cost=0.500% "+" ".join(yr))
roll=[]
for a,b in (("2021-01-04","2022-12-30"),("2023-01-03","2024-12-31"),("2025-01-02","2026-11-30")):
    s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
    oo=cold_run(start=s0,end=e0); roll.append(f"{a}..{b}:{np.median(oo['fin'][:,1]):.4f}")
print("COLD62 ROLL2Y cost=0.500% "+" ".join(roll))
def weekly_from_curve(curve,start=S):
    out={}; lr=np.diff(np.log(np.maximum(curve,1e-12)))
    for i,x in enumerate(days[start+1:start+1+len(lr)]):
        k=dt.date.fromisoformat(x).isocalendar()[:2]; out[k]=out.get(k,0)+lr[i]
    return np.array([out[k] for k in sorted(out)])
wk_eqw=weekly_from_curve(np.cumprod(1+mr[S:E]))
wk=np.array([weekly_from_curve(cur[k]) for k in range(30)]); n=min(len(wk_eqw),wk.shape[1])
print(f"WEEKLY COLD62 weeks={n} mean_wk_logret={wk[:,:n].mean():.5f} t_vs0={tstat(wk[:,:n].mean(0)):.2f} diff_vs_EQW_t={tstat(wk[:,:n].mean(0)-wk_eqw[:n]):.2f}")
print(f"WEEKLY EQW weeks={len(wk_eqw)} mean_wk_logret={wk_eqw.mean():.5f} t_vs0={tstat(wk_eqw):.2f}")

# ---- panic: limit-down>=50, next-day EQW hold5 (item12 calibre) ----
ndn=((R<=-0.095)&traded&main[None,:]).sum(1)  # simple limit-down count, item12 calibre
panic_days=[t for t in range(S,E-5) if ndn[t]>=50]
pan_ev=[(t+1,float(np.prod(1+mr[t+1:t+6])-1)) for t in panic_days]
print(f"PANIC days={len(panic_days)} ndn_max={int(ndn[S:E].max())} ev_gross_mean={np.mean([r for _,r in pan_ev]):.4f} ev_win={np.mean([r>0 for _,r in pan_ev]):.4f}")
regime_table("PANIC_EQW5D", pan_ev)
for c in COSTS:
    eq=1.0; free=S; ntr=0; facs=[]
    for t in panic_days:
        if t+1<free: continue
        r=float(np.prod(1+mr[t+1:t+6])-1); facs.append(1+r-c); eq*=1+r-c; free=t+6; ntr+=1
    seg={}
    for nm,m_ in (("seg21-23",lambda y:y<=2023),("seg24-26",lambda y:y>=2024)):
        e2=1.0; fr=S
        for t in panic_days:
            if t+1<fr or not m_(yrs[t+1]): continue
            e2*=1+float(np.prod(1+mr[t+1:t+6])-1)-c; fr=t+6
        seg[nm]=e2
    yrp={}
    for y in range(2021,2027):
        e2=1.0; fr=S
        for t in panic_days:
            if t+1<fr or yrs[t+1]!=y: continue
            e2*=1+float(np.prod(1+mr[t+1:t+6])-1)-c; fr=t+6
        yrp[y]=e2
    print(f"PANIC_SEQ cost={c:.3%} term={eq:.4f} ntr={ntr} mdd={dd_fac(facs):.4f} seg21-23={seg['seg21-23']:.4f} seg24-26={seg['seg24-26']:.4f} yr="+" ".join(f"{y}:{yrp[y]:.4f}" for y in yrp))
wkd={}
for en,r in pan_ev:
    k=dt.date.fromisoformat(days[en]).isocalendar()[:2]; wkd.setdefault(k,[]).append(r-0.005)
wm=np.array([np.mean(v) for v in wkd.values()])
print(f"WEEKLY PANIC event_weeks={len(wm)} mean_net={wm.mean():.4f} t={tstat(wm):.2f}")
# panic regime note: ret20/vol20 at panic entry distribution
for nm,x,g in (("RET20",ret20,g_r),("VOL20",vol20,g_v)):
    cnt=[int(sum(1 for t,_ in pan_ev if g[t]==k)) for k in range(3)]
    print(f"PANIC_REGIME_DIST {nm} counts={cnt}")
print("TRIALS zero new parameters; 2 regime vars x 3 terciles x 3 lines descriptive; tercile cutoffs full-window (lookahead in cutoff only, regime vars point-in-time); no filter proposed")
print("NOTE index = main-board EQW proxy (931 calibre main&traded&non-anomalous), no real index series locally - unverified vs CSI300/SSE; panic P1 frozen leg exact calibre unverified, item12 EQW5d used; cold pooled trades duplicate across 30 seeds, daily-curve attribution is portfolio-level check")
print("DONE938")
