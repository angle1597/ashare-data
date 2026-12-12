#!/usr/bin/env python3
"""942: extend cache panel 2026-12-09..11 from data-3y merged csv; rerun 3 frozen legs.
Legs (no tuning, trials=1 config/leg): cold62 D+gate lag1 (62_deep engine formulas),
W4 (44_w4 signal+run_single verbatim logic), panic basket-A 5d (item12 def approx).
Windows: end=2026-11-30 (anchor), 2026-12-08 (old panel end), 2026-12-11 (extended).
amount/isST/turnover for 12-09..11 are missing in source: amount/turn=NaN, isST=False
placeholder, all flagged unverified; legs use isST only via eligibility (risk noted).
Paper only."""
import os, json
import numpy as np, pandas as pd
from scipy import stats
W=os.path.expanduser("~/workspace/18w-work"); OUT=os.path.dirname(os.path.abspath(__file__))
d=np.load(f"{W}/data/cache_full5_v2.npz"); O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]; T,N=C.shape
bs=np.load(f"{W}/bs_aligned_v2.npz"); ISST=bs["isST"].astype(bool); AMT_BS=bs["amt"].astype(float)
tn=np.load(f"{W}/turn_aligned_v2.npz"); TURN=tn["turn"].astype(float)
print(f"OLD panel {T}x{N} {days[0]}..{days[-1]}")
# --- extend ---
csv=os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
df=pd.read_csv(csv,usecols=["date","symbol","open","high","low","close","volume","amount","isST","turnover"],
               dtype={"symbol":str})
df=df[df.date>="2026-12-07"]
sidx={s:i for i,s in enumerate(syms)}
for dt in ["2026-12-07","2026-12-08"]:  # overlap check vs cache
    sub=df[df.date==dt]; t=days.index(dt); ii=np.array([sidx[s] for s in sub.symbol])
    dc=np.abs(sub.close.values-C[t,ii]); dv=np.abs(sub.volume.values/100-V[t,ii])
    print(f"OVERLAP {dt} rows={len(sub)} close_maxdiff={np.nanmax(dc):.6f} vol_lots_maxdiff={np.nanmax(dv):.2f}")
newd=["2026-12-09","2026-12-10","2026-12-11"]; k=len(newd)
O2=np.vstack([O,np.full((k,N),np.nan)]); C2=np.vstack([C,np.full((k,N),np.nan)])
H2=np.vstack([H,np.full((k,N),np.nan)]); L2=np.vstack([L,np.full((k,N),np.nan)])
V2=np.vstack([V,np.full((k,N),np.nan)])
IS2=np.vstack([ISST,np.zeros((k,N),bool)]); AM2=np.vstack([AMT_BS,np.full((k,N),np.nan)])
TU2=np.vstack([TURN,np.full((k,N),np.nan)])
for j,dt in enumerate(newd):
    sub=df[df.date==dt]; ii=np.array([sidx[s] for s in sub.symbol]); t=T+j
    O2[t,ii]=sub.open.values; C2[t,ii]=sub.close.values; H2[t,ii]=sub.high.values
    L2[t,ii]=sub.low.values; V2[t,ii]=sub.volume.values/100.0  # shares->lots
    print(f"EXT {dt} rows={len(sub)} traded={(sub.volume.values>0).sum()} "
          f"amount_nonnull={sub.amount.notna().sum()} isST_nonnull={sub.isST.notna().sum()} "
          f"turnover_nonnull={sub.turnover.notna().sum()} (gaps=unverified)")
days2=days+newd
np.savez_compressed(f"{OUT}/cache_full5_v3_ext.npz",O=O2,C=C2,H=H2,L=L2,V=V2,
                    days=np.array(days2),syms=np.array(syms))
np.savez_compressed(f"{OUT}/bs_aligned_v3_ext.npz",isST=IS2,amt=AM2,days=np.array(days2),syms=np.array(syms))
np.savez_compressed(f"{OUT}/turn_aligned_v3_ext.npz",turn=TU2,days=np.array(days2),syms=np.array(syms))
print(f"NEW panel {O2.shape[0]}x{N} {days2[0]}..{days2[-1]} saved local npz x3 (not pushed, binary)")
O,C,H,L,V,ISST,days=O2,C2,H2,L2,V2,IS2,days2; T=len(days)
# --- shared features (62_deep verbatim) ---
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); o=cs.copy(); o[w:]=cs[w:]-cs[:-w]; return o
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"): hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
mask=elig&(pct(r20,elig)>0.6)&(pct(amt20,elig)<=0.2)&(pct(off60,elig)<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); above=lvl>pd.Series(lvl).rolling(20).mean().values
S=days.index("2021-01-04"); COSTS=(0.0025,0.005,0.01)
def stats_fin(fin,mdd):  # fin (nsim,3)
    return {f"c{c}":dict(med=round(float(np.median(fin[:,i])),4),
            p10=round(float(np.percentile(fin[:,i],10)),4),p90=round(float(np.percentile(fin[:,i],90)),4),
            mdd_med=round(float(np.median(mdd[:,i])),4)) for i,c in enumerate(COSTS)}
# --- cold62 engine (K=8,Hd=10,lag=1,gate20,seeds30) ---
def cold(end):
    e=max(i for i,x in enumerate(days) if x<=end); cands=[None]*T
    for t in range(S,e):
        if not above[t]: continue
        idx=np.where(mask[t-1]&traded[t]&~luS[t]&elig[t])[0]
        if len(idx): cands[t]=idx
    fin=np.zeros((30,3)); mdd=np.zeros((30,3)); ntr=np.zeros(30); curves=[]
    for kk in range(30):
        rng=np.random.default_rng(kk); cap=np.full((8,3),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        eq=np.zeros((e-S+1,3)); tl=0
        for t in range(S,e+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(COSTS)); hold[j]=-1; tl+=1
            if t<e and cands[t] is not None:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held={h for h in hold if h>=0}; cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
            v=cap.copy()
            for j in range(8):
                if hold[j]>=0: v[j]=cap[j]*(1+P[t,hold[j]]/P[ent[j],hold[j]]-1)
            eq[t-S]=v.sum(0)
        fin[kk]=eq[-1]; mdd[kk]=(eq/np.maximum.accumulate(eq,0)-1).min(0); ntr[kk]=tl; curves.append(eq[:,1])
    return fin,mdd,int(np.median(ntr)),np.array(curves),e
# --- W4 (44 verbatim signal/run_single, lot fraction 10k) ---
valid=np.isfinite(C)&~bad; LU=valid&(R>=0.095)
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60)/(H60-L60)
def w4(end):
    e=max(i for i,x in enumerate(days) if x<=end); sig={}
    for t in range(S+1,e):
        cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)
                      &np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
        if len(cand)==0: continue
        op=O[t,cand]/Cf[t-1,cand]; keep=cand[(op>=0.96)&(op<=0.97)]
        if len(keep): sig[t]=[int(i) for i in keep]
    def exit_next(en,i):
        x=en+1
        while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
        return x if x<T and np.isfinite(C[x,i]) else None
    fin=np.zeros((30,3)); ntr=[]; curves=[]
    for sd in range(30):
        rng=np.random.default_rng(sd); tl=[]; free=S
        for en in sorted(sig):
            if en<free or en>=e: continue
            idx=[i for i in sig[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i=int(rng.choice(idx)); x=exit_next(en,i)
            if x is None or x<=en: continue
            tl.append((en,x,i)); free=x+1
        taken=[]; free2=S
        for en,x,i in tl:
            if en<free2: continue
            sh=int(10000//(O[en,i]*100))*100
            if sh<=0: continue
            taken.append((en,x,i,sh*O[en,i]/10000)); free2=x+1
        for ci,c in enumerate(COSTS):
            eq=1.0
            for en,x,i,f in taken: eq*=1+f*(C[x,i]/O[en,i]-1-c)
            fin[sd,ci]=eq
        ntr.append(len(taken))
        curve=np.ones(e-S+1); eq=1.0; ti=0
        for t in range(S,e+1):
            while ti<len(taken) and taken[ti][1]==t:
                en,x,i,f=taken[ti]; eq*=1+f*(C[x,i]/O[en,i]-1-0.005); ti+=1
            curve[t-S]=eq
        curves.append(curve)
    mdd=np.array([ (cv/np.maximum.accumulate(cv)-1).min() for cv in curves])
    return fin,np.tile(mdd[:,None],(1,3)),int(np.median(ntr)),np.array(curves),e,sum(len(v) for v in sig.values())
# --- panic basket A 5d ---
def panic(end):
    e=max(i for i,x in enumerate(days) if x<=end)
    dn=np.sum(main&traded&~ISST&(R<=-0.095)&~bad,axis=1)
    pdays=[t for t in range(S,e) if dn[t]>=50]
    rets=[]; used=[]; exits=[]; free=S
    for t in pdays:
        en=t+1
        if en<free or en+4>e: continue
        idx=np.where(main&traded[t]&~ISST[t]&(Cf[t]>=3)&(nhist[t]>=120)
                     &traded[en]&np.isfinite(O[en])&(O[en]<Cf[t]*1.095))[0]
        if len(idx)<50: continue
        x=en+4; r=float(np.nanmean(C[x,idx]/O[en,idx]-1)); rets.append(r); used.append(days[t]); exits.append(x); free=x+1
    fin=np.array([[np.prod([1+r-c for r in rets])] for c in COSTS]).T
    curves=[]
    for c in COSTS:
        eq=1.0; curve=np.ones(e-S+1); ui=0
        # approx: apply at exit days in order
        for t in range(S,e+1):
            while ui<len(exits) and exits[ui]==t: eq*=1+rets[ui]-c; ui+=1
            curve[t-S]=eq
        curves.append(curve)
    mdd=np.array([(cv/np.maximum.accumulate(cv)-1).min() for cv in curves])[None,:]
    return fin,mdd,len(rets),np.array([curves[1]]),e,(len(pdays),used[-3:] if used else [])
# --- bench + weekly t (0.5% curve median seed vs bench) ---
def bench(e):
    lv=np.cumprod(1+mret[S+1:e+1]); return float(lv[-1]),float((lv/np.maximum.accumulate(lv)-1).min()),lv
def weekly_t(curve,e):
    import datetime as dt
    dd=days[S:e+1]; bl=np.concatenate([[1.0],bench(e)[2]])
    def wk(v):
        lr=np.diff(np.log(np.maximum(v,1e-12))); out={}
        for i,dstr in enumerate(dd[1:]):
            key=dt.date.fromisoformat(dstr).isocalendar()[:2]; out[key]=out.get(key,0)+lr[i]
        return out
    a,b=wk(curve),wk(bl); keys=sorted(set(a)&set(b))
    diff=np.array([a[k]-b[k] for k in keys]); av=np.array([a[k] for k in keys])
    t1=stats.ttest_1samp(av,0).statistic if len(av)>2 else np.nan
    t2=stats.ttest_1samp(diff,0).statistic if len(diff)>2 else np.nan
    return len(keys),round(float(t1),3),round(float(t2),3)
res={}
for name,fn in [("cold62",cold),("W4",w4),("panicA5d",panic)]:
    for end in ["2026-11-30","2026-12-08","2026-12-11"]:
        out=fn(end); fin,mdd,ntr,curves,e=out[:5]
        medcurve=curves[int(np.argsort(fin[:,1])[len(fin)//2])] if len(curves)>1 else curves[0]
        bf,bm,_=bench(e); wk=weekly_t(medcurve,e)
        seg={}
        for sn,send in [("2021-23","2023-12-31")]:
            o2=fn(send); seg[sn]=round(float(np.median(o2[0][:,1])),4)
        seg["2024-26_ratio"]=round(float(np.median(fin[:,1]))/seg["2021-23"],4) if seg["2021-23"] else None
        yr={}
        dd=np.array(days[S:e+1])
        for y in range(2021,2027):
            idx=np.where([x[:4]==str(y) for x in dd])[0]
            if len(idx): yr[y]=round(float(medcurve[idx[-1]]/(medcurve[max(idx[0]-1,0)] if y>2021 else 1.0)),4)
        extra=out[5] if len(out)>5 else None
        print(f"LEG {name} end={end} ntr_med={ntr} extra={extra} {json.dumps(stats_fin(fin,mdd))} "
              f"seg05={seg} yearly05_medseed={yr} bench_fin={bf:.4f} bench_mdd={bm:.4f} weekly(n,t,t_vs_bench)={wk}")
        res[f"{name}_{end}"]=dict(ntr=ntr,stats=stats_fin(fin,mdd),seg=seg,yearly=yr,bench=round(bf,4),weekly=wk)
print("TRIALS 3 legs x 1 frozen config = 3 (no tuning); ends are reconciliation, not selection")
print("DEC_SIGNALS cold_cands_1209_1211=", [int(mask[days.index(x)].sum()) for x in newd],
      "panic_dn_counts=", [int(np.sum(main&traded[days.index(x)]&~ISST[days.index(x)]&(R[days.index(x)]<=-0.095))) for x in newd])
json.dump(res,open(f"{OUT}/results.json","w"),ensure_ascii=False,indent=1)
print("DONE")
