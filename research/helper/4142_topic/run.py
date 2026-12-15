#!/usr/bin/env python3
"""4142 W4晚段衰减判别续（固定中心格只记录、按月分段，formal_pass=0）。
中心格(4100同引擎): t涨停>=9.8%且前2日无涨停、rp60<=0.5、PIT非ST、价>=3、主板,
 t+1开盘gap[-4%,-3%]买、t+2收盘卖(hold=1,T+1可执行),扣0.5%往返,单槽篮子复利。
本项只按入场月分段对比衰减，不调参不选优；trials=1。对照组=rp60<=0.5但gap[-2%,0%]同口径笔。"""
import pathlib, math, datetime
import numpy as np
from collections import defaultdict
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C=d['O'].astype(float),d['C'].astype(float); isST=bs['isST']
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"DATA T={len(days)} N={len(syms)} {days[0]}..{days[-1]} main_n={int(main.sum())} cache=cache_full5_v2+bs_aligned_v2")
print("CENTER gap[-0.04,-0.03] rp60<=0.5 hold=1 cost=0.005 claimed_term=2.7015(4100) trial_count=1")
ret=np.full_like(C,np.nan); ret[1:]=C[1:]/C[:-1]-1; limit=ret>=0.098
pool=[]; ctrl=[]; funnel=0; no_exit=0
for t in range(60,len(days)-2):
    if days[t][:4]<"2021": continue
    cand=np.where(limit[t]&~limit[t-1]&~limit[t-2]&main)[0]; funnel+=len(cand)
    if len(cand)==0: continue
    w=C[t-59:t+1][:,cand]; lo=np.nanmin(w,axis=0); hi=np.nanmax(w,axis=0)
    rp=(C[t,cand]-lo)/np.where(hi>lo,hi-lo,np.nan); gap=O[t+1,cand]/C[t,cand]-1
    ok=(~isST[t,cand])&(C[t,cand]>=3)&np.isfinite(O[t+1,cand])&(O[t+1,cand]>0)&np.isfinite(rp)&np.isfinite(gap)
    for j in np.where(ok)[0]:
        jj=int(cand[j]); ex=t+2
        if rp[j]<=0.5 and -0.04<=gap[j]<=-0.03:
            if np.isfinite(C[ex,jj]): pool.append((t+1,jj,C[ex,jj]/O[t+1,jj]-1))
            else: no_exit+=1
        elif rp[j]<=0.5 and -0.02<=gap[j]<=0.0 and np.isfinite(C[ex,jj]):
            ctrl.append((t+1,jj,C[ex,jj]/O[t+1,jj]-1))
pool.sort(); ctrl.sort()
print(f"POOL limit_cand={funnel} center_trades={len(pool)} center_no_exit_close={no_exit} ctrl_trades={len(ctrl)}")
def execute(trs,cost=0.005):
    by=defaultdict(list)
    for et,jj,g in trs: by[et].append(g-cost)
    eq=peak=1.0; dd=0.0; last=-1; baskets=[]
    for et in sorted(by):
        if et<=last: continue
        r=float(np.mean(by[et])); eq*=(1+r); last=et+1; peak=max(peak,eq); dd=min(dd,eq/peak-1)
        baskets.append((et,r,eq,len(by[et])))
    return baskets,eq,dd
baskets,term,dd=execute(pool); nets=np.array([g-0.005 for _,_,g in pool])
brets=np.array([b[1] for b in baskets])
print(f"CENTER n={len(pool)} baskets={len(baskets)} exec_trades={sum(b[3] for b in baskets)} mean%={nets.mean()*100:+.3f} win%={(nets>0).mean()*100:.1f} term={term:.4f} dd={dd:.4f} basket_mean%={brets.mean()*100:+.3f} basket_t={brets.mean()/(brets.std(ddof=1)/math.sqrt(len(brets))):+.3f}")
print(f"TRADE_NET_Q p10%={np.percentile(nets,10)*100:+.3f} median%={np.median(nets)*100:+.3f} p90%={np.percentile(nets,90)*100:+.3f}")
for cost in (0.0025,0.005,0.01):
    _,tc,dc=execute(pool,cost); print(f"COST roundtrip={cost*100:.2f}% term={tc:.4f} dd={dc:.4f}")
wk=defaultdict(list)
for et,r,eq,n in baskets:
    y,w,_=datetime.date.fromisoformat(days[et+1]).isocalendar(); wk[(y,w)].append(r)
wrets=np.array([np.mean(v) for v in wk.values()])
print(f"WEEKLY weeks={len(wrets)} week_mean%={wrets.mean()*100:+.3f} weekly_t={wrets.mean()/(wrets.std(ddof=1)/math.sqrt(len(wrets))):+.3f}")
cn=np.array([g-0.005 for _,_,g in ctrl])
# Welch diff t (trade level)
se=math.sqrt(nets.var(ddof=1)/len(nets)+cn.var(ddof=1)/len(cn))
print(f"CTRL gap[-0.02,0] rp60<=0.5 n={len(ctrl)} mean%={cn.mean()*100:+.3f} win%={(cn>0).mean()*100:.1f} diff_mean%={(nets.mean()-cn.mean())*100:+.3f} diff_t_welch={(nets.mean()-cn.mean())/se:+.3f}")
def seg(name,pred):
    trs=[x for x in pool if pred(days[x[0]])]
    if not trs: print(f"SEG {name} n=0"); return
    b,t_,d_=execute(trs); n=np.array([g-0.005 for _,_,g in trs])
    print(f"SEG {name} n={len(trs)} baskets={len(b)} mean%={n.mean()*100:+.3f} win%={(n>0).mean()*100:.1f} reset_term={t_:.4f} dd={d_:.4f}")
seg("2021-23",lambda s:s[:4] in("2021","2022","2023")); seg("2024-26",lambda s:s[:4] in("2024","2025","2026"))
seg("2024-25",lambda s:s[:4] in("2024","2025")); seg("2026",lambda s:s[:4]=="2026")
seg("2026H1",lambda s:"2026-01"<=s[:7]<="2026-06"); seg("2026H2_to1208",lambda s:s[:7]>="2026-07")
seg("last12m_entry>=2025-12",lambda s:s>="2025-12-01"); seg("prior_entry<2025-12",lambda s:s<"2025-12-01")
for y in sorted(set(days[x[0]][:4] for x in pool)): seg(f"Y{y}",lambda s,y=y:s[:4]==y)
# 按月: 全期有交易的月全列; 月因子=该月执行篮子(全路径)log贡献exp, 月均值=该月全部中心笔净均值
b_by_m=defaultdict(list)
for et,r,eq,n in baskets: b_by_m[days[et][:7]].append(r)
months=sorted(set(days[x[0]][:7] for x in pool))
print(f"MONTHS_WITH_TRADES {len(months)} {months[0]}..{months[-1]}")
for m in months:
    trs=[x for x in pool if days[x[0]][:7]==m]; n=np.array([g-0.005 for _,_,g in trs])
    bm=b_by_m.get(m,[]); fac=math.exp(sum(math.log1p(r) for r in bm)) if bm else float('nan')
    print(f"MONTH {m} n={len(trs)} baskets={len(bm)} mean%={n.mean()*100:+.3f} win%={(n>0).mean()*100:.1f} month_factor={fac:.4f}")
# 衰减判别汇总: 2026逐月正负、最近6个有交易月
m2026=[m for m in months if m.startswith("2026")]
neg=sum(1 for m in m2026 if np.mean([g-0.005 for x in pool if days[x[0]][:7]==m for g in [x[2]]])<0)
print(f"DECAY 2026_months={len(m2026)} neg_mean_months={neg} last_month={months[-1]} note=只记录不调参,晚段判别看SEG2026/2026H2/last12m与2021-23对比")
print("NOTE 数据止2026-12-08(cache),12-09后未核实不延伸;竞价价以t+1开盘代理,真实滑点未核实")
print("formal_pass=0")
