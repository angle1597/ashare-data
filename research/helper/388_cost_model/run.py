#!/usr/bin/env python3
"""388: explicit cost model (commission+min5, stamp 0.05% sell, transfer,
slippage 0/0.1/0.2% per side) recomputing 62 (anchor+clean) and W4,
vs packaged roundtrip 0.25/0.5/1%. Paper only.

Engines inherited verbatim in structure from 372 (62: K8 H10 thr .4/.2/.2,
seeds 0..29; anchor has 348 same-day misalignment, clean = gate s=t-1)
and 377 (W4: 3-4% low-open band, 5000 draws seed 377002, 1wan lot).
Anchors to reproduce: 62 anchor pack0.5% med 2.535, clean 1.926;
W4 pack0.5% med 3.6645.

Cost accounting (same convention as packaged: fee deducted from return
on buy notional): net factor per slot/trade =
  1 + r_adj - fee_rt,  r_adj=(1+r)*(1-slip)/(1+slip)-1,
  fee_rt = buy_comm + sell_comm + stamp + transfer (fractions of buy
  notional; sell-side items scaled by sell/buy notional = 1+r_adj),
  comm_yuan = max(rate*notional, min_yuan) per side.
62 main capital: total 80000 yuan (slot=10000 at start, matching the
task's 1wan-per-order); sensitivities total 10000 (slot1250) / 400000.
W4 main capital 10000 compounding (notional=f*equity), sens. 50000.
Capital compounds, so min-commission bite decays as equity grows
(and grows as it shrinks) -- modelled trade by trade, not as flat rate.
Stamp: task rate 0.05% sell flat; variant hist = 0.10% for sells
before 2023-08-28, 0.05% after (actual schedule; flat 0.05 understates
2021-23). Transfer assumed 0.001%/side flat (assumption, tiny).
Commission assumed wan2.5 (0.025%/side) min 5 yuan; variant wan1.
Packaged-equivalent cost: packaged grid 0..1% step 0.05% simulated on
identical picks; interpolate c matching each ladder median terminal.
Trials: cost scenarios are re-reads of identical picks, no param search;
62/W4 rules inherited from prior ~15000-set search. PIT isST, incl
delisted, T+1 (62 clean / W4; 62 anchor labelled misalignment)."""
import os, hashlib, math, time
from datetime import date
import numpy as np, pandas as pd
from scipy import stats

t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)

# ---------- scenarios ----------
# dict: name, kind pack(c) | lad(comm,min_yuan,stamp,transfer,slip,total0,hist)
def lad(name,comm=0.00025,miny=5.0,stamp=0.0005,trans=0.00001,slip=0.0,total0=80000.0,hist=False):
    return dict(name=name,kind="lad",comm=comm,miny=miny,stamp=stamp,trans=trans,slip=slip,total0=total0,hist=hist)
def pack(name,c): return dict(name=name,kind="pack",c=c,slip=0.0,total0=80000.0)
SC62=[pack("pack0.25",0.0025),pack("pack0.5",0.005),pack("pack1.0",0.01),
 lad("L0_gross",comm=0,miny=0,stamp=0,trans=0),
 lad("L1_comm_nomin",miny=0,stamp=0,trans=0),
 lad("L2_comm_min5",stamp=0,trans=0),
 lad("L3_+stamp",trans=0),
 lad("L4_explicit_slip0"),
 lad("L5_explicit_slip0.1",slip=0.001),
 lad("L6_explicit_slip0.2",slip=0.002),
 lad("L4hist_stamp",hist=True),
 lad("L5hist_stamp",slip=0.001,hist=True),
 lad("L5_nomin",miny=0,slip=0.001),
 lad("L5_wan1_min5",comm=0.0001,slip=0.001),
 lad("L4_cap1wan_total",total0=10000.0),
 lad("L5_cap1wan_total",slip=0.001,total0=10000.0),
 lad("L6_cap1wan_total",slip=0.002,total0=10000.0),
 lad("L4_cap40wan_total",total0=400000.0),
 lad("L5_cap40wan_total",slip=0.001,total0=400000.0),
 lad("L5_sliponly_nofees",comm=0,miny=0,stamp=0,trans=0,slip=0.001),
 lad("L6_sliponly_nofees",comm=0,miny=0,stamp=0,trans=0,slip=0.002),
]+[pack(f"grid{c:.4f}",c) for c in np.arange(0,0.01001,0.0005)]
# W4: total0 is starting equity (main 10000)
SCW=[]
for s in SC62:
    s=dict(s)
    if s["kind"]=="lad":
        s["total0"]=50000.0 if "cap40wan" in s["name"] else 10000.0
    else:
        s["total0"]=10000.0
        s["name"]=s["name"].replace("cap40wan_total","cap5wan").replace("cap1wan_total","cap1wan_dup")
    SCW.append(s)
# drop duplicate cap1wan for W4 (main already 1wan)
SCW=[s for s in SCW if "dup" not in s["name"]]
KEY=["pack0.5","L4_explicit_slip0","L5_explicit_slip0.1","L6_explicit_slip0.2"]
STAMP_CUT="2023-08-28"

def fee_rt(scen_list, r, buy_yuan, sell_day):
    """r scalar/array broadcastable to (...,nscen); buy_yuan same shape;
    sell_day str or array of str. Returns fee_rt, r_adj arrays (...,nscen)."""
    n=len(scen_list)
    slip=np.array([s["slip"] for s in scen_list])
    r=np.asarray(r,float); buy_yuan=np.asarray(buy_yuan,float)
    if r.ndim==0: r=np.full(n,float(r))
    if buy_yuan.ndim==0: buy_yuan=np.full(n,float(buy_yuan))
    r_adj=(1+r[...,None])*(1-slip)/(1+slip)-1 if r.ndim>0 and r.shape[-1]!=n else (1+r)*(1-slip)/(1+slip)-1
    # shapes: r either (nscen,) scalar-per-scen or (m,) trades -> (m,nscen)
    sell_ratio=1+r_adj
    fee=np.zeros_like(r_adj)
    for k,s in enumerate(scen_list):
        if s["kind"]=="pack":
            fee[...,k]=s["c"]; continue
        by=buy_yuan[...,k] if buy_yuan.shape==r_adj.shape else buy_yuan
        sy=by*sell_ratio[...,k]
        bc=np.maximum(s["comm"]*by,s["miny"])/np.maximum(by,1e-9) if s["miny"]>0 or s["comm"]>0 else 0.0
        sc=np.maximum(s["comm"]*sy,s["miny"])/np.maximum(by,1e-9) if s["miny"]>0 or s["comm"]>0 else 0.0
        if s["hist"]:
            sd=np.asarray(sell_day)
            rate=np.where(sd<STAMP_CUT,0.001,0.0005)
            stamp=rate*sell_ratio[...,k]
        else:
            stamp=s["stamp"]*sell_ratio[...,k]
        fee[...,k]=bc+sc+stamp+s["trans"]*(1+sell_ratio[...,k])
    return fee,r_adj

# analytic notional table (sell notional = buy, r=0)
print("ANALYTIC explicit RT cost % of buy notional (r=0, comm wan2.5 min5, stamp0.05 sell, transfer0.001/side)")
for notion in [1250,2500,5000,10000,20000,50000,100000]:
    bc=max(0.00025*notion,5)/notion; tot=2*bc+0.0005+0.00002
    s1=1-(1-0.001)/(1+0.001); s2=1-(1-0.002)/(1+0.002)
    print(f"ANALYTIC notional={notion} comm_side%={bc*100:.4f} explicit_RT%={tot*100:.4f} +slip0.1/side_equiv%={(tot+s1)*100:.4f} +slip0.2/side_equiv%={(tot+s2)*100:.4f}")
print(f"ANALYTIC slip_equiv_RT slip0.1/side={(1-0.999/1.001)*100:.4f}% slip0.2/side={(1-0.998/1.002)*100:.4f}% (exact (1+r) scaling approx)")

# ---------- data / 62 universe (372) ----------
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV"); days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape; bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
meta=pd.read_csv(f"{W}/data/meta.csv",dtype=str); name_of={r.code.replace(".",""):r.name for r in meta.itertuples()}
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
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
print(f"WINDOW62 {days[S]}..{days[E]} {E-S+1} trading days")
sl=slice(S-1,E)
print(f"FUNNEL62 elig_signal_base={int(elig[sl].sum())} G1_r20top40={int((elig&(r20p>0.6))[sl].sum())} G2_amt_le20={int((elig&(amtp<=0.2))[sl].sum())} G3_off_le20={int((elig&(offp<=0.2))[sl].sum())} mask_all={int(mask[sl].sum())} per_day={mask[sl].sum()/(E-S+1):.2f}")
print(f"FUNNEL62 gate_above_anchor={int(above[S:E].sum())}/{E-S} clean_gate_s={int(above[S-1:E-1].sum())}/{E-S} "
      f"cand_anchor={sum(int((mask[t-1]&traded[t]&~luS[t]&elig[t]).sum()) for t in range(S,E) if above[t])} "
      f"cand_clean={sum(int((mask[t-1]&traded[t]&~luS[t]).sum()) for t in range(S,E) if above[t-1])}")

def run62(entry="anchor",scen=SC62,K=8,Hd=10,start="2021-01-04",end="2026-11-30",nsim=30,curve=False,collect=False):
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
    nc=len(scen); tot0=np.array([s["total0"] for s in scen])
    fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim); curves=[]; trades=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        buy_yuan=np.zeros((K,nc)); active=np.zeros((K,nc),bool); eq=np.zeros((e0-s0+1,nc))
        for t in range(s0,e0+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and (t==e0 or (traded[t,i] and not dnS[t,i])):
                    r=P[t,i]/P[ent[j],i]-1
                    fee,r_adj=fee_rt(scen,r,np.maximum(buy_yuan[j],1.0),days[t])
                    fac=np.where(active[j],np.maximum(1+r_adj-fee,0.0),1.0)  # slot<300yuan cannot buy a lot: stays cash; loss floored at slot
                    cap[j]*=fac
                    if collect:
                        trades.append(dict(seed=k,ent=ent[j],ex=t,i=int(i),r=float(r),
                            buy_yuan_L4=float(buy_yuan[j][[s["name"] for s in scen].index("L4_explicit_slip0")]) if any(s["name"]=="L4_explicit_slip0" for s in scen) else np.nan,
                            fee_L4=float(fee[[s["name"] for s in scen].index("L4_explicit_slip0")]) if any(s["name"]=="L4_explicit_slip0" for s in scen) else np.nan,
                            fee_L5=float(fee[[s["name"] for s in scen].index("L5_explicit_slip0.1")]) if any(s["name"]=="L5_explicit_slip0.1" for s in scen) else np.nan))
                    hold[j]=-1
            if t<e0 and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick):
                        hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; buy_yuan[j]=cap[j]*tot0; active[j]=buy_yuan[j]>=300.0
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*(P[t,hold[j]]/P[ent[j],hold[j]])
            eq[t-s0]=v.sum(0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0)
        ntr[k]=sum(1 for tr in trades if tr["seed"]==k) if collect else ntr[k]
        if curve: curves.append(eq)
    if not collect:
        # ntr identical across scen; recount cheaply from a collect run only when needed
        pass
    return dict(fin=fin,mdd=mdd,ntr=ntr,s=s0,e=e0,trades=trades,curves=np.array(curves) if curve else None,scen=scen)

def summ62(tag,o):
    for k,s in enumerate(o["scen"]):
        if s["name"].startswith("grid"): continue
        f=o["fin"][:,k]
        print(f"62 {tag} scen={s['name']} term_med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} mdd_med={np.median(o['mdd'][:,k]):.4f}")
def equiv_pack(o,scen):
    names=[s["name"] for s in scen]
    grid=[(float(n[4:]),np.median(o["fin"][:,i])) for i,n in enumerate(names) if n.startswith("grid")]
    cs=np.array([g[0] for g in grid]); meds=np.array([g[1] for g in grid])
    for nm in ["L4_explicit_slip0","L5_explicit_slip0.1","L6_explicit_slip0.2","L4hist_stamp","L5hist_stamp"]:
        if nm not in names: continue
        target=np.median(o["fin"][:,names.index(nm)])
        # meds decreasing in c
        c_eq=float(np.interp(target,meds[::-1],cs[::-1])) if meds.min()<=target<=meds.max() else float("nan")
        print(f"EQUIV_PACK scen={nm} term_med={target:.4f} equiv_packaged_RT%={c_eq*100:.4f} (grid interp, identical picks)")
    print("GRID medians "+" ".join(f"{c*100:.2f}%:{mm:.4f}" for c,mm in grid[::2]))

res62={}
for entry in ["anchor","clean","random"]:
    o=run62(entry=entry,curve=True,collect=True); res62[entry]=o
    print(f"62 {entry} ntr_med={np.median(o['ntr']):.0f} pooled={len(o['trades'])}")
    summ62(entry,o); equiv_pack(o,SC62)
    tr=pd.DataFrame(o["trades"])
    if len(tr):
        by=tr["buy_yuan_L4"]
        print(f"62 {entry} L4 trade buy_yuan(slot,cap8wan) med={by.median():.0f} p10={by.quantile(0.1):.0f} p90={by.quantile(0.9):.0f} "
              f"share_buy_minbind(buy<20000)={(by<20000).mean():.4f} fee_L4_RT% mean={tr['fee_L4'].mean()*100:.4f} med={tr['fee_L4'].median()*100:.4f} "
              f"fee_L5_RT% mean={tr['fee_L5'].mean()*100:.4f} med={tr['fee_L5'].median()*100:.4f} (L5 fee excl slip price effect)")
# bench + weekly t (key scen, median curve as 372)
def bench(start="2021-01-04",end="2026-11-30"):
    s0=days.index(next(x for x in days if x>=start)); e0=max(i for i,x in enumerate(days) if x<=end)
    lv=np.cumprod(1+mret[s0+1:e0+1]); pk=np.maximum.accumulate(lv)
    return round(float(lv[-1]),4),round(float((lv/pk-1).min()),4)
print(f"BENCH62 mainEQ fin/mdd={bench()} seg21-23={bench(end='2023-12-29')} seg24-26={bench(start='2024-01-02')}")
def weekly62(o,ci):
    cur=np.median(o["curves"][:,:,ci],axis=0); dd=days[o["s"]:o["e"]+1]
    lr=np.diff(np.log(np.maximum(cur,1e-12))); wk={}
    for i,ds in enumerate(dd[1:]):
        key=date.fromisoformat(ds).isocalendar()[:2]; wk[key]=wk.get(key,0.0)+lr[i]
    keys=sorted(wk); return keys,np.array([wk[k] for k in keys])
names62=[s["name"] for s in SC62]
for entry in ["anchor","clean"]:
    o=res62[entry]
    for nm in KEY:
        ci=names62.index(nm); keys,a=weekly62(o,ci)
        wk={}; 
        for i,ds in enumerate(days[o["s"]+1:o["e"]+1]):
            key=date.fromisoformat(ds).isocalendar()[:2]; wk[key]=wk.get(key,0.0)+mret[o["s"]+1+i]
        b=np.array([wk[k] for k in keys]); tt,pp=stats.ttest_rel(a,b)
        _,ar=weekly62(res62["random"],ci); t2,p2=stats.ttest_rel(a,ar)
        print(f"WEEKLY62 {entry} scen={nm} weeks={len(keys)} vsEW mean_excess={np.mean(a-b):.5f} t={tt:.2f} p={pp:.4f} vsRANDOM t={t2:.2f} p={p2:.4f}")
# segments + yearly (key scen only, capital reset)
sub=[s for s in SC62 if s["name"] in KEY]
for entry in ["anchor","clean"]:
    for seg,kw in [("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))]:
        o=run62(entry=entry,scen=sub,**kw)
        print(f"SEG62 {entry} {seg} "+" ".join(f"{s['name']}={np.median(o['fin'][:,k]):.4f}(p10 {np.percentile(o['fin'][:,k],10):.4f})" for k,s in enumerate(sub)))
    for y in range(2021,2027):
        o=run62(entry=entry,scen=sub,start=f"{y}-01-01",end=(f"{y}-12-31" if y<2026 else "2026-11-30"))
        print(f"YEAR62 {entry} {y} "+" ".join(f"{s['name']}={np.median(o['fin'][:,k]):.4f}" for k,s in enumerate(sub)))
# best/worst seed0 anchor L5 net approx (r_adj - fee_L5)
tr=pd.DataFrame(res62["anchor"]["trades"]); t0d=tr[tr["seed"]==0].copy()
t0d["net_L5"]=(1+t0d["r"])*0.999/1.001-1-t0d["fee_L5"]
for lab,df in [("BEST10",t0d.nlargest(10,"net_L5")),("WORST10",t0d.nsmallest(10,"net_L5"))]:
    print(f"62anchor seed0 {lab} (net L5) "+" | ".join(f"{syms[int(r.i)]} {name_of.get(syms[int(r.i)],'未核实')} {days[int(r.ent)]}->{days[int(r.ex)]} net={r.net_L5:.4f} buy_yuan={r.buy_yuan_L4:.0f}" for r in df.itertuples()))

# ---------- W4 (377, 3-4% band only) ----------
yrs=np.array([int(x[:4]) for x in days]); di={x:i for i,x in enumerate(days)}
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
s0w=di["2021-01-04"]; e0w=max(i for i,x in enumerate(days) if x<="2026-11-30")
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy(); L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
eligw=np.zeros_like(valid); eligw[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=eligw.sum(1); ew_r=np.where(cnt>0,np.where(eligw,R,0).sum(1)/np.maximum(cnt,1),0.); ew_r[0]=0
ew_term=float(np.prod(1+ew_r[s0w:e0w])); ew_eq=np.cumprod(1+ew_r[s0w:e0w])
print(f"BENCHW4 main_EW terminal={ew_term:.4f} mdd={float((ew_eq/np.maximum.accumulate(ew_eq)-1).min()):.4f} window entry {days[s0w]}..{days[e0w-1]}")
wk_key={t:date(*map(int,days[t].split('-'))).isocalendar()[:2] for t in range(s0w,e0w)}
weeks=sorted(set(wk_key.values())); wk_idx={k:i for i,k in enumerate(weeks)}
ew_wk=np.zeros(len(weeks))
for t in range(s0w,e0w): ew_wk[wk_idx[wk_key[t]]]+=math.log1p(ew_r[t])
cand={}; funnel=dict(days_scanned=0,lu_prev=0,not_lu_prev2=0,main_valid_nonst_price=0,rp60=0,band34=0)
for t in range(2,T):
    if t<s0w or t>=e0w: continue
    funnel["days_scanned"]+=1
    a=np.where(LU[t-1])[0]; funnel["lu_prev"]+=len(a)
    a=a[~LU[t-2,a]]; funnel["not_lu_prev2"]+=len(a)
    a=a[main[a]&valid[t-1,a]&~ISST[t-1,a]&(Cf[t-1,a]>=3)]; funnel["main_valid_nonst_price"]+=len(a)
    a=a[np.isfinite(rp60[t-1,a])&(rp60[t-1,a]<=0.5)]; funnel["rp60"]+=len(a)
    if len(a):
        op=O[t,a]/Cf[t-1,a]; k=a[(op>=0.96)&(op<=0.97)&np.isfinite(O[t,a])]
        funnel["band34"]+=len(k)
        if len(k): cand[t]=k.astype(int)
print("FUNNELW4 "+" ".join(f"{k}={v}" for k,v in funnel.items())+f" entry_days={len(cand)} indep_weeks={len({wk_key[t] for t in cand})}")
def prepW(cand):
    out={}
    for en,idx in cand.items():
        idx=np.asarray(idx,int); x=np.full(len(idx),en+1,int)
        for _ in range(T):
            xc=np.minimum(x,T-1)
            bad_=(x<T)&(~np.isfinite(C[xc,idx])|(valid[xc,idx]&(R[xc,idx]<=-0.095)))
            if not bad_.any(): break
            x=np.where(bad_,x+1,x)
        ok=(x<T)&np.isfinite(C[np.minimum(x,T-1),idx])&(x>en); xc=np.minimum(x,T-1)
        p=O[en,idx].copy(); r=np.where(ok,C[xc,idx]/p-1,0.)
        sh=np.where(np.isfinite(p)&(p>0),(10000.//(np.where(p>0,p,np.nan)*100))*100,0)
        f=np.where(sh>0,sh*p/10000.,0.)
        out[en]=(x,r,f,ok,p)
    return out
PRE=prepW(cand)
ev=[]; evrows=[]
for en,idx in cand.items():
    x,r,f,ok,p=PRE[en]
    for jj,i in enumerate(idx):
        if ok[jj]: ev.append(r[jj]); evrows.append((en,int(i),float(r[jj]),float(f[jj]),int(x[jj])))
ev=np.array(ev)
print(f"W4 event n={len(ev)} mean={ev.mean():.4f} med={np.median(ev):.4f} win={np.mean(ev>0):.3f} sd={ev.std(ddof=1):.4f} t={ev.mean()/(ev.std(ddof=1)/math.sqrt(len(ev))):.2f} defer={sum(1 for en,i,r,f,x in evrows if x>en+1)} lot_f0={sum(1 for en,i,r,f,x in evrows if f<=0)}")
# event-layer explicit fee at 1wan equity
fees=[]
for en,i,r,f,x in evrows:
    if f<=0: continue
    fee,_=fee_rt([s for s in SCW if s["name"]=="L4_explicit_slip0"],r,f*10000.0,days[x]); fees.append(float(fee[0]))
fees=np.array(fees); print(f"W4 event L4 fee_RT% mean={fees.mean()*100:.4f} med={np.median(fees)*100:.4f} buy_notional med={np.median([f*10000 for *_,f,x in [(a,b,c,d,e) for a,b,c,d,e in evrows]]):.0f}")

def simW(cand,PRE,seed,entry_days,scen,nsim,want_wk=False,want_yr=False):
    rng=np.random.default_rng(seed); n=nsim; free=np.full(n,s0w,int); nc=len(scen)
    tot0=np.array([s["total0"] for s in scen])
    eq=np.ones((n,nc)); peak=np.ones((n,nc)); mdd=np.zeros((n,nc)); ntr=np.zeros(n,int)
    key_idx=[i for i,s in enumerate(scen) if s["name"] in KEY]
    wk=np.zeros((n,len(weeks),len(key_idx))) if want_wk else None
    yr=np.zeros((n,6,len(key_idx))) if want_yr else None
    minbind=np.zeros(nc); trades_ct=np.zeros(nc)
    for en in entry_days:
        idx=cand.get(en,[])
        if len(idx)==0: continue
        x,r,f,ok,p=PRE[en]; j=rng.integers(len(idx),size=n)
        act=(en>=free)&ok[j]
        if not act.any(): continue
        free=np.where(act,x[j]+1,free); rec=act&(f[j]>0)
        if rec.any():
            rr=r[j][rec]; ff=f[j][rec]
            buy_yuan=ff[:,None]*eq[rec]*tot0[None,:]   # (m,nc)
            sell_days=np.array([days[int(v)] for v in x[j][rec]])
            fee,r_adj=fee_rt(scen,rr,np.maximum(buy_yuan,1.0),sell_days)
            fac=np.where(buy_yuan>=300.0,np.maximum(1+ff[:,None]*(r_adj-fee),0.0),1.0)
            eq[rec]*=fac; peak[rec]=np.maximum(peak[rec],eq[rec]); mdd[rec]=np.minimum(mdd[rec],eq[rec]/peak[rec]-1)
            ntr[rec]+=1
            minbind+= (buy_yuan<20000).sum(0); trades_ct+=rec.sum()
            if want_wk:
                for kk,ci in enumerate(key_idx): wk[rec,wk_idx[wk_key[en]],kk]+=np.log(fac[:,ci])
            if want_yr:
                for kk,ci in enumerate(key_idx): yr[rec,yrs[en]-2021,kk]+=np.log(fac[:,ci])
    return dict(term=eq,mdd=mdd,ntr=ntr,wk=wk,yr=np.exp(yr) if want_yr else None,scen=scen,
                minbind_share=minbind/np.maximum(trades_ct,1))
edays=sorted(cand)
oW=simW(cand,PRE,377002,edays,SCW,5000,True,True)
print(f"W4 ntr_med={np.median(oW['ntr']):.0f} ntr_mean={oW['ntr'].mean():.1f}")
for k,s in enumerate(oW["scen"]):
    if s["name"].startswith("grid"): continue
    v=oW["term"][:,k]
    print(f"W4 scen={s['name']} term_med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} mean={v.mean():.4f} share>1={np.mean(v>1):.3f} share>2={np.mean(v>2):.3f} mdd_med={np.median(oW['mdd'][:,k]):.4f} buy_minbind_share={oW['minbind_share'][k]:.4f}")
equiv_pack(dict(fin=oW["term"]),SCW)
# random shape control (377 method)
pool={}
for t in edays:
    bp=np.where(main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(O[t]))[0]
    g=O[t,bp]/Cf[t-1,bp]; bp=bp[(g>=0.96)&(g<=0.97)]
    pool[t]=np.array([i for i in bp if i not in set(cand[t].tolist())],int)
subW=[s for s in SCW if s["name"] in KEY]
oR=simW(pool,prepW(pool),377102,edays,subW,2000,True,False)
# NOTE rng sequence differs from 377 random (scen count does not affect rng draws: integers per day only)
for k,s in enumerate(subW):
    v=oR["term"][:,k]; medW=np.median(oW["term"][:,[x["name"] for x in SCW].index(s["name"])])
    print(f"W4 RANDOM_SHAPE scen={s['name']} term_med={np.median(v):.4f} p10={np.percentile(v,10):.4f} W4med_pctile={100*np.mean(v<medW):.2f} n_ge={int((v>=medW).sum())}/2000 ntr_med={np.median(oR['ntr']):.0f}")
key_idx=[i for i,s in enumerate(SCW) if s["name"] in KEY]
for kk,ci in enumerate(key_idx):
    mi=int(np.argsort(oW["term"][:,ci])[2500]); diff=oW["wk"][mi,:,kk]-ew_wk
    tt,pp=stats.ttest_1samp(diff,0)
    ri=int(np.argsort(oR["term"][:,kk])[1000]); dd=oW["wk"][mi,:,kk]-oR["wk"][ri,:,kk]
    t2,p2=stats.ttest_1samp(dd,0)
    print(f"WEEKLYW4 scen={SCW[ci]['name']} weeks={len(weeks)} vsEW mean_diff={diff.mean():.5f} t={tt:.2f} p={pp:.4f} vsRANDmed t={t2:.2f} p={p2:.4f}")
    print(f"YEARW4 scen={SCW[ci]['name']} "+" ".join(f"{y}={np.median(oW['yr'][:,y-2021,kk]):.4f}" for y in range(2021,2027)))
for lab2,yset in [("2021-23",{2021,2022,2023}),("2024-26",{2024,2025,2026}),("roll2022-24",{2022,2023,2024}),("roll2023-25",{2023,2024,2025})]:
    ed=[t for t in edays if yrs[t] in yset]
    os_=simW(cand,PRE,377202,ed,subW,5000)
    print(f"SEGW4 {lab2} entry_days={len(ed)} ntr_med={np.median(os_['ntr']):.0f} "+" ".join(f"{s['name']}={np.median(os_['term'][:,k]):.4f}(p10 {np.percentile(os_['term'][:,k],10):.4f})" for k,s in enumerate(subW)))
srt=sorted(evrows,key=lambda z:z[2])
print("W4 WORST10 "+" | ".join(f"{syms[i]} {days[en]} r={r:.3f}" for en,i,r,f,x in srt[:10]))
print("W4 BEST10 "+" | ".join(f"{syms[i]} {days[en]} r={r:.3f}" for en,i,r,f,x in srt[-10:][::-1]))
print(f"TRIALS cost_scenarios62={len(SC62)} W4={len(SCW)} (incl 21pt packaged grid; identical picks, no param search; rules inherited ~15000-set search)")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE packaged cost was already an all-in RT assumption: explicit fees+slip REPLACE it, do not add on top. Slip is a price-effect assumption (buy +s, sell -s), not measured fill; auction/close fill quality 未核实. Commission wan2.5/min5 and transfer 0.001%/side are assumptions (broker-dependent 未核实). 62 anchor含348错位; clean is T+1 calibre. Paper only.")
