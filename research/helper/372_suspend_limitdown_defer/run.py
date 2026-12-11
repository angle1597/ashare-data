#!/usr/bin/env python3
"""372: 62 holding-period suspension / sealed limit-down exit deferral: frequency + terminal impact.
Base = 62 D+gate lag1 anchor (K8,H10,thr .4/.2/.2, gate entry-day t close, buy t close;
348: this anchor has same-day timing misalignment, NOT executable as stated).
Clean = 348 CLOSE calibre (gate at s=t-1, buy t close, skip luS[t], no elig[t]).
Exit modes (scheduled exit exd=ent+10):
 defer     : exit first t>=exd with traded & not dnS (executable; base 62 rule)
 force     : exit at exd at Cf/P even if suspended (stale Cf) or sealed dn -- DIAGNOSTIC ONLY, non-executable
 susp_only : defer only suspension, force dn exit at exd -- diagnostic
 dn_only   : defer only dn, force suspension exit at exd (stale) -- diagnostic
 cap3/5/10 : defer up to cap extra days, then force -- diagnostic beyond cap if still blocked
All same seeds 0..29, costs .25/.5/1% roundtrip per slot: cap*=1+r-cost.
Data cache_full5_v2.npz + bs_aligned_v2.npz (PIT isST, incl delisted)."""
import os, hashlib, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
W=os.path.expanduser("~/workspace/18w-work")
for f in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"]:
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}",flush=True)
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
print(f"WINDOW {days[S]}..{days[E]} {E-S+1} trading days")
# funnel (signal days S-1..E-1)
sl=slice(S-1,E)
print(f"FUNNEL elig_signal_base={int(elig[sl].sum())}")
print(f"FUNNEL G1_r20top40={int((elig&(r20p>0.6))[sl].sum())} G2_amt_le20={int((elig&(amtp<=0.2))[sl].sum())} G3_off_le20={int((elig&(offp<=0.2))[sl].sum())}")
print(f"FUNNEL mask_all={int(mask[sl].sum())} per_day={mask[sl].sum()/(E-S+1):.2f}")
print(f"FUNNEL gate_above_entrydays_anchor={int(above[S:E].sum())}/{E-S} clean_gate_s={int(above[S-1:E-1].sum())}/{E-S}")
cand_anchor=sum(int((mask[t-1]&traded[t]&~luS[t]&elig[t]).sum()) for t in range(S,E) if above[t])
cand_clean=sum(int((mask[t-1]&traded[t]&~luS[t]).sum()) for t in range(S,E) if above[t-1])
print(f"FUNNEL candidates_anchor={cand_anchor} candidates_clean={cand_clean}")

def can_exit(t,i,exd,mode,end):
    if t<exd: return False
    if t==end: return True
    susp=not traded[t,i]; dn=bool(dnS[t,i])
    if mode=="force": return t==exd
    if mode=="defer": return (not susp) and (not dn)
    if mode=="susp_only": return not susp
    if mode=="dn_only": return not dn
    if mode.startswith("cap"):
        cap=int(mode[3:]); return ((not susp) and (not dn)) or t>=exd+cap
    raise ValueError(mode)

def run(mode="defer",entry="anchor",mask_=None,K=8,Hd=10,costs=(0.0025,0.005,0.01),
        start="2021-01-04",end="2026-11-30",nsim=30,curve=False,collect=False):
    mask_=mask if mask_ is None else mask_
    s0=days.index(next(x for x in days if x>=start)); e0=max(i for i,x in enumerate(days) if x<=end)
    cands=[None]*T
    for t in range(s0,e0):
        if entry=="anchor":
            if not above[t]: continue
            mm=mask_[t-1]&traded[t]&~luS[t]&elig[t]
        elif entry=="clean":
            if not above[t-1]: continue
            mm=mask_[t-1]&traded[t]&~luS[t]
        elif entry=="random":  # gated anchor shape, elig pool
            if not above[t]: continue
            mm=elig[t-1]&traded[t]&~luS[t]&elig[t]
        idx=np.where(mm)[0]
        if len(idx): cands[t]=idx
    nc=len(costs); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim)
    curves=[]; trades=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((e0-s0+1,nc)); tl=[]
        for t in range(s0,e0+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and can_exit(t,i,exd[j],mode,e0):
                    r=P[t,i]/P[ent[j],i]-1
                    cap[j]*=(1+r-np.array(costs))
                    tl.append(dict(seed=k,ent=ent[j],exd=exd[j],ex=t,i=int(i),r=float(r),
                                   r_sched=float(P[min(exd[j],e0),i]/P[ent[j],i]-1)))
                    hold[j]=-1
            if t<e0 and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick):
                        hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*(P[t,hold[j]]/P[ent[j],hold[j]])
            eq[t-s0]=v.sum(0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=len(tl)
        if curve: curves.append(eq)
        if collect: trades.extend(tl)
    o=dict(fin=fin,mdd=mdd,ntr=ntr,s=s0,e=e0,trades=trades)
    if curve: o["curves"]=np.array(curves)
    return o

def summ(o,ci=1):
    f=o["fin"][:,ci]
    return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),mdd=round(float(np.median(o["mdd"][:,ci])),3),
                ntr=int(np.median(o["ntr"])))
def weekly(o,ci=1):
    cur=np.median(o["curves"][:,:,ci],axis=0); dd=np.array(days[o["s"]:o["e"]+1])
    lr=np.diff(np.log(cur)); wk={}
    for i,ds in enumerate(dd[1:]):
        key=dt.date.fromisoformat(ds).isocalendar()[:2]; wk[key]=wk.get(key,0.0)+lr[i]
    keys=sorted(wk); return keys,np.array([wk[k] for k in keys])
def wt(o,other=None,ci=1):
    keys,a=weekly(o,ci)
    if other is None:
        wk={}; dd=np.array(days[o["s"]:o["e"]+1])
        for i,ds in enumerate(dd[1:]):
            key=dt.date.fromisoformat(ds).isocalendar()[:2]; wk[key]=wk.get(key,0.0)+mret[o["s"]+1+i]
        b=np.array([wk[k] for k in keys])
    else:
        _,b=weekly(other,ci)
    t,p=stats.ttest_rel(a,b)
    return dict(n_weeks=len(keys),mean_wk_excess=round(float(np.mean(a-b)),4),t=round(float(t),2),p=round(float(p),4))
def bench(start="2021-01-04",end="2026-11-30"):
    s0=days.index(next(x for x in days if x>=start)); e0=max(i for i,x in enumerate(days) if x<=end)
    lv=np.cumprod(1+mret[s0+1:e0+1]); pk=np.maximum.accumulate(lv)
    return dict(fin=round(float(lv[-1]),3),mdd=round(float((lv/pk-1).min()),3))

TRIALS=0
variants=[("anchor_defer_BASE","defer","anchor"),("anchor_force_IDEALdiag","force","anchor"),
 ("anchor_susp_only_diag","susp_only","anchor"),("anchor_dn_only_diag","dn_only","anchor"),
 ("anchor_cap3_diag","cap3","anchor"),("anchor_cap5_diag","cap5","anchor"),("anchor_cap10_diag","cap10","anchor"),
 ("clean_defer","defer","clean"),("clean_force_IDEALdiag","force","clean"),
 ("random_defer","defer","random"),("random_force_diag","force","random")]
res={}
for tag,mode,entry in variants:
    o=run(mode=mode,entry=entry,curve=True,collect=(tag in ("anchor_defer_BASE","clean_defer","random_defer")))
    TRIALS+=1; res[tag]=o
    print(f"VAR {tag}: 0.25%={summ(o,0)} 0.5%={summ(o,1)} 1%={summ(o,2)}",flush=True)
base,ideal,clean,cleanf=res["anchor_defer_BASE"],res["anchor_force_IDEALdiag"],res["clean_defer"],res["clean_force_IDEALdiag"]
print(f"BENCH mainEQ {bench()} seg21-23 {bench(end='2023-12-29')} seg24-26 {bench(start='2024-01-02')}")
print(f"WEEKLY_T base_vs_bench {wt(base)} ideal_vs_bench {wt(ideal)} base_vs_ideal {wt(base,ideal)}")
print(f"WEEKLY_T clean_vs_bench {wt(clean)} clean_vs_cleanforce {wt(clean,cleanf)} base_vs_random {wt(base,res['random_defer'])}")
for tag,mode,entry in [("anchor_defer","defer","anchor"),("anchor_force","force","anchor"),
                        ("clean_defer","defer","clean"),("clean_force","force","clean")]:
    for seg,kw in [("2021-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))]:
        o=run(mode=mode,entry=entry,**kw); TRIALS+=1
        print(f"SEG {tag} {seg} 0.5%={summ(o,1)}")
    yr={}
    for y in range(2021,2027):
        o=run(mode=mode,entry=entry,start=f"{y}-01-01",end=(f"{y}-12-31" if y<2026 else "2026-11-30")); TRIALS+=1
        yr[y]=summ(o,1)["med"]
    print(f"YEARLY_indep_reset {tag} 0.5%med {yr}")
# ---- deferral anatomy on base trades (pooled 30 seeds) ----
for tag in ["anchor_defer_BASE","clean_defer","random_defer"]:
    tr=pd.DataFrame(res[tag]["trades"]); tr["extra"]=tr["ex"]-tr["exd"]
    # reason at scheduled exit day; encounters during (ent, exd]
    susp_at=np.array([not traded[int(r.exd),int(r.i)] if r.exd<=E else False for r in tr.itertuples()])
    dn_at=np.array([bool(dnS[int(r.exd),int(r.i)]) if r.exd<=E else False for r in tr.itertuples()])
    any_susp=np.array([bool((~traded[int(r.ent)+1:int(r.exd)+1,int(r.i)]).any()) for r in tr.itertuples()])
    any_dn=np.array([bool(dnS[int(r.ent)+1:int(r.exd)+1,int(r.i)].any()) for r in tr.itertuples()])
    n_susp=np.array([int((~traded[int(r.ent)+1:int(r.ex)+1,int(r.i)]).sum()) for r in tr.itertuples()])
    n_dn=np.array([int(dnS[int(r.ent)+1:int(r.ex)+1,int(r.i)].sum()) for r in tr.itertuples()])
    tr["susp_at"],tr["dn_at"],tr["any_susp"],tr["any_dn"]=susp_at,dn_at,any_susp,any_dn
    tr["n_susp_hold"],tr["n_dn_hold"]=n_susp,n_dn
    defer=tr[tr["extra"]>0]
    print(f"ANATOMY {tag}: n_pooled={len(tr)} ntr_med={int(np.median(res[tag]['ntr']))} "
          f"deferred={len(defer)} share={len(defer)/len(tr):.4f} "
          f"susp_at_sched={int(susp_at.sum())} share={susp_at.mean():.4f} dn_at_sched={int(dn_at.sum())} share={dn_at.mean():.4f} "
          f"both_at_sched={int((susp_at&dn_at).sum())}")
    print(f"ANATOMY {tag} during_hold_to_sched: any_susp_share={any_susp.mean():.4f} any_dn_share={any_dn.mean():.4f} "
          f"either_share={(any_susp|any_dn).mean():.4f}; to_actual_exit mean_susp_days={n_susp.mean():.3f} mean_dn_days={n_dn.mean():.3f}")
    if len(defer):
        print(f"ANATOMY {tag} extra_days: mean={defer['extra'].mean():.2f} med={defer['extra'].median():.0f} "
              f"p90={defer['extra'].quantile(0.9):.0f} max={defer['extra'].max()} "
              f"dist={defer['extra'].value_counts().sort_index().head(15).to_dict()} "
              f"slot_days_blocked_per_seed={len(defer)/30*defer['extra'].mean():.1f} share_of_slot_days={(tr['extra'].sum())/(len(tr)*10):.4f}")
        d_susp=defer[defer["susp_at"]]; d_dn=defer[defer["dn_at"]]
        for nm,dd_ in [("susp_trigger",d_susp),("dn_trigger",d_dn)]:
            if len(dd_):
                print(f"ANATOMY {tag} {nm}: n={len(dd_)} extra_mean={dd_['extra'].mean():.2f} extra_max={dd_['extra'].max()} "
                      f"r_defer_mean={dd_['r'].mean():.4f} r_sched_mean={dd_['r_sched'].mean():.4f} diff_mean={(dd_['r']-dd_['r_sched']).mean():.4f} "
                      f"diff_med={(dd_['r']-dd_['r_sched']).median():.4f} share_diff_pos={((dd_['r']-dd_['r_sched'])>0).mean():.3f}")
        print(f"ANATOMY {tag} deferred_paired: r_defer_mean={defer['r'].mean():.4f} r_sched_mean={defer['r_sched'].mean():.4f} "
              f"diff_mean={(defer['r']-defer['r_sched']).mean():.4f} diff_med={(defer['r']-defer['r_sched']).median():.4f} "
              f"share_diff_pos={((defer['r']-defer['r_sched'])>0).mean():.3f} "
              f"nondeferred_r_mean={tr[tr['extra']==0]['r'].mean():.4f} all_r_mean={tr['r'].mean():.4f} all_r_sched_mean={tr['r_sched'].mean():.4f}")
        # by year / segment
        tr["ey"]=[days[int(t)][:4] for t in tr["ent"]]
        for y,g in tr.groupby("ey"):
            print(f"ANATOMY {tag} year{y}: n={len(g)} defer_share={(g['extra']>0).mean():.4f} susp_at={g['susp_at'].mean():.4f} dn_at={g['dn_at'].mean():.4f} extra_mean_defer={g.loc[g['extra']>0,'extra'].mean() if (g['extra']>0).any() else 0:.2f}")
    if tag=="anchor_defer_BASE": base_tr=tr
# seed0 best/worst 10 (base), annotated
t0=base_tr[base_tr["seed"]==0].copy(); t0["r_net05"]=t0["r"]-0.005
def show(df,title):
    print(title)
    for r in df.itertuples():
        i=int(r.i)
        print(f"  {syms[i]} {name_of.get(syms[i],'未核实')} ent={days[int(r.ent)]} sched={days[int(r.exd)]} ex={days[int(r.ex)]} "
              f"extra={int(r.extra)} susp_at={bool(r.susp_at)} dn_at={bool(r.dn_at)} n_susp={int(r.n_susp_hold)} n_dn={int(r.n_dn_hold)} "
              f"r_net05={r.r_net05:.4f} r_sched_net05={r.r_sched-0.005:.4f} bench_hold={np.prod(1+mret[int(r.ent)+1:int(r.ex)+1])-1:.4f}")
show(t0.nlargest(10,"r_net05"),"BEST10 seed0 base")
show(t0.nsmallest(10,"r_net05"),"WORST10 seed0 base")
d0=t0[t0["extra"]>0]
print(f"SEED0 deferred n={len(d0)}/{len(t0)}")
if len(d0):
    show(d0.nlargest(min(10,len(d0)),"r_net05"),"BEST deferred seed0")
    show(d0.nsmallest(min(10,len(d0)),"r_net05"),"WORST deferred seed0")

# distinct deferred events (pooled seeds repeat same picks; independence check)
for tag in ["anchor_defer_BASE","clean_defer","random_defer"]:
    tr=pd.DataFrame(res[tag]["trades"]); tr["extra"]=tr["ex"]-tr["exd"]
    dd_=tr[tr["extra"]>0].drop_duplicates(["i","ent"])
    print(f"DISTINCT {tag}: pooled_deferred={int((tr['extra']>0).sum())} distinct_i_ent={len(dd_)} distinct_i={dd_['i'].nunique()}")
    for r in dd_.sort_values("ent").itertuples():
        i=int(r.i)
        print(f"  DISTINCT_EV {tag} {syms[i]} {name_of.get(syms[i],'未核实')} ent={days[int(r.ent)]} sched={days[int(r.exd)]} ex={days[int(r.ex)]} extra={int(r.extra)} r={r.r:.4f} r_sched={r.r_sched:.4f} diff={r.r-r.r_sched:.4f} seeds_hit={int(((tr['i']==i)&(tr['ent']==r.ent)).sum())}")
print(f"TRIALS this_run_variants_plus_seg_year={TRIALS} (no param search; 62 params inherited from prior ~15000-set search, 62/348 reports)")
print("NOTE force/susp_only/dn_only/cap-after-blocked exits are non-executable diagnostics; anchor entry has 348 same-day misalignment; clean_defer is the T+1-executable calibre (close fill + luS skip approx, slippage 未核实)")
