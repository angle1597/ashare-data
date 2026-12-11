#!/usr/bin/env python3
"""95: 42 unlock-avoid rule on 62 cold candidates. One predeclared cell only.
Ban: large unlock TOTAL_RATIO>=5% (42 definition), unlock trading day u with
1<=u-entry<=20 (entry close buy; unlock on entry day itself not banned, pre20
window passed). Ban new buys only; holdings not force-sold. No window scan.
Engine/features identical to 62_deep/run.py (D+gate lag1, K8 H10, seeds0-29).
Unlock data: 42 unlock_cache.csv (Eastmoney RPT_LIFT_STAGE, unverified vs filings).
"""
import os, json, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
W=os.path.expanduser("~/workspace/18w-work"); OUT=os.path.dirname(os.path.abspath(__file__))
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV"); days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape; bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True); ISST=bs["isST"].astype(bool)
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0); Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; bad=np.abs(R)>0.25; Rc=np.where(bad,0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
 cs=np.cumsum(x,0,dtype=float); o=cs.copy(); o[w:]=cs[w:]-cs[:-w]; return o
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"): hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
 P_=np.full_like(x,np.nan)
 for t in range(T):
  idx=np.where(elig[t])[0]
  if len(idx)>=300:
   o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
 return P_
mask=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P=np.cumprod(1+Rc,axis=0); m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); above=lvl>pd.Series(lvl).rolling(20).mean().values
s=days.index(next(x for x in days if x>="2021-01-04")); e=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW {days[s]}..{days[e]}")

# --- unlock ban matrix ---
cands_path=[os.environ.get("UNLOCK",""),f"{OUT}/unlock_cache.csv",f"{OUT}/../42_unlock/unlock_cache.csv",
 os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-42/42_unlock/unlock_cache.csv")]
up=next((p for p in cands_path if p and os.path.exists(p)),None); assert up,"unlock_cache.csv not found (set UNLOCK)"
u=pd.read_csv(up,dtype={"SECURITY_CODE":str}); print(f"UNLOCK_SRC {up} rows={len(u)}")
u["code"]=u["SECURITY_CODE"].str.zfill(6); u["fdate"]=u["FREE_DATE"].astype(str).str[:10]
u=u[u["code"].str[:3].isin(["600","601","603","605","000","001","002","003"])]
print(f"FUNNEL mainboard={len(u)} total_ratio>=0.05: {(u['TOTAL_RATIO']>=0.05).sum()}")
big=u[u["TOTAL_RATIO"]>=0.05].copy()
sym_idx={s[-6:]:i for i,s in enumerate(syms)}; day_idx={x:i for i,x in enumerate(days)}
import bisect
unlock_day=np.zeros((T,N),bool); n_map=n_unmap=0
for r in big.itertuples():
 i=sym_idx.get(r.code); j=bisect.bisect_left(days,r.fdate)  # non-trading day -> next trading day (42)
 if i is None or j>=T: n_unmap+=1; continue
 unlock_day[j,i]=True; n_map+=1
print(f"FUNNEL big_mapped={n_map} unmapped={n_unmap} unique_stock_days={int(unlock_day.sum())}")
# ban[t,i]= unlock in t+1..t+20
cs=np.vstack([np.zeros((1,N)),np.cumsum(unlock_day,0)])
ban=np.zeros((T,N),bool)
for t in range(T):
 hi=min(T,t+21); ban[t]=(cs[hi]-cs[t+1])>0 if t+1<T else False
print(f"BAN cells in window={int(ban[s:e+1].sum())}")

def run(mask_=None,use_ban=False,K=8,Hd=10,costs=(0.0025,0.005,0.01),start="2021-01-04",end="2026-11-30",nsim=30,curve=False,collect=False):
 mask_=mask if mask_ is None else mask_
 s0=days.index(next(x for x in days if x>=start)); e0=max(i for i,x in enumerate(days) if x<=end)
 cands=[None]*T
 for t in range(s0,e0):
  if not above[t]: continue
  mm=mask_[t-1]&traded[t]&~luS[t]&elig[t]
  if use_ban: mm=mm&~ban[t]
  idx=np.where(mm)[0]
  if len(idx): cands[t]=idx
 nc=len(costs); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim); curves=[]; trades=[]
 for k in range(nsim):
  rng=np.random.default_rng(k); cap=np.full((K,nc),1/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
  eq=np.zeros((e0-s0+1,nc)); tl=[]
  for t in range(s0,e0+1):
   for j in range(K):
    i=hold[j]
    if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e0):
     r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(costs)); tl.append(dict(seed=k,ent=ent[j],ex=t,i=int(i),r=float(r))); hold[j]=-1
   if t<e0 and cands[t] is not None:
    free=[j for j in range(K) if hold[j]<0]
    if free:
     held={h for h in hold if h>=0}; cl=[i for i in cands[t] if i not in held]
     pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
     for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
   v=cap.copy()
   for j in range(K):
    if hold[j]>=0: v[j]=cap[j]*(1+P[t,hold[j]]/P[ent[j],hold[j]]-1)
   eq[t-s0]=v.sum(0)
  fin[k]=eq[-1]; mdd[k]=(eq/np.maximum.accumulate(eq,0)-1).min(0); ntr[k]=len(tl)
  if curve: curves.append(eq)
  if collect: trades+=tl
 o=dict(fin=fin,mdd=mdd,ntr=ntr,s=s0,e=e0,trades=trades)
 if curve:o["curves"]=np.array(curves)
 return o
def summ(o,ci=1):
 f=o["fin"][:,ci]; return dict(med=round(float(np.median(f)),4),p10=round(float(np.percentile(f,10)),4),p90=round(float(np.percentile(f,90)),4),mdd_med=round(float(np.median(o["mdd"][:,ci])),4),ntr_med=int(np.median(o["ntr"])))
def wk_series(vals,s0,e0):
 dd=days[s0:e0+1]; lr=np.diff(np.log(vals)); wk={}
 for i,ds in enumerate(dd[1:]):
  key=dt.date.fromisoformat(ds).isocalendar()[:2]; wk[key]=wk.get(key,0)+lr[i]
 k=sorted(wk); return k,np.array([wk[x] for x in k])
def wk_t(a_vals,b_vals,s0,e0):
 _,a=wk_series(a_vals,s0,e0); _,b=wk_series(b_vals,s0,e0); t,p=stats.ttest_rel(a,b)
 return dict(n_weeks=len(a),mean_wk_diff=round(float(np.mean(a-b)),5),t=round(float(t),3),p=round(float(p),4))
def yearly(o,ci=1):
 cur=o["curves"][:,:,ci]; dd=np.array(days[o["s"]:o["e"]+1]); out={}
 for y in range(2021,2027):
  idx=np.where([x[:4]==str(y) for x in dd])[0]
  if len(idx): out[y]=round(float(np.median(cur[:,idx[-1]]/(cur[:,idx[0]-1] if y>2021 and idx[0]>0 else 1)-1)),4)
 return out

RES={}
base=run(curve=True,collect=True); banr=run(use_ban=True,curve=True,collect=True)
for name,o in (("base",base),("ban",banr)):
 RES[name]={f"cost{c}":summ(o,ci) for ci,c in enumerate((0.0025,0.005,0.01))}; RES[name]["yearly05"]=yearly(o)
 print(name.upper(),RES[name],flush=True)
for ci,c in enumerate((0.0025,0.005,0.01)):
 dfin=banr["fin"][:,ci]-base["fin"][:,ci]; dmdd=banr["mdd"][:,ci]-base["mdd"][:,ci]
 print(f"PAIRED cost{c}: med_diff={np.median(dfin):.4f} mean_diff={np.mean(dfin):.4f} seeds_ban_better={int((dfin>0).sum())}/30 mdd_med_diff={np.median(dmdd):.4f} seeds_mdd_better={int((dmdd>0).sum())}/30")
 RES[f"paired{c}"]=dict(med_diff=round(float(np.median(dfin)),4),mean_diff=round(float(np.mean(dfin)),4),better=int((dfin>0).sum()),mdd_med_diff=round(float(np.median(dmdd)),4),mdd_better=int((dmdd>0).sum()))
# weekly paired diff (median curves, 0.5%)
wt=wk_t(np.median(banr["curves"][:,:,1],0),np.median(base["curves"][:,:,1],0),base["s"],base["e"])
print("WEEKLY-T ban-base median curves:",wt); RES["weekly_ban_minus_base"]=wt
# bench + random control
lv=np.cumprod(1+mret[s+1:e+1]); print(f"BENCH eqw fin={lv[-1]:.4f} mdd={(lv/np.maximum.accumulate(lv)-1).min():.4f}")
# weekly t vs bench for ban
_,a=wk_series(np.median(banr["curves"][:,:,1],0),s,e); wk={}
for i,ds in enumerate(days[s:e]):
 key=dt.date.fromisoformat(days[s+1+i]).isocalendar()[:2]; wk[key]=wk.get(key,0)+mret[s+1+i]
b=np.array([wk[k] for k in sorted(wk)]); t,p=stats.ttest_rel(a,b); print(f"WEEKLY-T ban vs bench t={t:.3f} p={p:.4f} mean_wk_excess={np.mean(a-b):.5f}")
rnd=run(mask_=elig,curve=True); print("RANDOM gated:",{f"cost{c}":summ(rnd,ci) for ci,c in enumerate((0.0025,0.005,0.01))})
print("WEEKLY-T ban vs random:",wk_t(np.median(banr["curves"][:,:,1],0),np.median(rnd["curves"][:,:,1],0),s,e))
# segments + rolling fixed-rule years
for seg,kw in (("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))):
 bo,ao=run(**kw),run(use_ban=True,**kw)
 print(f"SEG {seg} base={summ(bo)} ban={summ(ao)} med_diff={np.median(ao['fin'][:,1]-bo['fin'][:,1]):.4f} mdd_diff={np.median(ao['mdd'][:,1]-bo['mdd'][:,1]):.4f}")
 RES[seg]=dict(base=summ(bo),ban=summ(ao))
for y in (2024,2025,2026):
 kw=dict(start=f"{y}-01-01",end="2026-11-30" if y==2026 else f"{y}-12-31")
 bo,ao=run(**kw),run(use_ban=True,**kw)
 print(f"ROLL fixed-rule {y} (train prior3y no param change) base={summ(bo)} ban={summ(ao)} med_diff={np.median(ao['fin'][:,1]-bo['fin'][:,1]):.4f}")

# --- candidate-level mis-kill (误杀) ---
rows=[]
for t in range(s,e-10):
 if not above[t]: continue
 idx=np.where(mask[t-1]&traded[t]&~luS[t]&elig[t])[0]
 for i in idx:
  r=P[t+10,i]/P[t,i]-1; rows.append(dict(entry=days[t],sym=syms[i],banned=bool(ban[t,i]),r_gross=r,r_net05=r-0.005,
   bench10=float(np.prod(1+mret[t+1:t+11])-1)))
cand=pd.DataFrame(rows); cand["excess"]=cand.r_gross-cand.bench10; cand.to_csv(f"{OUT}/candidates.csv",index=False)
print(f"CANDIDATES n={len(cand)} banned={int(cand.banned.sum())} share={cand.banned.mean():.4f} entry_days={cand.entry.nunique()}")
def wk_t0(df,col):
 if len(df)==0: return dict(n=0)
 g=df.groupby(df.entry.map(lambda x:dt.date.fromisoformat(x).isocalendar()[:2]))[col].mean()
 t,p=stats.ttest_1samp(g,0) if len(g)>2 else (np.nan,np.nan)
 return dict(n=len(df),weeks=len(g),mean=round(float(df[col].mean()),5),median=round(float(df[col].median()),5),
  wk_mean=round(float(g.mean()),5),wk_t=round(float(t),3),p=round(float(p),4),win_net05=round(float((df.r_net05>0).mean()),4),
  share_lt_m10=round(float((df.r_gross<-0.10).mean()),4),share_gt_p10=round(float((df.r_gross>0.10).mean()),4))
for lab,df in (("ALL",cand),("BANNED",cand[cand.banned]),("ALLOWED",cand[~cand.banned])):
 print(f"MISKILL {lab} net05:",wk_t0(df,"r_net05"),"excess:",wk_t0(df,"excess"))
for seg,lo,hi in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
 for lab,df in (("BANNED",cand[cand.banned]),("ALLOWED",cand[~cand.banned])):
  print(f"MISKILL {seg} {lab} net05:",wk_t0(df[(df.entry>=lo)&(df.entry<=hi)],"r_net05"))
for y in range(2021,2027):
 df=cand[cand.banned&(cand.entry.str[:4]==str(y))]; print(f"MISKILL banned {y}:",wk_t0(df,"r_net05"))
for y in (2024,2025,2026):
 df=cand[cand.banned&(cand.entry.str[:4]==str(y))]; print(f"ROLL miskill banned {y} net05 wk_t above")
# actual base trades that would be banned
tr=pd.DataFrame(base["trades"]); tr["banned"]=[bool(ban[int(a),int(b)]) for a,b in zip(tr.ent,tr.i)]
print(f"BASE-TRADES pooled={len(tr)} banned={int(tr.banned.sum())} share={tr.banned.mean():.4f} banned_mean_r={tr[tr.banned].r.mean() if tr.banned.any() else float('nan'):.5f} allowed_mean_r={tr[~tr.banned].r.mean():.5f}")
# breakeven-ish: paired diff sign across costs already; trials
print("TRIALS 1 predeclared cell (ban vs base); costs3; segments2; rolling3 fixed; no window/threshold scan")
json.dump(RES,open(f"{OUT}/results.json","w"),ensure_ascii=False,indent=1,default=str)
print("SAVED candidates.csv results.json")
