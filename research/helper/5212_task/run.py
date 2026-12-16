#!/usr/bin/env python3
"""5212 R1 pool-split x 62 cold pool: intersection/complement + 50/50 sleeve overlay.
R1 frozen S9A (prereg43/4732): Fri pool LU40>=6 & r20>=0, main, C>=3, PIT non-ST,
R[fri]<9.5%, C[fri+10] finite (frozen, lookahead disclosed); t+1 limit-up split ->
buy t+2 open rel in (-9.5%,9.5%), 10k lot100, sell en+5 close defer missing/limit-down<=60d,
single-ticket sequential, 30 seeds.
62 frozen 3071/5194: elig main/PIT isST/>=120d/price>=3/no |R|>25% in 60d;
cand r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2; T signal T+1 close buy, 8 slots,
hold10 close sell defer sealed-down/suspension, signal-day cand>20 burst skip, 30 seeds.
Intersection (predeclared): R1 buyable event (fri,i) with 62 mask[fri,i] (same signal day);
also reported mask[en-1,i]. Complement = R1 events not in same-day intersection.
Overlay: daily-rebalanced 50/50 sleeve of paired same-seed 62 and R1 equity curves
(rebalance cost uncharged, disclosed). No new params searched. Paper only.
Data: ~/workspace/18w-work cache_full5_v2.npz + bs_aligned_v2.npz (5194 same source).
"""
import os, datetime as dt, warnings
warnings.filterwarnings('ignore')
import numpy as np
W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window 2021-01-04..2026-11-30")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
mask62=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
s=days.index("2021-01-04"); e=max(i for i,x in enumerate(days) if x<="2026-11-30")
COSTS=[0.0025,0.005,0.01]
# ---- 62 engine (5194 verbatim logic), curves per seed x cost ----
def run62():
    cands=[None]*T; burst=0; sigdays=0
    for t in range(s,e):
        sigdays+=1
        if int(mask62[t-1].sum())>20: burst+=1; continue
        idx=np.where(mask62[t-1]&traded[t]&~luS[t]&elig[t])[0]
        if len(idx): cands[t]=idx
    curves=np.zeros((30,len(COSTS),e-s+1)); ntr=np.zeros(30)
    for k in range(30):
        rng=np.random.default_rng(k); cap=np.full((8,len(COSTS)),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8; ntl=0
        for t in range(s,e+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(COSTS)); hold[j]=-1; ntl+=1
            if t<e and cands[t] is not None:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
            v=cap.copy()
            for j in range(8):
                i=hold[j]
                if i>=0: v[j]=cap[j]*P[t,i]/P[ent[j],i]
            curves[k,:,t-s]=v.sum(0)
        ntr[k]=ntl
    print(f"62 burst_days={burst}/{sigdays} trades_med={np.median(ntr):.0f} cand_days_total={int(mask62[s:e].sum())}")
    return curves
# ---- R1 engine (4732 logic on v2 panel) ----
fri=[t for t,x in enumerate(days) if dt.date.fromisoformat(x).weekday()==4]
entries=[t for t in fri if t>=250 and t+20<T and t+2<=e]
jdx=np.arange(N)
def defer_close(ex):
    ex=ex.copy()
    for _ in range(60):
        badx=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
        if not badx.any(): break
        ex=np.where(badx,np.minimum(ex+1,T-1),ex)
    return ex,np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
def build_r1():
    cand={}; sig=0
    for t in entries:
        thr=np.where(ISST[t-40:t],0.048,0.095)
        lu40=(R[t-40:t]>=thr).sum(axis=0); ret20=Cf[t]/Cf[t-20]-1
        pool=main&np.isfinite(C[t])&np.isfinite(C[t+10])&(C[t]>=3)&(~ISST[t])&(R[t]<0.095)&(lu40>=6)&(ret20>=0)
        t1lu=R[t+1]>=np.where(ISST[t+1],0.048,0.095)
        idx=np.where(pool&np.isfinite(C[t+1])&t1lu)[0]; sig+=len(idx); lst=[]
        if len(idx):
            en=t+2; o=O[en]; rel=o/C[t+1]-1
            entry_ok=np.isfinite(o)&(rel>-0.095)&(rel<0.095)
            ex,ok=defer_close(np.full(N,en+5,dtype=np.int32)); ok&=entry_ok
            for i in idx:
                if not ok[i]: continue
                ep=O[en,i]; sh=int(10000//(ep*100))*100
                if sh<=0: continue
                lst.append(dict(en=en,ex=int(ex[i]),i=int(i),fri=t,f=float(sh*ep/10000),
                                r=float(C[ex[i],i]/ep-1)))
        cand[t]=lst
    print(f"R1 pool_fridays={len(entries)} {days[entries[0]]}..{days[entries[-1]]} signals={sig} buyable={sum(len(v) for v in cand.values())}")
    return cand
def r1_curves(cand):
    curves=np.zeros((30,len(COSTS),e-s+1)); ntr=np.zeros(30)
    for k in range(30):
        rng=np.random.default_rng(k); taken=[]; free=entries[0]
        for t in entries:
            if t+2<free or t+2>e: continue
            c=cand.get(t,[])
            if not c: continue
            tr=c[int(rng.integers(len(c)))]; taken.append(tr); free=tr['ex']+1
        ntr[k]=len(taken)
        for ci,cost in enumerate(COSTS):
            eq=np.ones(e-s+1); cap=1.0; ti=0; cur=None
            for tt in range(s,e+1):
                while ti<len(taken) and taken[ti]['en']==tt: cur=(taken[ti],cap); ti+=1
                if cur is not None:
                    z,base=cur
                    if tt<=z['ex']:
                        ep=O[z['en'],z['i']]
                        eq[tt-s]=base*(1-z['f']+z['f']*Cf[tt,z['i']]/ep)
                        if tt==z['ex']:
                            cap=base*(1+z['f']*(z['r']-cost)); eq[tt-s]=cap; cur=None
                    else: cur=None; eq[tt-s]=cap
                else: eq[tt-s]=cap
            curves[k,ci]=eq
    return curves,ntr
def summ(tag,curves):
    yrs=np.array([int(x[:4]) for x in days[s+1:e+1]])
    for ci,cost in enumerate(COSTS):
        fin=curves[:,ci,-1]; mdds=np.array([ (c/np.maximum.accumulate(c)-1).min() for c in curves[:,ci]])
        rets=curves[:,ci,1:]/curves[:,ci,:-1]-1
        seg1=np.median([np.prod(1+rets[k,yrs<=2023]) for k in range(30)])
        seg2=np.median([np.prod(1+rets[k,yrs>=2024]) for k in range(30)])
        yr=" ".join(f"yr{y}={np.median([np.prod(1+rets[k,yrs==y]) for k in range(30)]):.4f}" for y in range(2021,2027))
        print(f"{tag} cost={cost:.3%} term_med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} mdd_med={np.median(mdds):.4f} seg21-23={seg1:.4f} seg24-26={seg2:.4f} {yr}")
def weekly_t(tag,curves):
    # median curve @0.5% vs mainboard EW, weekly log excess
    cur=np.median(curves[:,1],axis=0); dd=days[s:e+1]
    lr=np.diff(np.log(np.maximum(cur,1e-12))); br=mret[s+1:e+1]; wk={}
    for i,x in enumerate(dd[1:]):
        key=dt.date.fromisoformat(x).isocalendar()[:2]; wk.setdefault(key,[0.0,0.0])
        wk[key][0]+=lr[i]; wk[key][1]+=br[i]
    a=np.array([wk[k][0] for k in sorted(wk)]); b=np.array([wk[k][1] for k in sorted(wk)])
    ex=a-b; t=ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex))) if ex.std(ddof=1)>0 else float('nan')
    print(f"WEEKLY {tag} @0.5% n={len(ex)} excess_mean={ex.mean():.6f} t={t:.4f} corr_with_EW={np.corrcoef(a,b)[0,1]:.4f}")
    return a
c62=run62(); cand=build_r1(); cR1,nR1=r1_curves(cand)
print(f"R1 trades_med={np.median(nR1):.0f}")
summ("62_ONLY",c62); summ("R1_ONLY",cR1)
print(f"ANCHOR 62@0.5% med={np.median(c62[:,1,-1]):.4f} target5194=2.7307 diff={np.median(c62[:,1,-1])-2.7307:+.6f}")
assert abs(np.median(c62[:,1,-1])-2.7307)<5e-4
print(f"ANCHOR R1@0.5% med={np.median(cR1[:,1,-1]):.4f} ref4732/439=0.0037 (panel v2 to 2026-11-30 vs v3ext to 12-11, diff disclosed)")
# intersection / complement
ev=[tr for v in cand.values() for tr in v]
inter=[tr for tr in ev if mask62[tr['fri'],tr['i']]]
inter_en=[tr for tr in ev if mask62[tr['en']-1,tr['i']]]
comp=[tr for tr in ev if not mask62[tr['fri'],tr['i']]]
set62=set(zip(*np.where(mask62[s:e]))); set62={(int(a)+s,int(b)) for a,b in set62}
setR1={(tr['fri'],tr['i']) for tr in ev}
for tag,sub in (("INTER_fri",inter),("INTER_en-1",inter_en),("COMP_R1not62",comp),("R1_ALL",ev)):
    net=np.array([tr['r']-0.005 for tr in sub]) if sub else np.array([np.nan])
    print(f"{tag} events={len(sub)} share_of_R1={len(sub)/max(len(ev),1):.4f} net_mean@0.5%={np.nanmean(net):.4f} net_med={np.nanmedian(net):.4f} winrate={np.nanmean(net>0):.4f}")
print(f"SETS 62_cand_day_stock={len(set62)} R1_fri_stock={len(setR1)} intersect={len(set62&setR1)} jaccard={len(set62&setR1)/max(len(set62|setR1),1):.6f}")
print(f"DIAG mask62_on_entry_fridays={int(mask62[entries].sum())} R1_events_elig62_at_fri={sum(bool(elig[tr['fri'],tr['i']]) for tr in ev)}/{len(ev)} R1_events_mask62_any_pm10d={sum(bool(mask62[max(0,tr['fri']-10):tr['fri']+11,tr['i']].any()) for tr in ev)}/{len(ev)}")
def sub_cand(keep):
    return {t:[tr for tr in lst if keep(tr)] for t,lst in cand.items()}
cI,nI=r1_curves(sub_cand(lambda tr: bool(mask62[tr['fri'],tr['i']])))
cC,nC=r1_curves(sub_cand(lambda tr: not mask62[tr['fri'],tr['i']]))
print(f"INTER trades_med={np.median(nI):.0f} COMP trades_med={np.median(nC):.0f}")
summ("R1_INTER62",cI); summ("R1_COMP",cC)
# 50/50 daily-rebalanced sleeve, paired seeds
ov=np.zeros_like(c62)
for ci in range(3):
    r62=c62[:,ci,1:]/c62[:,ci,:-1]-1; rR=cR1[:,ci,1:]/cR1[:,ci,:-1]-1
    ov[:,ci,0]=1.0; ov[:,ci,1:]=np.cumprod(1+0.5*r62+0.5*rR,axis=1)
summ("OVERLAY_50_50_dailyrebal",ov)
# buy-hold 50/50 initial (no rebalance) diagnostic @0.5
bh=0.5*c62[:,1]+0.5*cR1[:,1]
print(f"OVERLAY_BH50 @0.5% term_med={np.median(bh[:,-1]):.4f} mdd_med={np.median([(c/np.maximum.accumulate(c)-1).min() for c in bh]):.4f}")
w62=weekly_t("62_ONLY",c62); wR=weekly_t("R1_ONLY",cR1); wO=weekly_t("OVERLAY50",ov)
print(f"CORR weekly_log 62_vs_R1={np.corrcoef(w62,wR)[0,1]:.4f} (median curves @0.5%)")
ew=np.cumprod(1+mret[s:e+1]); ew=ew/ew[0]
print(f"EW_MAIN term={ew[-1]:.4f} mdd={(ew/np.maximum.accumulate(ew)-1).min():.4f}")
print("formal_pass=0 (overlay diagnostic; R1 falsified leg, no five-line/split-half pass claimed)")
