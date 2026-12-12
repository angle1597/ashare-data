#!/usr/bin/env python3
"""1067-1071 descriptive batch. Engine helper981 frozen legs, zero new params, trials=1 each.
1067 cold gate-off diagnostic candidate hold10 vs gate-on (all candidates, no slots).
1068 panic entry delay +1 day diagnostic (same picks top3 per trigger, hold10).
1069 W4 open-ratio half bands event-level.
1070 combo monthly rebalance turnover/cost drag by year (30 seeds).
1071 three-leg same-day active overlap vs independence (seed0 intervals)."""
import os,hashlib,warnings,importlib.util,json
warnings.filterwarnings('ignore')
import numpy as np,pandas as pd
spec=importlib.util.spec_from_file_location("h981",os.path.expanduser('~/workspace/helper981/run.py'))
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
Panel,run_cold,run_w4,run_panic,w4_events=h.Panel,h.run_cold,h.run_w4,h.run_panic,h.w4_events
combine,summarize,weekly_log,mdd,stats,panic_picks=h.combine,h.summarize,h.weekly_log,h.mdd,h.stats,h.panic_picks
COSTS=[0.0025,0.005,0.01]
def sha(f):return hashlib.sha256(open(f,'rb').read()).hexdigest()
ext=os.path.expanduser('~/workspace/helper942')
p=Panel(f"{ext}/cache_full5_v3_ext.npz",f"{ext}/bs_aligned_v3_ext.npz")
for f in p.files:print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
a=p.di["2021-01-04"];b=p.di["2026-12-11"];dates=p.days[a:b+1];ret_dates=dates[1:]
ret_yrs=np.array([int(x[:4]) for x in ret_dates]);yrs=np.array([int(x[:4]) for x in dates])
by=w4_events(p,a,b)
print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signals={sum(len(v) for v in by.values())} panic_days={int((p.nDN[a:b]>=50).sum())}")
ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]);ew_w=weekly_log(ew,dates)
print(f"EW term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
store={}
for cost in COSTS:
    legs={};tr={}
    for leg in ("cold","w4","panic"):
        seeds=range(30) if leg!="panic" else [0];eqs=[]
        for sd in seeds:
            if leg=="cold":eq,t=run_cold(p,a,b,cost,sd)
            elif leg=="w4":eq,t=run_w4(p,a,b,cost,sd,by)
            else:eq,t,_=run_panic(p,a,b,cost,sd)
            eqs.append(eq);tr.setdefault(leg,[]).append(t)
        legs[leg]=np.array(eqs)
        tm,t10,t90=stats(legs[leg][:,-1])
        print(f"LEG {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(tr[leg][0])}")
    eqs=[];turns=[]
    for sd in range(30):
        lr=np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
        eq,tn,_=combine(lr,dates,"eq",cost);eqs.append(eq);turns+=tn
    eqs=np.array(eqs);store[cost]=(legs,eqs,tr)
    print(f"COMBO cost={cost:.3%} term_med={np.median(eqs[:,-1]):.4f} p10={np.percentile(eqs[:,-1],10):.4f} p90={np.percentile(eqs[:,-1],90):.4f} mdd_med={stats([mdd(e) for e in eqs])[0]:.4f} turn_mean={np.mean(turns):.4f} n_rebal={len(turns)//30}")
    if cost==0.005:
        summarize("eq3net cost=0.500%",eqs,dates,ret_yrs,ew_w)
        for leg in ("cold","w4","panic"):summarize(f"{leg} cost=0.500%",legs[leg],dates,ret_yrs,ew_w)
assert abs(np.median(store[0.005][1][:,-1])-2.6656)<5e-5
assert abs(np.median(store[0.005][0]["cold"][:,-1])-1.9978)<5e-5
assert abs(np.median(store[0.005][0]["w4"][:,-1])-3.4146)<5e-5
assert abs(store[0.005][0]["panic"][0,-1]-2.2082)<5e-5
print("ASSERT combo/cold/w4/panic 0.5% term medians match 1061: 2.6656/1.9978/3.4146/2.2082")

def summ_rets(name,r):
    r=np.asarray(r,float);r=r[np.isfinite(r)]
    if len(r)==0:print(f"{name} n=0");return
    print(f"{name} n={len(r)} win={np.mean(r>0):.4f} mean_net={r.mean():.4f} med_net={np.median(r):.4f} p10={np.percentile(r,10):.4f} p90={np.percentile(r,90):.4f}")

# 1067 gate on/off candidate diagnostic, hold10 close-to-close, cost 0.5%
print("==1067 cold gate diagnostic: candidates maskA[t-1]&traded[t]&~luS[t], entry t close, exit t+10 close (no deferral, no slots), net=gross-0.005; gate=above[t-1]==")
for gate in (True,False):
    allr=[];byyr={}
    for t in range(a,b-9):
        if bool(p.above[t-1])!=gate:continue
        cand=np.where(p.maskA[t-1]&p.traded[t]&~p.luS[t])[0]
        if len(cand)==0:continue
        r=p.P[t+10,cand]/p.P[t,cand]-1-0.005
        allr.append(r);byyr.setdefault(int(dates[t-a][:4]),[]).append(r)
    allr=np.concatenate(allr) if allr else np.array([])
    summ_rets(f"GATE1067 {'on' if gate else 'off'}",allr)
    for y in sorted(byyr):summ_rets(f"GATE1067 {'on' if gate else 'off'} yr{y}",np.concatenate(byyr[y]))

# 1068 panic delay
print("==1068 panic delay diagnostic: trigger nDN[t-1]>=50, picks=panic_picks(t-1) top3 filtered at entry day (finite C,R<9.5%), entry t vs t+1 close, exit entry+10 close no deferral, net=gross-0.005; overlapping triggers counted per trigger==")
for delay in (0,1):
    allr=[];byyr={}
    for t in range(a,b-10):
        if p.nDN[t-1]<50:continue
        en=t+delay
        pool=[i for i in panic_picks(p,t-1) if np.isfinite(p.C[en,i]) and p.R[en,i]<0.095][:3]
        if not pool:continue
        r=np.array([p.Cf[en+10,i]/p.Cf[en,i]-1-0.005 for i in pool])
        allr.append(r);byyr.setdefault(int(dates[t-a][:4]),[]).append(r)
    summ_rets(f"PANIC1068 delay{delay}",np.concatenate(allr))
    for y in sorted(byyr):summ_rets(f"PANIC1068 delay{delay} yr{y}",np.concatenate(byyr[y]))

# 1069 W4 half bands event level
print("==1069 W4 half bands event-level all signals, gross=Cf[exit]/O[entry]-1, net=gross-0.005 (no lot fraction)==")
ev=[]
for en,lst in by.items():
    for i,op,x in lst:ev.append((en,i,op,p.Cf[x,i]/p.O[en,i]-1-0.005))
for lo,hi,lab in [(0.96,0.965,"lo[0.960,0.965)"),(0.965,0.970001,"hi[0.965,0.970]")]:
    r=np.array([e[3] for e in ev if lo<=e[2]<hi]);summ_rets(f"W4BAND1069 {lab}",r)
    for y in range(2021,2027):
        r=np.array([e[3] for e in ev if lo<=e[2]<hi and int(p.days[e[0]][:4])==y]);summ_rets(f"W4BAND1069 {lab} yr{y}",r)

# 1070 rebalance turnover/cost by year
print("==1070 combo monthly rebalance: tau=one-way turnover at month-first prior close, cost drag approx sum(tau*c) per year (additive approx, exact deduction multiplicative tau*c each rebal), 30 seeds median==")
legs=store[0.005][0]
per_seed=[]
for sd in range(30):
    lr=np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
    # replicate combine to get turn dates
    R=lr.T;months=[d[:7] for d in dates];w=np.array([1/3]*3);rec=[]
    for t in range(len(R)):
        if months[t+1]!=months[t]:
            target=np.array([1/3]*3);turn=float(np.abs(target-w).sum()/2);rec.append((dates[t+1],turn));w=target
        r=float(w@R[t]);w=w*(1+R[t])/(1+r)
    per_seed.append(rec)
for y in range(2021,2027):
    taus=np.array([[tn for d,tn in rec if int(d[:4])==y] for rec in per_seed],dtype=float)
    if taus.size==0:continue
    print(f"REBAL1070 yr{y} n_rebal={taus.shape[1]} tau_sum_med={np.median(taus.sum(1)):.4f} tau_mean_med={np.median(taus.mean(1)):.4f} drag_0.25pct={np.median(taus.sum(1))*0.0025:.4f} drag_0.5pct={np.median(taus.sum(1))*0.005:.4f} drag_1pct={np.median(taus.sum(1))*0.01:.4f}")
taus=np.array([[tn for d,tn in rec] for rec in per_seed],dtype=float)
print(f"REBAL1070 all n_rebal={taus.shape[1]} tau_sum_med={np.median(taus.sum(1)):.4f} tau_mean_med={np.median(taus.mean(1)):.4f} drag_0.5pct_total_approx={np.median(taus.sum(1))*0.005:.4f}")

# 1071 overlap seed0
print("==1071 active-day overlap seed0: active=entry..exit inclusive from trades (cold/w4/panic 0.5%), share of window days; indep=product of marginals==")
tr=store[0.005][2];act={}
for leg in ("cold","w4","panic"):
    m=np.zeros(b-a+1,bool)
    for t_ in tr[leg][0]:
        en,x=t_[0],t_[1];m[max(en,a)-a:min(x,b)-a+1]=True
    act[leg]=m
for y in list(range(2021,2027))+[0]:
    m=np.ones(b-a+1,bool) if y==0 else (yrs==y)
    s={leg:act[leg][m].mean() for leg in act}
    line=f"OVERLAP1071 {'all' if y==0 else y} ndays={int(m.sum())} "+" ".join(f"{leg}={s[leg]:.4f}" for leg in act)
    for l1,l2 in [("cold","w4"),("cold","panic"),("w4","panic")]:
        ov=(act[l1]&act[l2])[m].mean();line+=f" {l1}&{l2}={ov:.4f}(indep{s[l1]*s[l2]:.4f},ratio{ov/(s[l1]*s[l2]) if s[l1]*s[l2]>0 else float('nan'):.3f})"
    line+=f" all3={(act['cold']&act['w4']&act['panic'])[m].mean():.4f} none={(~act['cold']&~act['w4']&~act['panic'])[m].mean():.4f}"
    print(line)
print("DONE trials=1 each, descriptive only, no parameter search, paper only")
