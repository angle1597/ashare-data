#!/usr/bin/env python3
"""Item 405 incremental vs 373: EXECUTABLE T+1 calibre + capacity/participation. 373 legacy (same-day misalignment, gate/elig[t]+buy close t) cited only; headline here: signal s close decision mask+gate[s]+cap-quintile[s] (proxy amt/(turn/100), official cap unverified), buy s+1 open excl open-limit approx, hold 10d close sell defer sealed-down/susp, 8 slots, seeds0..29, costs .25/.5/1%. Capacity: slot=NAV/8 vs amt20_bs (daily_bs CNY 20d mean) participation shares for NAV 0.1/1/10/100M. Universe main-board incl delisted, PIT isST, listed>=120, price>=3, no |R|>25% 60d. Paper only."""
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

# ---- 405 specific ----
ARMS=[("base_all",-1,2,8),("Q1_le20",-1,0.2,8),("Q2_20_40",0.2,0.4,8),("Q3_40_60",0.4,0.6,8),
      ("Q4_60_80",0.6,0.8,8),("Q5_gt80",0.8,2,8),("V3_Q1Q2_le40",-1,0.4,8)]
# candidate funnel + capacity (executable fillable)
rows=[]
for e in range(S,E):
 for i in cand_list(e,"exec_open"):
  s=e-1; cp=cap_pct[s,i]; q=min(int(cp*5)+1,5) if np.isfinite(cp) else 0
  ex=exit_day(e,i)
  rows.append(dict(e=e,s=s,i=int(i),q=q,cp=cp,fcap=FCAP[s,i],amt20=amt20_bs[s,i],
    amt_entry=AMT_BS[e,i],amt_exit=AMT_BS[ex,i],turn=TURN[s,i],
    gross=P[ex,i]/P[e,i]*(Cf[e,i]/O[e,i])-1,ex=ex,year=int(days[e][:4])))
ev=pd.DataFrame(rows); ev["net"]=ev["gross"]-0.005
print(f"CAND exec_open fillable total={len(ev)} cap_missing={int((ev.q==0).sum())}")
for q in range(1,6):
 g=ev[ev.q==q]
 print(f"CAND Q{q} n={len(g)} share={len(g)/max(len(ev),1):.4f} fcap_proxy_med={g.fcap.median():.3g} "
       f"amt20_bs_med={g.amt20.median():.3g} amt20_p10={g.amt20.quantile(.1):.3g} amt20_p90={g.amt20.quantile(.9):.3g} "
       f"amt_entry_med={g.amt_entry.median():.3g} turn_med={g.turn.median():.3f}")
g=ev
print(f"CAND base amt20_bs_med={g.amt20.median():.3g} p10={g.amt20.quantile(.1):.3g} fcap_med={g.fcap.median():.3g}")
# capacity: slot=NAV/8, participation vs amt20_bs (signal) and entry-day amt
for nav in (100_000,1_000_000,10_000_000,100_000_000):
 slot=nav/8
 for q in range(0,6):
  gg=ev if q==0 else ev[ev.q==q]
  if len(gg)==0: continue
  part=slot/gg.amt20; parte=slot/gg.amt_entry; pf=slot/gg.fcap
  print(f"CAPACITY NAV={nav} slot={slot:.0f} {'base' if q==0 else 'Q'+str(q)} n={len(gg)} "
        f"part_amt20_med={part.median():.4f} p90={part.quantile(.9):.4f} share_gt1pct={(part>0.01).mean():.4f} "
        f"share_gt5pct={(part>0.05).mean():.4f} share_gt10pct={(part>0.10).mean():.4f} share_gt20pct={(part>0.20).mean():.4f} "
        f"part_entry_med={parte.median():.4f} share_entry_gt10pct={(parte>0.10).mean():.4f} "
        f"slot_over_fcap_med={pf.median():.5f} p90={pf.quantile(.9):.5f}")
# max NAV for participation caps at median / p10 amt20 (slot=NAV/8)
for q in range(0,6):
 gg=ev if q==0 else ev[ev.q==q]
 if len(gg)==0: continue
 for capr in (0.05,0.10):
  print(f"CAPACITY_MAXNAV {'base' if q==0 else 'Q'+str(q)} part_cap={capr} "
        f"NAV_at_med_amt20={8*capr*gg.amt20.median():.3g} NAV_at_p10_amt20={8*capr*gg.amt20.quantile(.1):.3g}")
# exit-side liquidity (ex post, for warning only)
for q in range(0,6):
 gg=ev if q==0 else ev[ev.q==q]
 if len(gg):
  print(f"EXITLIQ {'base' if q==0 else 'Q'+str(q)} amt_exit_med={gg.amt_exit.median():.3g} "
        f"amt_exit_p10={gg.amt_exit.quantile(.1):.3g} defer_days_med={(gg.ex-gg.e-10).median():.1f} "
        f"share_deferred={((gg.ex-gg.e)>10).mean():.4f}")

res={}
for tag,lo,hi,K in ARMS:
 o=run("exec_open",lo,hi,K); res[tag]=o; print_full(tag,o)
o=run("rand_open"); res["RAND_OPEN"]=o; print_full("RAND_OPEN",o)
# legacy reference arm only to quantify misalignment delta (cite 373, not headline)
o=run("legacy_close"); res["LEGACY_base_ref"]=o; print_full("LEGACY_base_ref",o)
for tag in [a[0] for a in ARMS]+["RAND_OPEN","LEGACY_base_ref"]: yearly(tag,res[tag])
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
 s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
 for tag,lo,hi,K in ARMS:
  o=run("exec_open",lo,hi,K,start=s0,end=e0)
  print(f"SEGMENT {seg} {tag} standalone exec_open: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(["0.25%","0.5%","1%"]))+f" occ_mean={o['occ'].mean():.2f}",flush=True)
for a,b in (("2021-01-04","2022-12-30"),("2022-01-04","2023-12-29"),("2023-01-03","2024-12-31"),
            ("2024-01-02","2025-12-31"),("2025-01-02","2026-11-30")):
 s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
 for tag,lo,hi,K in (ARMS[0],ARMS[1],ARMS[2],ARMS[6]):
  o=run("exec_open",lo,hi,K,start=s0,end=e0)
  print(f"ROLL2Y {days[s0]}..{days[e0]} {tag} 0.5%: {summ(o,1)} occ_mean={o['occ'].mean():.2f}",flush=True)
for tag in [a[0] for a in ARMS]+["RAND_OPEN","LEGACY_base_ref"]:
 weekly_line(tag,res[tag],base_o=None if tag=="base_all" else res["base_all"],
             rand_o=res["RAND_OPEN"] if tag not in ("RAND_OPEN",) else None)
bench()
for q in range(1,6):
 g=ev[ev.q==q]["net"]
 if len(g)==0: print(f"EVENT Q{q} n=0"); continue
 ts,pv=stats.ttest_1samp(g,0)
 print(f"EVENT Q{q} n={len(g)} mean_net={g.mean():.4f} med={g.median():.4f} win={(g>0).mean():.3f} "
       f"p10={g.quantile(.1):.4f} p90={g.quantile(.9):.4f} t_vs0={ts:.2f} p={pv:.4f} "
       f"seg21_23_mean={ev[(ev.q==q)&(ev.year<=2023)]['net'].mean():.4f} n21_23={int(((ev.q==q)&(ev.year<=2023)).sum())} "
       f"seg24_26_mean={ev[(ev.q==q)&(ev.year>=2024)]['net'].mean():.4f} n24_26={int(((ev.q==q)&(ev.year>=2024)).sum())}")
def show(row,lab):
 e,i=int(row.e),int(row.i)
 print(f"{lab} entry={days[e]} sym={syms[i]} Q{int(row.q)} cap_pct={row.cp:.3f} fcap_proxy={row.fcap:.3g} "
       f"amt20_bs={row.amt20:.3g} open={O[e,i]:.2f} exit={days[int(row.ex)]} gross={row.gross:.4f} net05={row.net:.4f} "
       f"pr20={pr20[e-1,i]:.3f} pamt20={pamt[e-1,i]:.3f} poff60={poff[e-1,i]:.3f}")
print("BEST10 dedup-by-symbol exec_open:")
for _,r in ev.sort_values("net",ascending=False).drop_duplicates("i").head(10).iterrows(): show(r,"BESTD")
print("WORST10 dedup-by-symbol exec_open:")
for _,r in ev.sort_values("net").drop_duplicates("i").head(10).iterrows(): show(r,"WORSTD")
print(f"TRIALS 7 exec arms (base+Q1-5+V3) + RAND_OPEN + LEGACY ref = 9 portfolio arms x 3 costs = 27 cells "
      f"+ capacity 4 NAV x 6 groups (descriptive, no search) + event 5 quintiles. Elapsed {time.time()-t0:.0f}s. "
      f"HEADLINE exec_open T+1: signal s close decision (mask+gate[s]+cap quintile[s]), buy s+1 open excl open-limit approx, "
      f"hold 10d close sell defer dn/susp, 8 slots. LEGACY arm = 373 same-day misalignment, reference only. "
      f"Float-cap proxy amt/(turn/100) signal-day PIT, official cap 未核实; amt20_bs=daily_bs amt CNY 20d mean; "
      f"participation=slot/amt20, impact cost 未核实 (no fill data); open-limit threshold 1.095 tick rounding 未核实; "
      f"weekly/event t overlap optimistic; paper only.")
