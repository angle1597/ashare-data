#!/usr/bin/env python3
"""HELPER_TODO #46 leader vs follower within sector, first limit-up day.
Hypothesis/mechanism: sector leader seals first (information/attention), followers
seal later on spillover; if spillover is exhausted by next open, followers (rank>=4)
should underperform leader next-open 5d. Prior six-year conclusion: chasing
limit-up / followers negative -- re-confirm.
Industry: Sina 48 boards static snapshot cache_bk_members.pkl (safe-unpickled
builtins only), NOT point-in-time, survivorship bias, delisted mostly unmapped.
Seal order: NO minute/seal-time data locally (unverified). Daily proxy primary:
rank within industry-day by Low/prevClose desc (stayed near limit all day =
earliest-seal proxy), tie Open/prevClose desc, amount desc. Variants: open-gap
desc, amount desc, random rank placebo.
Primary fixed before running: main board, real non-ST, price>=3, listed>=120d,
sealed LU on T (R>=9.5% & close at high), no sealed LU T-1 (first board),
industry-day >=4 such stocks, groups rank1 / 2-3 / 4+, buy T+1 open (open gap
>=9.5% = sealed at open, unbuyable, skipped+counted), sell close entry+5
(defer limit-down/suspension <=10d), costs round-trip 0.25/0.5/1%.
Portfolio: K=5 slots, random fill among day's group signals, 30 seeds.
Trials counted in output. Run: python3 run.py
"""
import json, os, pickle, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
W=os.path.expanduser("~/workspace/18w-work"); OUT=os.path.dirname(os.path.abspath(__file__))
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
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)
# adjusted open: scale raw open by same factor as close that day
Oadj=np.where(np.isfinite(O)&np.isfinite(C)&(C>0), O*(Cf/np.where(C>0,C,np.nan)), np.nan)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
s=days.index(next(x for x in days if x>="2021-01-04")); e=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW signal {days[s]}..{days[e]} {e-s+1} trading days; entry=T+1 open, exit=entry+5 close")

# industry static snapshot, safe unpickle (builtins containers only)
class Safe(pickle.Unpickler):
    _OK={'dict':dict,'list':list,'tuple':tuple,'set':set,'frozenset':frozenset,'str':str,'int':int,'float':float,'bool':bool,'bytes':bytes}
    def find_class(self,module,name):
        if module=='builtins' and name in self._OK: return self._OK[name]
        raise pickle.UnpicklingError(f"blocked {module}.{name}")
with open(os.path.expanduser("~/workspace/ashare-data/research/data/cache_bk_members.pkl"),'rb') as f: bk=Safe(f).load()
ind_names=list(bk.keys()); sym2idx={x:i for i,x in enumerate(syms)}
stock_ind=np.full(N,-1,dtype=int)
for gi,name in enumerate(ind_names):
    for code in bk[name]:
        if code in sym2idx and stock_ind[sym2idx[code]]<0: stock_ind[sym2idx[code]]=gi
print(f"INDUSTRY Sina static snapshot boards={len(ind_names)} members_total={sum(len(v) for v in bk.values())} covered_in_v2={int((stock_ind>=0).sum())}/{N} covered_of_all_syms={int(((stock_ind>=0)&main).sum())}/{int(main.sum())} NOTE not PIT, survivorship bias, delisted mostly unmapped (unverified PIT)")
print("SEAL_ORDER minute/seal-time data: NOT available locally (unverified); daily proxy used, see docstring")

def build_events(proxy="low", min_count=4, first_days=1, seed=46):
    rng=np.random.default_rng(seed); rows=[]; funnel=dict(lu_first_elig=0,industry_mapped=0,ind_day_ge_min=0,entry_buyable=0,entry_unbuyable_open_lu=0,entry_not_traded_or_st=0,exit_ok=0)
    for t in range(max(s,2), e-6):  # entry t+1, exit entry+5 <= e-? t+6<=e
        first=luS[t]&elig[t]&(stock_ind>=0)
        for k in range(1,first_days+1): first&=~luS[t-k]
        idx=np.where(first)[0]; funnel['lu_first_elig']+=int((luS[t]&elig[t]&~luS[t-1]).sum()); funnel['industry_mapped']+=len(idx)
        by={}
        for i in idx: by.setdefault(int(stock_ind[i]),[]).append(int(i))
        for gi,members in by.items():
            if len(members)<min_count: continue
            funnel['ind_day_ge_min']+=len(members)
            def key(i):
                pc=Cf[t-1,i]
                if proxy=="low": return (-(Lf[t,i]/pc), -(O[t,i]/pc if np.isfinite(O[t,i]) else 0), -AMT[t,i], syms[i])
                if proxy=="open": return (-(O[t,i]/pc if np.isfinite(O[t,i]) else 0), -(Lf[t,i]/pc), -AMT[t,i], syms[i])
                if proxy=="amount": return (-AMT[t,i], -(Lf[t,i]/pc), syms[i])
                return (rng.random(),)
            members=sorted(members,key=key)
            for rank,i in enumerate(members,1):
                grp="rank1" if rank==1 else ("rank2_3" if rank<=3 else "rank4plus")
                D=t+1
                if not (traded[D,i] and np.isfinite(Oadj[D,i]) and not ISST[D,i]):
                    funnel['entry_not_traded_or_st']+=1; continue
                gap=Oadj[D,i]/Cf[t,i]-1
                if gap>=0.095:
                    funnel['entry_unbuyable_open_lu']+=1
                    rows.append(dict(t=t,signal=days[t],entry=days[D],code=syms[i],name=name_of.get(syms[i],""),industry=ind_names[gi],ind_count=len(members),rank=rank,grp=grp,buyable=False,gap=float(gap),r=np.nan,r_h1=np.nan,r_h3=np.nan,r_h10=np.nan,amt_signal=float(AMT[t,i])))
                    continue
                funnel['entry_buyable']+=1
                def exit_r(h):
                    x=D+h
                    while x<min(D+h+10,e) and (not traded[x,i] or dnS[x,i]): x+=1
                    return float(Cf[x,i]/Oadj[D,i]-1), x
                r5,x5=exit_r(5); funnel['exit_ok']+=1
                rows.append(dict(t=t,signal=days[t],entry=days[D],exit=days[x5],code=syms[i],name=name_of.get(syms[i],""),industry=ind_names[gi],ind_count=len(members),rank=rank,grp=grp,buyable=True,gap=float(gap),r=r5,r_h1=exit_r(1)[0],r_h3=exit_r(3)[0],r_h10=exit_r(10)[0] if D+10<=e else np.nan,amt_signal=float(AMT[t,i]),amt_entry=float(AMT_BS[D,i]) if np.isfinite(AMT_BS[D,i]) else np.nan,i=i,D=D))
    return pd.DataFrame(rows), funnel

ev,funnel=build_events()
print(f"FUNNEL primary {funnel}")
print(f"EVENTS total_rows={len(ev)} buyable={int(ev.buyable.sum())} unbuyable={int((~ev.buyable).sum())} ind_days={ev.groupby(['signal','industry']).ngroups}")
for grp,g in ev.groupby('grp'):
    print(f"UNBUYABLE {grp}: signals={len(g)} unbuyable_open_lu={int((~g.buyable).sum())} rate={float((~g.buyable).mean()):.4f} gap_median_buyable={g[g.buyable].gap.median():.4f}")
buy=ev[ev.buyable].copy(); buy['D']=buy['D'].astype(int); buy['i']=buy['i'].astype(int)
buy['week']=buy.entry.map(lambda x:f"{x[:4]}-{dt.date.fromisoformat(x).isocalendar()[1]:02d}")
# benchmark forward 5d per entry day: main non-ST price>=3 traded, open->close+5
bench_fwd={}
for D in sorted(buy.D.unique()):
    if D+5>e: continue
    idx=np.where(main&traded[D]&(~ISST[D])&(Cf[D]>=3)&np.isfinite(Oadj[D])&(Oadj[D]/Cf[D-1]-1<0.095))[0]
    bench_fwd[D]=float(np.mean(Cf[D+5,idx]/Oadj[D,idx]-1))
buy['bench']=buy.D.map(bench_fwd); buy['excess']=buy.r-buy.bench
def ev_stats(df,label):
    out={}
    for grp in ("rank1","rank2_3","rank4plus"):
        g=df[df.grp==grp]
        if len(g)==0: continue
        wk=g.groupby('week').apply(lambda x:(x.r-0.005).mean())
        tt=float(wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk)))) if len(wk)>2 else np.nan
        rec=dict(n=len(g),weeks=int(g.week.nunique()),gross_mean=round(float(g.r.mean()),4),net05=round(float(g.r.mean()-0.005),4),
                 median=round(float(g.r.median()),4),win_net05=round(float((g.r>0.005).mean()),4),
                 h1_net05=round(float(g.r_h1.mean()-0.005),4),h3_net05=round(float(g.r_h3.mean()-0.005),4),h10_net05=round(float(g.r_h10.mean()-0.005),4),
                 excess_vs_bench=round(float(g.excess.mean()),4) if 'excess' in g else None,
                 seg21_23_net05=round(float(g[g.entry<'2024'].r.mean()-0.005),4),seg24_26_net05=round(float(g[g.entry>='2024'].r.mean()-0.005),4),
                 wk_t_net05=round(tt,2),gap_med=round(float(g.gap.median()),4))
        out[grp]=rec; print(f"EVENT {label} {grp}: {rec}")
    for a,b in (("rank1","rank4plus"),("rank2_3","rank4plus"),("rank1","rank2_3")):
        wa=df[df.grp==a].groupby('week').r.mean(); wb=df[df.grp==b].groupby('week').r.mean()
        j=pd.concat([wa,wb],axis=1,join='inner').dropna()
        if len(j)>2:
            tt,pp=stats.ttest_rel(j.iloc[:,0],j.iloc[:,1])
            print(f"EVENT_DIFF {label} {a}-{b}: weeks={len(j)} mean_diff={float((j.iloc[:,0]-j.iloc[:,1]).mean()):.4f} t={tt:.2f} p={pp:.4f}")
            out[f"diff_{a}_{b}"]=dict(weeks=len(j),mean_diff=round(float((j.iloc[:,0]-j.iloc[:,1]).mean()),4),t=round(float(tt),2),p=round(float(pp),4))
    # yearly net05
    for grp in ("rank1","rank2_3","rank4plus"):
        g=df[df.grp==grp]; yr={y:round(float(g[g.entry.str[:4]==str(y)].r.mean()-0.005),4) if (g.entry.str[:4]==str(y)).any() else None for y in range(2021,2027)}
        print(f"EVENT_YEARLY net05 {label} {grp}: {yr}"); out[grp]['yearly_net05']=yr
    return out
RES=dict(funnel=funnel)
RES['event_primary']=ev_stats(buy,"primary_low_ge4")
buy.drop(columns=['i','D'],errors='ignore').to_csv(f"{OUT}/events.csv",index=False)

# ---- portfolio sim ----
def cands_from(df,grp):
    c={}
    for r in df[(df.grp==grp)&(df.buyable)].itertuples(): c.setdefault(int(r.D),[]).append(int(r.i))
    return c
def run(cands,K=5,Hd=5,costs=(0.0025,0.005,0.01),nsim=30,start=None,end=None,capacity_cny=None,curve=False,collect=False):
    s0=s if start is None else days.index(next(x for x in days if x>=start))
    e0=e if end is None else max(i for i,x in enumerate(days) if x<=end)
    fin=np.zeros((nsim,len(costs))); mdd=np.zeros_like(fin); ntr=np.zeros(nsim,dtype=int); curves=[]; trades=[]
    for k in range(nsim):
        rng=np.random.default_rng(46000+k); cap=np.full((K,len(costs)),1.0/K); hold=np.full(K,-1); ent=np.zeros(K,dtype=int); exd=np.zeros(K,dtype=int); frac=np.ones(K)
        eq=np.zeros((e0-s0+1,len(costs))); tl=[]
        for t in range(s0,e0+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e0):
                    r=Cf[t,i]/Oadj[ent[j],i]-1; cap[j]*=(1+frac[j]*(r-np.array(costs)))
                    tl.append(dict(seed=k,ent=int(ent[j]),ex=t,i=int(i),r=float(r))); hold[j]=-1
            if t<e0 and t in cands:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick):
                        i=int(i); hold[j]=i; ent[j]=t; exd[j]=t+Hd
                        if capacity_cny is not None:
                            slot=cap[j,0]*capacity_cny; a=AMT_BS[t,i]
                            frac[j]=1.0 if not np.isfinite(a) or slot<=0 else min(1.0,0.01*a/slot)
                        else: frac[j]=1.0
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*(1+frac[j]*(Cf[t,hold[j]]/Oadj[ent[j],hold[j]]-1))
            eq[t-s0]=v.sum(0)
        fin[k]=eq[-1]; mdd[k]=(eq/np.maximum.accumulate(eq,0)-1).min(0); ntr[k]=len(tl)
        if curve: curves.append(eq)
        if collect and k==0: trades.extend(tl)
    return dict(fin=fin,mdd=mdd,ntr=ntr,yrs=(e0-s0)/243,s=s0,e=e0,curves=np.array(curves) if curve else None,trades=trades)
def summ(o,ci=1):
    f=o["fin"][:,ci]; return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),p90=round(float(np.percentile(f,90)),3),
        mdd_med=round(float(np.median(o["mdd"][:,ci])),3),ntr=int(np.median(o["ntr"])))
def yearly(o,ci=1):
    cur=o["curves"][:,:,ci]; dd=np.array(days[o["s"]:o["e"]+1]); yr={}
    for y in range(2021,2027):
        idx=np.where([x[:4]==str(y) for x in dd])[0]
        if len(idx)==0: continue
        i0=max(idx[0]-1,0); rr=cur[:,idx[-1]]/cur[:,i0]-1 if y>2021 else cur[:,idx[-1]]-1
        yr[y]=(round(float(np.median(rr)),3),round(float(np.percentile(rr,10)),3))
    return yr
def weekly_curve(o,ci=1):
    cur=np.median(o["curves"][:,:,ci],axis=0); dd=np.array(days[o["s"]:o["e"]+1]); wk={}
    for i,dstr in enumerate(dd[1:]): wk[dt.date.fromisoformat(dstr).isocalendar()[:2]]=wk.get(dt.date.fromisoformat(dstr).isocalendar()[:2],0)+np.log(max(cur[i+1],1e-9)/max(cur[i],1e-9))
    keys=sorted(wk); return keys,np.array([wk[k] for k in keys])
def wk_vs(o,other=None):
    keys,a=weekly_curve(o)
    if other is None:
        wk={}
        for i in range(o["s"]+1,o["e"]+1): wk[dt.date.fromisoformat(days[i]).isocalendar()[:2]]=wk.get(dt.date.fromisoformat(days[i]).isocalendar()[:2],0)+mret[i]
        b=np.array([wk[k] for k in keys])
    else: _,b=weekly_curve(other)
    tt,pp=stats.ttest_rel(a,b); return dict(n_weeks=len(keys),mean_wk_excess=round(float(np.mean(a-b)),4),t=round(float(tt),2),p=round(float(pp),4))
lv=np.cumprod(1+mret[s+1:e+1]); bench=dict(fin=round(float(lv[-1]),3),mdd=round(float((lv/np.maximum.accumulate(lv)-1).min()),3))
print(f"BENCH main EW close-close fin={bench}")
# random same-shape: elig entry-day names, open not sealed
rand_c={}
for D in range(s+1,e-5):
    idx=np.where(elig[D]&np.isfinite(Oadj[D])&(Oadj[D]/Cf[D-1]-1<0.095))[0]
    if len(idx): rand_c[D]=list(idx)
rand=run(rand_c,curve=True); print(f"PORT random_elig 0.25/0.5/1: {[summ(rand,ci) for ci in range(3)]}")
port={}
all_trades=[]
for grp in ("rank1","rank2_3","rank4plus"):
    c=cands_from(buy,grp); o=run(c,curve=True,collect=True)
    rec={f"cost{ci}":summ(o,ci) for ci in range(3)}
    rec['yearly_0.5']=yearly(o); rec['wk_vs_bench']=wk_vs(o); rec['wk_vs_random']=wk_vs(o,rand)
    for seg,kw in (("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))):
        rec[seg]=summ(run(c,**kw),1)
    # breakeven scan
    costs=tuple(round(0.001*i,4) for i in range(0,21)); scan=run(c,costs=costs)
    meds=[round(float(np.median(scan["fin"][:,i])),3) for i in range(len(costs))]
    be=None
    for i in range(len(costs)-1):
        if meds[i]>=1>=meds[i+1]: be=round(costs[i]+(meds[i]-1)/(meds[i]-meds[i+1])*0.001,4)
    rec['breakeven_cost']=be; rec['breakeven_scan_med']=meds
    for cap_cny in (100000,500000,2000000):
        rec[f'capacity_{cap_cny}']=summ(run(c,costs=(0.005,),capacity_cny=cap_cny),0)
    # concentration top3 months median curve 0.5%
    cur=np.median(o["curves"][:,:,1],axis=0); dd=np.array(days[s:e+1]); ms={}
    for i in range(1,len(dd)): ms[dd[i][:7]]=ms.get(dd[i][:7],0)+np.log(max(cur[i],1e-9)/max(cur[i-1],1e-9))
    ms=pd.Series(ms).sort_values(ascending=False)
    rec['conc_top3']={k:round(float(v),4) for k,v in ms.head(3).items()}
    rec['conc_share_log']=round(float(ms.head(3).sum()/ms.sum()),4) if ms.sum()!=0 else None
    rec['pos_months']=f"{int((ms>0).sum())}/{len(ms)}"
    port[grp]=rec; print(f"PORT {grp}: {rec}")
    for x in o['trades']:
        all_trades.append(dict(grp=grp,code=syms[x['i']],name=name_of.get(syms[x['i']],""),entry=days[x['ent']],exit=days[x['ex']],net05=round(x['r']-0.005,4)))
RES['portfolio']=port; RES['bench']=bench; RES['random']=[summ(rand,ci) for ci in range(3)]
tdf=pd.DataFrame(all_trades); tdf.to_csv(f"{OUT}/trades.csv",index=False)
for grp,g in tdf.groupby('grp'):
    print(f"TRADES seed0 {grp} n={len(g)} net05_mean={g.net05.mean():.4f}")
    print(f"BEST5 {grp}\n"+g.nlargest(5,'net05').to_string(index=False)); print(f"WORST5 {grp}\n"+g.nsmallest(5,'net05').to_string(index=False))
# regime for rank1 median curve
o1=run(cands_from(buy,"rank1"),curve=True); cur=np.median(o1["curves"][:,:,1],axis=0); dd=np.array(days[s:e+1])
ms={}; bm={}
for i in range(1,len(dd)):
    ms[dd[i][:7]]=ms.get(dd[i][:7],0)+np.log(max(cur[i],1e-9)/max(cur[i-1],1e-9)); bm[dd[i][:7]]=bm.get(dd[i][:7],0)+mret[s+i]
j=pd.concat([pd.Series(ms).rename("strat"),pd.Series(bm).rename("bench")],axis=1)
for lab,q in [("bench_month>2%",j[j.bench>0.02]),("bench_month_-2..2%",j[(j.bench>=-0.02)&(j.bench<=0.02)]),("bench_month<-2%",j[j.bench<-0.02])]:
    print(f"REGIME rank1 {lab}: months={len(q)} strat_mean={q.strat.mean():.4f} bench_mean={q.bench.mean():.4f} excess={q.strat.mean()-q.bench.mean():.4f}")
# variants: proxies, min_count, first_days, placebo random rank, K1/K8, H10 (event for proxy/min/first; portfolio rank1+rank4)
variants={}
for proxy in ("open","amount","random"):
    evv,_=build_events(proxy=proxy); bv=evv[evv.buyable].copy(); bv['D']=bv['D'].astype(int); bv['i']=bv['i'].astype(int); bv['week']=bv.entry.map(lambda x:f"{x[:4]}-{dt.date.fromisoformat(x).isocalendar()[1]:02d}"); bv['excess']=np.nan
    print(f"--- VARIANT proxy={proxy} funnel_buyable={len(bv)}"); variants[f"proxy_{proxy}"]=ev_stats(bv,f"proxy_{proxy}")
    for grp in ("rank1","rank4plus"): print(f"VARIANT_PORT proxy={proxy} {grp}: {summ(run(cands_from(bv,grp)),1)}")
for mc in (2,1,6):
    evv,_=build_events(min_count=mc); bv=evv[evv.buyable].copy(); bv['D']=bv['D'].astype(int); bv['i']=bv['i'].astype(int); bv['week']=bv.entry.map(lambda x:f"{x[:4]}-{dt.date.fromisoformat(x).isocalendar()[1]:02d}"); bv['excess']=np.nan
    print(f"--- VARIANT min_count={mc} buyable={len(bv)}"); variants[f"min_count_{mc}"]=ev_stats(bv,f"min{mc}")
for fd in (2,3):
    evv,_=build_events(first_days=fd); bv=evv[evv.buyable].copy(); bv['D']=bv['D'].astype(int); bv['i']=bv['i'].astype(int); bv['week']=bv.entry.map(lambda x:f"{x[:4]}-{dt.date.fromisoformat(x).isocalendar()[1]:02d}"); bv['excess']=np.nan
    print(f"--- VARIANT first_no_lu_prior{fd}d buyable={len(bv)}"); variants[f"first_{fd}"]=ev_stats(bv,f"first{fd}")
for K in (1,8):
    for grp in ("rank1","rank4plus"): print(f"VARIANT_PORT K={K} {grp}: {summ(run(cands_from(buy,grp),K=K),1)}")
for grp in ("rank1","rank2_3","rank4plus"): print(f"VARIANT_PORT H=10 {grp}: {summ(run(cands_from(buy,grp),Hd=10),1)}")
RES['variants_event']=variants
# rolling OOS: grid proxy(3: low/open/amount) x group(3)=9, train 3y pick best, test next year; fixed rank1-low
grid={}
for proxy in ("low","open","amount"):
    evv,_=build_events(proxy=proxy); bv=evv[evv.buyable].copy(); bv['D']=bv['D'].astype(int); bv['i']=bv['i'].astype(int)
    for grp in ("rank1","rank2_3","rank4plus"): grid[(proxy,grp)]=cands_from(bv,grp)
oos=[]; cum_ch=1.0; cum_fx=1.0
for y in (2024,2025,2026):
    best=None
    for k,c in grid.items():
        o=run(c,nsim=10,costs=(0.005,),start=f"{y-3}-01-01",end=f"{y-1}-12-31"); med=float(np.median(o["fin"][:,0]))
        if best is None or med>best[0]: best=(med,k)
    te=run(grid[best[1]],costs=(0.005,),start=f"{y}-01-01",end=f"{y}-12-31" if y<2026 else "2026-11-30")
    fx=run(grid[("low","rank1")],costs=(0.005,),start=f"{y}-01-01",end=f"{y}-12-31" if y<2026 else "2026-11-30")
    cum_ch*=float(np.median(te["fin"][:,0])); cum_fx*=float(np.median(fx["fin"][:,0]))
    rec=dict(test_year=y,chosen=str(best[1]),train_med=round(best[0],3),test_med=round(float(np.median(te["fin"][:,0])),3),
             test_p10=round(float(np.percentile(te["fin"][:,0],10)),3),fixed_rank1_test_med=round(float(np.median(fx["fin"][:,0])),3))
    oos.append(rec); print(f"OOS {rec}")
print(f"OOS cumulative chosen={cum_ch:.3f} fixed_rank1={cum_fx:.3f} grid=9/yr")
RES['oos']=oos
print("TRIALS: primary 3 groups; proxy variants 3x3 groups(+random placebo 3); min_count 3x3; first_days 2x3; K variants 2x2; H10 3; random portfolio 1; rolling grid 9/yr x3yr. Conservative total configs ~62; Bonferroni |z| ~3.35. No threshold scanning beyond these declared variants.")
with open(f"{OUT}/results.json","w") as f: json.dump(RES,f,ensure_ascii=False,indent=1,default=str)
print("DONE")
