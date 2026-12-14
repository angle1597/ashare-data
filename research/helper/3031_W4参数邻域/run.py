#!/usr/bin/env python3
"""3031 W4 参数邻域 (±20%) 稳定性: 事件层敏感性, 非选参、非过线判定。
W4基线(据MEMORY 2026-12-11): 前日涨停、前2日无涨停、60日相对位置<=0.5;
次日低开3-4%开盘买、再下一交易日收盘卖(T+1可执行口径, 假设标注)。
数据: 本地 cache_full5_v2.npz + bs_aligned_v2.npz (1500日 2020-09-28~2026-12-08, 主板3446, PIT isST)。
涨停近似: close/prev_close-1>=9.8% (主板10%限, 近似口径未核实与原W4实现是否一致)。
过滤: isST[t]=False, close[t]>=3。成本: 每笔扣0.5%。
网格: 低开下限{2.4,3.0,3.6}% x 上限{3.2,4.0,4.8}% (lo<hi) x 相对位置{0.4,0.5,0.6}。
"""
import numpy as np, itertools, os
base=os.path.expanduser("~/workspace/18w-work")
z=np.load(f"{base}/data/cache_full5_v2.npz",allow_pickle=True)
b=np.load(f"{base}/bs_aligned_v2.npz",allow_pickle=True)
O,C,H,L,days,syms=z["O"],z["C"],z["H"],z["L"],z["days"],z["syms"]
isST=b["isST"]
assert (days==b["days"]).all() and (syms==b["syms"]).all()
print(f"days={days[0]}..{days[-1]} n_days={len(days)} n_syms={len(syms)}")
ret=np.full_like(C,np.nan); ret[1:]=C[1:]/C[:-1]-1
limit=ret>=0.098
# 60日相对位置 (含t)
rel=np.full_like(C,np.nan)
for t in range(59,len(days)):
    w=C[t-59:t+1]
    lo=np.nanmin(w,axis=0); hi=np.nanmax(w,axis=0)
    rel[t]=(C[t]-lo)/np.maximum(hi-lo,1e-9)
trials=0
print("lo% hi% relpos n mean% median% win% p10%")
results={}
for lo,hi,rp in itertools.product([2.4,3.0,3.6],[3.2,4.0,4.8],[0.4,0.5,0.6]):
    if lo>=hi: continue
    trials+=1
    rs=[]
    for t in range(60,len(days)-2):
        sig=limit[t]&~limit[t-1]&~limit[t-2]&(rel[t]<=rp)&~isST[t]&(C[t]>=3)
        idx=np.where(sig)[0]
        for j in idx:
            o=O[t+1,j]
            if not np.isfinite(o) or not np.isfinite(C[t+2,j]): continue
            gap=o/C[t,j]-1
            if -hi/100<=gap<=-lo/100:
                rs.append(C[t+2,j]/o-1-0.005)
    rs=np.array(rs)
    if len(rs):
        print(f"{lo} {hi} {rp} {len(rs)} {rs.mean()*100:.3f} {np.median(rs)*100:.3f} {(rs>0).mean()*100:.1f} {np.percentile(rs,10)*100:.3f}")
        results[(lo,hi,rp)]=(len(rs),rs.mean())
    else:
        print(f"{lo} {hi} {rp} 0 nan nan nan nan")
print(f"trials={trials}")
base_r=results.get((3.0,4.0,0.5))
print(f"baseline_lo3_hi4_rp0.5 n={base_r[0]} mean%={base_r[1]*100:.3f}" if base_r else "baseline none")
means=[v[1] for v in results.values()]
print(f"grid_mean_min%={min(means)*100:.3f} grid_mean_max%={max(means)*100:.3f} positive_cells={sum(1 for m in means if m>0)}/{len(means)}")
print("formal_pass=0 (W4已降级观察, 本项只做邻域敏感性, 不选参不报过线)")
