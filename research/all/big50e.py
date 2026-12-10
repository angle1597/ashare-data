import numpy as np, pandas as pd
exec(open('big50c.py').read().split("rules={")[0])
rules={
 '底部三倍量大阳(r60<-0.2,vr>3,ret 6-9.5%)':b[(b.r60<-0.2)&(b.vr>3)&(b.ret_t>0.06)],
 '深跌后放量阳(r60<-0.3,vr>2,ret>3%)':b[(b.r60<-0.3)&(b.vr>2)&(b.ret_t>0.03)],
 '三倍量大阳(vr>3,ret 6-9.5%,r20<0.1)':b[(b.vr>3)&(b.ret_t>0.06)&(b.r20<0.1)],
}
half=b.t.median()
for k,s in rules.items():
    if len(s)<30: print(k,len(s)); continue
    r=sim(s); h1=r[s.t.values<half]; h2=r[s.t.values>=half]
    print(f"{k}: n={len(s)} 命中{s.hit.mean()*100:.2f}% 均{r.mean()*100:.2f}% 胜率{(r>0).mean()*100:.0f}% t={r.mean()/r.std()*np.sqrt(len(r)):.1f} 前/后{h1.mean()*100:.2f}/{h2.mean()*100:.2f}")
