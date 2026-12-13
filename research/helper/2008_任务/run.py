#!/usr/bin/env python3
"""2008 月份效应: W4 按买入公历月1-12分组, 检验收益是否集中于个别月份.
W4(与2003/2004同口径, 精确复现终值校验): T-1涨停(R>=9.5%)且T-2未涨停(首板),
rp60(T-1)<=0.5, 主板, point-in-time非ST, 价>=3; T日开盘/昨收 in [0.96,0.97]开盘买,
T+1收盘卖(跌停/停牌顺延). 成本往返主报0.5%.
事件层: 全部带内信号逐笔净收益按买入月分组(n/净均值/胜率/t/中位/贡献占比),
并做按买入日等权桶(同日多信号先平均)稳健版; 单票满仓层: 逐月剔除(leave-one-month-out)
30种子终值中位, 看终值是否靠个别月份. 对照: 主板等权日收益按月 + 与W4持有期匹配的
等权收益(买入前日收盘->卖出日收盘, 毛)及超额. 春节/年报季仅按公历月标注, 农历未核实.
"""
import json
from collections import defaultdict
from datetime import date
import numpy as np
from scipy import stats

WORK='/home/hatch/workspace/18w-work'; DATA=WORK+'/data'
d=np.load(f'{DATA}/cache_full5_v2.npz',allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape
b=np.load(f'{WORK}/bs_aligned_v2.npz',allow_pickle=False)
ISST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
print(f'inspect cache_full5_v2: keys={list(d.files)} shape={C.shape} {days[0]}..{days[-1]}')
print(f'inspect bs_aligned_v2: keys={list(b.files)} isST={ISST.shape}')
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; valid=np.isfinite(C)&~bad
LU=valid&(R>=0.095)
yrs=np.array([int(x[:4]) for x in days]); mos=np.array([int(x[5:7]) for x in days])
didx={x:i for i,x in enumerate(days)}
s=didx['2021-01-04']; e=didx['2026-11-30']
print(f'eval buy {days[s]}..{days[e]} (signals en<e, 与2004同)')

prevC=np.vstack([Cf[:1],Cf[:-1]])
open_ratio=O/prevC
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60)/(H60-L60)

def exit_defer(en,i,x):
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)):
        x+=1
    return x if x<T and np.isfinite(C[x,i]) else None

# 主板等权日收益/水平(对照)
Rc=np.where(bad,0.0,R)
ew_ret=np.array([np.mean(Rc[t,main&valid[t]&~ISST[t]]) if (main&valid[t]&~ISST[t]).sum()>300 else 0.0
                 for t in range(T)])
ew_level=np.cumprod(1+ew_ret)

# W4带内信号
band={}
for t in range(s+1,e):
    cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)
                  &np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
    sel=[int(i) for i in cand if np.isfinite(O[t,i]) and 0.96<=open_ratio[t,i]<=0.97]
    if sel: band[t]=sel
print('W4 band signal_days',len(band),'signals',sum(len(v) for v in band.values()))

COST=0.005
events=[]  # en,i,month,gross,net,ew_matched_gross,excess
for t,v in sorted(band.items()):
    for i in v:
        x=exit_defer(t,i,t+1)
        if x is None or x<=t: continue
        g=float(C[x,i]/O[t,i]-1)
        ew_m=float(ew_level[x]/ew_level[t-1]-1)  # 前日收盘->卖出日收盘, 近似同持有期
        events.append(dict(en=t,ex=x,i=i,yr=int(yrs[t]),mo=int(mos[t]),
                           gross=g,net=g-COST,ew=ew_m,excess=g-COST-ew_m))
print('events executable',len(events))

def stat(arr):
    a=np.asarray(arr,float); n=len(a)
    if n==0: return dict(n=0)
    sd=float(np.std(a,ddof=1)) if n>1 else 0.0
    return dict(n=n,mean=round(float(np.mean(a)),4),median=round(float(np.median(a)),4),
                win=round(float(np.mean(a>0)),4),
                t=round(float(np.mean(a)/(sd/np.sqrt(n))),3) if sd>0 else None,
                sd=round(sd,4),sum=round(float(np.sum(a)),4))

total_net_sum=sum(ev['net'] for ev in events)
print(json.dumps(dict(ALL_event_net05=stat([ev['net'] for ev in events]),
                      ALL_event_gross=stat([ev['gross'] for ev in events]),
                      ALL_excess_vs_EWmatched=stat([ev['excess'] for ev in events]),
                      ALL_ew_matched=stat([ev['ew'] for ev in events])),ensure_ascii=False))

# 按月: 事件层 + 日桶层 + 对照 + 两段
day_bucket=defaultdict(list)
for ev in events: day_bucket[ev['en']].append(ev['net'])
month_rows={}
for mo in range(1,13):
    evs=[ev for ev in events if ev['mo']==mo]
    db=[float(np.mean(v)) for t,v in day_bucket.items() if mos[t]==mo]
    ew_days=[float(ew_ret[t]) for t in range(s,e) if mos[t]==mo]
    row=dict(month=mo,event_net05=stat([ev['net'] for ev in evs]),
             share_of_total_net_sum=(round(sum(ev['net'] for ev in evs)/total_net_sum,4)
                                     if evs and total_net_sum!=0 else None),
             daybucket_net05=stat(db),
             excess_vs_EWmatched=stat([ev['excess'] for ev in evs]),
             ew_matched_mean=round(float(np.mean([ev['ew'] for ev in evs])),4) if evs else None,
             ew_daily=dict(n_days=len(ew_days),
                           mean_daily=round(float(np.mean(ew_days)),5),
                           t=round(float(np.mean(ew_days)/(np.std(ew_days,ddof=1)/np.sqrt(len(ew_days)))),3),
                           cumprod_all_years=round(float(np.prod([1+x for x in ew_days])),4)),
             seg21_23=stat([ev['net'] for ev in evs if ev['yr']<=2023]),
             seg24_26=stat([ev['net'] for ev in evs if ev['yr']>=2024]))
    month_rows[mo]=row
    print(json.dumps(row,ensure_ascii=False))

# 集中度
pos_sum=sum(max(0.0,sum(ev['net'] for ev in events if ev['mo']==mo)) for mo in range(1,13))
shares=sorted(((mo,sum(ev['net'] for ev in events if ev['mo']==mo)) for mo in range(1,13)),
              key=lambda kv:-kv[1])
conc=dict(month_net_sums_ranked=[(mo,round(v,4)) for mo,v in shares],
          total_net_sum=round(total_net_sum,4),positive_month_sum=round(pos_sum,4),
          top1_share_of_total=round(shares[0][1]/total_net_sum,4),
          top3_share_of_total=round(sum(v for _,v in shares[:3])/total_net_sum,4),
          top1_share_of_positive=round(shares[0][1]/pos_sum,4),
          top3_share_of_positive=round(sum(v for _,v in shares[:3])/pos_sum,4),
          n_positive_months=int(sum(1 for _,v in shares if v>0)),
          n_months_with_signals=int(sum(1 for mo in range(1,13)
                                        if any(ev['mo']==mo for ev in events))))
print(json.dumps(dict(concentration=conc),ensure_ascii=False))

# 月间差异检验(描述性; 同日多信号不独立, p偏乐观)
groups=[[ev['net'] for ev in events if ev['mo']==mo] for mo in range(1,13)]
groups=[g for g in groups if len(g)>=2]
F,pF=stats.f_oneway(*groups); Hk,pK=stats.kruskal(*groups)
db_groups=[[float(np.mean(v)) for t,v in day_bucket.items() if mos[t]==mo] for mo in range(1,13)]
db_groups=[g for g in db_groups if len(g)>=2]
F2,pF2=stats.f_oneway(*db_groups)
print(json.dumps(dict(month_diff_event_ANOVA_F=round(float(F),3),p=round(float(pF),4),
                      Kruskal_H=round(float(Hk),3),p_kruskal=round(float(pK),4),
                      daybucket_ANOVA_F=round(float(F2),3),p_daybucket=round(float(pF2),4),
                      note='同日/同月信号不独立,p为描述性下限'),ensure_ascii=False))

# 单票满仓层(与2004同: 随机1只/日, 整手比例, 两遍防重叠) + 逐月剔除
def lot_fraction(p,cap=10000.0):
    if not np.isfinite(p) or p<=0: return 0.0
    sh=int(cap//(p*100))*100
    return sh*p/cap if sh>0 else 0.0

def run_single(sig,cost=0.005,seeds=range(30)):
    runs=[]
    for sd in seeds:
        rng=np.random.default_rng(sd); tl=[]; free=s
        for en in sorted(sig):
            if en<free or en>=e: continue
            idx=[i for i in sig[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i=int(rng.choice(idx)); x=exit_defer(en,i,en+1)
            if x is None or x<=en: continue
            tl.append((en,x,i)); free=x+1
        taken=[]; free2=s
        for en,x,i in tl:
            if en<free2: continue
            f=lot_fraction(O[en,i])
            if f<=0: continue
            taken.append(dict(en=en,ex=x,i=i,r=float(C[x,i]/O[en,i]-1),f=float(f),
                              yr=int(yrs[en]),mo=int(mos[en])))
            free2=x+1
        eq=1.0; curve=[1.0]
        for tr in taken:
            eq*=1+tr['f']*(tr['r']-cost); curve.append(eq)
        runs.append(dict(terminal=eq,trades=taken,curve=curve))
    return runs

def summ(name,runs,cost):
    terms=np.array([r['terminal'] for r in runs])
    med=runs[int(np.argsort(terms)[len(terms)//2])]
    seg={}
    for nm,m in (('21-23',lambda y:y<=2023),('24-26',lambda y:y>=2024)):
        vals=[float(np.prod([1+t['f']*(t['r']-cost) for t in r['trades'] if m(t['yr'])] or [1.0])) for r in runs]
        seg[nm]=round(float(np.median(vals)),4)
    yr={}
    for y in range(2021,2027):
        vals=[float(np.prod([1+t['f']*(t['r']-cost) for t in r['trades'] if t['yr']==y] or [1.0])) for r in runs]
        yr[y]=round(float(np.median(vals)),4)
    curve=np.array(med['curve']); dd=float(np.min(curve/np.maximum.accumulate(curve)-1)) if len(curve)>1 else 0.0
    out=dict(arm=name,cost=cost,n_trades_med=int(np.median([len(r['trades']) for r in runs])),
             terminal_median=round(float(np.median(terms)),4),
             p10=round(float(np.percentile(terms,10)),4),p90=round(float(np.percentile(terms,90)),4),
             maxdd_median_seed=round(dd,4),segments=seg,yearly=yr)
    print(json.dumps(out,ensure_ascii=False)); return out

for cost in (0.0025,0.005,0.01):
    summ('W4_full',run_single(band,cost=cost),cost)

# 已执行笔(30种子合并, 仅看月份分布; 同一信号跨种子重复, 非独立样本)
runs05=run_single(band,cost=0.005)
exec_by_month={mo:stat([t['r']-0.005 for r in runs05 for t in r['trades'] if t['mo']==mo])
               for mo in range(1,13)}
print(json.dumps(dict(executed_pooled_30seeds_by_month=exec_by_month,
                      note='跨种子重复计数,仅分布参考'),ensure_ascii=False))

# 逐月剔除终值 + 剔除top1/top3月
for mo in range(1,13):
    sig={t:v for t,v in band.items() if mos[t]!=mo}
    summ(f'W4_excl_month_{mo:02d}',run_single(sig,cost=0.005),0.005)
for k in (1,3):
    drop={mo for mo,_ in shares[:k]}
    sig={t:v for t,v in band.items() if mos[t] not in drop}
    summ(f'W4_excl_top{k}_months_{sorted(drop)}',run_single(sig,cost=0.005),0.005)
    evs=[ev['net'] for ev in events if ev['mo'] not in drop]
    print(json.dumps(dict(arm=f'event_excl_top{k}',dropped=sorted(drop),**stat(evs)),ensure_ascii=False))

# 对照终值 + 周t(ISO周, 日桶净收益按周平均)
print(json.dumps(dict(benchmark_main_EW_gross_terminal=round(float(ew_level[e]/ew_level[s-1]),4),
    seg21_23=round(float(ew_level[didx['2023-12-29']]/ew_level[s-1]),4),
    seg24_26=round(float(ew_level[e]/ew_level[didx['2023-12-29']]),4)),ensure_ascii=False))
wk=defaultdict(list)
for t,v in day_bucket.items():
    y,m,dd_=(int(x) for x in days[t].split('-'))
    iso=date(y,m,dd_).isocalendar(); wk[(iso[0],iso[1])].append(float(np.mean(v)))
wm=np.array([np.mean(v) for v in wk.values()])
print(json.dumps(dict(W4_daybucket_ISOweeks=len(wm),
    weekly_t_net05=round(float(np.mean(wm)/(np.std(wm,ddof=1)/np.sqrt(len(wm)))),3)),ensure_ascii=False))
print('DONE')
