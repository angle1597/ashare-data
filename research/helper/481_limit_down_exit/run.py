#!/usr/bin/env python3
"""481 跌停卖不出压力: 持有期末遇封跌停顺延概率/尾部损失/终值p10影响.
候选: 62冷门D+门lag1 anchor(372口径,含同日错位非可执行)+clean(T+1可执行近似)+随机对照; W4(116口径).
口径: dnS=traded & R<=-9.5% & 收盘贴最低(<=L*1.001); W4原引擎跌停判定=R<=-9.5%(不查贴最低),保留原样并另报dnS子集.
臂: defer=真实(停牌+封跌停顺延至首个可卖日收盘); dnforce=诊断不可执行(只顺延停牌,封跌停日在计划日收盘强平);
    stressK=defer且计划日封跌停的笔收益因子再乘0.9^K(K=1,2,3,模拟额外K个封板日;槽位占用不延长,偏乐观,标注).
62: 8槽持10日,30种子0..29同种子配对,成本0.25/0.5/1%往返/笔. W4: 单票顺序,30种子,整手f,成本同三档.
数据 cache_full5_v2+bs_aligned_v2 PIT isST含退市. 纸面only. 无参数搜索."""
import os,hashlib,datetime as dt,json
import numpy as np,pandas as pd
from scipy import stats
W=os.path.expanduser("~/workspace/18w-work")
for f in [f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"]:
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}",flush=True)
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV"); days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape; bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R); valid=np.isfinite(C)&~bad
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
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
r20p,amtp,offp=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(r20p>0.6)&(amtp<=0.2)&(offp<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); above=lvl>pd.Series(lvl).rolling(20).mean().values
S=days.index(next(x for x in days if x>="2021-01-04")); E=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} {E-S+1} trading days")
print(f"FUNNEL mask_all_signal={int(mask[S-1:E].sum())} per_day={mask[S-1:E].sum()/(E-S+1):.2f} gate_anchor={int(above[S:E].sum())}/{E-S}")

def can_exit(t,i,exd,mode,end):
    if t<exd: return False
    if t==end: return True
    susp=not traded[t,i]; dn=bool(dnS[t,i])
    if mode in ("defer","stress1","stress2","stress3"): return (not susp) and (not dn)
    if mode=="dnforce": return not susp
    raise ValueError(mode)

def run62(mode="defer",entry="anchor",K=8,Hd=10,costs=(0.0025,0.005,0.01),
          start="2021-01-04",end="2026-11-30",nsim=30,curve=False,collect=False):
    s0=days.index(next(x for x in days if x>=start)); e0=max(i for i,x in enumerate(days) if x<=end)
    cands=[None]*T
    for t in range(s0,e0):
        if entry=="anchor":
            if not above[t]: continue
            mm=mask[t-1]&traded[t]&~luS[t]&elig[t]
        elif entry=="clean":
            if not above[t-1]: continue
            mm=mask[t-1]&traded[t]&~luS[t]
        elif entry=="random":
            if not above[t]: continue
            mm=elig[t-1]&traded[t]&~luS[t]&elig[t]
        idx=np.where(mm)[0]
        if len(idx): cands[t]=idx
    nc=len(costs); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim)
    curves=[]; trades=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((e0-s0+1,nc)); tl=[]
        for t in range(s0,e0+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and can_exit(t,i,exd[j],mode,e0):
                    r=P[t,i]/P[ent[j],i]-1
                    dn_at=bool(dnS[min(exd[j],e0),i])
                    if mode.startswith("stress") and dn_at:
                        r=(1+r)*(0.9**int(mode[6:]))-1
                    cap[j]*=(1+r-np.array(costs))
                    tl.append(dict(seed=k,ent=ent[j],exd=exd[j],ex=t,i=int(i),r=float(r),dn_at=dn_at,
                                   r_sched=float(P[min(exd[j],e0),i]/P[ent[j],i]-1)))
                    hold[j]=-1
            if t<e0 and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick):
                        hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*(P[t,hold[j]]/P[ent[j],hold[j]])
            eq[t-s0]=v.sum(0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=len(tl)
        if curve: curves.append(eq)
        if collect: trades.extend(tl)
    o=dict(fin=fin,mdd=mdd,ntr=ntr,s=s0,e=e0,trades=trades)
    if curve: o["curves"]=np.array(curves)
    return o

def summ(o,ci=1):
    f=o["fin"][:,ci]
    return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),mdd=round(float(np.median(o["mdd"][:,ci])),3),
                ntr=int(np.median(o["ntr"])))
def paired(a,b,ci=1):  # a-b same seed
    dlt=a["fin"][:,ci]-b["fin"][:,ci]; ratio=a["fin"][:,ci]/b["fin"][:,ci]
    return dict(d_med=round(float(np.median(dlt)),3),d_p10=round(float(np.percentile(dlt,10)),3),
                d_p90=round(float(np.percentile(dlt,90)),3),ratio_med=round(float(np.median(ratio)),4),
                share_a_better=round(float((dlt>0).mean()),3))
def weekly(o,ci=1):
    cur=np.median(o["curves"][:,:,ci],axis=0); dd=np.array(days[o["s"]:o["e"]+1])
    lr=np.diff(np.log(cur)); wk={}
    for i,ds in enumerate(dd[1:]):
        key=dt.date.fromisoformat(ds).isocalendar()[:2]; wk[key]=wk.get(key,0.0)+lr[i]
    keys=sorted(wk); return keys,np.array([wk[k] for k in keys])
def wt(o,other=None,ci=1):
    keys,a=weekly(o,ci)
    if other is None:
        wk={}; dd=np.array(days[o["s"]:o["e"]+1])
        for i,ds in enumerate(dd[1:]):
            key=dt.date.fromisoformat(ds).isocalendar()[:2]; wk[key]=wk.get(key,0.0)+mret[o["s"]+1+i]
        b=np.array([wk[k] for k in keys])
    else:
        _,b=weekly(other,ci)
    t,p=stats.ttest_rel(a,b)
    return dict(n_weeks=len(keys),mean_wk_excess=round(float(np.mean(a-b)),5),t=round(float(t),2),p=round(float(p),4))

TRIALS=0; res={}
for entry in ("anchor","clean","random"):
    for mode in ("defer","dnforce","stress1","stress2","stress3"):
        tag=f"62_{entry}_{mode}"
        o=run62(mode=mode,entry=entry,curve=(mode in("defer","dnforce")),
                collect=(mode=="defer")); TRIALS+=1; res[tag]=o
        print(f"VAR {tag}: 0.25%={summ(o,0)} 0.5%={summ(o,1)} 1%={summ(o,2)}",flush=True)
    for ci,cl in ((0,"0.25%"),(1,"0.5%"),(2,"1%")):
        print(f"PAIRED62 {entry} defer-dnforce {cl} {paired(res[f'62_{entry}_defer'],res[f'62_{entry}_dnforce'],ci)}")
    for K_ in (1,2,3):
        print(f"PAIRED62 {entry} stress{K_}-defer 0.5% {paired(res[f'62_{entry}_stress{K_}'],res[f'62_{entry}_defer'],1)}")
# bench + weekly
lv=np.cumprod(1+mret[S+1:E+1]); pk=np.maximum.accumulate(lv)
print(f"BENCH mainEQ fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
print(f"WEEKLY_T 62_anchor defer_vs_bench {wt(res['62_anchor_defer'])} defer_vs_dnforce {wt(res['62_anchor_defer'],res['62_anchor_dnforce'])} clean_defer_vs_dnforce {wt(res['62_clean_defer'],res['62_clean_dnforce'])} anchor_vs_random {wt(res['62_anchor_defer'],res['62_random_defer'])}")
for entry in ("anchor","clean"):
    for mode in ("defer","dnforce"):
        for seg,kw in [("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))]:
            o=run62(mode=mode,entry=entry,**kw); TRIALS+=1
            print(f"SEG62 {entry}_{mode} {seg} 0.5%={summ(o,1)}")
        yr={}
        for y in range(2021,2027):
            o=run62(mode=mode,entry=entry,start=f"{y}-01-01",end=(f"{y}-12-31" if y<2026 else "2026-11-30")); TRIALS+=1
            yr[y]=summ(o,1)["med"]
        print(f"YEARLY62_indep_reset {entry}_{mode} 0.5%med {yr}")
# dn anatomy 62 (pooled seeds, defer trades)
for entry in ("anchor","clean","random"):
    tr=pd.DataFrame(res[f"62_{entry}_defer"]["trades"]); tr["extra"]=tr["ex"]-tr["exd"]
    dn=tr[tr["dn_at"]]; diff=dn["r"]-dn["r_sched"]
    per_seed=tr.groupby("seed")["dn_at"].sum()
    print(f"DN62 {entry}: n_pooled={len(tr)} dn_at_sched={len(dn)} prob_per_trade={len(dn)/len(tr):.4f} "
          f"per_seed_mean={per_seed.mean():.2f} share_seeds_ge1={(per_seed>=1).mean():.3f} max_per_seed={int(per_seed.max())} "
          f"distinct_events={dn.drop_duplicates(['i','ent']).shape[0]}")
    if len(dn):
        print(f"DN62 {entry} tail: extra_mean={dn['extra'].mean():.2f} extra_max={int(dn['extra'].max())} "
              f"diff_mean={diff.mean():.4f} diff_med={diff.median():.4f} diff_p10={diff.quantile(0.1):.4f} diff_min={diff.min():.4f} "
              f"share_diff_neg={(diff<0).mean():.3f} r_defer_mean={dn['r'].mean():.4f} r_sched_mean={dn['r_sched'].mean():.4f} "
              f"all_r_mean={tr['r'].mean():.4f} drag_per_trade_all={diff.sum()/len(tr):.5f}")
        tr["ey"]=[days[int(t)][:4] for t in tr["ent"]]
        print(f"DN62 {entry} by_year_prob "+str({y:round(float(g['dn_at'].mean()),4) for y,g in tr.groupby('ey')}))
        dd_=dn.drop_duplicates(["i","ent"]).sort_values("ent")
        for r in dd_.itertuples():
            print(f"  DN_EV62 {entry} {syms[int(r.i)]} ent={days[int(r.ent)]} sched={days[int(r.exd)]} ex={days[int(r.ex)]} extra={int(r.extra)} r={r.r:.4f} r_sched={r.r_sched:.4f} diff={r.r-r.r_sched:.4f} seeds_hit={int(((tr['i']==r.i)&(tr['ent']==r.ent)).sum())}")

# ---------------- W4 (116口径) ----------------
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60)/(H60-L60); LU=valid&(R>=0.095)
sig={}; allpool={}
for t in range(S+1,E):
    cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
    if len(cand)==0: continue
    op=O[t,cand]/Cf[t-1,cand]; keep=cand[(op>=0.96)&(op<=0.97)]
    if len(keep): sig[t]=[int(i) for i in keep]
    allpool[t]=[int(i) for i in np.where(main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3))[0]]
print(f"W4_SIGNALS days={len(sig)} total={sum(len(v) for v in sig.values())} (116锚:186/247)")
def w4_exit(en,i,mode):
    x=en+1
    if mode=="dnforce":
        while x<T and not np.isfinite(C[x,i]): x+=1
    else:  # defer/stress: 原引擎 R<=-9.5% 或停牌顺延
        while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x if x<T and np.isfinite(C[x,i]) else None
def lot_fraction(p):
    if not np.isfinite(p) or p<=0: return 0.0
    sh=int(10000//(p*100))*100; return sh*p/10000 if sh>0 else 0.0
def run_w4(mode,cost=0.005,pool=None,seed0=0):
    pool=sig if pool is None else pool; runs=[]
    for sd in range(30):
        rng=np.random.default_rng(seed0+sd); tl=[]; free=S
        for en in sorted(pool):
            if en<free or en>=E: continue
            idx=[i for i in pool[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i=int(rng.choice(idx)); x=w4_exit(en,i,mode)
            if x is None or x<=en: continue
            tl.append((en,x,i)); free=x+1
        taken=[]; free2=S; eq=1.0; peak=1.0; mdd=0.0
        for en,x,i in tl:
            if en<free2: continue
            f=lot_fraction(O[en,i])
            if f<=0: continue
            r=float(C[x,i]/O[en,i]-1)
            dn_at=bool(valid[en+1,i] and R[en+1,i]<=-0.095)
            if mode.startswith("stress") and dn_at: r=(1+r)*(0.9**int(mode[6:]))-1
            taken.append(dict(en=en,ex=x,i=i,r=r,f=f,dn_at=dn_at,
                              dnS_at=bool(dnS[en+1,i]),yr=int(days[en][:4]),
                              r_sched=float(Cf[en+1,i]/O[en,i]-1) if np.isfinite(C[en+1,i]) else np.nan))
            eq*=1+f*(r-cost); peak=max(peak,eq); mdd=min(mdd,eq/peak-1); free2=x+1
        runs.append(dict(terminal=eq,mdd=mdd,trades=taken))
    return runs
def summ_w4(runs):
    terms=np.array([r["terminal"] for r in runs])
    seg={}
    for nm,mm in (("21-23",lambda y:y<=2023),("24-26",lambda y:y>=2024)):
        vals=[float(np.prod([1+t["f"]*(t["r"]-0.005) for t in r["trades"] if mm(t["yr"])])) if any(mm(t["yr"]) for t in r["trades"]) else np.nan for r in runs]
        seg[nm]=round(float(np.nanmedian(vals)),4)
    return dict(med=round(float(np.median(terms)),4),p10=round(float(np.percentile(terms,10)),4),
                p90=round(float(np.percentile(terms,90)),4),mdd_med=round(float(np.median([r["mdd"] for r in runs])),4),
                ntr_med=int(np.median([len(r["trades"]) for r in runs])),seg=seg)
w4={}
for mode in ("defer","dnforce","stress1","stress2","stress3"):
    for cost in (0.0025,0.005,0.01):
        runs=run_w4(mode,cost); TRIALS+=1; w4[(mode,cost)]=runs
        print(f"VAR W4_{mode} cost={cost} {summ_w4(runs)}",flush=True)
for cost in (0.0025,0.005,0.01):
    a=np.array([r["terminal"] for r in w4[("defer",cost)]]); b=np.array([r["terminal"] for r in w4[("dnforce",cost)]])
    print(f"PAIREDW4 defer-dnforce cost={cost} d_med={np.median(a-b):.4f} d_p10={np.percentile(a-b,10):.4f} d_p90={np.percentile(a-b,90):.4f} ratio_med={np.median(a/b):.4f} share_defer_better={(a>b).mean():.3f}")
for K_ in (1,2,3):
    a=np.array([r["terminal"] for r in w4[(f"stress{K_}",0.005)]]); b=np.array([r["terminal"] for r in w4[("defer",0.005)]])
    print(f"PAIREDW4 stress{K_}-defer cost=0.005 d_med={np.median(a-b):.4f} ratio_med={np.median(a/b):.4f}")
# W4 yearly (0.5% defer/dnforce, 独立年内连乘中位)
for mode in ("defer","dnforce"):
    yr={}
    for y in range(2021,2027):
        vals=[float(np.prod([1+t["f"]*(t["r"]-0.005) for t in r["trades"] if t["yr"]==y])) if any(t["yr"]==y for t in r["trades"]) else np.nan for r in w4[(mode,0.005)]]
        yr[y]=round(float(np.nanmedian(vals)),4)
    print(f"YEARLYW4 {mode} 0.5%med {yr}")
# W4 dn anatomy pooled + event-level
tr=pd.DataFrame([dict(seed=sd,**t) for sd,r in enumerate(w4[("defer",0.005)]) for t in r["trades"]])
tr["extra"]=tr["ex"]-(tr["en"]+1); dn=tr[tr["dn_at"]]; diff=dn["r"]-dn["r_sched"]
per_seed=tr.groupby("seed")["dn_at"].sum()
print(f"DNW4 pooled: n={len(tr)} dn_at_sched(R<=-9.5%)={len(dn)} prob={len(dn)/len(tr):.4f} dnS_sealed={int(tr['dnS_at'].sum())} prob_sealed={tr['dnS_at'].mean():.4f} "
      f"per_seed_mean={per_seed.mean():.2f} share_seeds_ge1={(per_seed>=1).mean():.3f} distinct_events={dn.drop_duplicates(['i','en']).shape[0]}")
if len(dn):
    print(f"DNW4 tail: extra_mean={dn['extra'].mean():.2f} extra_max={int(dn['extra'].max())} diff_mean={diff.mean():.4f} diff_med={diff.median():.4f} "
          f"diff_p10={diff.quantile(0.1):.4f} diff_min={diff.min():.4f} share_diff_neg={(diff<0).mean():.3f} r_defer_mean={dn['r'].mean():.4f} r_sched_mean={dn['r_sched'].mean():.4f} drag_per_trade_all={diff.sum()/len(tr):.5f}")
    print(f"DNW4 by_year_prob "+str({int(y):round(float(g['dn_at'].mean()),4) for y,g in tr.groupby('yr')}))
    for r in dn.drop_duplicates(["i","en"]).sort_values("en").itertuples():
        print(f"  DN_EVW4 {syms[int(r.i)]} en={days[int(r.en)]} sched={days[int(r.en)+1]} ex={days[int(r.ex)]} extra={int(r.extra)} dnS={bool(r.dnS_at)} r={r.r:.4f} r_sched={r.r_sched:.4f} diff={r.r-r.r_sched:.4f} seeds_hit={int(((tr['i']==r.i)&(tr['en']==r.en)).sum())}")
ev=[]
for en,idxs in sig.items():
    for i in idxs:
        x=w4_exit(en,i,"defer")
        if x is not None and x>en and np.isfinite(O[en,i]):
            ev.append(dict(en=en,ex=x,i=i,dn_at=bool(valid[en+1,i] and R[en+1,i]<=-0.095),
                           r=float(C[x,i]/O[en,i]-1),r_sched=float(Cf[en+1,i]/O[en,i]-1)))
ev=pd.DataFrame(ev); edn=ev[ev["dn_at"]]
print(f"DNW4 event_level: n={len(ev)} dn_at={len(edn)} prob={len(edn)/len(ev):.4f} diff_mean={(edn['r']-edn['r_sched']).mean() if len(edn) else np.nan:.4f}")
# W4 random control (116: allpool, seed1000+)
rc=run_w4("defer",0.005,pool={t:allpool[t] for t in sig if t in allpool},seed0=1000); TRIALS+=1
print(f"W4_RANDOM defer 0.5% {summ_w4(rc)}")
# W4 weekly paired t (exit-week bucket, median-seed? use all-seed mean weekly log factor)
def w4_weekly(runs):
    wk={}
    for r in runs:
        for t in r["trades"]:
            key=dt.date.fromisoformat(days[t["ex"]]).isocalendar()[:2]
            wk[key]=wk.get(key,0.0)+np.log1p(t["f"]*(t["r"]-0.005))/30
    return wk
wa,wb=w4_weekly(w4[("defer",0.005)]),w4_weekly(w4[("dnforce",0.005)])
keys=sorted(set(wa)|set(wb)); a=np.array([wa.get(k,0) for k in keys]); b=np.array([wb.get(k,0) for k in keys])
t,p=stats.ttest_rel(a,b)
print(f"WEEKLY_T W4 defer_vs_dnforce exitweek n={len(keys)} mean_diff={np.mean(a-b):.5f} t={t:.2f} p={p:.4f}")
print(f"TRIALS arms_run={TRIALS} (no param search; 62/W4参数继承既有搜索,见62/116报告; stressK为事前固定压力档)")
print("NOTE dnforce/stress为诊断/压力非可执行; 62anchor含同日错位; dnS日线封板近似,盘中开板成交未核实; stress不延长槽位占用偏乐观; pooled跨种子非独立")
