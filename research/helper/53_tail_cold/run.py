#!/usr/bin/env python3
"""HELPER_TODO #53: tail-30min volume lift x cold pool (D+gate lag1, 62-deep base).
Predeclared cells (fixed before running):
 PRIMARY-A follow: cold candidate on signal day T AND tail lift on T
   (tail30_ret>=1% AND vr>1, vr=tail vol share / median prior20, >=15 obs)
   -> buy T+1 close (62 lag1 timing), hold 10d close, gate, 8 slots.
 PRIMARY-B exclude/排雷: cold candidate AND known minute data AND NOT tail lift.
 CONTROLS: full cold base (must reproduce 2.535 @0.5%), sample-restricted cold
   (known minute data only), full-pool exclude-known-lift (unknown kept),
   main-board EW, gated random same-shape, event-layer known-no-lift group.
Minute sample: helper-14 285 stocks + fetch_cold_tail.py top-200 cold stocks
 (P3 narrowing; selection by candidate-days only, not by tail outcome).
 Minute data ends 2026-08-06; cross window signal<=2026-08-06. NOT full board.
T+1 executable: tail known at T close, entry T+1 close; exit +10d close,
 limit-down/suspension delay; sealed limit-up entry excluded (engine).
Costs round-trip 0.25/0.5/1%. Weekly t on ISO-week means (overlap-safe).
Run: ~/workspace/expert-lane-B/venv/bin/python run.py > output.txt 2>&1
 (needs pyarrow for parquet; paths overridable PILOT/EXPANDED/COLDTAIL/V2DIR)"""
import os, json, datetime as dt
import numpy as np, pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__))
W=os.environ.get("V2DIR",os.path.expanduser("~/workspace/18w-work"))
PILOT=os.environ.get("PILOT",os.path.expanduser("~/workspace/helper-03-hf-intraday/hf_intraday_daily_pilot.parquet"))
EXP=os.environ.get("EXPANDED",os.path.expanduser("~/workspace/helper-14-tail_lift/expanded_daily.parquet"))
CT=os.environ.get("COLDTAIL",os.path.join(HERE,"cold_tail_daily.parquet"))
def tstat(x):
 x=np.asarray(x,float); x=x[np.isfinite(x)]
 return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>=3 and x.std(ddof=1)>0 else float("nan")
# ---------- panel + cold mask (62deep formulas verbatim) ----------
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV"); days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]; T,N=C.shape
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True); ISST=bs["isST"].astype(bool); AMT_BS=bs["amt"].astype(float)
meta=pd.read_csv(f"{W}/data/meta.csv",dtype=str); name_of={r.code[-6:]:r.name for r in meta.itertuples()}
print(f"DATA v2 T={T} N={N} {days[0]}..{days[-1]}")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0); Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0; bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
 cs=np.cumsum(x,0,dtype=float); o=cs.copy(); o[w:]=cs[w:]-cs[:-w]; return o
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.); amt20=rsum(AMT,20)/20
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
  o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+.5)/len(idx)
 return P
mask=elig&(pct(r20,elig)>0.6)&(pct(amt20,elig)<=0.2)&(pct(off60,elig)<=0.2)
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)]); lvl=np.cumprod(1+mret)
above=lvl>pd.Series(lvl).rolling(20).mean().values
# ---------- slot engine (62deep, trimmed) ----------
def run(mask_=None,K=8,Hd=10,lag=1,gate=True,costs=(0.0025,0.005,0.01),start="2021-01-04",end="2026-11-30",nsim=30,curve=False,collect=False):
 mask_=mask if mask_ is None else mask_
 s0=days.index(next(x for x in days if x>=start)); e0=max(i for i,x in enumerate(days) if x<=end)
 cands=[None]*T
 for t in range(s0,e0):
  if gate and not above[t]: continue
  mm=mask_[t-lag]&traded[t]&~luS[t]
  if lag: mm=mm&elig[t]
  idx=np.where(mm)[0]
  if len(idx): cands[t]=idx
 nc=len(costs); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim); curves=[]; trades=[]
 for k in range(nsim):
  rng=np.random.default_rng(k); cap=np.full((K,nc),1./K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
  eq=np.zeros((e0-s0+1,nc)); tl=[]
  for t in range(s0,e0+1):
   for j in range(K):
    i=hold[j]
    if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e0):
     r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(costs))
     tl.append(dict(seed=k,ent=ent[j],ex=t,i=int(i),r=float(r),amt_en=float(AMT_BS[ent[j],i])))
     hold[j]=-1
   if t<e0 and cands[t] is not None:
    free=[j for j in range(K) if hold[j]<0]
    if free:
     held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
     pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
     for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
   v=cap.copy()
   for j in range(K):
    if hold[j]>=0: v[j]=cap[j]*(P[t,hold[j]]/P[ent[j],hold[j]])
   eq[t-s0]=v.sum(0)
  fin[k]=eq[-1]; mdd[k]=(eq/np.maximum.accumulate(eq,0)-1).min(0); ntr[k]=len(tl)
  if curve: curves.append(eq)
  if collect and k==0: trades=tl
 out=dict(fin=fin,mdd=mdd,ntr=ntr,yrs=(e0-s0)/243,s=s0,e=e0,trades=trades)
 if curve: out["curves"]=np.array(curves)
 return out
def summ(o,ci=1):
 f=o["fin"][:,ci]; return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),
  p90=round(float(np.percentile(f,90)),3),mdd_med=round(float(np.median(o["mdd"][:,ci])),3),ntr_med=int(np.median(o["ntr"])))
def yearly(o,ci=1):
 cur=o["curves"][:,:,ci]; dd=np.array(days[o["s"]:o["e"]+1]); yr={}
 for y in range(2021,2027):
  idx=np.where([x[:4]==str(y) for x in dd])[0]
  if len(idx)==0: continue
  rr=cur[:,idx[-1]]/cur[:,max(idx[0]-1,0)]-1 if y>2021 else cur[:,idx[-1]]-1
  yr[y]=(round(float(np.median(rr)),3),round(float(np.percentile(rr,10)),3))
 return yr
def weekly(o,ci=1):
 cur=np.median(o["curves"][:,:,ci],axis=0); dd=days[o["s"]:o["e"]+1]; wk={}
 for i in range(1,len(dd)):
  key=dt.date.fromisoformat(dd[i]).isocalendar()[:2]; wk[key]=wk.get(key,0.)+np.log(cur[i]/cur[i-1])
 return wk
def weekly_t(o,other=None):
 a=weekly(o)
 if other is None:
  b={}; dd=days[o["s"]:o["e"]+1]
  for i in range(1,len(dd)):
   key=dt.date.fromisoformat(dd[i]).isocalendar()[:2]; b[key]=b.get(key,0.)+mret[o["s"]+i]
 else: b=weekly(other)
 keys=sorted(set(a)&set(b)); diff=np.array([a[k]-b[k] for k in keys])
 return dict(n_weeks=len(keys),mean_wk_excess=round(float(diff.mean()),4),t=round(tstat(diff),2))
def bench(start="2021-01-04",end="2026-11-30"):
 s0=days.index(next(x for x in days if x>=start)); e0=max(i for i,x in enumerate(days) if x<=end)
 lv=np.cumprod(1+mret[s0+1:e0+1]); return dict(fin=round(float(lv[-1]),3),mdd=round(float((lv/np.maximum.accumulate(lv)-1).min()),3))
RES={}
# ---------- base alignment ----------
base=run(curve=True,collect=True)
B={f"cost{c}":summ(base,ci) for ci,c in enumerate((0.0025,0.005,0.01))}
B["yearly"]=yearly(base); B["2021-23"]=summ(run(end="2023-12-29")); B["2024-26"]=summ(run(start="2024-01-02"))
B["weekly_t_vs_bench"]=weekly_t(base); print("BASE full cold D+gate lag1:",B,flush=True)
print("BENCH EW:",bench(),"2021-23",bench(end="2023-12-29"),"2024-26",bench(start="2024-01-02"))
rc=run(mask_=elig,curve=True); print("RANDOM gated:",{f"cost{c}":summ(rc,ci) for ci,c in enumerate((0.0025,0.005,0.01))},"weekly_t base_vs_random",weekly_t(base,rc))
RES["base"]=B; RES["bench"]=bench()
# ---------- minute tail ----------
frames=[]
for path,src in [(PILOT,"pilot"),(EXP,"random220"),(CT,"coldtop200")]:
 if os.path.exists(path):
  f=pd.read_parquet(path); f["code"]=f.code.str.replace("test_hf_","",regex=False); f["src"]=src
  frames.append(f[["code","date","tail30_ret","tail30_vol_share","day_vol","src"]]); print("MINUTE",src,f.code.nunique(),"stocks",len(f),"rows")
df=pd.concat(frames,ignore_index=True).drop_duplicates(["code","date"]).sort_values(["code","date"])
df["date"]=pd.to_datetime(df["date"]); df["vr"]=np.nan
for code,g in df.groupby("code",sort=False):
 med=g.tail30_vol_share.shift(1).rolling(20,min_periods=15).median()
 df.loc[g.index,"vr"]=g.tail30_vol_share/med
day_i={x:i for i,x in enumerate(days)}; sym_i={s[-6:]:j for j,s in enumerate(syms)}
df["t"]=df.date.dt.strftime("%Y-%m-%d").map(day_i); df["j"]=df.code.map(sym_i)
df=df[df.t.notna()&df.j.notna()&df.vr.notna()&(df.day_vol>0)].copy(); df["t"]=df.t.astype(int); df["j"]=df.j.astype(int)
print(f"MINUTE merged stocks={df.code.nunique()} rows={len(df)} {df.date.min().date()}..{df.date.max().date()}")
known=np.zeros((T,N),bool); lift=np.zeros((T,N),bool); tailret=np.full((T,N),np.nan); vrA=np.full((T,N),np.nan)
known[df.t.values,df.j.values]=True; tailret[df.t.values,df.j.values]=df.tail30_ret.values; vrA[df.t.values,df.j.values]=df.vr.values
lift=known&(tailret>=0.01)&(vrA>1.0); down=known&(tailret<=-0.01)&(vrA>1.0)
s=days.index("2021-01-04"); e=max(i for i,x in enumerate(days) if x<="2026-08-06")
cand=mask.copy(); cand[:s]=False; cand[e+1:]=False
print(f"FUNNEL cold cand-days {s}..{e} ({days[s]}..{days[e]}): {int(cand.sum())}")
print(f"FUNNEL known-minute cand-days: {int((cand&known).sum())} ({(cand&known).sum()/cand.sum():.4f}) stocks={int((cand&known).any(0).sum())}")
print(f"FUNNEL tail-lift cand-days: {int((cand&lift).sum())} known-no-lift: {int((cand&known&~lift).sum())} tail-down: {int((cand&down).sum())} unknown: {int((cand&~known).sum())}")
# gate at entry day (engine opens only if above[entry])
gate_entry=np.zeros((T,N),bool); gate_entry[:-1]=above[1:,None]
print(f"FUNNEL gate-entry cand-days: {int((cand&gate_entry).sum())} lift&gate: {int((cand&lift&gate_entry).sum())} known-no-lift&gate: {int((cand&known&~lift&gate_entry).sum())}")
# ---------- event layer ----------
def event(mask_sig,Hd=10,label=""):
 ts,js=np.where(mask_sig); rows=[]
 for t,j in zip(ts,js):
  en=t+1
  if en>=T or not above[en] or not elig[en,j] or luS[en,j] or not traded[en,j]: continue
  x=en+Hd
  while x<T-1 and (not traded[x,j] or dnS[x,j]): x+=1
  if x>=T: continue
  r=P[x,j]/P[en,j]-1; b=lvl[x]/lvl[en]-1
  rows.append(dict(t=int(t),en=int(en),ex=int(x),j=int(j),code=syms[j][-6:],r=float(r),bench=float(b),excess=float(r-b),
                   tail=float(tailret[t,j]) if known[t,j] else np.nan,vr=float(vrA[t,j]) if known[t,j] else np.nan,
                   amt_en=float(AMT_BS[en,j])))
 ev=pd.DataFrame(rows)
 if len(ev)==0: print(f"EVENT {label} n=0"); return ev,{}
 ev["week"]=[dt.date.fromisoformat(days[t]).isocalendar()[:2] for t in ev.en]
 wk=ev.groupby("week").excess.mean(); wkr=ev.groupby("week").r.mean()
 out=dict(n=len(ev),weeks=int(ev.week.nunique()),stocks=int(ev.code.nunique()),
  mean_r=round(float(ev.r.mean()),4),med_r=round(float(ev.r.median()),4),win=round(float((ev.r>0.005).mean()),3),
  mean_excess=round(float(ev.excess.mean()),4),weekly_t_excess=round(tstat(wk.values),2),
  net05_mean=round(float(ev.r.mean()-0.005),4),
  seg1_excess=round(float(ev[ev.en<days.index("2024-01-02")].excess.mean()),4) if (ev.en<days.index("2024-01-02")).any() else None,
  seg2_excess=round(float(ev[ev.en>=days.index("2024-01-02")].excess.mean()),4) if (ev.en>=days.index("2024-01-02")).any() else None,
  yearly_excess={int(y):round(float(g.excess.mean()),4) for y,g in ev.groupby(ev.en.map(lambda t:int(days[t][:4])))},
  amt_en_med=int(ev.amt_en.median()),amt_en_p10=int(ev.amt_en.quantile(.1)))
 print(f"EVENT {label} H{Hd}: {out}",flush=True); return ev,out
ev_lift,O_lift=event(cand&lift,label="PRIMARY-A cold+tail-lift")
ev_nolift,O_nolift=event(cand&known&~lift,label="cold known-no-lift")
ev_known,O_known=event(cand&known,label="cold known(sample)")
ev_all,O_all=event(cand,label="cold all")
ev_unk,O_unk=event(cand&~known,label="cold unknown")
ev_down,O_down=event(cand&down,label="cold tail-down mirror")
# paired weekly diff lift vs no-lift
def paired(a,b,label):
 wa=a.groupby("week").excess.mean(); wb=b.groupby("week").excess.mean(); k=wa.index.intersection(wb.index)
 diff=(wa[k]-wb[k]).values; print(f"PAIRED-WEEKLY {label}: weeks={len(k)} mean_diff={diff.mean():.4f} t={tstat(diff):.2f}")
 return dict(weeks=int(len(k)),mean_diff=round(float(diff.mean()),4),t=round(tstat(diff),2))
RES["paired_lift_vs_nolift"]=paired(ev_lift,ev_nolift,"lift minus no-lift excess")
RES["event"]={"lift":O_lift,"nolift":O_nolift,"known":O_known,"all":O_all,"unknown":O_unk,"down":O_down}
# variants: thresholds x vr, hold5
var={}
for th in (0.005,0.01,0.015,0.02):
 for vth in (1.0,1.5):
  _,o=event(cand&known&(tailret>=th)&(vrA>vth),label=f"variant tail>={th} vr>{vth}")
  var[f"tail{th}_vr{vth}"]=o
_,var["lift_H5"]=event(cand&lift,Hd=5,label="variant lift H5")
_,var["nolift_H5"]=event(cand&known&~lift,Hd=5,label="variant no-lift H5")
# entry-day tail diagnostic (known only at entry close; approx executable at close auction, NOT primary)
lift_entry=np.zeros_like(lift); lift_entry[:-1]=lift[1:]
_,var["lift_on_entry_day_diag"]=event(cand&lift_entry,label="diag lift on entry day")
RES["variants_event"]=var
# rolling OOS: fixed rule yearly already; grid select prior-3y threshold, test next year (event excess)
grid=[(th,vth) for th in (0.005,0.01,0.015,0.02) for vth in (1.0,1.5)]
# precompute event frames per grid cell cheaply via event() silent-ish (prints ok)
cell_ev={}
for th,vth in grid:
 ev,_=event(cand&known&(tailret>=th)&(vrA>vth),label=f"oos-cell tail{th} vr{vth}"); cell_ev[(th,vth)]=ev
oos={}
for y in (2024,2025,2026):
 tr=[t for t in range(T) if y-3<=int(days[t][:4])<y]; lo,hi=min(tr),max(tr)
 best=None
 for cell,ev in cell_ev.items():
  g=ev[(ev.en>=lo)&(ev.en<=hi)]
  if len(g)>=20 and (best is None or g.excess.mean()>best[1]): best=(cell,float(g.excess.mean()),len(g))
 ev=cell_ev[best[0]]; g=ev[ev.en.map(lambda t:int(days[t][:4]))==y]
 oos[y]=dict(chosen=str(best[0]),train_excess=round(best[1],4),train_n=best[2],test_n=len(g),
             test_excess=round(float(g.excess.mean()),4) if len(g) else None)
 print(f"ROLLING-OOS {y}: {oos[y]}")
RES["rolling_oos"]=oos
# ---------- portfolio layer (cross window end 2026-08-06) ----------
END="2026-08-06"
ports={}
def port(label,mask_,end=END):
 o=run(mask_=mask_,end=end,curve=True,collect=True)
 d_={f"cost{c}":summ(o,ci) for ci,c in enumerate((0.0025,0.005,0.01))}
 d_["yearly"]=yearly(o); d_["2021-23"]=summ(run(mask_=mask_,end="2023-12-29")); d_["2024-26"]=summ(run(mask_=mask_,start="2024-01-02",end=end))
 d_["weekly_t_vs_bench"]=weekly_t(o); ports[label]=(o,d_); print(f"PORT {label} (end {end}): {d_}",flush=True); return o,d_
o_samp,_=port("sample-cold known-only",mask&known)
o_follow,_=port("PRIMARY-A follow cold+lift",mask&lift)
o_excl,_=port("PRIMARY-B exclude-lift known-only",mask&known&~lift)
o_full_excl,_=port("full-pool exclude-known-lift (unknown kept)",mask&~lift)
o_base_win,_=port("full cold base same window",mask)
print("WEEKLY-T follow vs sample-cold:",weekly_t(o_follow,o_samp))
print("WEEKLY-T exclude vs sample-cold:",weekly_t(o_excl,o_samp))
print("WEEKLY-T full-excl vs base-window:",weekly_t(o_full_excl,o_base_win))
print("BENCH window:",bench(end=END))
RES["ports"]={k:v[1] for k,v in ports.items()}
RES["weekly_t"]={"follow_vs_sample":weekly_t(o_follow,o_samp),"excl_vs_sample":weekly_t(o_excl,o_samp),
                 "full_excl_vs_basewin":weekly_t(o_full_excl,o_base_win)}
# breakeven + concentration for full-excl and follow
for label,mask_ in [("follow",mask&lift),("full_excl",mask&~lift),("excl_known",mask&known&~lift)]:
 costs=tuple(round(0.001*i,4) for i in range(0,31)); o=run(mask_=mask_,end=END,costs=costs)
 meds=np.array([np.median(o["fin"][:,i]) for i in range(len(costs))]); be=None
 for i in range(len(costs)-1):
  if (meds[i]-1)*(meds[i+1]-1)<=0 and meds[i]!=meds[i+1]:
   be=round(float(costs[i]+(1-meds[i])*(costs[i+1]-costs[i])/(meds[i+1]-meds[i])),4); break
 print(f"BREAKEVEN {label}: med=1 at roundtrip cost {be} scan0/0.5/1/1.5/2%={[round(float(meds[i]),3) for i in (0,5,10,15,20)]}")
 RES.setdefault("breakeven",{})[label]=be
for label,o in [("follow",o_follow),("full_excl",o_full_excl)]:
 cur=np.median(o["curves"][:,:,1],axis=0); dd=np.array(days[o["s"]:o["e"]+1]); months=sorted(set(x[:7] for x in dd))
 lm={}; prev=1.
 for mo in months:
  idx=np.where([x[:7]==mo for x in dd])[0]; lm[mo]=float(np.log(cur[idx[-1]]/prev)); prev=cur[idx[-1]]
 tot=sum(lm.values()); top3=sorted(lm.items(),key=lambda kv:-kv[1])[:3]
 print(f"CONCENTRATION {label}: total_log={tot:.4f} top3={[(m,round(v,4)) for m,v in top3]} share={sum(v for _,v in top3)/tot if tot!=0 else float('nan'):.4f} terminal_wo_top3={np.exp(tot-sum(v for _,v in top3)):.3f} worst_month={min(lm.items(),key=lambda kv:kv[1])}")
# capacity from event entry turnover: ticket=account/8 vs 1% amt
for label,ev in [("lift",ev_lift),("nolift",ev_nolift)]:
 print(f"CAPACITY {label}: amt_med={int(ev.amt_en.median())} amt_p10={int(ev.amt_en.quantile(.1))} "+
       " ".join(f"acct{int(a/10000)}w_over1pct={float((a/8>0.01*ev.amt_en).mean()):.4f}" for a in (100000,500000,2000000)))
# best/worst follow trades seed0
tr=pd.DataFrame(o_follow["trades"])
if len(tr):
 tr["code"]=[syms[i][-6:] for i in tr.i]; tr["name"]=[name_of.get(syms[i].replace("sh","").replace("sz",""),"") if False else name_of.get(syms[i][-6:],"") for i in tr.i]
 tr["entry"]=[days[t] for t in tr.ent]; tr["exit"]=[days[t] for t in tr.ex]; tr["r_net05"]=tr.r-0.005
 print("FOLLOW seed0 best10:\n",tr.nlargest(10,"r")[["code","name","entry","exit","r_net05"]].to_string(index=False))
 print("FOLLOW seed0 worst10:\n",tr.nsmallest(10,"r")[["code","name","entry","exit","r_net05"]].to_string(index=False))
 tr.to_csv(os.path.join(HERE,"trades_follow_seed0.csv"),index=False)
ev_lift.to_csv(os.path.join(HERE,"events_lift.csv"),index=False)
ev_nolift.to_csv(os.path.join(HERE,"events_nolift.csv"),index=False)
print("TRIALS: primary 2 (follow/exclude) + controls 5 + event groups 6 + threshold grid 8 + H5 2 + entry-day diag 1 + mirror 1 + portfolio 5 + breakeven 3 = 33 cells this item; inherited: cold rule from ~15000-set screen (62), tail rule from item14 ~80 cells. Bonferroni |t| for 33 ~3.17")
json.dump(RES,open(os.path.join(HERE,"results.json"),"w"),indent=1,default=str)
print("DONE results.json written")
