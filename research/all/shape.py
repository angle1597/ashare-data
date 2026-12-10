import numpy as np,pandas as pd
exec(open('big50c.py').read().split('rules=')[0])
z2=np.load('cache/full.npz',allow_pickle=True); Cc=z2['C']
hi60=pd.DataFrame(Cc).rolling(60).max().values; lo60=pd.DataFrame(Cc).rolling(60).min().values
b['rng60']=hi60[b.t.values,b.j.values]/lo60[b.t.values,b.j.values]-1
b['at60hi']=Cc[b.t.values,b.j.values]>=hi60[b.t.values,b.j.values]*0.999
rules={
 '高位:60日涨>80%':b[b.r60>0.8],
 '高位:60日涨>80%且离高点>15%(已回落)':b[(b.r60>0.8)&(b.dhi<-0.15)],
 '平台突破:60日振幅<30%+创60日新高+量比≥2+20日涨<20%':b[(b.rng60<0.3)&b.at60hi&(b.vr>=2)&(b.r20<0.2)],
 '平台突破(振幅<40%,量比≥1.5)':b[(b.rng60<0.4)&b.at60hi&(b.vr>=1.5)&(b.r20<0.2)],
 '低位首次放量:离250日高<-40%+量比≥2+当日涨3-9.5%':b[(b.dhi<-0.4)&(b.vr>=2)&(b.ret_t>0.03)],
}
half=b.t.median()
for k,s in rules.items():
    r=sim(s,tp=0.2,sl=0.08); r50=sim(s); h1=r[s.t.values<half]; h2=r[s.t.values>=half]
    print(f"{k}: n={len(s)} 两周+50%命中{s.hit.mean()*100:.2f}% 10日均{s.r10.mean()*100:.2f}% | 止盈20/止损8 每笔{r.mean()*100:.2f}% 胜率{(r>0).mean()*100:.0f}% t={r.mean()/r.std()*np.sqrt(len(r)):.1f} 前/后{h1.mean()*100:.2f}/{h2.mean()*100:.2f} | 止盈50版{r50.mean()*100:.2f}%")
