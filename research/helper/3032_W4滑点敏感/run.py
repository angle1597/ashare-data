#!/usr/bin/env python3
"""3032 W4 滑点0.5%/1%/1.5%终值敏感。基线口径同3031。
终值口径(标注): 事件层每笔等权复利 prod(1+r_i) 仅作敏感性标尺,
同日多信号全计会高估可部署终值, 不是单票账户终值(取舍口径未核实)。
滑点为每笔往返总扣减, 在0.5%成本基线之上? 本项定义: 总扣减=滑点档位本身
(0.5/1.0/1.5%), 另列0%毛收益参照。"""
import numpy as np, os
base=os.path.expanduser("~/workspace/18w-work")
z=np.load(f"{base}/data/cache_full5_v2.npz",allow_pickle=True)
b=np.load(f"{base}/bs_aligned_v2.npz",allow_pickle=True)
O,C,days,syms=z["O"],z["C"],z["days"],z["syms"]; isST=b["isST"]
print(f"days={days[0]}..{days[-1]} n_syms={len(syms)}")
ret=np.full_like(C,np.nan); ret[1:]=C[1:]/C[:-1]-1
limit=ret>=0.098
rel=np.full_like(C,np.nan)
for t in range(59,len(days)):
    w=C[t-59:t+1]; lo=np.nanmin(w,axis=0); hi=np.nanmax(w,axis=0)
    rel[t]=(C[t]-lo)/np.maximum(hi-lo,1e-9)
gross=[]
for t in range(60,len(days)-2):
    sig=limit[t]&~limit[t-1]&~limit[t-2]&(rel[t]<=0.5)&~isST[t]&(C[t]>=3)
    for j in np.where(sig)[0]:
        o=O[t+1,j]
        if np.isfinite(o) and np.isfinite(C[t+2,j]) and -0.04<=o/C[t,j]-1<=-0.03:
            gross.append(C[t+2,j]/o-1)
gross=np.array(gross); print(f"n={len(gross)} gross_mean%={gross.mean()*100:.3f} gross_median%={np.median(gross)*100:.3f}")
print("slip% mean% median% win% event_compound_x")
for s in [0.0,0.5,1.0,1.5,2.0]:
    r=gross-s/100
    print(f"{s} {r.mean()*100:.3f} {np.median(r)*100:.3f} {(r>0).mean()*100:.1f} {np.prod(1+r):.4f}")
print("trials=1 baseline x 5 slip levels (sensitivity, not selection)")
print("formal_pass=0")
