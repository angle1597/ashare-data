# 恐慌日按排序挑前k只：20日跌幅最大 / 缩量下跌评分 ；看前k只的事件均值、分年
import numpy as np
from common import *
exec(open('panic_pick.py').read().split("start=np.where")[0].split("def groups")[0])
exec("def exit_idx"+open('panic_pick.py').read().split("def exit_idx")[1].split("start=np.where")[0])
start=np.where(days>='2021-01-01')[0][0]
def score(t,kind):
    U=UNIV[t]&np.isfinite(r20[t])&np.isfinite(A20[t])
    if kind=='r20': s=r20[t].copy()
    elif kind=='r20_lowvr': s=qrank(r20[t],U)+qrank(vr[t],U)
    elif kind=='r20_lowA': s=qrank(r20[t],U)+0.5*qrank(A20[t],U)
    elif kind=='r10': s=r10[t].copy()
    s=np.where(U,s,np.nan);return s
for th in (30,50,80):
  for kind in ('r20','r20_lowvr','r20_lowA','r10'):
    for entry in ('open','close'):
      for h in (5,10):
        out={}
        for t in range(start,T-h-2):
            if nDN[t]<th: continue
            s=score(t,kind);idx=np.where(np.isfinite(s))[0];idx=idx[np.argsort(s[idx])]
            rr=[]
            for i in idx:
                z=trade(t,i,entry,h)
                if z is not None: rr.append(z)
                if len(rr)>=20: break
            for k in (1,2,3,5,10,20): out.setdefault(k,[]).append((t,np.mean(rr[:k])))
        line=f'{th} {kind:10s} {entry:5s} {h:2d}d '
        for k,l in out.items():
            m=np.array([x[1] for x in l]);tt=np.array([x[0] for x in l]);h1=yrs[tt]<='2023'
            line+=f'| top{k}: {m.mean()*100:+.1f} 中{np.median(m)*100:+.1f} ({m[h1].mean()*100:+.1f},{m[~h1].mean()*100:+.1f}) '
        print(line,flush=True)
