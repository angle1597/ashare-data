#!/usr/bin/env python3
"""25: cold-pool definition scan (amount pct / turnover pct, 5 tiers each).
Mechanism first: neglected stocks (low amount / low turnover) with deep 60d
drawdown but 20d relative strength; forced/impatient sellers + hot-money
abandonment leave a neglect discount that marginal buying repairs. If the
effect is real, tightening/loosening the neglect threshold one tier should
not flip the result (flat neighbourhood); an isolated peak is mining noise.
Analyst coverage / institutional holding: NO verified point-in-time panel in
local v2 data -> marked unverified, not scanned, not fabricated.
Predeclared rules (before running):
 tiers b in [0.05,0.10,0.15,0.20,0.30] for amt20 pct (A), turn20 pct (T,
 replaces amt leg), and cross A x T (25, both legs). Other D legs fixed:
 r20 pct>0.6, off60 pct<=0.2, gate bench>20dMA on entry day, T signal ->
 T+1 close buy (lag1, T+1-executable), K=8, H=10, seeds 0..29.
 Baseline A_0.20 must reproduce 62: 0.5% med 2.535 p10 2.185 mdd -0.216.
 Flat/adoptable: interior tier(s) only (neighbours on both sides), candidate
 and ALL neighbours both segments (2021-23/2024-26, indep reruns, 0.5%) >1,
 min neighbour full med / candidate full med >=0.70 (peak rejection).
 Rank adoptable by min(early,late) then full med. Peak config reported only.
Trials: 35 distinct configs + rolling-OOS 3x35 train evals + 1 random control;
 plus prior ~15000-set search that produced D (selection bias not erased).
Data: cache_full5_v2 + bs_aligned_v2 (real isST) + turn_aligned_v2.
"""
import json, os, datetime as dt, itertools
import warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy import stats
W=os.path.expanduser("~/workspace/18w-work"); OUT=os.path.dirname(os.path.abspath(__file__))
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV"); days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True); ISST=bs["isST"].astype(bool); AMT_BS=bs["amt"].astype(float)
tn=np.load(f"{W}/turn_aligned_v2.npz",allow_pickle=True)
assert list(tn["days"])==days and list(tn["syms"])==syms
TURN=tn["turn"].astype(float)
print(f"DATA v2 T={T} N={N} {days[0]}..{days[-1]} turn finite share {np.isfinite(TURN).mean():.4f} turn med(finite) {np.nanmedian(TURN):.4f}")
print("ANALYST/INST: unverified - no verified point-in-time panel in local v2 data; not scanned")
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
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
# turn20: 20d mean of daily turnover % over traded finite days; require >=15 obs
tv=np.where(traded&np.isfinite(TURN),TURN,0.0); tc=(traded&np.isfinite(TURN)).astype(float)
turn20=np.where(rsum(tc,20)>=15, rsum(tv,20)/np.maximum(rsum(tc,20),1), np.nan)
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"): hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t]&np.isfinite(x[t]))[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
r20p=pct(r20,elig); amtp=pct(amt20,elig); offp=pct(off60,elig); turnp=pct(turn20,elig)
base_legs=elig&(r20p>0.6)&(offp<=0.2)
TIERS=[0.05,0.10,0.15,0.20,0.30]
CONFIGS={}
for b in TIERS: CONFIGS[f"A_{b:.2f}"]=base_legs&(amtp<=b)
for b in TIERS: CONFIGS[f"T_{b:.2f}"]=base_legs&(turnp<=b)
for a,t in itertools.product(TIERS,TIERS): CONFIGS[f"X_a{a:.2f}_t{t:.2f}"]=base_legs&(amtp<=a)&(turnp<=t)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); above=lvl>pd.Series(lvl).rolling(20).mean().values
s=days.index(next(x for x in days if x>="2021-01-04")); e=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} {e-s+1} trading days")
print(f"FUNNEL elig/day mean {elig[s:e+1].sum(1).mean():.1f} | r20+off legs/day mean {base_legs[s:e+1].sum(1).mean():.2f} zero-days {int((base_legs[s:e+1].sum(1)==0).sum())} | turn20 finite among elig {np.isfinite(turn20[s:e+1][elig[s:e+1]]).mean():.4f}")
# overlap A0.2 vs T0.2 (descriptive, candidate-days in window)
a2=CONFIGS["A_0.20"][s:e+1]; t2=CONFIGS["T_0.20"][s:e+1]
print(f"OVERLAP A_0.20 cand-days {int(a2.sum())} T_0.20 {int(t2.sum())} both {int((a2&t2).sum())} jaccard {(a2&t2).sum()/max((a2|t2).sum(),1):.4f}")
COSTS=(0.0,0.0025,0.005,0.01,0.015,0.02)
def run(mask_,K=8,Hd=10,costs=COSTS,start="2021-01-04",end="2026-11-30",nsim=30,curve=False):
    s0=days.index(next(x for x in days if x>=start)); e0=max(i for i,x in enumerate(days) if x<=end)
    cands=[None]*T
    for t in range(s0,e0):
        if not above[t]: continue
        idx=np.where(mask_[t-1]&traded[t]&~luS[t]&elig[t])[0]
        if len(idx): cands[t]=idx
    nc=len(costs); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim); curves=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((e0-s0+1,nc)); n=0
        for t in range(s0,e0+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e0):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(costs)); hold[j]=-1; n+=1
            if t<e0 and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*(1+P[t,hold[j]]/P[ent[j],hold[j]]-1)
            eq[t-s0]=v.sum(0)
        fin[k]=eq[-1]; mdd[k]=(eq/np.maximum.accumulate(eq,0)-1).min(0); ntr[k]=n
        if curve: curves.append(eq)
    out=dict(fin=fin,mdd=mdd,ntr=ntr,s=s0,e=e0,yrs=(e0-s0)/243)
    if curve: out["curves"]=np.array(curves)
    return out
def summ(o,ci=2):
    f=o["fin"][:,ci]
    return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),mdd=round(float(np.median(o["mdd"][:,ci])),3),
                ntr=int(np.median(o["ntr"])))
def breakeven(o):
    vals=np.median(o["fin"],axis=0); cs=np.array(COSTS)
    for i in range(len(cs)-1):
        if (vals[i]-1)*(vals[i+1]-1)<=0 and vals[i]!=vals[i+1]:
            return round(float(cs[i]+(1-vals[i])*(cs[i+1]-cs[i])/(vals[i+1]-vals[i])),4)
    return None
def weekly(o,ci=2,other=None):
    cur=np.median(o["curves"][:, :, ci],axis=0); dd=np.array(days[o["s"]:o["e"]+1])
    def wk_series(vals,is_logret=False):
        wk={}
        lr=vals if is_logret else np.diff(np.log(vals))
        for i,dstr in enumerate(dd[1:]):
            key=dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key]=wk.get(key,0.0)+lr[i]
        return np.array([wk[k] for k in sorted(wk)])
    a=wk_series(cur)
    b=wk_series(mret[o["s"]+1:o["e"]+1],True) if other is None else wk_series(np.median(other["curves"][:,:,ci],axis=0))
    t,p=stats.ttest_rel(a,b)
    return dict(n_weeks=len(a),t=round(float(t),2),p=round(float(p),4),mean_wk_excess=round(float(np.mean(a-b)),4))
def yearly(o,ci=2):
    cur=o["curves"][:,:,ci]; dd=np.array(days[o["s"]:o["e"]+1]); yr={}
    for y in range(2021,2027):
        idx=np.where([x[:4]==str(y) for x in dd])[0]
        if not len(idx): continue
        rr=cur[:,idx[-1]]/cur[:,max(idx[0]-1,0)]-1 if y>2021 else cur[:,idx[-1]]-1
        yr[y]=(round(float(np.median(rr)),3),round(float(np.percentile(rr,10)),3))
    return yr
def bench_stats(start="2021-01-04",end="2026-11-30"):
    s0=days.index(next(x for x in days if x>=start)); e0=max(i for i,x in enumerate(days) if x<=end)
    lv=np.cumprod(1+mret[s0+1:e0+1]); dd=np.array(days[s0:e0+1]); by={}; prev=1.0
    for y in range(2021,2027):
        idx=np.where([x[:4]==str(y) for x in dd[1:]])[0]
        if len(idx): by[y]=round(float(lv[idx[-1]]/prev-1),3); prev=lv[idx[-1]]
    return dict(fin=round(float(lv[-1]),3),mdd=round(float((lv/np.maximum.accumulate(lv)-1).min()),3),by_year=by)
RES={}; rows={}
for name,mask_ in CONFIGS.items():
    o=run(mask_,curve=True); early=run(mask_,end="2023-12-29"); late=run(mask_,start="2024-01-02")
    cand=mask_[s:e+1].sum(1)
    rows[name]=dict(cand_day=round(float(cand.mean()),2),zero_days=int((cand==0).sum()),
        c025=summ(o,1),c05=summ(o,2),c10=summ(o,3),early=summ(early,2),late=summ(late,2),
        weekly_vs_bench=weekly(o),breakeven=breakeven(o),yearly=yearly(o))
    r=rows[name]
    print(f"CFG {name}: cand/day {r['cand_day']} zero {r['zero_days']} ntr {r['c05']['ntr']} "
          f"med025 {r['c025']['med']} med05 {r['c05']['med']} p10 {r['c05']['p10']} p90 {r['c05']['p90']} med10 {r['c10']['med']} "
          f"mdd {r['c05']['mdd']} early {r['early']['med']} late {r['late']['med']} wk_t {r['weekly_vs_bench']['t']} be {r['breakeven']}",flush=True)
    if name=="A_0.20": base_o=o
BENCH=bench_stats(); print(f"BENCH main-board EQW {BENCH} early {bench_stats(end='2023-12-29')} late {bench_stats(start='2024-01-02')}")
rc=run(elig,curve=True); print(f"RANDOM-CONTROL gated {summ(rc)} weekly_vs_bench {weekly(rc)}")
# neighbourhood / flatness (predeclared)
def neighbours(name):
    if name.startswith("A_") or name.startswith("T_"):
        fam=name[0]; i=TIERS.index(float(name[2:]))
        if i==0 or i==len(TIERS)-1: return None
        return [f"{fam}_{TIERS[i-1]:.2f}",f"{fam}_{TIERS[i+1]:.2f}"]
    a=float(name[3:7]); t=float(name[9:13]); i=TIERS.index(a); j=TIERS.index(t)
    if i in (0,len(TIERS)-1) or j in (0,len(TIERS)-1): return None
    return [f"X_a{TIERS[i-1]:.2f}_t{t:.2f}",f"X_a{TIERS[i+1]:.2f}_t{t:.2f}",f"X_a{a:.2f}_t{TIERS[j-1]:.2f}",f"X_a{a:.2f}_t{TIERS[j+1]:.2f}"]
adopt=[]
for name,r in rows.items():
    nb=neighbours(name)
    if nb is None: continue
    flat_ratio=min(rows[n]["c05"]["med"] for n in nb)/r["c05"]["med"]
    both=all(rows[x]["early"]["med"]>1 and rows[x]["late"]["med"]>1 for x in [name]+nb)
    ok=bool(both and flat_ratio>=0.70)
    print(f"FLAT {name}: neighbours {nb} min_nb_med {min(rows[n]['c05']['med'] for n in nb)} flat_ratio {flat_ratio:.3f} both_segments_all>1 {both} adoptable {ok} min_seg {min(r['early']['med'],r['late']['med'])}")
    if ok: adopt.append((min(r["early"]["med"],r["late"]["med"]),r["c05"]["med"],name))
adopt.sort(reverse=True)
peak=max(rows,key=lambda n:rows[n]["c05"]["med"])
print(f"ADOPTABLE ranked {adopt}")
print(f"PEAK (report only, not adopted unless ranked first above) {peak} med05 {rows[peak]['c05']['med']} early {rows[peak]['early']['med']} late {rows[peak]['late']['med']}")
rep=adopt[0][2] if adopt else "A_0.20"
print(f"REPRESENTATIVE {rep} (top adoptable by min-segment; baseline A_0.20 if none)")
rep_o=run(CONFIGS[rep],curve=True) if rep!="A_0.20" else base_o
print(f"REP yearly {yearly(rep_o)} weekly_vs_bench {weekly(rep_o)} weekly_vs_random {weekly(rep_o,other=rc)} weekly_vs_baseline {weekly(rep_o,other=base_o) if rep!='A_0.20' else 'same'}")
print(f"BASE yearly {yearly(base_o)} weekly_vs_bench {weekly(base_o)} weekly_vs_random {weekly(base_o,other=rc)}")
# monthly concentration for rep
cur=np.median(rep_o["curves"][:,:,2],axis=0); dd=np.array(days[s:e+1]); months=sorted(set(x[:7] for x in dd))
prev=1.0; lm={}
for mo in months:
    idx=np.where([x[:7]==mo for x in dd])[0]; lm[mo]=float(np.log(cur[idx[-1]]/prev)); prev=float(cur[idx[-1]])
tot=sum(lm.values()); top3=sorted(lm.items(),key=lambda kv:-kv[1])[:3]
print(f"CONC rep top3 {[(k,round(float(np.exp(v)-1),4)) for k,v in top3]} share_log {sum(v for _,v in top3)/tot:.4f} terminal_wo_top3 {np.exp(tot-sum(v for _,v in top3)):.3f} pos_months {sum(1 for v in lm.values() if v>0)}/{len(months)} worst_month {min(lm,key=lm.get)} {np.exp(min(lm.values()))-1:.4f}")
# rolling OOS: choose among 35 on train 3y (10 seeds), test next year (30)
WF={}
for y in (2024,2025,2026):
    sc=[]
    for name,mask_ in CONFIGS.items():
        o=run(mask_,nsim=10,start=f"{y-3}-01-01",end=f"{y-1}-12-31")
        sc.append((float(np.median(o["fin"][:,2])),name))
    sc.sort(reverse=True); chosen=sc[0][1]
    te=dict(start=f"{y}-01-01",end="2026-11-30" if y==2026 else f"{y}-12-31")
    WF[y]=dict(chosen=chosen,train_med=round(sc[0][0],3),
        test=summ(run(CONFIGS[chosen],**te)),fixed_rep=summ(run(CONFIGS[rep],**te)),
        fixed_base=summ(run(CONFIGS["A_0.20"],**te)))
    print(f"WF {y}: {WF[y]}",flush=True)
for key in ("test","fixed_rep","fixed_base"):
    print(f"WF cumulative {key} {np.prod([WF[y][key]['med'] for y in WF]):.3f}")
print(f"TRIALS distinct_configs 35 (A5+T5+X25; A_0.20=baseline) + rolling train evals 105 + random 1; analyst/inst 0 (unverified); prior ~15000-set search inherited")
RES=dict(rows=rows,bench=BENCH,random=summ(rc),adoptable=adopt,peak=peak,representative=rep,
         wf={str(k):v for k,v in WF.items()},
         meta=dict(tiers=TIERS,window="2021-01-04..2026-11-30",analyst_inst="unverified, not scanned"))
json.dump(RES,open(f"{OUT}/results.json","w"),ensure_ascii=False,indent=1,default=str)
pd.DataFrame([dict(config=k,cand_day=v["cand_day"],zero_days=v["zero_days"],ntr=v["c05"]["ntr"],
    med025=v["c025"]["med"],med05=v["c05"]["med"],p10=v["c05"]["p10"],p90=v["c05"]["p90"],med10=v["c10"]["med"],
    mdd=v["c05"]["mdd"],early=v["early"]["med"],late=v["late"]["med"],wk_t=v["weekly_vs_bench"]["t"],
    breakeven=v["breakeven"]) for k,v in rows.items()]).to_csv(f"{OUT}/scan.csv",index=False)
print("SAVED results.json scan.csv")
