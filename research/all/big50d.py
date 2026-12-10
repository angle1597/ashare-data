import numpy as np, pandas as pd
exec(open('big50c.py').read().split("rules={")[0])
rules={
 '低位首次放量(r60<0,vr>2.5,r20<0.1,当日涨<5%)':b[(b.r60<0)&(b.vr>2.5)&(b.r20<0.1)&(b.ret_t<0.05)],
 '低位放量阳线(r60<-0.15,vr>2,ret 3-9%)':b[(b.r60<-0.15)&(b.vr>2)&(b.ret_t>0.03)],
 '近新高缩量整理后放量(dhi>-0.05,r20<0.15,vr>2)':b[(b.dhi>-0.05)&(b.r20<0.15)&(b.vr>2)],
}
half=b.t.median()
for k,s in rules.items():
    r=sim(s); h1=r[s.t.values<half]; h2=r[s.t.values>=half]
    print(f"{k}: n={len(s)} 命中{s.hit.mean()*100:.2f}% 均{r.mean()*100:.2f}% 胜率{(r>0).mean()*100:.0f}% t={r.mean()/r.std()*np.sqrt(len(r)):.1f} 前/后{h1.mean()*100:.2f}/{h2.mean()*100:.2f}")
