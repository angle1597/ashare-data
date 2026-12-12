#!/usr/bin/env python3
"""931 survivorship audit: delisted last-60d returns + terminal-value haircut
when delisted stocks are included, per main line (EQW control / 62 cold / W4).
INCL = panel as-is (delisted retained to last traded day). EXCL = lookahead
survivorship-biased universe: every stock that eventually delists removed from
the universe entirely (eligibility, percentiles, gate EQW, signals).
Haircut = INCL/EXCL - 1 (how much the biased version overstates terminal).
Delisted := traded at least once and last traded day (finite C & V>0) more than
20 trading days before panel end. Frozen rules only (425 cold clean calibre,
821/766 W4, 821 EQW); zero new parameters, no scan. Paper only, no orders.
"""
import os, hashlib, datetime as dt
import numpy as np, pandas as pd
W = os.path.expanduser("~/workspace/18w-work")
FILES = [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{W}/data/meta.csv"]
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

# ---- delisted set ----
last=np.where(traded.any(0), T-1-np.argmax(traded[::-1],0), -1)
gone=(last>=0)&(last<T-21)
never=last<0
meta=pd.read_csv(FILES[2]); out=dict(zip(meta.code.str.replace('.','',regex=False),meta.outDate.astype(str)))
gi=np.where(gone)[0]
print(f"DELIST gone={int(gone.sum())} alive_last21={int((last>=T-21).sum())} never_traded={int(never.sum())} "
      f"gone_with_meta_outDate={sum(out.get(syms[i],'nan')!='nan' for i in gi)}/{len(gi)} main_gone={int((gone&main).sum())}")
from collections import Counter
print(f"DELIST_BY_LASTYEAR {dict(sorted(Counter(days[last[i]][:4] for i in gi).items()))}")
for w_ in (20,60,120):
    r=np.array([C[last[i],i]/C[last[i]-w_,i]-1 for i in gi if last[i]>=w_ and np.isfinite(C[last[i]-w_,i]) and C[last[i]-w_,i]>0])
    print(f"LAST{w_} n={len(r)} mean={r.mean():.4f} med={np.median(r):.4f} p10={np.percentile(r,10):.4f} p90={np.percentile(r,90):.4f} "
          f"min={r.min():.4f} frac_lt_-50pct={np.mean(r<-0.5):.4f} frac_pos={np.mean(r>0):.4f}")
# ST status near end of life
print(f"DELIST_ST_at_last={int(ISST[last[gi],gi].sum())}/{len(gi)} ST_ever_last60={int(sum(ISST[max(0,last[i]-59):last[i]+1,i].any() for i in gi))}/{len(gi)}")

def eqw_series(excl):
    m=main&traded&~bad&(np.arange(T)[:,None]>0)
    if excl: m=m&~gone[None,:]
    return np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
def prod_seg(ret, lo, hi): return float(np.prod(1+ret[lo:hi]))
for tag,excl in (("INCL",False),("EXCL",True)):
    mr=eqw_series(excl)
    print(f"EQW {tag} term={prod_seg(mr,S,E):.4f} seg21-23={prod_seg(mr,S,days.index('2024-01-02')):.4f} "
          f"seg24-26={prod_seg(mr,days.index('2024-01-02'),E):.4f} "
          f"yr="+",".join(f"{y}:{prod_seg(mr,max(S,np.where(yrs==y)[0][0]),min(E,np.where(yrs==y)[0][-1]+1)):.4f}" for y in range(2021,2027)))
    lv=np.cumprod(1+mr[S:E]); print(f"EQW {tag} mdd={(lv/np.maximum.accumulate(lv)-1).min():.4f}")
mr_i, mr_e = eqw_series(False), eqw_series(True)
print(f"EQW HAIRCUT incl/excl-1={prod_seg(mr_i,S,E)/prod_seg(mr_e,S,E)-1:.4f} "
      f"seg21-23={prod_seg(mr_i,S,days.index('2024-01-02'))/prod_seg(mr_e,S,days.index('2024-01-02'))-1:.4f} "
      f"seg24-26={prod_seg(mr_i,days.index('2024-01-02'),E)/prod_seg(mr_e,days.index('2024-01-02'),E)-1:.4f}")

# ---- 62 cold (425 clean calibre), incl vs excl ----
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2); off60=Cf/hi60-1
nhist=np.cumsum(traded,0); P=np.cumprod(1+Rc,axis=0)
def cold_mask(excl):
    elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
    if excl: elig=elig&~gone[None,:]
    def pct(x,el):
        Pp=np.full_like(x,np.nan)
        for t in range(T):
            idx=np.where(el[t])[0]
            if len(idx)<300: continue
            o=np.argsort(np.argsort(x[t,idx])); Pp[t,idx]=(o+0.5)/len(idx)
        return Pp
    return elig&(pct(r20,elig)>0.6)&(pct(amt20,elig)<=0.2)&(pct(off60,elig)<=0.2)
def cold_run(mask, above, start=S, end=E, K=8, Hd=10, nsim=30):
    cold=[None]*T
    for t in range(start,end):
        idx=np.where(mask[t-1]&traded[t]&~luS[t])[0]
        if len(idx): cold[t]=idx
    gate=np.zeros(T,bool); gate[1:]=above[:-1]
    fin=np.zeros((nsim,3)); mdd=np.zeros((nsim,3)); ntr=np.zeros(nsim); curves=[]; gone_tr=np.zeros(nsim)
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((K,3),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((end-start+1,3)); tl=0; gt=0
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(COSTS)); hold[j]=-1; tl+=1; gt+=bool(gone[i])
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
        fin[k]=eq[-1]; mdd[k]=(eq/np.maximum.accumulate(eq,0)-1).min(0); ntr[k]=tl; gone_tr[k]=gt; curves.append(eq)
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),gone_tr=gone_tr)
cold_res={}
for tag,excl in (("INCL",False),("EXCL",True)):
    mask=cold_mask(excl); mr=eqw_series(excl); lvl=np.cumprod(1+mr)
    above=lvl>pd.Series(lvl).rolling(20).mean().values
    cand=int(mask[S:E].sum()); cand_gone=int((mask[S:E]&gone[None,:]).sum())
    o=cold_run(mask,above); cold_res[tag]=(o,mask,above)
    for ci,c in enumerate(COSTS):
        f=o['fin'][:,ci]
        print(f"COLD62 {tag} cost={c:.3%} cand_stockdays={cand} cand_gone={cand_gone} med={np.median(f):.4f} p10={np.percentile(f,10):.4f} "
              f"p90={np.percentile(f,90):.4f} mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))} gone_trades_med={float(np.median(o['gone_tr'])):.1f}")
for ci,c in enumerate(COSTS):
    fi=cold_res['INCL'][0]['fin'][:,ci]; fe=cold_res['EXCL'][0]['fin'][:,ci]; ratio=fi/fe
    print(f"COLD62 HAIRCUT cost={c:.3%} med_ratio-1={np.median(fi)/np.median(fe)-1:.4f} paired_ratio_med={np.median(ratio):.4f} "
          f"paired_diff_med={np.median(fi-fe):.4f} paired_diff_t={(fi-fe).mean()/((fi-fe).std(ddof=1)/np.sqrt(30)):.2f} seeds_incl_lt_excl={int((fi<fe).sum())}/30")
# cold segments / yearly / rolling standalone 0.5%
for tag in ("INCL","EXCL"):
    _,mask,above=cold_res[tag]
    for nm,a,b in (("seg21-23","2021-01-04","2023-12-29"),("seg24-26","2024-01-02","2026-11-30")):
        s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
        o=cold_run(mask,above,start=s0,end=e0); f=o['fin'][:,1]
        print(f"COLD62 {tag} {nm} cost=0.500% med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} mdd_med={np.median(o['mdd'][:,1]):.4f}")
    yr=[]
    for y in range(2021,2027):
        s0=days.index(next(x for x in days if x>=f"{y}-01-01")); e0=max(i for i,x in enumerate(days) if x<=(f"{y}-12-31" if y<2026 else "2026-11-30"))
        o=cold_run(mask,above,start=s0,end=e0); yr.append(f"{y}:{np.median(o['fin'][:,1]):.4f}")
    print(f"COLD62 {tag} YEAR_STANDALONE cost=0.500% "+" ".join(yr))
    roll=[]
    for a,b in (("2021-01-04","2022-12-30"),("2023-01-03","2024-12-31"),("2025-01-02","2026-11-30")):
        s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
        o=cold_run(mask,above,start=s0,end=e0); roll.append(f"{a}..{b}:{np.median(o['fin'][:,1]):.4f}")
    print(f"COLD62 {tag} ROLL2Y cost=0.500% "+" ".join(roll))

# ---- W4 (821/766 frozen), incl vs excl ----
valid=np.isfinite(C)&~(np.abs(R)>0.25); LU=valid&(R>=0.095)
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60)/(H60-L60)
def w4_sig(excl):
    sig={}
    for t in range(S+1,E):
        cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
        if excl: cand=np.array([i for i in cand if not gone[i]])
        if len(cand):
            op=O[t,cand]/Cf[t-1,cand]; keep=cand[(op>=0.96)&(op<=0.97)]
            if len(keep): sig[t]=[int(i) for i in keep]
    return sig
def exit_day(en,i):
    x=en+1
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x if x<T and np.isfinite(C[x,i]) else None
def lot_frac(price):
    if not np.isfinite(price) or price<=0: return 0.0
    sh=int(10_000//(price*100))*100; return sh*price/10_000 if sh>0 else 0.0
def w4_run(sig,cost,lo=S,hi=E):
    out=[]
    for sd in range(30):
        rng=np.random.default_rng(sd); tl=[]; free=lo
        for en in sorted(sig):
            if en<lo or en>=hi or en<free: continue
            idx=[i for i in sig[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i=int(rng.choice(idx)); x=exit_day(en,i)
            if x is None or x<=en: continue
            tl.append((en,x,i)); free=x+1
        trades=[]; free2=lo
        for en,x,i in tl:
            if en<free2: continue
            f=lot_frac(O[en,i])
            if f<=0: continue
            r=C[x,i]/O[en,i]-1
            trades.append(dict(en=en,x=x,i=i,r=float(r),yr=int(yrs[en]),fac=float(1+f*(r-cost))))
            free2=x+1
        eq=1.0
        for tr in trades: eq*=tr['fac']
        out.append(dict(term=eq,trades=trades))
    return out
def dd_fac(facs):
    eq=peak=1.0; m=0.0
    for f in facs: eq*=f; peak=max(peak,eq); m=min(m,eq/peak-1)
    return m
w4_res={}
for tag,excl in (("INCL",False),("EXCL",True)):
    sig=w4_sig(excl); nsig=sum(len(v) for v in sig.values()); ngone=sum(1 for v in sig.values() for i in v if gone[i])
    ev=[(en,i,float(C[exit_day(en,i),i]/O[en,i]-1)) for en,idxs in sig.items() for i in idxs if exit_day(en,i)]
    print(f"W4 {tag} signals={nsig} signal_days={len(sig)} signals_gone={ngone} events={len(ev)} ev_mean={np.mean([r for *_,r in ev]):.4f}")
    w4_res[tag]={}
    for c in COSTS:
        runs=w4_run(sig,c); w4_res[tag][c]=runs; terms=np.array([r['term'] for r in runs])
        dds=np.array([dd_fac([t['fac'] for t in r['trades']]) for r in runs])
        seg={}
        for nm,m in (("seg21-23",lambda y:y<=2023),("seg24-26",lambda y:y>=2024)):
            seg[nm]=float(np.median([np.prod([t['fac'] for t in r['trades'] if m(t['yr'])]) for r in runs]))
        yr=" ".join(f"{y}:{float(np.median([np.prod([t['fac'] for t in r['trades'] if t['yr']==y]) for r in runs])):.4f}" for y in range(2021,2027))
        print(f"W4 {tag} cost={c:.3%} med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} "
              f"mdd_med={np.median(dds):.4f} seg21-23={seg['seg21-23']:.4f} seg24-26={seg['seg24-26']:.4f} ntr_med={int(np.median([len(r['trades']) for r in runs]))} yr {yr}")
for c in COSTS:
    ti=np.array([r['term'] for r in w4_res['INCL'][c]]); te=np.array([r['term'] for r in w4_res['EXCL'][c]])
    print(f"W4 HAIRCUT cost={c:.3%} med_ratio-1={np.median(ti)/np.median(te)-1:.4f} paired_diff_med={np.median(ti-te):.4f} "
          f"paired_diff_t={(ti-te).mean()/((ti-te).std(ddof=1)/np.sqrt(30)):.2f} seeds_incl_lt_excl={int((ti<te).sum())}/30")

# ---- weekly t: each line INCL vs EQW INCL, and INCL-EXCL weekly (cold curves / W4 events) ----
def weekly_from_curve(curve, start=S):
    out={}
    lr=np.diff(np.log(np.maximum(curve,1e-12)))
    for i,x in enumerate(days[start+1:start+1+len(lr)]):
        k=dt.date.fromisoformat(x).isocalendar()[:2]; out[k]=out.get(k,0)+lr[i]
    return np.array([out[k] for k in sorted(out)])
def tstat(x): return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))
wk_eqw=weekly_from_curve(np.cumprod(1+mr_i[S:E]))
for tag in ("INCL","EXCL"):
    cur=cold_res[tag][0]['curves'][:,:,1]
    wk=np.array([weekly_from_curve(cur[k]) for k in range(30)])
    n=min(len(wk_eqw),wk.shape[1])
    print(f"WEEKLY COLD62 {tag} cost=0.500% weeks={n} mean_wk_logret={wk[:,:n].mean():.5f} t_vs0={tstat(wk[:,:n].mean(0)):.2f} "
          f"diff_vs_EQWINCL_t={tstat(wk[:,:n].mean(0)-wk_eqw[:n]):.2f}")
sig_i=w4_sig(False)
ev=[(en,float(C[exit_day(en,i),i]/O[en,i]-1)-0.005) for en,idxs in sig_i.items() for i in idxs if exit_day(en,i)]
wkd={}
for en,r in ev:
    k=dt.date.fromisoformat(days[en]).isocalendar()[:2]; wkd.setdefault(k,[]).append(r)
wm=np.array([np.mean(v) for v in wkd.values()])
print(f"WEEKLY W4 INCL cost=0.500% event_weeks={len(wm)} weekly_mean_net={wm.mean():.4f} weekly_t={tstat(wm):.2f}")
print(f"WEEKLY EQW INCL weeks={len(wk_eqw)} mean_wk_logret={wk_eqw.mean():.5f} t_vs0={tstat(wk_eqw):.2f}")
# rolling EQW 2y
for tag,mr in (("INCL",mr_i),("EXCL",mr_e)):
    roll=[]
    for a,b in (("2021-01-04","2022-12-30"),("2023-01-03","2024-12-31"),("2025-01-02","2026-11-30")):
        s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
        roll.append(f"{a}..{b}:{prod_seg(mr,s0,e0):.4f}")
    print(f"EQW {tag} ROLL2Y gross "+" ".join(roll))
gev=[(days[en],syms[i],float(C[exit_day(en,i),i]/O[en,i]-1)) for en,idxs in sig_i.items() for i in idxs if gone[i] and exit_day(en,i)]
print(f"W4_GONE_EVENTS n={len(gev)} mean={np.mean([r for *_,r in gev]):.4f} med={np.median([r for *_,r in gev]):.4f} detail={[(a,b,round(r,4)) for a,b,r in gev]}")
_m=cold_res['INCL'][1]; print(f"COLD62 cand_gone_share={int((_m[S:E]&gone[None,:]).sum())/int(_m[S:E].sum()):.4f}")
print("TRIALS zero new parameters; 3 lines x INCL/EXCL x cost3 + segments/yearly/rolling descriptive; frozen rules 425/821")
print("NOTE delisted last-60d uses traded-day index last-60 (calendar gaps if suspended); post-delist recovery/OTC value unverified, terminal price = last traded close; never-traded 77 excluded from both arms")
print("DONE931")
