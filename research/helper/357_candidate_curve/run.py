#!/usr/bin/env python3
"""Item 357: 62 candidate-count curve over time; scarce intervals & cash drag.

MANIFEST (frozen before run):
- 62 baseline as in 341: G1 r20 pct>0.6, G2 amt20 pct<=0.2, G3 off60 pct<=0.2
  (signal t-1), G4 entry-day main-board EW level>20d MA. Universe main board
  incl delisted, PIT isST excluded daily, listed>=120d, close>=3, no |R|>25%
  prior 60d. t close buy (eligible/traded/not sealed limit-up), hold 10d,
  exit close (sealed limit-down/suspension defer), 8 slots, seeds 0..29,
  costs 0.25/0.5/1% round trip, window 2021-01-04..2026-11-30.
  Data cache_full5_v2.npz + bs_aligned_v2.npz, SHA256 printed.
- Monthly (calendar month of trading days in window; 2021-01 from 01-04):
  cand_open = mean #cand62 on G4-open entry days (0 if none; NaN if no open
  day), cand_all = mean over all entry days in month (G4-closed counts 0),
  gate_share = open/entry days, occ = mean occupied slots (30 seeds, after
  entry), occ_rate=occ/8, cash_w = mean daily cash capital / marked equity
  (0.5% cost leg), port_ret = median-seed monthly equity return (0.5%),
  ew_ret = main-board EW monthly return. Entry days = t in [S,E).
- SCARCE definition (pre-stated, not tuned): month is candidate-scarce if
  cand_open < 2.0 OR occ < 4.0 slots. Consecutive scarce months merged into
  intervals. Occupancy bands for return comparison (pre-stated): empty/low
  occ<2, low 2<=occ<4, mid 4<=occ<6, full occ>=6. Compare monthly port_ret
  (mean/median/win) vs ew_ret and excess, scarce vs non-scarce, by band.
  Monthly n=71, bands descriptive only, no significance claim (overlapping
  10d holds, occupancy endogenous to gate/market).
- Trial count: 1 rule, 1 scarce definition, 4 bands; no parameter search.
- Paper only, no orders. Close-fill slippage unverified.
"""
import os, hashlib, datetime as dt, time
from collections import defaultdict
import numpy as np, pandas as pd
from scipy import stats
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}",flush=True)
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
print(f"DATA v2 T={T} N={N} days {days[0]}..{days[-1]}")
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
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
pr,pa,po=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
G=[elig&(pr>0.6),elig&(pa<=0.2),elig&(po<=0.2)]
mask=G[0]&G[1]&G[2]
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
S=days.index(next(x for x in days if x>="2021-01-04"))
E=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) above={int(above[S:E].sum())} below={int((~above[S:E]).sum())}")
for i,nm in enumerate(["G1_r20>0.6","G2_amt20<=0.2","G3_off60<=0.2"]):
    base=elig[S-1:E-1].sum(); pas=G[i][S-1:E-1].sum()
    print(f"FUNNEL {nm}: pass={int(pas)}/{int(base)} share={pas/base:.4f} per_day={pas/(E-S-1):.1f}")
exec_t=traded&~luS&elig
cand62=[None]*T; cand_n=np.zeros(T)
for t in range(S,E):
    idx=np.where(mask[t-1]&exec_t[t])[0]
    cand_n[t]=len(idx)
    if len(idx): cand62[t]=idx
print(f"FUNNEL cand62_above={int(sum(cand_n[t] for t in range(S,E) if above[t]))} cand62_alldays={int(cand_n[S:E].sum())} "
      f"cand_per_open_day={np.mean([cand_n[t] for t in range(S,E) if above[t]]):.3f} cand_per_all_day={cand_n[S:E].mean():.3f} "
      f"open_days={int(above[S:E].sum())}/{E-S} gate_share={above[S:E].mean():.4f}")

def run_port(cand,gate,seeds,start=S,end=E,K=8,Hd=10,costs=(0.0025,0.005,0.01)):
    costs=np.array(costs); nc=len(costs)
    fin=np.zeros((len(seeds),nc)); mdd=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds))
    curves=[]; occ=np.zeros((len(seeds),end-start+1)); cashw=np.zeros((len(seeds),end-start+1))
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((end-start+1,nc)); tl=0
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    cap[j]*=(1+P[t,i]/P[ent[j],i]-1-costs); tl+=1; hold[j]=-1
            if t<end and gate[t] and cand[t] is not None and len(cand[t]):
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cand[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            occ[si,t-start]=sum(1 for h in hold if h>=0)
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0)
            cashw[si,t-start]=cap[[j for j in range(K) if hold[j]<0],1].sum()/eq[t-start,1] if any(h<0 for h in hold) else 0.0
        fin[si]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[si]=(eq/pk-1).min(0); curves.append(eq); ntr[si]=tl
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ,cashw=cashw)
def summ(o,ci):
    f=o["fin"][:,ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")
base=run_port(cand62,above,range(30))
for ci,c in enumerate(["0.25%","0.5%","1%"]):
    print(f"BASELINE62 FULL cost={c}: {summ(base,ci)} occ_mean={base['occ'].mean():.3f} occ_rate={base['occ'].mean()/8:.4f} "
          f"cash_w_mean={base['cashw'].mean():.4f} cash_slot_share={1-base['occ'].mean()/8:.4f}")
def weekly_t(o,start,end,label):
    dd=np.array(days[start:end+1]); wk={}
    for i,x in enumerate(dd[1:]):
        k=dt.date.fromisoformat(x).isocalendar()[:2]; wk[k]=wk.get(k,0)+mret[start+1+i]
    br=np.array([wk[k] for k in sorted(wk)])
    out={}; lr=np.diff(np.log(np.maximum(o["curves"][:,:,1],1e-12)),axis=1)
    for i,x in enumerate(dd[1:]):
        k=dt.date.fromisoformat(x).isocalendar()[:2]; out[k]=out.get(k,0)+lr[:,i]
    wa=np.array([out[k] for k in sorted(out)])
    tt,pp=stats.ttest_1samp(wa.mean(1)-br,0)
    print(f"WEEKLY {label} vs EW: n_weeks={len(br)} mean_diff={np.mean(wa.mean(1)-br):.5f} t={tt:.2f} p={pp:.4f}")
    return tt,pp,len(br)
weekly_t(base,S,E,"62 FULL")
lv=np.cumprod(1+mret[S+1:E+1]); pk=np.maximum.accumulate(lv)
print(f"BENCH main-board EW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
    o=run_port(cand62,above,range(30),start=s0,end=e0)
    print(f"SEGMENT {seg} 62 standalone: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(["0.25%","0.5%","1%"]))+
          f" occ={o['occ'].mean():.3f} cash_w={o['cashw'].mean():.4f}")
    weekly_t(o,s0,e0,f"62 {seg}")
for y in range(2021,2027):
    s0=S if y==2021 else days.index(next(x for x in days if x>=f"{y}-01-01"))
    e0=E if y==2026 else max(i for i,x in enumerate(days) if x<=f"{y}-12-31")
    o=run_port(cand62,above,range(30),start=s0,end=e0)
    idx=[t for t in range(s0,e0+1) if days[t][:4]==str(y)]
    print(f"YEAR {y} {days[s0]}..{days[e0]} ndays={e0-s0+1}: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(["0.25%","0.5%","1%"]))+
          f" occ={o['occ'].mean():.3f} cash_w={o['cashw'].mean():.4f} ew_ret={np.prod(1+mret[idx])-1:.4f} "
          f"cand_open={np.mean([cand_n[t] for t in range(s0,e0) if above[t]]) if above[s0:e0].any() else float('nan'):.3f} gate_share={above[s0:e0].mean():.4f}")
    weekly_t(o,s0,e0,f"62 {y}")

# ---- monthly curve (full-window run; occupancy/cash/equity from base) ----
eq=base["curves"][:,:,1]  # seeds x days S..E, 0.5%
months=sorted(set(days[t][:7] for t in range(S,E+1)))
rows=[]
prev_eq=np.ones(eq.shape[0])
for mo in months:
    ts=[t for t in range(S,E+1) if days[t][:7]==mo]
    ets=[t for t in ts if t<E]  # entry days
    open_ts=[t for t in ets if above[t]]
    cand_open=np.mean([cand_n[t] for t in open_ts]) if open_ts else np.nan
    cand_all=np.mean([cand_n[t] for t in ets]) if ets else np.nan
    occ_m=base["occ"][:,[t-S for t in ts]].mean()
    cash_m=base["cashw"][:,[t-S for t in ts]].mean()
    last=ts[-1]-S
    port_ret=np.median(eq[:,last]/prev_eq-1); prev_eq=eq[:,last].copy()
    ew_ret=np.prod(1+mret[[t for t in ts if t>S]])-1
    scarce=bool((np.isfinite(cand_open) and cand_open<2.0) or occ_m<4.0)
    rows.append(dict(mo=mo,nd=len(ts),open=len(open_ts),gate=len(open_ts)/max(len(ets),1),
                     cand_open=cand_open,cand_all=cand_all,occ=occ_m,cash=cash_m,
                     port=port_ret,ew=ew_ret,scarce=scarce))
    print(f"MONTH {mo} ndays={len(ts)} open_days={len(open_ts)} gate_share={rows[-1]['gate']:.3f} "
          f"cand_open={cand_open:.2f} cand_all={cand_all:.2f} occ={occ_m:.2f} occ_rate={occ_m/8:.3f} cash_w={cash_m:.3f} "
          f"port_ret={port_ret:+.4f} ew_ret={ew_ret:+.4f} excess={port_ret-ew_ret:+.4f} scarce={int(scarce)}")
print("ASCII cand_open per month (1 char = 1 cand/day, cap 20):")
for r in rows:
    n=0 if not np.isfinite(r["cand_open"]) else min(20,int(round(r["cand_open"])))
    print(f"  {r['mo']} {'#'*n:<20s} {r['cand_open']:.2f} occ={r['occ']:.2f}{' SCARCE' if r['scarce'] else ''}")
# scarce intervals (consecutive)
intervals=[]; cur=None
for r in rows:
    if r["scarce"]:
        if cur is None: cur=[r["mo"],r["mo"],1]
        else: cur[1]=r["mo"]; cur[2]+=1
    else:
        if cur: intervals.append(cur); cur=None
if cur: intervals.append(cur)
for a,b,n in intervals:
    sub=[r for r in rows if a<=r["mo"]<=b]
    print(f"SCARCE_INTERVAL {a}..{b} months={n} cand_open_mean={np.nanmean([r['cand_open'] for r in sub]):.2f} "
          f"occ_mean={np.mean([r['occ'] for r in sub]):.2f} cash_w_mean={np.mean([r['cash'] for r in sub]):.3f} "
          f"port_comp={np.prod([1+r['port'] for r in sub])-1:+.4f} ew_comp={np.prod([1+r['ew'] for r in sub])-1:+.4f}")
print(f"SCARCE total_months={sum(r['scarce'] for r in rows)}/{len(rows)} intervals={len(intervals)} "
      f"longest={max((n for _,_,n in intervals),default=0)}")
def group(label,sub):
    if not sub: print(f"GROUP {label}: n=0"); return
    p=np.array([r["port"] for r in sub]); e=np.array([r["ew"] for r in sub])
    print(f"GROUP {label}: n_months={len(sub)} port_mean={p.mean():+.4f} port_med={np.median(p):+.4f} port_win={np.mean(p>0):.3f} "
          f"ew_mean={e.mean():+.4f} ew_med={np.median(e):+.4f} excess_mean={np.mean(p-e):+.4f} excess_med={np.median(p-e):+.4f} "
          f"port_comp={np.prod(1+p)-1:+.4f} ew_comp={np.prod(1+e)-1:+.4f} occ_mean={np.mean([r['occ'] for r in sub]):.2f} "
          f"cash_w_mean={np.mean([r['cash'] for r in sub]):.3f} cand_open_mean={np.nanmean([r['cand_open'] for r in sub]):.2f} gate_mean={np.mean([r['gate'] for r in sub]):.3f}")
group("scarce(cand_open<2 or occ<4)",[r for r in rows if r["scarce"]])
group("non_scarce",[r for r in rows if not r["scarce"]])
group("occ<2 empty/low",[r for r in rows if r["occ"]<2])
group("2<=occ<4 low",[r for r in rows if 2<=r["occ"]<4])
group("4<=occ<6 mid",[r for r in rows if 4<=r["occ"]<6])
group("occ>=6 full",[r for r in rows if r["occ"]>=6])
group("cand_open<2",[r for r in rows if np.isfinite(r["cand_open"]) and r["cand_open"]<2])
group("cand_open>=5",[r for r in rows if np.isfinite(r["cand_open"]) and r["cand_open"]>=5])
# correlation (descriptive)
for nm,key in (("cand_open","cand_open"),("occ","occ"),("cash_w","cash"),("gate_share","gate")):
    x=np.array([r[key] for r in rows],float); y=np.array([r["port"]-r["ew"] for r in rows])
    ok=np.isfinite(x)
    print(f"CORR {nm} vs monthly_excess: pearson={np.corrcoef(x[ok],y[ok])[0,1]:.3f} spearman={stats.spearmanr(x[ok],y[ok]).statistic:.3f} n={int(ok.sum())}")
# yearly monthly aggregates + 2026 check vs 264
for y in range(2021,2027):
    sub=[r for r in rows if r["mo"][:4]==str(y)]
    ets=[t for t in range(S,E) if days[t][:4]==str(y) and above[t]]
    allts=[t for t in range(S,E) if days[t][:4]==str(y)]
    print(f"YEARAGG {y} months={len(sub)} scarce_months={sum(r['scarce'] for r in sub)} cand_open_dayweighted={np.mean([cand_n[t] for t in ets]):.3f} cand_all_dayweighted={np.mean([cand_n[t] for t in allts]):.3f} cand_gateonly_all={np.mean([cand_n[t] if above[t] else 0 for t in allts]):.3f} "
          f"occ_mean={np.mean([r['occ'] for r in sub]):.3f} cash_w_mean={np.mean([r['cash'] for r in sub]):.4f} gate_share={np.mean([r['gate'] for r in sub]):.4f}")
allc=np.array([cand_n[t] for t in range(S,E) if above[t]])
c26=np.array([cand_n[t] for t in range(S,E) if above[t] and days[t][:4]=="2026"])
print(f"CHECK2026 cand_open_mean={c26.mean():.3f} pctile_in_open_days={100*np.mean(allc<=c26.mean()):.1f} open_days2026={len(c26)}")
print(f"TRIALS 1 rule, 1 pre-stated scarce definition, 4 occupancy bands, no search. "
      f"Elapsed {time.time()-t0:.0f}s. NOTE monthly bands descriptive/endogenous; overlapping holds; close slippage未核实; paper only.")
