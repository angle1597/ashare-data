#!/usr/bin/env python3
"""HELPER_TODO #95: 42 unlock-avoidance as a ban-buy rule, ONE grid only.
Base = #62 D+gate lag1 exactly (8 slots, daily, hold10, r20p>0.6 & amtp<=0.2 &
 offp<=0.2, entry signal+1 close, gate entry-day main EW > 20d MA, 30 seeds).
Ban (only grid): candidate skipped if a BIG unlock (same caliber as #42:
 Eastmoney RPT_LIFT_STAGE, aggregate code+date+type, TOTAL_RATIO>=5%, all types)
 has t0 (FREE_DATE rolled to next trading day) with 1<=t0-entry<=20 trading days,
 i.e. entry inside #42 pre20 window [t0-20,t0-1]. Ban-buy only; holdings not sold.
PIT: FREE_DATE is set by listing/placement date + lockup term, known years ahead,
 and unlock calendars are published in advance -> date is PIT-knowable. Caveat:
 TOTAL_RATIO/type taken from today's database snapshot (denominator may have
 changed, voluntary extensions possible) = mild lookahead, marked unverified.
Verdict rule (pre-set): adopt only if terminal diff>=0 AND drawdown improves
 AND false-kill (banned candidates' counterfactual 10d return) not significantly
 positive; else risk-warning only. 403/429: stop, no retry.
"""
import json, os, time, urllib.parse, urllib.request, urllib.error
import datetime as dt
import numpy as np, pandas as pd
from scipy import stats
W=os.path.expanduser("~/workspace/18w-work"); OUT=os.path.dirname(os.path.abspath(__file__))
# ---- unlock data: same source/caliber as #42 ----
def fetch():
    rows=[]
    for y in range(2021,2027):
        page=1
        while True:
            p={"reportName":"RPT_LIFT_STAGE","columns":"ALL","pageNumber":str(page),"pageSize":"5000",
               "sortColumns":"FREE_DATE","sortTypes":"1","source":"WEB","client":"WEB",
               "filter":f"(FREE_DATE>='{y}-01-01')(FREE_DATE<='{y}-12-31')"}
            url="https://datacenter-web.eastmoney.com/api/data/v1/get?"+urllib.parse.urlencode(p)
            req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0","Referer":"https://data.eastmoney.com/"})
            try:
                with urllib.request.urlopen(req,timeout=30) as r: body=json.loads(r.read().decode())
            except urllib.error.HTTPError as e:
                print(f"STOP http={e.code} year={y} page={page}"); raise SystemExit(1)
            res=body.get("result") or {}; data=res.get("data") or []
            print(f"FETCH year={y} page={page} pages={res.get('pages')} rows={len(data)}")
            rows+=data
            if page>=int(res.get("pages") or 1): break
            page+=1; time.sleep(0.5)
        time.sleep(0.5)
    df=pd.DataFrame(rows); df.to_csv(f"{OUT}/unlock_cache.csv",index=False); return df
cache=f"{OUT}/unlock_cache.csv"
raw=pd.read_csv(cache,dtype={"SECURITY_CODE":str}) if os.path.exists(cache) else fetch()
print(f"RAW rows={len(raw)}")
raw["code6"]=raw.SECURITY_CODE.astype(str).str.zfill(6); raw["free_date"]=raw.FREE_DATE.astype(str).str[:10]
MAIN=("600","601","603","605","000","001","002","003")
def typ(s):
    s=str(s)
    if "定向增发" in s or "非公开发行" in s or "定增" in s: return "dingzeng"
    if "首发" in s: return "ipo"
    if "股权激励" in s: return "incentive"
    return "other"
raw["type"]=raw.FREE_SHARES_TYPE.map(typ)
mb=raw[raw.code6.str.startswith(MAIN)].copy()
agg=mb.groupby(["code6","free_date","type"],as_index=False).agg(total_ratio=("TOTAL_RATIO","sum"))
big=agg[agg.total_ratio>=0.05].copy()
print(f"FUNNEL raw={len(raw)} mainboard={len(mb)} agg_code_date_type={len(agg)} big_ge5={len(big)} big_by_type={big.type.value_counts().to_dict()} date_range={raw.free_date.min()}..{raw.free_date.max()}")
# ---- panel + features: verbatim #62 ----
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape
main=np.array([s[-6:][:3] in MAIN for s in syms])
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
r20p=pct(r20); amtp=pct(amt20); offp=pct(off60)
mask=elig&(r20p>0.6)&(amtp<=0.2)&(offp<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]}")
# ---- ban matrix on ENTRY day ----
ci={s[-6:]:i for i,s in enumerate(syms)}; day_arr=np.array(days)
ban_entry=np.zeros((T,N),bool); n_big_mapped=0
for _,r in big.iterrows():
    t0=int(np.searchsorted(day_arr,r.free_date))
    if r.code6 not in ci or t0>=T: continue
    n_big_mapped+=1; i=ci[r.code6]
    lo,hi=max(0,t0-20),t0-1
    if hi>=lo: ban_entry[lo:hi+1,i]=True
print(f"FUNNEL big_mapped_to_panel={n_big_mapped} ban_entry_cells={int(ban_entry.sum())}")
mask_ban=mask.copy(); mask_ban[:-1]=mask[:-1]&~ban_entry[1:]; mask_ban[-1]=False
s0=days.index(next(x for x in days if x>="2021-01-04")); e0=max(i for i,x in enumerate(days) if x<="2026-11-30")
cand_cells=int(mask[s0:e0].sum()); banned_cells=int((mask[s0:e0]&~mask_ban[s0:e0]).sum())
print(f"FUNNEL signal_candidate_cells_20210104_20261130={cand_cells} banned_cells={banned_cells} banned_share={banned_cells/max(cand_cells,1):.4f}")
# ---- slot engine: verbatim #62 ----
def run(K=8,Hd=10,lag=1,costs=(0.0025,0.005,0.01),start="2021-01-04",end="2026-11-30",nsim=30,curve=False,mask_=None):
    mask_=mask if mask_ is None else mask_
    s=days.index(next(x for x in days if x>=start)); e=max(i for i,x in enumerate(days) if x<=end)
    cands=[None]*T
    for t in range(s,e):
        if not above[t]: continue
        mm=mask_[t-lag]&traded[t]&~luS[t]&elig[t]; idx=np.where(mm)[0]
        if len(idx): cands[t]=idx
    nc=len(costs); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim); curves=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((e-s+1,nc)); ntl=0
        for t in range(s,e+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(costs)); hold[j]=-1; ntl+=1
            if t<e and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                i=hold[j]
                if i>=0: v[j]=cap[j]*P[t,i]/P[ent[j],i]
            eq[t-s]=v.sum(0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=ntl
        if curve: curves.append(eq)
    out=dict(fin=fin,mdd=mdd,ntr=ntr,s=s,e=e)
    if curve: out["curves"]=np.array(curves)
    return out
def summ(o,ci_):
    f=o["fin"][:,ci_]; md=o["mdd"][:,ci_]
    return dict(med=round(float(np.median(f)),4),p10=round(float(np.percentile(f,10)),4),
      p90=round(float(np.percentile(f,90)),4),mdd_med=round(float(np.median(md)),4),ntr=int(np.median(o["ntr"])))
def weekly(cur_med,s,e):
    lr=np.diff(np.log(cur_med)); wk={}
    for i,dd in enumerate(days[s+1:e+1]):
        key=dt.date.fromisoformat(dd).isocalendar()[:2]; wk[key]=wk.get(key,0.0)+lr[i]
    return wk
res={}
for name,mk in [("base62",mask),("ban95",mask_ban)]:
    o=run(curve=True,mask_=mk); res[name]=o
    print(name,{f"cost{c}":summ(o,ci_) for ci_,c in enumerate((0.0025,0.005,0.01))})
    cur=o["curves"][:,:,1]; dd=np.array(days[o["s"]:o["e"]+1]); yr={}
    for y in range(2021,2027):
        idx=np.where([x[:4]==str(y) for x in dd])[0]; i0=max(idx[0]-1,0); i1=idx[-1]
        rr=cur[:,i1]/cur[:,i0]-1 if y>2021 else cur[:,i1]-1
        yr[y]=round(float(np.median(rr)),4)
    print(name,"yearly_med_0.5%",yr)
    for seg,kw in (("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))):
        print(name,seg,summ(run(mask_=mk,**kw),1))
    wk=weekly(np.median(cur,axis=0),o["s"],o["e"])
    bw={}
    for i,dday in enumerate(days[o["s"]+1:o["e"]+1]):
        key=dt.date.fromisoformat(dday).isocalendar()[:2]; bw[key]=bw.get(key,0.0)+mret[o["s"]+1+i]
    keys=sorted(wk); a=np.array([wk[k] for k in keys]); b=np.array([bw[k] for k in keys])
    tt,pp=stats.ttest_rel(a,b)
    print(f"{name} weekly_vs_bench n_weeks={len(keys)} mean_wk_excess={np.mean(a-b):.6f} t={tt:.4f} p={pp:.4f}")
    res[name+"_wk"]=wk
# paired diffs
for ci_,c in enumerate((0.0025,0.005,0.01)):
    dfin=res["ban95"]["fin"][:,ci_]-res["base62"]["fin"][:,ci_]
    dmdd=res["ban95"]["mdd"][:,ci_]-res["base62"]["mdd"][:,ci_]
    print(f"DIFF cost={c} term_med_diff={np.median(res['ban95']['fin'][:,ci_])-np.median(res['base62']['fin'][:,ci_]):.4f} paired_seed_diff_med={np.median(dfin):.4f} seeds_ban_ge_base={int((dfin>=0).sum())}/30 mdd_med_diff={np.median(res['ban95']['mdd'][:,ci_])-np.median(res['base62']['mdd'][:,ci_]):.4f} paired_mdd_diff_med={np.median(dmdd):.4f}")
keys=sorted(res["base62_wk"]); a=np.array([res["ban95_wk"][k] for k in keys]); b=np.array([res["base62_wk"][k] for k in keys])
tt,pp=stats.ttest_rel(a,b)
print(f"DIFF weekly ban-base n_weeks={len(keys)} mean={np.mean(a-b):.6f} t={tt:.4f} p={pp:.4f}")
bench=float(np.prod(1+mret[s0:e0+1])); print(f"BENCH main_EW_gross_20210104_20261130={bench:.4f}")
o_rc=run(mask_=elig); print("RANDOM gated",{f"cost{c}":summ(o_rc,ci_) for ci_,c in enumerate((0.0025,0.005,0.01))})
# ---- false-kill counterfactual: all candidate entry cells, hold10 close->close ----
recs=[]
for t in range(s0,e0-10):
    if not above[t]: continue
    mm=mask[t-1]&traded[t]&~luS[t]&elig[t]
    for i in np.where(mm)[0]:
        if not (traded[t+10,i] or np.isfinite(C[t+10,i])): continue
        recs.append((days[t],int(days[t][:4]),bool(ban_entry[t,i]),P[t+10,i]/P[t,i]-1))
cf=pd.DataFrame(recs,columns=["date","year","banned","ret10"])
cf["week"]=pd.to_datetime(cf.date).dt.strftime("%G-W%V")
def wk_t(sub,col="ret10"):
    s=sub.groupby("week")[col].mean()
    if len(s)<3 or s.std(ddof=1)==0: return len(s),float("nan")
    return len(s),float(s.mean()/(s.std(ddof=1)/np.sqrt(len(s))))
for nm,sub in [("banned",cf[cf.banned]),("kept",cf[~cf.banned])]:
    nw,tt=wk_t(sub)
    print(f"COUNTERFACTUAL {nm} n={len(sub)} weeks={nw} ret10_gross_mean={sub.ret10.mean():.6f} median={sub.ret10.median():.6f} net0.5_mean={sub.ret10.mean()-0.005:.6f} wk_t_gross={tt:.4f} win={float((sub.ret10>0).mean()):.4f}")
    for seg,m in [("2021-23",sub.year<=2023),("2024-26",sub.year>=2024)]:
        ss=sub[m]; nw2,tt2=wk_t(ss)
        print(f"COUNTERFACTUAL {nm} {seg} n={len(ss)} ret10_gross_mean={ss.ret10.mean():.6f} wk_t={tt2:.4f}")
    print(f"COUNTERFACTUAL {nm} yearly_mean",{int(y):round(float(g.ret10.mean()),6) for y,g in sub.groupby('year')},
          "yearly_n",{int(y):int(len(g)) for y,g in sub.groupby('year')})
# banned minus kept, weekly paired where both present
bw2=cf[cf.banned].groupby("week").ret10.mean(); kw2=cf[~cf.banned].groupby("week").ret10.mean()
both=pd.concat([bw2,kw2],axis=1,keys=["b","k"]).dropna()
tt,pp=stats.ttest_rel(both.b,both.k)
print(f"COUNTERFACTUAL banned-minus-kept weekly n_weeks={len(both)} mean_diff={float((both.b-both.k).mean()):.6f} t={tt:.4f} p={pp:.4f}")
print("TRIALS grids=1 (ban window20, big>=5% fixed from #42, no search); costs=3; seeds=30; segments=2; yearly=6; counterfactual=1")
print("DONE")
