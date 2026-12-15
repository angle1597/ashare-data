#!/usr/bin/env python3
"""4478 月度换仓 vs 周度换仓成本拖累对照 (62爆发日变体, 信号定义不改).
机制一句: 换仓越慢, 交易次数越少、成本拖累越小, 但信号陈旧/现金闲置可能吃掉收益; 本题只测这笔账.
预注册口径(写死全报, 不挑最优格, 不改冻结规则, formal_pass=0):
 信号(沿4471/4152冻结): 主板, 含面板内退市, PIT isST<0.5, 价>=3, nhist>=120, bad60=0,
   冷门分位 r20>0.6 & amt20<=0.2 & off60<=0.2 (t-1日信号), 候选数>20爆发日不入场,
   t日可交易且非封涨停入场, 8槽等权随机选(30种子), T+1(最早次日后按计划日收盘卖),
   卖出日停牌/封跌停顺延至可卖日(窗口末强制按末价结), 成本按原口径 cap*=(P_exit/P_entry-cost).
 三臂(仅换仓节奏不同):
  A weekly_hold10 : 原口径近似周度, 入场后hold=10交易日卖(基线, assert复现2.7307@0.5%).
  B monthly_hold20: 入场时点/选股同A, hold=20交易日卖(约月度持有, 入场仍滚动).
  C monthly_cal   : 真月末换仓, 仅每月首个交易日允许入场(用该日候选集, 无候选则槽位现金闲置至下月),
                    卖出日=入场月最后一个交易日收盘(顺延规则同上); 持有约一自然月.
 成本档: 0(毛, 仅算拖累)/0.25/0.5/1% 四档; 报告终值中位(30种子).
 换手口径: one_way_turnover_per_year = (entries中位/years)/8槽, years=窗口交易日/252;
   round_trip=2x one-way. 成本拖累: drag_term=毛终值-净终值; drag_ann=(毛/净)^(1/years)-1.
 指标: p10/p90/回撤中位/两段(21-23,24-26权益比中位)/逐年/周t(中位种子权益曲线周对数收益t)/
   对照=B,C相对A同种子同成本终值差配对t.
 trials: 3臂x4成本=12格(预注册, 全报); 不扫hold/月份参数.
复跑: python3 run.py > output.txt (只读 ~/workspace/18w-work 本地面板)
"""
import pathlib, datetime, warnings
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
yrs=np.array([int(x[:4]) for x in days]); mons=np.array([x[:7] for x in days])
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} arms=3 costs=4 trials_new=12 (prespecified, all cells reported, no selection)")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
nhist=np.cumsum(traded,0); P=np.cumprod(1+Rc,axis=0)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan)
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1
s=days.index(next(x for x in days if x>='2021-01-04')); e=max(i for i,x in enumerate(days) if x<='2026-11-30')
YEARS=(e-s+1)/252.0
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1} years252={YEARS:.4f} universe=mainboard PIT_isST<0.5 incl_delisted_in_panel price>=3")
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
# 62 candidates (frozen)
elig=main&traded&(nhist>=120)&(Cf>=3.0)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        ii=np.where(elig[t])[0]
        if len(ii)<300: continue
        o=np.argsort(np.argsort(x[t,ii])); Pp[t,ii]=(o+0.5)/len(ii)
    return Pp
pr,pa,po=pct(r20),pct(amt20),pct(off60)
mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
cv={}
for t in range(s,e):
    if int(mask[t-1].sum())>20: continue
    ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
    if len(ii): cv[t]=ii
print(f"CANDIDATES days={len(cv)} total={sum(len(v) for v in cv.values())}")
first_day={t for t in range(s,e+1) if t==s or mons[t]!=mons[t-1]}
last_day_of_month={}
for t in range(s,e+1): last_day_of_month[mons[t]]=t
print(f"CALENDAR month_first_days_in_window={len(first_day)} cand_on_month_first={sum(1 for t in first_day if t in cv)}")
def run(seed,cost,arm):
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold_i=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    eq=np.zeros(e-s+1); entries=0; hold_days=0; exits=0
    for t in range(s,e+1):
        for j in range(K):
            i=hold_i[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
                cap[j]*=(P[t,i]/P[ent[j],i]-cost); hold_days+=t-ent[j]; exits+=1; hold_i[j]=-1
        allow = (t in cv) and (arm!='monthly_cal' or t in first_day)
        if t<e and allow:
            free=[j for j in range(K) if hold_i[j]<0]; held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold_i[j]=int(i); ent[j]=t; entries+=1
                    exd[j]= t+10 if arm=='weekly_hold10' else t+20 if arm=='monthly_hold20' else last_day_of_month[mons[t]]
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/P[ent[j],hold_i[j]]
        eq[t-s]=v.sum()
    return eq,entries,hold_days,exits
def seg(eqs):
    last={y:max(t for t in range(s,e+1) if yrs[t]==y) for y in range(2021,2027)}
    segv=(float(np.median(eqs[:,last[2023]-s])), float(np.median(eqs[:,e-s]/eqs[:,last[2023]-s])))
    yr={y:(float(np.median(eqs[:,last[y]-s])) if y==2021 else float(np.median(eqs[:,last[y]-s]/eqs[:,last[y-1]-s]))) for y in range(2021,2027)}
    return segv,yr
def weekt(eqs):
    med=np.median(eqs,axis=0); wk={}
    for k,t in enumerate(range(s,e+1)):
        iso=datetime.date.fromisoformat(days[t]).isocalendar()[:2]; wk[iso]=med[k]
    vals=np.array(list(wk.values())); return tstat(np.diff(np.log(vals))), len(vals)-1
ARMS=['weekly_hold10','monthly_hold20','monthly_cal']
base_terms={}
for arm in ARMS:
    med={}; store={}
    for cost in (0.0,0.0025,0.005,0.01):
        rr=[run(sd,cost,arm) for sd in range(30)]
        eqs=np.array([x[0] for x in rr]); store[cost]=(eqs,rr)
        med[cost]=float(np.median(eqs[:,-1]))
    eqs5,rr5=store[0.005]; terms=eqs5[:,-1]
    if arm=='weekly_hold10':
        assert abs(med[0.005]-2.7307)<0.00005,"62 replica failed"; print("REPLICA_OK weekly_hold10 baseline=2.7307")
        base_terms={c:store[c][0][:,-1].copy() for c in store}
    segv,yr=seg(eqs5); wt,nwk=weekt(eqs5)
    dd=float(np.median([np.min(q/np.maximum.accumulate(q)-1) for q in eqs5]))
    ent_med=float(np.median([x[1] for x in rr5]))
    avg_hold=float(np.median([x[2]/x[3] if x[3] else np.nan for x in rr5]))
    ow=(ent_med/YEARS)/8.0
    drag={c:(med[0.0]-med[c], (med[0.0]/med[c])**(1/YEARS)-1) for c in (0.0025,0.005,0.01)}
    difft=tstat(terms-base_terms[0.005]) if arm!='weekly_hold10' else float('nan')
    print(f"ARM {arm} entries_med={ent_med:.1f} entries_per_year={ent_med/YEARS:.2f} avg_hold_days_med={avg_hold:.2f} "
          f"oneway_turnover_per_year={ow:.4f} roundtrip_per_year={2*ow:.4f}")
    print(f"ARM {arm} term_gross={med[0.0]:.4f} term_c025={med[0.0025]:.4f} term_c05={med[0.005]:.4f} term_c10={med[0.01]:.4f} "
          f"drag_c025={drag[0.0025][0]:.4f} drag_ann_c025={drag[0.0025][1]:.4%} drag_c05={drag[0.005][0]:.4f} drag_ann_c05={drag[0.005][1]:.4%} "
          f"drag_c10={drag[0.01][0]:.4f} drag_ann_c10={drag[0.01][1]:.4%}")
    print(f"ARM {arm} p10_c05={np.percentile(terms,10):.4f} p90_c05={np.percentile(terms,90):.4f} dd_med_c05={dd:.4f} "
          f"seg21-23={segv[0]:.4f} seg24-26={segv[1]:.4f} yr=" + ",".join(f"{y}:{yr[y]:.4f}" for y in yr) +
          f" week_t={wt:.3f} nweeks={nwk} diff_vs_weekly_c05_paired_t={difft:.3f}")
print("NOTE cost-drag description only; monthly arms are prespecified variants, best arm must not be selected/reported as passing; frozen 62 rule unchanged")
print("formal_pass=0 (monthly-vs-weekly cost-drag audit only; no selection/rescue, paper-only candidate unchanged)")
