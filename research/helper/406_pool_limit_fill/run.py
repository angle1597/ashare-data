#!/usr/bin/env python3
"""Item 406: cold-pool limit-up unfillable share + exclusion bias. Headline executable T+1: signal s mask+gate[s], buy s+1 open excl open-limit approx (O>=1.095*prev close, tick unverified), hold10 close defer, 8 slots seeds0..29 costs .25/.5/1%. Legacy pool (mask[t-1]+elig[t]+gate[t], sealed luS=R>=9.5%&close@high) for comparability w/ 373/348 misalignment warning. Fictional-include arms = bias bound, NOT attainable. Universe main incl delisted PIT isST. Paper only."""
import hashlib, os, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=[f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz",f"{W}/turn_aligned_v2.npz"]
for f in FILES: print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}",flush=True)
d=np.load(FILES[0],allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(FILES[1],allow_pickle=True); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); AMT_BS=bs["amt"].astype(float)
tu=np.load(FILES[2],allow_pickle=True); assert list(tu["days"])==days and list(tu["syms"])==syms
TURN=tu["turn"].astype(float)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999)
dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
 cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
# real CNY amount (bs amt); 20d mean ending signal day, NaN-safe approx (0-fill)
amt20_bs=rsum(np.where(np.isfinite(AMT_BS),AMT_BS,0.0),20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1
nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
 P=np.full_like(x,np.nan)
 for t in range(T):
  idx=np.where(el[t])[0]
  if len(idx)<300: continue
  o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
 return P
pr20,pamt,poff=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(pr20>0.6)&(pamt<=0.2)&(poff<=0.2)
cap_ok=np.isfinite(AMT_BS)&(AMT_BS>0)&np.isfinite(TURN)&(TURN>0)
FCAP=np.where(cap_ok,AMT_BS/(TURN/100.0),np.nan)
cap_pct=pct(np.log(np.where(cap_ok,FCAP,np.nan)),elig&cap_ok)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
S=days.index(next(x for x in days if x>="2021-01-04"))
E=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW entry {days[S]}..{days[E]} ({E-S+1} trading days) gate_open_signal_days={int(above[S-1:E-1].sum())}/{E-S} gate_open_entry_days_legacy={int(above[S:E].sum())}/{E-S}")
print(f"FUNNEL main={int(main.sum())}/{N} elig_stockdays_window={int(elig[S:E].sum())} cold_mask_stockdays_window={int(mask[S:E].sum())} isST_stockdays_main_window={int((ISST[S:E]&main).sum())}")
# open-limit approx on entry day e vs prior close (tick rounding 未核实)
open_lu=np.zeros_like(traded); open_lu[1:]=traded[1:]&np.isfinite(O[1:])&(O[1:]>=Cf[:-1]*1.095)
touch_lu=np.zeros_like(traded); touch_lu[1:]=traded[1:]&(Hf[1:]>=Cf[:-1]*1.095)

def cand_list(e,mode,lo=-1,hi=2):
 """mode exec_open: signal s=e-1 mask+gate[s], buy e open, excl open_lu/not traded.
    exec_open_incl: fictional fill at open even if open_lu.
    legacy_close: mask[e-1]+gate[e]+elig[e], buy e close, excl sealed luS.
    legacy_close_incl: fictional fill at close even if sealed.
    rand_open: elig[s] random pool, buy e open excl open_lu."""
 s=e-1
 if mode in ("exec_open","exec_open_incl"):
  if not above[s]: return np.array([],dtype=int)
  idx=np.where(mask[s]&traded[e]&np.isfinite(O[e])&(O[e]>0))[0]
  if mode=="exec_open": idx=np.array([i for i in idx if not open_lu[e,i]],dtype=int)
 elif mode in ("legacy_close","legacy_close_incl"):
  if not above[e]: return np.array([],dtype=int)
  idx=np.where(mask[s]&traded[e]&elig[e])[0]
  if mode=="legacy_close": idx=np.array([i for i in idx if not luS[e,i]],dtype=int)
 elif mode=="rand_open":
  if not above[s]: return np.array([],dtype=int)
  idx=np.where(elig[s]&traded[e]&np.isfinite(O[e])&(O[e]>0)&~open_lu[e])[0]
 else: raise ValueError(mode)
 if not (lo==-1 and hi==2):
  idx=np.array([i for i in idx if np.isfinite(cap_pct[s,i]) and lo<cap_pct[s,i]<=hi],dtype=int)
 return idx

def run(mode="exec_open",lo=-1,hi=2,K=8,Hd=10,costs=(0.0025,0.005,0.01),nsim=30,start=S,end=E):
 cold={t:cand_list(t,mode,lo,hi) for t in range(start,end)}
 nc=len(costs); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim)
 curves=[]; occ=np.zeros((nsim,end-start+1))
 for k in range(nsim):
  rngc=np.random.default_rng(k)
  cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; ratio=[1.0]*K
  eq=np.zeros((end-start+1,nc)); tl=0
  for t in range(start,end+1):
   for j in range(K):
    i=hold[j]
    if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
     r=P[t,i]/P[ent[j],i]*ratio[j]-1
     cap[j]*=(1+r-np.array(costs)); hold[j]=-1; tl+=1
   if t<end and len(cold.get(t,[])):
    free=[j for j in range(K) if hold[j]<0]
    if free:
     held=set(h for h in hold if h>=0)
     cl=[int(i) for i in cold[t] if i not in held]
     if cl:
      pick=list(rngc.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
      for j,i in zip(free,pick):
       hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
       ratio[j]=(Cf[t,i]/O[t,i]) if mode.endswith("open") or mode=="exec_open_incl" else 1.0
   vv=cap.copy()
   for j in range(K):
    if hold[j]>=0: vv[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]*ratio[j]
   eq[t-start]=vv.sum(0); occ[k,t-start]=sum(1 for h in hold if h>=0)
  fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=tl
  curves.append(eq)
 return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ)

def summ(o,ci):
 f=o["fin"][:,ci]
 return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
         f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")
def print_full(tag,o):
 for ci,c in enumerate(["0.25%","0.5%","1%"]):
  print(f"FULL {tag} cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f}",flush=True)
dd=np.array(days[S:E+1])
def yearly(tag,o):
 cur=o['curves'][:,:,1]; yr={}
 for y in range(2021,2027):
  idx=np.where([x[:4]==str(y) for x in dd])[0]
  i0=max(idx[0]-1,0); rr=cur[:,idx[-1]]/cur[:,i0]-1 if y>2021 else cur[:,idx[-1]]-1
  yr[y]=(round(float(np.median(rr)),3),round(float(np.percentile(rr,10)),3))
 print(f"YEARLY {tag} 0.5% med/p10: {yr}")
def weekly(o,ci=1):
 cur=o['curves'][:,:,ci]; out={}
 lr=np.diff(np.log(np.maximum(cur,1e-12)),axis=1)
 for i,x in enumerate(dd[1:]):
  key=dt.date.fromisoformat(x).isocalendar()[:2]; out[key]=out.get(key,0)+lr[:,i]
 return np.array([out[k] for k in sorted(out)])
wk={}
for i,x in enumerate(dd[1:]):
 key=dt.date.fromisoformat(x).isocalendar()[:2]; wk[key]=wk.get(key,0)+mret[S+1+i]
br=np.array([wk[k] for k in sorted(wk)])
def weekly_line(tag,o,base_o=None,rand_o=None):
 w=weekly(o); t1,p1=stats.ttest_1samp(w.mean(1)-br,0)
 line=f"WEEKLY {tag} vs EQW: n={len(br)} mean_diff={np.mean(w.mean(1)-br):.5f} t={t1:.2f} p={p1:.4f}"
 if base_o is not None:
  wb=weekly(base_o); t2,p2=stats.ttest_1samp(w.mean(1)-wb.mean(1),0)
  line+=f" | vs base: mean_diff={np.mean(w.mean(1)-wb.mean(1)):.5f} t={t2:.2f} p={p2:.4f}"
 if rand_o is not None:
  wr=weekly(rand_o); t3,p3=stats.ttest_1samp(w.mean(1)-wr.mean(1),0)
  line+=f" | vs RAND: mean_diff={np.mean(w.mean(1)-wr.mean(1)):.5f} t={t3:.2f} p={p3:.4f}"
 print(line)
def bench():
 lv=np.cumprod(1+mret[S+1:E+1]); pk=np.maximum.accumulate(lv)
 print(f"BENCH main-board EQW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
def exit_day(e,i):
 ex=e+10
 while ex<E and not (traded[ex,i] and not dnS[ex,i]): ex+=1
 return ex

# ---- 406 specific ----
# Legacy pool: entry t, mask[t-1]&elig[t]&traded[t]&gate[t]; sealed luS[t] = unfillable at close
rows=[]
for e in range(S,E):
 if not above[e]: continue
 s=e-1
 for i in np.where(mask[s]&traded[e]&elig[e])[0]:
  ex=exit_day(e,i); cp=cap_pct[s,i]; q=min(int(cp*5)+1,5) if np.isfinite(cp) else 0
  rows.append(dict(e=e,i=int(i),q=q,sealed=bool(luS[e,i]),open_lu=bool(open_lu[e,i]),
    touch=bool(touch_lu[e,i]),year=int(days[e][:4]),
    gross_close=P[ex,i]/P[e,i]-1,ex=ex,amt_entry=AMT_BS[e,i],amt20=amt20_bs[s,i],fcap=FCAP[s,i]))
lg=pd.DataFrame(rows); lg["net_close"]=lg["gross_close"]-0.005
print(f"LEGACY_POOL n={len(lg)} sealed_lu_n={int(lg.sealed.sum())} sealed_share={lg.sealed.mean():.4f} "
      f"open_lu_n={int(lg.open_lu.sum())} open_lu_share={lg.open_lu.mean():.4f} touch_n={int(lg.touch.sum())} touch_share={lg.touch.mean():.4f}")
for y,g in lg.groupby("year"):
 print(f"LEGACY_YEAR {int(y)} n={len(g)} sealed_share={g.sealed.mean():.4f} open_lu_share={g.open_lu.mean():.4f}")
for q in range(1,6):
 g=lg[lg.q==q]
 if len(g): print(f"LEGACY_Q Q{q} n={len(g)} sealed_share={g.sealed.mean():.4f} open_lu_share={g.open_lu.mean():.4f}")
for lab,g in (("sealed",lg[lg.sealed]),("fillable",lg[~lg.sealed]),("all",lg)):
 ts,pv=stats.ttest_1samp(g["net_close"],0) if len(g)>1 else (np.nan,np.nan)
 print(f"LEGACY_RET {lab} n={len(g)} mean_net_close10={g.net_close.mean():.4f} med={g.net_close.median():.4f} "
       f"win={(g.net_close>0).mean():.3f} p10={g.net_close.quantile(.1):.4f} p90={g.net_close.quantile(.9):.4f} t_vs0={ts:.2f} p={pv:.4f}")
a,b=lg[lg.sealed]["net_close"],lg[~lg.sealed]["net_close"]
ts,pv=stats.ttest_ind(a,b,equal_var=False)
print(f"LEGACY_BIAS sealed_minus_fillable_mean={a.mean()-b.mean():.4f} welch_t={ts:.2f} p={pv:.4f} "
      f"exclusion_bias_all_minus_fillable={lg.net_close.mean()-b.mean():.4f} "
      f"identity_share_x_diff={lg.sealed.mean()*(a.mean()-b.mean()):.4f}")
for seg,cond in (("2021-23",lg.year<=2023),("2024-26",lg.year>=2024)):
 g=lg[cond]; aa,bb=g[g.sealed]["net_close"],g[~g.sealed]["net_close"]
 print(f"LEGACY_SEG {seg} n={len(g)} sealed_share={g.sealed.mean():.4f} sealed_mean={aa.mean():.4f} "
       f"fillable_mean={bb.mean():.4f} exclusion_bias={g.net_close.mean()-bb.mean():.4f}")
# Executable pool: signal s mask+gate[s]; entry e=s+1 categories
rows=[]
for e in range(S,E):
 s=e-1
 if not above[s]: continue
 for i in np.where(mask[s])[0]:
  ex=exit_day(e,i); cp=cap_pct[s,i]; q=min(int(cp*5)+1,5) if np.isfinite(cp) else 0
  cat=("not_traded" if not traded[e,i] else "open_lu" if open_lu[e,i] else
       "sealed_close_not_open" if luS[e,i] else "touch_not_sealed" if touch_lu[e,i] else "fillable_open")
  # next-day chase for unfillable: buy e+1 open if traded & not open_lu, hold to e+1+10
  chase=np.nan
  if e+1<E and traded[e+1,i] and not open_lu[e+1,i] and np.isfinite(O[e+1,i]) and O[e+1,i]>0:
   ex2=exit_day(e+1,i); chase=P[ex2,i]/P[e+1,i]*(Cf[e+1,i]/O[e+1,i])-1-0.005
  rows.append(dict(e=e,i=int(i),q=q,cat=cat,year=int(days[e][:4]),sealed=bool(luS[e,i]),
    gross_open=(P[ex,i]/P[e,i]*(Cf[e,i]/O[e,i])-1) if traded[e,i] and np.isfinite(O[e,i]) and O[e,i]>0 else np.nan,
    gross_close=P[ex,i]/P[e,i]-1 if traded[e,i] else np.nan,ex=ex,chase_net=chase,
    gap=(O[e,i]/Cf[s,i]-1) if np.isfinite(O[e,i]) else np.nan,amt20=amt20_bs[s,i],fcap=FCAP[s,i]))
exd=pd.DataFrame(rows); exd["net_open"]=exd["gross_open"]-0.005; exd["net_close"]=exd["gross_close"]-0.005
print(f"EXEC_POOL n={len(exd)} (signal mask+gate[s], entry s+1)")
for cat,g in exd.groupby("cat"):
 print(f"EXEC_CAT {cat} n={len(g)} share={len(g)/len(exd):.4f} mean_net_open_hyp={g.net_open.mean():.4f} "
       f"mean_net_close_hyp={g.net_close.mean():.4f} med_gap={g.gap.median():.4f} chase_next_open_n={int(g.chase_net.notna().sum())} "
       f"chase_mean_net={g.chase_net.mean():.4f} chase_med={g.chase_net.median():.4f}")
unf=exd[exd.cat.isin(["open_lu","not_traded"])]
fill=exd[~exd.cat.isin(["open_lu","not_traded"])]
print(f"EXEC_UNFILLABLE n={len(unf)} share={len(unf)/len(exd):.4f} sealed_close_share_all={exd.sealed.mean():.4f}")
for lab,g in (("open_lu",exd[exd.cat=="open_lu"]),("fillable_open_all",fill),("sealed_close",exd[exd.sealed]),("not_sealed",exd[~exd.sealed])):
 gg=g["net_close"].dropna(); ts,pv=stats.ttest_1samp(gg,0) if len(gg)>1 else (np.nan,np.nan)
 print(f"EXEC_RET_CLOSEHYP {lab} n={len(gg)} mean_net={gg.mean():.4f} med={gg.median():.4f} win={(gg>0).mean():.3f} t_vs0={ts:.2f} p={pv:.4f}")
aa=exd[exd.cat=="open_lu"]["net_close"].dropna(); bb=fill["net_close"].dropna()
ts,pv=stats.ttest_ind(aa,bb,equal_var=False)
print(f"EXEC_BIAS openlu_minus_fillable_closehyp_mean={aa.mean()-bb.mean():.4f} welch_t={ts:.2f} p={pv:.4f} "
      f"exclusion_bias_alltraded_minus_fillable={exd.net_close.mean()-bb.mean():.4f}")
for y,g in exd.groupby("year"):
 print(f"EXEC_YEAR {int(y)} n={len(g)} open_lu_share={(g.cat=='open_lu').mean():.4f} "
       f"sealed_share={g.sealed.mean():.4f} not_traded_share={(g.cat=='not_traded').mean():.4f}")
for q in range(1,6):
 g=exd[exd.q==q]
 if len(g): print(f"EXEC_Q Q{q} n={len(g)} open_lu_share={(g.cat=='open_lu').mean():.4f} sealed_share={g.sealed.mean():.4f}")
# Portfolio bias: fictional-include vs exclude, paired seeds
ARMS=[("exec_open_excl","exec_open"),("exec_open_incl_fict","exec_open_incl"),
      ("legacy_close_excl","legacy_close"),("legacy_close_incl_fict","legacy_close_incl"),
      ("RAND_OPEN","rand_open")]
res={}
for tag,mode in ARMS:
 o=run(mode); res[tag]=o; print_full(tag,o)
for pair in (("exec_open_incl_fict","exec_open_excl"),("legacy_close_incl_fict","legacy_close_excl")):
 for ci,c in enumerate(["0.25%","0.5%","1%"]):
  dlt=res[pair[0]]["fin"][:,ci]-res[pair[1]]["fin"][:,ci]
  ratio=res[pair[0]]["fin"][:,ci]/res[pair[1]]["fin"][:,ci]
  print(f"PORTFOLIO_BIAS {pair[0]}_minus_{pair[1]} cost={c} delta_med={np.median(dlt):.3f} "
        f"delta_p10={np.percentile(dlt,10):.3f} delta_p90={np.percentile(dlt,90):.3f} ratio_med={np.median(ratio):.3f} "
        f"share_seeds_incl_higher={(dlt>0).mean():.3f}")
for tag,_ in ARMS: yearly(tag,res[tag])
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
 s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
 for tag,mode in ARMS[:4]:
  o=run(mode,start=s0,end=e0)
  print(f"SEGMENT {seg} {tag} standalone: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(["0.25%","0.5%","1%"]))+f" occ_mean={o['occ'].mean():.2f}",flush=True)
for a,b in (("2021-01-04","2022-12-30"),("2022-01-04","2023-12-29"),("2023-01-03","2024-12-31"),
            ("2024-01-02","2025-12-31"),("2025-01-02","2026-11-30")):
 s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
 for tag,mode in ARMS[:2]:
  o=run(mode,start=s0,end=e0)
  print(f"ROLL2Y {days[s0]}..{days[e0]} {tag} 0.5%: {summ(o,1)} occ_mean={o['occ'].mean():.2f}",flush=True)
for tag,_ in ARMS:
 weekly_line(tag,res[tag],base_o=None if tag=="exec_open_excl" else res["exec_open_excl"],
             rand_o=res["RAND_OPEN"] if tag!="RAND_OPEN" else None)
bench()
def show(row,lab,df_kind):
 e,i=int(row.e),int(row.i)
 extra=f"cat={row["cat"]}" if df_kind=="exec" else f"sealed={row.sealed}"
 print(f"{lab} entry={days[e]} sym={syms[i]} Q{int(row.q)} {extra} exit={days[int(row.ex)]} "
       f"net_close_hyp={row.net_close:.4f} amt20_bs={row.amt20:.3g} fcap_proxy={row.fcap:.3g}")
print("BEST10 sealed legacy dedup (hypothetical close fill, NOT attainable):")
for _,r in lg[lg.sealed].sort_values("net_close",ascending=False).drop_duplicates("i").head(10).iterrows(): show(r,"BESTSEALED","legacy")
print("WORST10 sealed legacy dedup (hypothetical):")
for _,r in lg[lg.sealed].sort_values("net_close").drop_duplicates("i").head(10).iterrows(): show(r,"WORSTSEALED","legacy")
print("BEST10 open_lu exec dedup (hypothetical close fill):")
for _,r in exd[exd.cat=="open_lu"].sort_values("net_close",ascending=False).drop_duplicates("i").head(10).iterrows(): show(r,"BESTOPENLU","exec")
print(f"TRIALS 5 portfolio arms x 3 costs = 15 cells + event pools (legacy/exec) descriptive, no search. "
      f"Elapsed {time.time()-t0:.0f}s. HEADLINE exec_open_excl T+1 (signal s, buy s+1 open excl open-limit); "
      f"incl_fict arms are fictional-fill bias bounds, NOT attainable; legacy arms contain 348 same-day misalignment. "
      f"Sealed luS=R>=9.5% & close at high (approx, tick/queue 未核实); open_lu=O>=1.095*prev close approx; "
      f"intraday queue fill probability 未核实 (no tick/order data); event/weekly t overlap optimistic; paper only.")
