#!/usr/bin/env python3
"""4098 W4滑点敏感: 冻结中心格(4057/4074复算口径) hold=1,
gap[-4%,-3%], rp60<=0.5, t日涨停>=9.8%且前2日无涨停, PIT非ST, 价>=3,
t+1开盘买 t+2收盘卖(T+1可执行), 单槽篮子复利(同入场日等权,下一入场>卖出日).
诊断不调参: (1)往返成本0.25/0.5/1%三档: 全期/两段/2026段终值+回撤+篮子t;
(2)竞价价偏移+-0.3%两向: A价差口径(选股冻结,买入价=open*(1+-0.3%),毛收益重算,
另扣0.5%往返; +为不利/买贵, -为有利/买便宜); B选股口径(偏移后gap重新落入
[-4%,-3%]才入选且按偏移价买, 扣0.5%); (3)盈亏平衡往返成本: 二分求全期/两段/
2026段终值=1的成本, 及篮子净均值=0的成本(=篮子毛均值).
formal_pass=0: W4已衰减/分半失败, 只诊断不升级.
"""
import sys, os, pathlib, math, csv
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
from collections import defaultdict
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C=d['O'].astype(float),d['C'].astype(float); isST=bs['isST']
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"DATA T={len(days)} N={len(syms)} {days[0]}..{days[-1]}")
print("CENTER gap[-0.04,-0.03] rp60<=0.5 hold=1 (4057/4078 frozen, 4074 replica term@0.5%=2.7015)")
ret=np.full_like(C,np.nan); ret[1:]=C[1:]/C[:-1]-1; limit=ret>=0.098
pool=[]; funnel=0
for t in range(60,len(days)-2):
    if days[t][:4]<"2021": continue
    cand=np.where(limit[t]&~limit[t-1]&~limit[t-2]&main)[0]; funnel+=len(cand)
    if len(cand)==0: continue
    w=C[t-59:t+1][:,cand]; lo=np.nanmin(w,axis=0); hi=np.nanmax(w,axis=0)
    rp=(C[t,cand]-lo)/np.where(hi>lo,hi-lo,np.nan)
    gap=O[t+1,cand]/C[t,cand]-1
    ok=(~isST[t,cand])&(C[t,cand]>=3)&np.isfinite(O[t+1,cand])&(O[t+1,cand]>0)&np.isfinite(rp)&np.isfinite(gap)&np.isfinite(C[t+2,cand])
    for j in np.where(ok)[0]:
        jj=int(cand[j])
        pool.append(dict(et=t+1,idx=jj,rp=float(rp[j]),gap=float(gap[j]),
                         gross=float(C[t+2,jj]/O[t+1,jj]-1),yr=days[t+1][:4]))
print(f"POOL limit_cand={funnel} after_ST_price_finite={len(pool)}")
center=[x for x in pool if x['rp']<=0.5 and -0.04<=x['gap']<=-0.03]
print(f"CENTER_TRADES n={len(center)}")

def stats(trs,cost=0.005,gross_key='gross'):
    if not trs: return dict(n=0,baskets=0,mean=np.nan,win=np.nan,term=1.0,dd=0.0,bt=np.nan,bmean=np.nan)
    nets=np.array([x[gross_key]-cost for x in trs]); by=defaultdict(list)
    for x in trs: by[x['et']].append(x[gross_key]-cost)
    eq=peak=1.0; dd=0.0; last=-1; brets=[]
    for et in sorted(by):
        if et<=last: continue
        r=float(np.mean(by[et])); brets.append(r); eq*=1+r; last=et+1
        peak=max(peak,eq); dd=min(dd,eq/peak-1)
    b=np.array(brets)
    bt=float(b.mean()/(b.std(ddof=1)/math.sqrt(len(b)))) if len(b)>1 and b.std(ddof=1)>0 else np.nan
    return dict(n=len(trs),baskets=len(b),mean=float(nets.mean()),win=float((nets>0).mean()),
                term=eq,dd=dd,bt=bt,bmean=float(b.mean()))
def fmt(tag,s):
    print(f"{tag} n={s['n']} baskets={s['baskets']} mean%={s['mean']*100:+.3f} win%={s['win']*100:.1f} "
          f"term={s['term']:.4f} dd={s['dd']:.4f} basket_mean%={s['bmean']*100:+.3f} basket_t={s['bt']:+.3f}")
segs=[("ALL",center),("SEG_2021-23",[x for x in center if x['yr'] in('2021','2022','2023')]),
      ("SEG_2024-26",[x for x in center if x['yr'] in('2024','2025','2026')]),
      ("SEG_2026",[x for x in center if x['yr']=='2026'])]
rows=[]
for cost in (0.0025,0.005,0.01):
    for name,trs in segs:
        s=stats(trs,cost); fmt(f"COST{cost*100:.2f}%_{name}",s)
        rows.append([f"cost{cost*100:.2f}%",name,s['n'],s['baskets'],f"{s['mean']*100:+.3f}",f"{s['term']:.4f}",f"{s['dd']:.4f}",f"{s['bt']:+.3f}"])
# 竞价偏移 A: 选股冻结, 买价偏移
for off in (0.003,-0.003):
    trs=[dict(x,gross=(1+x['gross'])/(1+off)-1) for x in center]
    for name,sub in [("ALL",trs),("SEG_2026",[x for x in trs if x['yr']=='2026'])]:
        s=stats(sub,0.005); fmt(f"OFFSET_A_price{off*100:+.1f}%_cost0.50%_{name}",s)
        rows.append([f"offsetA{off*100:+.1f}%",name,s['n'],s['baskets'],f"{s['mean']*100:+.3f}",f"{s['term']:.4f}",f"{s['dd']:.4f}",f"{s['bt']:+.3f}"])
# 竞价偏移 B: 偏移后gap重选 + 偏移价买
for off in (0.003,-0.003):
    trs=[]
    for x in pool:
        if x['rp']>0.5: continue
        g2=(1+x['gap'])*(1+off)-1
        if -0.04<=g2<=-0.03:
            trs.append(dict(x,gross=(1+x['gross'])/(1+off)-1))
    s=stats(trs,0.005); fmt(f"OFFSET_B_reselect{off*100:+.1f}%_cost0.50%_ALL",s)
    rows.append([f"offsetB{off*100:+.1f}%","ALL",s['n'],s['baskets'],f"{s['mean']*100:+.3f}",f"{s['term']:.4f}",f"{s['dd']:.4f}",f"{s['bt']:+.3f}"])
# 盈亏平衡: 二分终值=1 (成本单调降终值)
def breakeven(trs):
    lo,hi=-0.05,0.10
    if stats(trs,lo)['term']<1: return np.nan
    for _ in range(60):
        mid=(lo+hi)/2
        if stats(trs,mid)['term']>1: lo=mid
        else: hi=mid
    return (lo+hi)/2
for name,trs in segs:
    be=breakeven(trs); s0=stats(trs,0.0)
    print(f"BREAKEVEN_{name} roundtrip_cost_term1%={be*100:.3f} basket_gross_mean%={s0['bmean']*100:+.3f} "
          f"term@0%={s0['term']:.4f} baskets={s0['baskets']}")
    rows.append(["breakeven",name,s0['n'],s0['baskets'],f"{be*100:.3f}","","",""])
with open(pathlib.Path(__file__).parent/"sensitivity.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["variant","segment","n","baskets","mean_pct_or_be_pct","term","dd","basket_t"]); w.writerows(rows)
print("TRIALS this_item: cost3x4seg + offsetA2x2 + offsetB2 + breakeven4 (same frozen cell, diagnostic, no selection)")
print("formal_pass=0")
