#!/usr/bin/env python3
"""HELPER_TODO #44: holders + chip-concentration proxy + cold pool cross.
No chip-distribution (cost-concentration) field exists in local data (checked
holdernum columns: no 90%/70% chip band); proxy = holder-count change
(concentration up when holder count falls), labelled unverified as chip proxy.
PRIMARY (fixed before running): cold pool D (r20 top40% & amt20 lowest20% &
off60 deepest20%, elig as 62) with PRIORITY to concentrated names:
latest disclosed holder ratio <= -5% and notice age <=180 calendar days,
notice date STRICTLY BEFORE signal day T (PIT, intraday timing unknown);
fill remaining slots from other cold candidates. K=8, H=10, gate (bench>20dMA
on entry day), T signal -> T+1 close buy (lag1, entry-day elig + non-sealed
limit-up recheck), exit close +10d, limit-down/suspension defer. Costs
0.25/0.5/1% round-trip per slot. Baseline must reproduce 62-deep 2.535.
Trials: primary + 9 variants + baseline + random + placebo = 13 portfolio
configs; rolling-OOS grid 12/yr counted separately. Event split descriptive.
Run: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 run.py
"""
import json, os, glob, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
W=os.path.expanduser("~/workspace/18w-work"); HD=os.path.expanduser("~/workspace/helper05_work/data")
OUT=os.path.dirname(os.path.abspath(__file__))
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV"); days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape; bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
ISST=bs["isST"].astype(bool); AMT_BS=bs["amt"].astype(float)
meta=pd.read_csv(f"{W}/data/meta.csv",dtype=str); name_of={r.code.replace(".",""):r.name for r in meta.itertuples()}
print(f"DATA v2 T={T} N={N} {days[0]}..{days[-1]}")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0); Cf=C.copy()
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
r20p=pct(r20,elig); amtp=pct(amt20,elig); offp=pct(off60,elig)
cold=elig&(r20p>0.6)&(amtp<=0.2)&(offp<=0.2)
P=np.cumprod(1+Rc,axis=0); m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)]); lvl=np.cumprod(1+mret)
above=lvl>pd.Series(lvl).rolling(20).mean().values
s=days.index(next(x for x in days if x>="2021-01-04")); e=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} {e-s+1} trading days")

# ---------- holders PIT matrices ----------
fs=sorted(glob.glob(f"{HD}/holdernum_*.parquet"))
df=pd.concat([pd.read_parquet(f) for f in fs],ignore_index=True)
print(f"HOLDER columns={df.columns.tolist()}")
print("CHIP_FIELD_CHECK: no chip-distribution/cost-band column present; proxy=holder-count change (unverified as chip concentration)")
for c in ["END_DATE","HOLD_NOTICE_DATE"]: df[c]=pd.to_datetime(df[c])
df["code"]=df.SECURITY_CODE.astype(str).str.zfill(6)
funnel=[("holder rows item5",len(df))]
df=df[(df.HOLDER_NUM>0)&(df.PRE_HOLDER_NUM>0)].copy(); funnel.append(("holder_num>0 both",len(df)))
df=df[df.HOLD_NOTICE_DATE>=df.END_DATE].copy(); funnel.append(("notice>=end",len(df)))
df=df.sort_values(["code","HOLD_NOTICE_DATE","END_DATE"]).reset_index(drop=True)
df["ratio"]=df.HOLDER_NUM/df.PRE_HOLDER_NUM-1
g=df.groupby("code"); df["ratio_prev"]=g.ratio.shift(1); df["prev_notice"]=g.HOLD_NOTICE_DATE.shift(1)
df=df[df.prev_notice.isna()|(df.prev_notice<=df.HOLD_NOTICE_DATE)].copy(); funnel.append(("prev disclosed by notice",len(df)))
df=df.drop_duplicates(["code","HOLD_NOTICE_DATE"],keep="last"); funnel.append(("dedup code-notice keep latest END",len(df)))
sym_i={x[-6:]:j for j,x in enumerate(syms)}
ratio=np.full((T,N),np.nan); ratio_prev=np.full((T,N),np.nan); age=np.full((T,N),np.nan); end_age=np.full((T,N),np.nan)
day_ts=pd.to_datetime(days).values
for code,gg in df.groupby("code"):
    j=sym_i.get(code)
    if j is None: continue
    notice=gg.HOLD_NOTICE_DATE.values
    idx=np.searchsorted(notice,day_ts,side="left")-1  # notice strictly before signal day
    ok=idx>=0; ii=np.maximum(idx,0)
    ratio[ok,j]=gg.ratio.values[ii[ok]]; ratio_prev[ok,j]=gg.ratio_prev.values[ii[ok]]
    age[ok,j]=(day_ts[ok]-notice[ii[ok]]).astype("timedelta64[D]").astype(float)
    end_age[ok,j]=(day_ts[ok]-gg.END_DATE.values[ii[ok]]).astype("timedelta64[D]").astype(float)
print(f"HOLDERS codes_in_panel={sum(1 for c in df.code.unique() if c in sym_i)} notice {df.HOLD_NOTICE_DATE.min().date()}..{df.HOLD_NOTICE_DATE.max().date()} lag_med_d={(df.HOLD_NOTICE_DATE-df.END_DATE).dt.days.median()}")
def conc(thr=-0.05,max_age=180): return np.isfinite(ratio)&(ratio<=thr)&(age<=max_age)
CONC=conc()
win=np.zeros(T,bool); win[s:e+1]=True
funnel += [("cold candidate-days in window",int((cold&win[:,None]).sum())),
 ("cold cand-days with any disclosed holder data (PIT)",int((cold&win[:,None]&np.isfinite(ratio)).sum())),
 ("cold cand-days fresh age<=180",int((cold&win[:,None]&np.isfinite(ratio)&(age<=180)).sum())),
 ("cold cand-days concentrated ratio<=-5% age<=180 (PRIMARY tier)",int((cold&win[:,None]&CONC).sum())),
 ("cold cand-days dispersed ratio>=+5% age<=180",int((cold&win[:,None]&np.isfinite(ratio)&(ratio>=0.05)&(age<=180)).sum())),
 ("distinct concentrated cold codes",int(len(np.unique(np.where(cold&win[:,None]&CONC)[1]))))]
for k,v in funnel: print(f"FUNNEL {k}: {v}")
cc=cold&win[:,None]
print(f"COLD_CAND per day med={np.median(cc[s:e+1].sum(1)):.0f} mean={cc[s:e+1].sum(1).mean():.2f} conc per day med={np.median((cc&CONC)[s:e+1].sum(1)):.0f} mean={(cc&CONC)[s:e+1].sum(1).mean():.2f} share_conc={(cc&CONC).sum()/cc.sum():.4f} holder_age_at_cold_med={np.nanmedian(np.where(cc,age,np.nan)):.0f}d end_age_med={np.nanmedian(np.where(cc,end_age,np.nan)):.0f}d")

# ---------- slot engine (62 + priority tier) ----------
def run(mask_=None,prio=None,K=8,Hd=10,costs=(0.0025,0.005,0.01),start="2021-01-04",end="2026-11-30",nsim=30,curve=False,collect=0,capacity_cny=None):
    mask_=cold if mask_ is None else mask_
    s0=days.index(next(x for x in days if x>=start)); e0=max(i for i,x in enumerate(days) if x<=end)
    cands=[None]*T
    for t in range(s0,e0):
        if not above[t]: continue
        mm=mask_[t-1]&traded[t]&~luS[t]&elig[t]
        idx=np.where(mm)[0]
        if len(idx):
            if prio is not None: idx=np.concatenate([idx[prio[t-1,idx]],idx[~prio[t-1,idx]]])
            cands[t]=idx
    nc=len(costs); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim); curves=[]; trades=[]; nconc=np.zeros(nsim)
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; frac=[1.0]*K; tl=[]
        eq=np.zeros((e0-s0+1,nc))
        for t in range(s0,e0+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e0):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+frac[j]*(r-np.array(costs)))
                    tl.append(dict(seed=k,ent=ent[j],ex=t,i=int(i),r=float(r),conc=bool(prio[ent[j]-1,i]) if prio is not None else bool(CONC[ent[j]-1,i]),
                                   ratio=float(ratio[ent[j]-1,i]) if np.isfinite(ratio[ent[j]-1,i]) else None,
                                   age=float(age[ent[j]-1,i]) if np.isfinite(age[ent[j]-1,i]) else None,amt_en=float(AMT_BS[ent[j],i])))
                    hold[j]=-1
            if t<e0 and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    if prio is not None:
                        tier1=[i for i in cl if prio[t-1,i]]; tier2=[i for i in cl if not prio[t-1,i]]
                        pick=[]
                        for tier in (tier1,tier2):
                            need=len(free)-len(pick)
                            if need<=0: break
                            pick+=list(rng.choice(tier,need,replace=False)) if len(tier)>need else tier
                    else:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick):
                        i=int(i); hold[j]=i; ent[j]=t; exd[j]=t+Hd
                        if capacity_cny is not None:
                            slot=cap[j,0]*capacity_cny; a=AMT_BS[t,i]
                            frac[j]=1.0 if not np.isfinite(a) else min(1.0,0.01*a/slot)
                        else: frac[j]=1.0
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*(1+frac[j]*(P[t,hold[j]]/P[ent[j],hold[j]]-1))
            eq[t-s0]=v.sum(0)
        fin[k]=eq[-1]; mdd[k]=(eq/np.maximum.accumulate(eq,0)-1).min(0); ntr[k]=len(tl)
        nconc[k]=sum(x["conc"] for x in tl)
        if curve: curves.append(eq)
        if collect==2 or (collect==1 and k==0): trades.extend(tl)
    out=dict(fin=fin,mdd=mdd,ntr=ntr,nconc=nconc,yrs=(e0-s0)/243,s=s0,e=e0,trades=trades)
    if curve: out["curves"]=np.array(curves)
    return out
def summ(o,ci=1):
    f=o["fin"][:,ci]; return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),
        p90=round(float(np.percentile(f,90)),3),cagr=round(float(np.median(f)**(1/o["yrs"])-1),3),
        mdd_med=round(float(np.median(o["mdd"][:,ci])),3),ntr=int(np.median(o["ntr"])),nconc_med=int(np.median(o["nconc"])))
def yearly(o,ci=1):
    cur=o["curves"][:,:,ci]; dd=np.array(days[o["s"]:o["e"]+1]); yr={}
    for y in range(2021,2027):
        idx=np.where([x[:4]==str(y) for x in dd])[0]
        if len(idx)==0: continue
        i0=max(idx[0]-1,0); rr=cur[:,idx[-1]]/cur[:,i0]-1 if y>2021 else cur[:,idx[-1]]-1
        yr[y]=(round(float(np.median(rr)),3),round(float(np.percentile(rr,10)),3))
    return yr
def weekly(o,ci=1):
    cur=np.median(o["curves"][:,:,ci],axis=0); dd=np.array(days[o["s"]:o["e"]+1]); wk={}
    for i,dstr in enumerate(dd[1:]): wk[dt.date.fromisoformat(dstr).isocalendar()[:2]]=wk.get(dt.date.fromisoformat(dstr).isocalendar()[:2],0)+np.log(cur[i+1]/cur[i])
    keys=sorted(wk); return keys,np.array([wk[k] for k in keys])
def wk_t(o,other=None):
    keys,a=weekly(o)
    if other is None:
        wk={}; dd=np.array(days[o["s"]:o["e"]+1])
        for i,dstr in enumerate(dd[1:]): k=dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[k]=wk.get(k,0)+mret[o["s"]+1+i]
        b=np.array([wk[k] for k in keys])
    else: _,b=weekly(other)
    t,p=stats.ttest_rel(a,b); return dict(n_weeks=len(keys),mean_wk_excess=round(float(np.mean(a-b)),4),t=round(float(t),2),p=round(float(p),4))
def bench_stats():
    lv=np.cumprod(1+mret[s+1:e+1]); return dict(fin=round(float(lv[-1]),3),mdd=round(float((lv/np.maximum.accumulate(lv)-1).min()),3))
RES={"funnel":funnel}
base=run(curve=True); B={f"cost{c}":summ(base,ci) for ci,c in enumerate((0.0025,0.005,0.01))}
print(f"BASELINE cold D+gate lag1 (must be 2.535): {B} bench={bench_stats()} wk_vs_bench={wk_t(base)}")
RES["baseline"]=B
prim=run(prio=CONC,curve=True,collect=2)
PR={f"cost{c}":summ(prim,ci) for ci,c in enumerate((0.0025,0.005,0.01))}
PR["yearly_0.5%"]=yearly(prim); PR["wk_vs_bench"]=wk_t(prim); PR["wk_vs_baseline"]=wk_t(prim,base)
for seg,kw in (("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))):
    PR[seg]=summ(run(prio=CONC,**kw),1); PR[seg+"_baseline"]=summ(run(**kw),1)
print(f"PRIMARY priority conc5 age180: {PR}"); RES["primary"]=PR
# breakeven scan
costs=tuple(round(0.001*i,4) for i in range(0,21)); scan=run(prio=CONC,costs=costs)
meds=[round(float(np.median(scan["fin"][:,i])),3) for i in range(len(costs))]
print(f"BREAKEVEN scan costs={costs} med={meds}")
be=None
for i in range(len(costs)-1):
    if meds[i]>=1>=meds[i+1]: be=round(costs[i]+(meds[i]-1)/(meds[i]-meds[i+1])*0.001,4)
print(f"BREAKEVEN cost med=1: {be}"); RES["breakeven"]={"costs":costs,"med":meds,"be":be}
# concentration top3 months median curve
cur=np.median(prim["curves"][:,:,1],axis=0); dd=np.array(days[s:e+1]); ms={}
for i in range(1,len(dd)): ms[dd[i][:7]]=ms.get(dd[i][:7],0)+np.log(cur[i]/cur[i-1])
ms=pd.Series(ms).sort_values(ascending=False)
print(f"CONCENTRATION top3={ {k:round(float(v),4) for k,v in ms.head(3).items()} } share_log={ms.head(3).sum()/ms.sum():.4f} ex_top3_term={np.exp(ms.sum()-ms.head(3).sum()):.3f} pos_months={int((ms>0).sum())}/{len(ms)}")
RES["concentration"]={"top3":{k:round(float(v),4) for k,v in ms.head(3).items()},"share":round(float(ms.head(3).sum()/ms.sum()),4)}
for cap_cny in (100000,500000,2000000):
    print(f"CAPACITY {cap_cny}: {summ(run(prio=CONC,costs=(0.005,),capacity_cny=cap_cny),0)}")
# variants
variants={}
def go(name,**kw):
    o=run(**kw); variants[name]=summ(o,1); print(f"VARIANT {name}: {variants[name]}",flush=True); return o
go("hard_conc5",mask_=cold&CONC)
go("prio_conc0",prio=conc(0.0))
go("prio_conc10",prio=conc(-0.10))
go("prio_two_neg",prio=np.isfinite(ratio)&(ratio<0)&np.isfinite(ratio_prev)&(ratio_prev<0)&(age<=180))
go("prio_dispersed5_reverse",prio=np.isfinite(ratio)&(ratio>=0.05)&(age<=180))
go("prio_conc5_age90",prio=conc(-0.05,90))
go("prio_conc5_age365",prio=conc(-0.05,365))
go("hard_conc0",mask_=cold&conc(0.0))
go("prio_conc5_endage365",prio=CONC&(end_age<=365))
rand=go("random_eligible_same_shape",mask_=elig,curve=True)
print(f"PRIMARY wk_vs_random: {wk_t(prim,rand) if 'curves' in rand else 'no curve'}")
# placebo: shuffle conc flag among cold cand-days per day (seed 44), priority on shuffled
rngp=np.random.default_rng(44); placebo=np.zeros_like(CONC)
for t in range(T):
    idx=np.where(cold[t])[0]; k=int(CONC[t,idx].sum())
    if k: placebo[t,rngp.choice(idx,k,replace=False)]=True
go("placebo_shuffled_priority",prio=placebo)
RES["variants"]=variants
# event split: cold candidate-days, entry t+1 close -> +10 close (defer dn/susp <=10)
rows=[]
for t in range(s,e-11):
    idx=np.where(cold[t]&elig[t+1]&traded[t+1]&~luS[t+1])[0]
    for i in idx:
        x=t+11
        while x<min(t+21,T-1) and (not traded[x,i] or dnS[x,i]): x+=1
        r=P[x,i]/P[t+1,i]-1
        grp="conc5" if CONC[t,i] else ("fresh_nonconc" if np.isfinite(ratio[t,i]) and age[t,i]<=180 else "stale_or_nodata")
        rows.append(dict(t=t,entry=days[t+1],week=days[t+1][:4]+"-"+str(dt.date.fromisoformat(days[t+1]).isocalendar()[1]).zfill(2),
                         i=int(i),r=float(r),grp=grp,ratio=float(ratio[t,i]) if np.isfinite(ratio[t,i]) else np.nan,gate=bool(above[t+1])))
ev=pd.DataFrame(rows)
# bench forward per entry day: EW elig names entry->+10 (no defer, approx as 62 cand fwd)
bf={}
for t in range(s,e-11):
    idx=np.where(elig[t+1]&traded[t+11])[0]; bf[t+1]=float(np.mean(P[t+11,idx]/P[t+1,idx]-1))
ev["bench"]=ev.t.map(lambda t:bf[t+1]); ev["excess"]=ev.r-ev.bench
for gate_only in (False,True):
    q=ev[ev.gate] if gate_only else ev
    for grp,gg in q.groupby("grp"):
        wk=gg.groupby("week").excess.mean(); tt=wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk))) if len(wk)>2 else np.nan
        print(f"EVENT gate={gate_only} {grp}: n={len(gg)} weeks={gg.week.nunique()} gross_mean={gg.r.mean():.4f} net05={gg.r.mean()-0.005:.4f} median={gg.r.median():.4f} win={(gg.r>0).mean():.4f} excess={gg.excess.mean():.4f} wk_t_excess={tt:.2f} seg21-23_net05={gg[gg.entry<'2024'].r.mean()-0.005:.4f} seg24-26_net05={gg[gg.entry>='2024'].r.mean()-0.005:.4f}")
    a=q[q.grp=="conc5"].groupby("week").excess.mean(); b=q[q.grp=="fresh_nonconc"].groupby("week").excess.mean()
    j=pd.concat([a,b],axis=1,join="inner").dropna(); tt,pp=stats.ttest_rel(j.iloc[:,0],j.iloc[:,1])
    print(f"EVENT_DIFF gate={gate_only} conc5-fresh_nonconc weekly paired weeks={len(j)} mean_diff={float((j.iloc[:,0]-j.iloc[:,1]).mean()):.4f} t={tt:.2f} p={pp:.4f}")
ev.to_csv(f"{OUT}/events.csv",index=False)
# rolling OOS grid thr x mode x age
grid={}
for thr in (0.0,-0.05,-0.10):
    for max_age in (90,180):
        cm=conc(thr,max_age); grid[(thr,max_age,"prio")]=dict(prio=cm); grid[(thr,max_age,"hard")]=dict(mask_=cold&cm)
oos=[]; cum_chosen=1.0; cum_fixed=1.0
for y in (2024,2025,2026):
    best=None
    for k,kw in grid.items():
        o=run(start=f"{y-3}-01-01",end=f"{y-1}-12-31",nsim=10,costs=(0.005,),**kw); med=float(np.median(o["fin"][:,0]))
        if best is None or med>best[0]: best=(med,k)
    te=run(start=f"{y}-01-01",end=f"{y}-12-31" if y<2026 else "2026-11-30",costs=(0.005,),**grid[best[1]])
    fx=run(start=f"{y}-01-01",end=f"{y}-12-31" if y<2026 else "2026-11-30",costs=(0.005,),prio=CONC)
    cum_chosen*=float(np.median(te["fin"][:,0])); cum_fixed*=float(np.median(fx["fin"][:,0]))
    rec=dict(test_year=y,chosen=str(best[1]),train_med=round(best[0],3),test_med=round(float(np.median(te["fin"][:,0])),3),
             test_p10=round(float(np.percentile(te["fin"][:,0],10)),3),fixed_test_med=round(float(np.median(fx["fin"][:,0])),3))
    oos.append(rec); print(f"OOS {rec}",flush=True)
print(f"OOS cumulative chosen={cum_chosen:.3f} fixed_primary={cum_fixed:.3f} grid=12/yr")
RES["oos"]=oos
# trades seed0 primary best/worst + regime monthly
tr=[x for x in prim["trades"] if x["seed"]==0]
tdf=pd.DataFrame([dict(code=syms[x["i"]],name=name_of.get(syms[x["i"]].replace(".",""),""),entry=days[x["ent"]],exit=days[x["ex"]],
    net05=round(x["r"]-0.005,4),conc=x["conc"],ratio=x["ratio"],age=x["age"],amt_en=x["amt_en"]) for x in tr])
tdf.to_csv(f"{OUT}/trades.csv",index=False)
print(f"TRADES seed0 n={len(tdf)} conc_share={tdf.conc.mean():.4f} conc_net05_mean={tdf[tdf.conc].net05.mean():.4f} nonconc_net05_mean={tdf[~tdf.conc].net05.mean():.4f}")
print("BEST10\n"+tdf.nlargest(10,"net05").to_string(index=False)); print("WORST10\n"+tdf.nsmallest(10,"net05").to_string(index=False))
# regime: monthly strat vs bench by bench month sign
bm={}
for i in range(1,len(dd)): bm[dd[i][:7]]=bm.get(dd[i][:7],0)+mret[s+i]
bm=pd.Series(bm); j=pd.concat([ms.rename("strat"),bm.rename("bench")],axis=1)
for lab,q in [("bench_month>2%",j[j.bench>0.02]),("bench_month_-2..2%",j[(j.bench>=-0.02)&(j.bench<=0.02)]),("bench_month<-2%",j[j.bench<-0.02])]:
    print(f"REGIME {lab}: months={len(q)} strat_mean={q.strat.mean():.4f} bench_mean={q.bench.mean():.4f} excess={q.strat.mean()-q.bench.mean():.4f}")
print("TRIALS: 13 portfolio configs (baseline,primary,9 variants,random,placebo) + rolling grid 12/yr x3yr + event splits 3 groups x2 gate; Bonferroni |z| for 13 ~2.89, for 49 ~3.29")
with open(f"{OUT}/results.json","w") as f: json.dump(RES,f,ensure_ascii=False,indent=1,default=str)
print("DONE")
