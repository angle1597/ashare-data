#!/usr/bin/env python3
"""389: 62 capacity: principals 1/10/50/100 wan, 8 slots, order=slot capital (init P/8,
compounding thereafter; fixed P/8 distribution also reported on base trades).
Participation p = order / entry-day true amount (bs amt, yuan; fallback 100*C*V, V in lots).
Impact (UNVERIFIED coefficient): one-way = Y * sigma20(pre-entry) * sqrt(p), Y in {.1,.3,.5,1};
incremental on top of 0.5% roundtrip base cost (possible double-count, see report).
Cap modes theta in {1,2,5}%: skip = candidate infeasible if p>theta or <1 lot(100sh);
partial = fill min(order, theta*amt) rounded down to lot, unfilled cash idle in slot till exit.
Exit impact symmetric on sell amount / exit-day amount. Anchor=62 (348 same-day misalignment,
not executable); clean=348 CLOSE calibre. PIT isST, incl delisted, defer exit if susp/sealed-dn.
"""
import os, hashlib, datetime as dt, itertools
import numpy as np, pandas as pd
from scipy import stats
W = os.path.expanduser("~/workspace/18w-work")
for f in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"]:
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}", flush=True)
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O,C,H,L,V = (d[k].astype(float) for k in "OCHLV"); days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N = C.shape; bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str); name_of={r.code.replace(".",""):r.name for r in meta.itertuples()}
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V)>0)
Cf = C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R = np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad = np.abs(R)>0.25; Rc = np.where(bad,0.0,R)
Hf = np.where(np.isfinite(H),H,Cf); Lf = np.where(np.isfinite(L),L,Cf)
luS = traded&(R>=0.095)&(Cf>=Hf*0.999); dnS = traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); o=cs.copy(); o[w:]=cs[w:]-cs[:-w]; return o
bad60 = rsum(bad,61); AMT = np.where(traded,Cf*np.nan_to_num(V),0.0); amt20 = rsum(AMT,20)/20
# true amount in yuan: bs amt; fallback 100*C*V (V in lots of 100 shares)
AMTT = np.where(np.isfinite(AMT_BS)&(AMT_BS>0), AMT_BS, 100.0*AMT)
print(f"AMT_SOURCE bs_coverage_traded={np.mean(np.isfinite(AMT_BS[traded])&(AMT_BS[traded]>0)):.4f} "
      f"ratio_bs_over_100CV_med={np.nanmedian((AMT_BS/(100*AMT))[traded&(AMT>0)&np.isfinite(AMT_BS)]):.4f}")
r20 = np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C,np.nan)
with np.errstate(all="ignore"): hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded,0)
elig = main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
r20p,amtp,offp = pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask = elig&(r20p>0.6)&(amtp<=0.2)&(offp<=0.2)
P = np.cumprod(1+Rc,axis=0)
# sigma20 ending at t (uses returns up to t); entry uses sigma20[t-1] PIT
sig20 = np.full_like(C,0.025)
cs1,cs2 = np.cumsum(Rc,0),np.cumsum(Rc**2,0)
for t in range(20,T):
    s1,s2 = cs1[t]-cs1[t-20],cs2[t]-cs2[t-20]
    var = np.maximum(s2/20-(s1/20)**2,1e-8); sig20[t]=np.sqrt(var)
m = main&traded&~bad&(np.arange(T)[:,None]>0)
mret = np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); above = lvl>pd.Series(lvl).rolling(20).mean().values
S = days.index(next(x for x in days if x>="2021-01-04")); E = max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} {E-S+1} trading days")
sl = slice(S-1,E)
print(f"FUNNEL elig_signal_base={int(elig[sl].sum())}")
print(f"FUNNEL G1_r20top40={int((elig&(r20p>0.6))[sl].sum())} G2_amt_le20={int((elig&(amtp<=0.2))[sl].sum())} G3_off_le20={int((elig&(offp<=0.2))[sl].sum())}")
print(f"FUNNEL mask_all={int(mask[sl].sum())} per_day={mask[sl].sum()/(E-S+1):.2f}")
print(f"FUNNEL gate_above_entrydays_anchor={int(above[S:E].sum())}/{E-S} clean_gate_s={int(above[S-1:E-1].sum())}/{E-S}")
cand_anchor = sum(int((mask[t-1]&traded[t]&~luS[t]&elig[t]).sum()) for t in range(S,E) if above[t])
cand_clean = sum(int((mask[t-1]&traded[t]&~luS[t]).sum()) for t in range(S,E) if above[t-1])
print(f"FUNNEL candidates_anchor={cand_anchor} candidates_clean={cand_clean}")

PRINCIPALS = [10_000, 100_000, 500_000, 1_000_000]
def run(entry="anchor", principal=100_000, mode="base", theta=None, Y=0.5,
        costs=(0.0025,0.005,0.01), start="2021-01-04", end="2026-11-30", nsim=30,
        curve=False, collect=False):
    """mode: base(no cap/impact/lot) | impact | skip | partial. costs tuple only for base;
    capacity modes single 0.5% + impact."""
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
    K,Hd=8,10
    nc=len(costs) if mode=="base" else 1
    fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim)
    curves=[]; trades=[]; diag=[]
    for k in range(nsim):
        rng=np.random.default_rng(k)
        cap=np.full((K,nc),principal/K) if mode!="base" else np.full((K,nc),1.0/K)
        hold=[-1]*K; ent=[0]*K; exd=[0]*K; frac=np.ones(K); impb=np.zeros(K); order=np.zeros(K)
        eq=np.zeros((e0-s0+1,nc)); tl=[]
        for t in range(s0,e0+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and (t==e0 or (traded[t,i] and not dnS[t,i])):
                    r=P[t,i]/P[ent[j],i]-1
                    if mode=="base":
                        cap[j]*=(1+r-np.array(costs))
                    else:
                        sell=order[j]*frac[j]*(1+r); ps=sell/AMTT[t,i] if AMTT[t,i]>0 else 0.0
                        imps=Y*sig20[max(t-1,0),i]*np.sqrt(min(ps,1.0))
                        cap[j]=cap[j]*(1-frac[j])+order[j]*frac[j]*(1+r-0.005-impb[j]-imps)
                        diag.append((order[j],frac[j],imps,ps))
                    tl.append(dict(seed=k,ent=ent[j],ex=t,i=int(i),r=float(r)))
                    hold[j]=-1; frac[j]=1.0
            if t<e0 and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[i for i in cands[t] if i not in held]
                    # replicate 372 anchor draw exactly; capacity modes scan same picks first, then shuffled remainder
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                    if mode=="base":
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
                    else:
                        rest=[i for i in cl if i not in set(pick)]; rng.shuffle(rest); cl=pick+rest
                        ci=0
                        for j in free:
                            ordj=cap[j,0]
                            while ci<len(cl):
                                i=int(cl[ci]); ci+=1
                                if i in held: continue
                                amt=AMTT[t,i]; p=ordj/amt if amt>0 else 9e9
                                if mode=="skip" and p>theta: continue
                                fill=ordj if mode!="partial" else min(ordj,theta*amt)
                                lots=int(fill//(100*Cf[t,i]))
                                if mode in ("skip","partial") and lots<1: continue
                                if mode in ("skip","partial"): fill=lots*100*Cf[t,i]
                                hold[j]=i; ent[j]=t; exd[j]=t+Hd; held.add(i)
                                order[j]=ordj; frac[j]=fill/ordj
                                pf=fill/amt if amt>0 else 0.0
                                impb[j]=Y*sig20[t-1,i]*np.sqrt(min(pf,1.0))
                                tl[-0:]  # noop
                                diag.append(("entry",ordj,frac[j],impb[j],pf))
                                break
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0:
                    if mode=="base": v[j]=cap[j]*(P[t,hold[j]]/P[ent[j],hold[j]])
                    else: v[j]=cap[j]*(1-frac[j])+order[j]*frac[j]*(P[t,hold[j]]/P[ent[j],hold[j]])
            eq[t-s0]=v.sum(0)/(principal if mode!="base" else 1.0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=len(tl)
        if curve: curves.append(eq)
        if collect: trades.extend(tl)
    o=dict(fin=fin,mdd=mdd,ntr=ntr,s=s0,e=e0,trades=trades,diag=diag)
    if curve: o["curves"]=np.array(curves)
    return o

def summ(o,ci=0):
    f=o["fin"][:,ci]
    return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),mdd=round(float(np.median(o["mdd"][:,ci])),3),
                ntr=int(np.median(o["ntr"])))
def weekly(o,ci=0):
    cur=np.median(o["curves"][:,:,ci],axis=0); dd=np.array(days[o["s"]:o["e"]+1])
    lr=np.diff(np.log(cur)); wk={}
    for i,ds in enumerate(dd[1:]):
        key=dt.date.fromisoformat(ds).isocalendar()[:2]; wk[key]=wk.get(key,0.0)+lr[i]
    keys=sorted(wk); return keys,np.array([wk[k] for k in keys])
def wt(o,other=None,ci=0):
    keys,a=weekly(o,ci)
    if other is None:
        wk={}; dd=np.array(days[o["s"]:o["e"]+1])
        for i,ds in enumerate(dd[1:]):
            key=dt.date.fromisoformat(ds).isocalendar()[:2]; wk[key]=wk.get(key,0.0)+mret[o["s"]+1+i]
        b=np.array([wk[k] for k in keys])
    else: _,b=weekly(other,ci)
    t,p=stats.ttest_rel(a,b)
    return dict(n_weeks=len(keys),mean_wk_excess=round(float(np.mean(a-b)),4),t=round(float(t),2),p=round(float(p),4))
def bench(start="2021-01-04",end="2026-11-30"):
    s0=days.index(next(x for x in days if x>=start)); e0=max(i for i,x in enumerate(days) if x<=end)
    lv=np.cumprod(1+mret[s0+1:e0+1]); pk=np.maximum.accumulate(lv)
    return dict(fin=round(float(lv[-1]),3),mdd=round(float((lv/pk-1).min()),3))

TRIALS=0
base=run(collect=True,curve=True); TRIALS+=1
clean=run(entry="clean",curve=True); TRIALS+=1
rand=run(entry="random"); TRIALS+=1
print(f"BASE anchor 0.25%={summ(base,0)} 0.5%={summ(base,1)} 1%={summ(base,2)}")
print(f"BASE clean348 0.25%={summ(clean,0)} 0.5%={summ(clean,1)} 1%={summ(clean,2)}")
print(f"BASE random 0.5%={summ(rand,1)}")
print(f"BENCH mainEQ {bench()} seg21-23 {bench(end='2023-12-29')} seg24-26 {bench(start='2024-01-02')}")
print(f"WEEKLY_T anchor_vs_bench {wt(base,ci=1)} clean_vs_bench {wt(clean,ci=1)}")

# ---- fixed-nominal participation distribution on base trades (unique ent,i primary) ----
tr=pd.DataFrame(base["trades"]).drop_duplicates(["ent","i"]).copy()
tr["amt"]=AMTT[tr.ent.values,tr.i.values]; tr["price"]=Cf[tr.ent.values,tr.i.values]
tr["sig"]=sig20[tr.ent.values-1,tr.i.values]; tr["examt"]=AMTT[tr.ex.values,tr.i.values]
print(f"TRADES pooled={len(base['trades'])} unique_ent_i={len(tr)} amt_wan_pct="
      f"{ {q:round(float(np.percentile(tr.amt,q))/1e4,1) for q in [5,10,25,50,75,90,95]} } "
      f"price_pct={ {q:round(float(np.percentile(tr.price,q)),2) for q in [10,50,90]} } "
      f"sig20_med={tr.sig.median():.4f}")
for pr in PRINCIPALS:
    order=pr/8; p=order/tr.amt; lots=np.floor(order/(100*tr.price))
    print(f"FIXED principal={pr} order={order:.0f} p_pct={{}} feas_le1pct={np.mean(p<=0.01):.4f} "
          f"le2pct={np.mean(p<=0.02):.4f} le5pct={np.mean(p<=0.05):.4f} lot_ok={np.mean(lots>=1):.4f} "
          f"lot_waste_med={np.median(1-lots*100*tr.price/order):.4f} "
          f"p_dist={ {q:round(float(np.percentile(p,q)),5) for q in [50,75,90,95,99]} } p_max={p.max():.5f}")
    for Y in (0.1,0.3,0.5,1.0):
        imp=Y*tr.sig*np.sqrt(np.minimum(p,1))
        print(f"  IMPACT1way_fixed Y={Y} mean_bps={imp.mean()*1e4:.2f} med_bps={imp.median()*1e4:.2f} "
              f"p90_bps={np.percentile(imp,90)*1e4:.2f} roundtrip2x_mean_bps={2*imp.mean()*1e4:.2f}")

# ---- dynamic capacity sims ----
res={}
for pr in PRINCIPALS:
    for Y in (0.1,0.3,0.5,1.0):
        o=run(principal=pr,mode="impact",Y=Y,curve=(Y==0.5)); TRIALS+=1; res[(pr,"impact",Y)]=o
        dg=[x for x in o["diag"] if x[0]=="entry"]
        pf=np.array([x[4] for x in dg]); imp=np.array([x[3] for x in dg])
        print(f"CAP principal={pr} impact_only Y={Y} {summ(o)} dyn_p_med={np.median(pf):.5f} dyn_p_p90={np.percentile(pf,90):.5f} "
              f"feas_le1={np.mean(pf<=.01):.4f} le2={np.mean(pf<=.02):.4f} le5={np.mean(pf<=.05):.4f} impbuy_mean_bps={imp.mean()*1e4:.2f}")
    for mode in ("skip","partial"):
        for theta in (0.01,0.02,0.05):
            o=run(principal=pr,mode=mode,theta=theta,Y=0.5,curve=(theta==0.02)); TRIALS+=1; res[(pr,mode,theta)]=o
            dg=[x for x in o["diag"] if x[0]=="entry"]; fr=np.array([x[2] for x in dg])
            print(f"CAP principal={pr} {mode} theta={theta} Y=0.5 {summ(o)} fill_frac_mean={fr.mean():.4f} "
                  f"fill_frac_med={np.median(fr):.4f} full_share={np.mean(fr>=0.999):.4f}")
# clean robustness at extremes
for pr in (10_000,1_000_000):
    for mode in ("skip","partial"):
        o=run(entry="clean",principal=pr,mode=mode,theta=0.02,Y=0.5); TRIALS+=1
        print(f"CAP_CLEAN principal={pr} {mode} theta=0.02 Y=0.5 {summ(o)}")
# segments: partial theta2 each principal; yearly 100wan partial
for pr in PRINCIPALS:
    for seg,kw in [("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))]:
        o=run(principal=pr,mode="partial",theta=0.02,Y=0.5,**kw); TRIALS+=1
        print(f"SEG partial2 principal={pr} {seg} {summ(o)}")
yr={}
for y in range(2021,2027):
    o=run(principal=1_000_000,mode="partial",theta=0.02,Y=0.5,start=f"{y}-01-01",
          end=(f"{y}-12-31" if y<2026 else "2026-11-30")); TRIALS+=1; yr[y]=summ(o)["med"]
print(f"YEARLY_indep_reset partial2_100wan {yr}")
for pr in PRINCIPALS:
    o=res[(pr,"partial",0.02)]
    print(f"WEEKLY_T partial2 principal={pr} vs_bench {wt(o)}")
# best/worst base trades seed0 with amt
tr0=pd.DataFrame([t for t in base["trades"] if t["seed"]==0]).copy()
tr0["r_net05"]=tr0.r-0.005; tr0["amt_wan"]=AMTT[tr0.ent.values,tr0.i.values]/1e4
tr0["name"]=[name_of.get(syms[i],syms[i]) for i in tr0.i]; tr0["code"]=[syms[i][-6:] for i in tr0.i]
tr0["ent_d"]=[days[t] for t in tr0.ent]
for tag,sub in [("BEST10",tr0.nlargest(10,"r_net05")),("WORST10",tr0.nsmallest(10,"r_net05"))]:
    print(tag+" "+" | ".join(f"{r.name}{r.code} {r.ent_d} r={r.r_net05:.4f} amt_wan={r.amt_wan:.0f} "
          f"p_100wan={125000/(r.amt_wan*1e4):.4f}" for r in sub.itertuples()))
# thinnest unique trades
thin=tr.nsmallest(10,"amt").copy(); thin["name"]=[name_of.get(syms[i],syms[i]) for i in thin.i]
thin["code"]=[syms[i][-6:] for i in thin.i]; thin["ent_d"]=[days[t] for t in thin.ent]
print("THIN10 "+" | ".join(f"{r.name}{r.code} {r.ent_d} amt_wan={r.amt/1e4:.0f} price={r.price:.2f} r={r.r:.4f}" for r in thin.itertuples()))
print(f"TRIALS total_configs={TRIALS} (base3+cap{4*10}+clean4+seg8+yearly6); inherited_param_screen~15000 not counted")
