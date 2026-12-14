#!/usr/bin/env python3
"""3033 W4资金容量: 基线199笔入场日成交额amt分布; 单票1万/10万/100万占amt比例,
及占amt 1%/3%/5%对应的可部署资金上限分布。可成交率定义(标注): 假设单笔
下单<=当日成交额x%可全成(未核实盘口/竞价量), 则资金F可成交率=占比amt>=F/x%。"""
import numpy as np, os
base=os.path.expanduser("~/workspace/18w-work")
z=np.load(f"{base}/data/cache_full5_v2.npz",allow_pickle=True)
b=np.load(f"{base}/bs_aligned_v2.npz",allow_pickle=True)
O,C,days,syms=z["O"],z["C"],z["days"],z["syms"]; isST,amt=b["isST"],b["amt"].astype(float)
ret=np.full_like(C,np.nan); ret[1:]=C[1:]/C[:-1]-1; limit=ret>=0.098
rel=np.full_like(C,np.nan)
for t in range(59,len(days)):
    w=C[t-59:t+1]; lo=np.nanmin(w,axis=0); hi=np.nanmax(w,axis=0)
    rel[t]=(C[t]-lo)/np.maximum(hi-lo,1e-9)
amts=[]
for t in range(60,len(days)-2):
    sig=limit[t]&~limit[t-1]&~limit[t-2]&(rel[t]<=0.5)&~isST[t]&(C[t]>=3)
    for j in np.where(sig)[0]:
        o=O[t+1,j]
        if np.isfinite(o) and np.isfinite(C[t+2,j]) and -0.04<=o/C[t,j]-1<=-0.03:
            amts.append(amt[t+1,j])
a=np.array(amts); a=a[np.isfinite(a)]
print(f"n={len(a)} entry_amt_wan p10={np.percentile(a,10)/1e4:.0f} p25={np.percentile(a,25)/1e4:.0f} median={np.median(a)/1e4:.0f} p75={np.percentile(a,75)/1e4:.0f} p90={np.percentile(a,90)/1e4:.0f}")
for F in [1e4,1e5,1e6,1e7]:
    print(f"fund={F/1e4:.0f}wan share_of_amt_median%={np.median(F/a)*100:.4f} p90%={np.percentile(F/a,90)*100:.4f}")
for x in [1,3,5]:
    cap=a*x/100
    print(f"cap_at_{x}pct_amt_wan p10={np.percentile(cap,10)/1e4:.1f} median={np.median(cap)/1e4:.1f} p90={np.percentile(cap,90)/1e4:.1f}")
    for F in [1e4,1e5,1e6]:
        print(f"  fund={F/1e4:.0f}wan fillable_rate%={(cap>=F).mean()*100:.1f}")
print("trials=1 baseline capacity profile")
print("formal_pass=0")
