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
# 1072 W4 bands 2026 monthly
print("==1072 W4 bands 2026 monthly event-level net=gross-0.005==")
ev=[]
for en,lst in by.items():
    for i,op,x in lst:ev.append((en,i,op,p.Cf[x,i]/p.O[en,i]-1-0.005))
for m in range(1,13):
    for lo,hi,lab in [(0.96,0.965,"lo"),(0.965,0.970001,"hi")]:
        r=np.array([e[3] for e in ev if lo<=e[2]<hi and p.days[e[0]][:4]=="2026" and int(p.days[e[0]][5:7])==m])
        summ_rets(f"W4M1072 2026-{m:02d} {lab}",r)
for lab,lo,hi in [("lo",0.96,0.965),("hi",0.965,0.970001)]:
    r=np.array([e[3] for e in ev if lo<=e[2]<hi and p.days[e[0]][:4]=="2026"]);summ_rets(f"W4M1072 2026all {lab}",r)
    r=np.array([e[3] for e in ev if lo<=e[2]<hi and p.days[e[0]][:4]!="2026"]);summ_rets(f"W4M1072 2021-25 {lab}",r)
# 1073 panic delay by depth
print("==1073 panic delay by trigger depth nDN[t-1] 50-99/>=100, same picks, net=gross-0.005==")
for dlo,dhi,lab in [(50,100,"50-99"),(100,10**9,">=100")]:
    for delay in (0,1):
        allr=[];byyr={}
        for t in range(a,b-10):
            if not (dlo<=p.nDN[t-1]<dhi):continue
            en=t+delay
            pool=[i for i in panic_picks(p,t-1) if np.isfinite(p.C[en,i]) and p.R[en,i]<0.095][:3]
            if not pool:continue
            r=np.array([p.Cf[en+10,i]/p.Cf[en,i]-1-0.005 for i in pool]);allr.append(r);byyr.setdefault(int(dates[t-a][:4]),[]).append(r)
        summ_rets(f"PANIC1073 depth{lab} delay{delay}",np.concatenate(allr) if allr else np.array([]))
        for y in sorted(byyr):summ_rets(f"PANIC1073 depth{lab} delay{delay} yr{y}",np.concatenate(byyr[y]))
# 1074 combo zero rebalance cost counterfactual (legs at 0.5%)
print("==1074 combo rebalance cost 0 vs 0.005, legs fixed 0.5%, 30 seeds==")
legs=store[0.005][0]
for rc in (0.0,0.005):
    eqs=[]
    for sd in range(30):
        lr=np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
        eq,_,_=combine(lr,dates,"eq",rc);eqs.append(eq)
    eqs=np.array(eqs)
    print(f"COMBO1074 rebal_cost={rc:.3%} term_med={np.median(eqs[:,-1]):.4f} p10={np.percentile(eqs[:,-1],10):.4f} p90={np.percentile(eqs[:,-1],90):.4f} mdd_med={stats([mdd(e) for e in eqs])[0]:.4f}")
    for y in range(2021,2027):
        m=ret_yrs==y;fac=np.median(np.prod(1+(eqs[:,1:]/eqs[:,:-1]-1)[:,m],axis=1))
        print(f"COMBO1074 rebal_cost={rc:.3%} yr{y} factor_med={fac:.4f}")
# 1075 cold candidate count tercile vs fwd10, yearly
print("==1075 cold gate-on candidate count within-year tercile (by day) vs candidate fwd10 net, pooled candidates==")
rows=[]
for t in range(a,b-9):
    if not bool(p.above[t-1]):continue
    cand=np.where(p.maskA[t-1]&p.traded[t]&~p.luS[t])[0]
    if len(cand)==0:continue
    rows.append((int(dates[t-a][:4]),len(cand),p.P[t+10,cand]/p.P[t,cand]-1-0.005))
for y in list(range(2021,2027))+[0]:
    sub=[r for r in rows if y==0 or r[0]==y]
    if not sub:continue
    cnts=np.array([r[1] for r in sub]);q1,q2=np.percentile(cnts,[33.333,66.667])
    print(f"COLD1075 {'all' if y==0 else y} gate_days={len(sub)} cnt_p33={q1:.2f} cnt_p67={q2:.2f} cnt_med={np.median(cnts):.2f}")
    for lab,cond in [("lo",lambda c:c<=q1),("mid",lambda c:q1<c<=q2),("hi",lambda c:c>q2)]:
        rr=[r[2] for r in sub if cond(r[1])]
        summ_rets(f"COLD1075 {'all' if y==0 else y} {lab}",np.concatenate(rr) if rr else np.array([]))
# 1076 active leg count vs combo daily return (seed0)
print("==1076 active leg count seed0 (entry..exit inclusive) vs combo seed0 daily return dated dates[1:]==")
tr=store[0.005][2];act={}
for leg in ("cold","w4","panic"):
    m=np.zeros(b-a+1,bool)
    for t_ in tr[leg][0]:m[max(t_[0],a)-a:min(t_[1],b)-a+1]=True
    act[leg]=m
nact=(act["cold"].astype(int)+act["w4"].astype(int)+act["panic"].astype(int))[1:]
combo0=store[0.005][1][0];cret=combo0[1:]/combo0[:-1]-1
for y in list(range(2021,2027))+[0]:
    ym=np.ones(len(cret),bool) if y==0 else (ret_yrs==y)
    for k in range(4):
        r=cret[ym&(nact==k)]
        if len(r):print(f"ACTIVE1076 {'all' if y==0 else y} legs{k} ndays={len(r)} share={len(r)/ym.sum():.4f} mean={r.mean():.6f} vol={r.std(ddof=1) if len(r)>1 else 0:.6f} win={np.mean(r>0):.4f}")
        else:print(f"ACTIVE1076 {'all' if y==0 else y} legs{k} ndays=0")
# 1077 cold slot utilization seed0 yearly
print("==1077 cold slot utilization seed0: concurrent holdings/8 per day==")
slots=np.zeros(b-a+1)
for t_ in tr["cold"][0]:slots[max(t_[0],a)-a:min(t_[1],b)-a+1]+=1
for y in list(range(2021,2027))+[0]:
    m=np.ones(b-a+1,bool) if y==0 else (yrs==y);s=slots[m]
    print(f"SLOT1077 {'all' if y==0 else y} ndays={int(m.sum())} mean_slots={s.mean():.4f} util={s.mean()/8:.4f} full_share={np.mean(s>=8):.4f} zero_share={np.mean(s==0):.4f} p90={np.percentile(s,90):.2f}")
# 1078 sign agreement of leg daily returns on combo up/down days (seed0 legs)
print("==1078 leg daily return sign agreement seed0, combo up/down days==")
lr0=np.array([legs["cold"][0][1:]/legs["cold"][0][:-1]-1,legs["w4"][0][1:]/legs["w4"][0][:-1]-1,legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
for y in list(range(2021,2027))+[0]:
    ym=np.ones(len(cret),bool) if y==0 else (ret_yrs==y)
    for lab,cond in [("up",cret>0),("down",cret<0)]:
        m=ym&cond
        if m.sum()==0:continue
        pos=(lr0[:,m]>0).mean(axis=1);neg=(lr0[:,m]<0).mean(axis=1);zero=(lr0[:,m]==0).mean(axis=1)
        print(f"SIGN1078 {'all' if y==0 else y} combo_{lab} ndays={int(m.sum())} pos_share cold/w4/panic={pos[0]:.4f}/{pos[1]:.4f}/{pos[2]:.4f} neg={neg[0]:.4f}/{neg[1]:.4f}/{neg[2]:.4f} zero={zero[0]:.4f}/{zero[1]:.4f}/{zero[2]:.4f}")
# 1079 W4 next-day (exit+1) diagnostic
print("==1079 W4 hold extension diagnostic: entry open to exit close (orig) vs exit+1 close, event-level net-0.005, descriptive only==")
for extra in (0,1,2):
    allr=[];byyr={}
    for en,lst in by.items():
        for i,op,x in lst:
            if x+extra>b:continue
            r=p.Cf[x+extra,i]/p.O[en,i]-1-0.005;allr.append(r);byyr.setdefault(int(p.days[en][:4]),[]).append(r)
    summ_rets(f"W4EXT1079 extra{extra}",np.array(allr))
    for y in sorted(byyr):summ_rets(f"W4EXT1079 extra{extra} yr{y}",np.array(byyr[y]))
# 1080 panic candidate fwd curve 5/10/20
print("==1080 panic picks fwd 5/10/20 close-to-close net-0.005 (same picks/entry, descriptive)==")
for hold in (5,10,20):
    allr=[];byyr={}
    for t in range(a,b-hold):
        if p.nDN[t-1]<50:continue
        pool=[i for i in panic_picks(p,t-1) if np.isfinite(p.C[t,i]) and p.R[t,i]<0.095][:3]
        if not pool:continue
        r=np.array([p.Cf[t+hold,i]/p.Cf[t,i]-1-0.005 for i in pool]);allr.append(r);byyr.setdefault(int(dates[t-a][:4]),[]).append(r)
    summ_rets(f"PANIC1080 hold{hold}",np.concatenate(allr))
    for y in sorted(byyr):summ_rets(f"PANIC1080 hold{hold} yr{y}",np.concatenate(byyr[y]))
# 1081 cold candidate fwd curve 5/10/20
print("==1081 cold gate-on candidates fwd 5/10/20 net-0.005 pooled candidates, descriptive==")
for hold in (5,10,20):
    allr=[];byyr={}
    for t in range(a,b-hold+1):
        if not bool(p.above[t-1]):continue
        cand=np.where(p.maskA[t-1]&p.traded[t]&~p.luS[t])[0]
        if len(cand)==0:continue
        r=p.P[t+hold,cand]/p.P[t,cand]-1-0.005;allr.append(r);byyr.setdefault(int(dates[t-a][:4]),[]).append(r)
    summ_rets(f"COLD1081 hold{hold}",np.concatenate(allr))
    for y in sorted(byyr):summ_rets(f"COLD1081 hold{hold} yr{y}",np.concatenate(byyr[y]))
print("DONE trials=1 each, descriptive only, no parameter search, paper only")
