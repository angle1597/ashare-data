import numpy as np,pandas as pd
exec(open('shape.py').read().split('rules={')[0])
Cc=z2['C']; T=len(Cc)
f20=np.full_like(Cc,np.nan); f20[:-20]=Cc[20:]/Cc[:-20]-1
b['r20f']=f20[b.t.values,b.j.values]
hi120=pd.DataFrame(Cc).rolling(120).max().values
b['at120hi']=Cc[b.t.values,b.j.values]>=hi120[b.t.values,b.j.values]*0.999
base=b[(b.vr>=1.5)&(b.r20<0.2)]
rules={
 '底部(离250日高<-30%)+创60日新高':base[(b.dhi<-0.3)&b.at60hi],
 '底部(离250日高<-30%)+创60日新高+60日振幅<40%':base[(b.dhi<-0.3)&b.at60hi&(b.rng60<0.4)],
 '底部(离250日高<-40%)+创60日新高':base[(b.dhi<-0.4)&b.at60hi],
 '中低位(-30%~-15%)+创120日新高':base[(b.dhi.between(-0.3,-0.15))&b.at120hi],
 '底部+创120日新高(离250日高<-25%)':base[(b.dhi<-0.25)&b.at120hi],
}
half=b.t.median()
for k,s in rules.items():
    r=sim(s,tp=0.2,sl=0.08); h1=r[s.t.values<half]; h2=r[s.t.values>=half]
    print(f"{k}: n={len(s)} 10日均{s.r10.mean()*100:.2f}% 20日均{np.nanmean(s.r20f)*100:.2f}% 两周+50%命中{s.hit.mean()*100:.2f}% | 每笔{r.mean()*100:.2f}% 胜率{(r>0).mean()*100:.0f}% t={r.mean()/r.std()*np.sqrt(len(r)):.1f} 前/后{h1.mean()*100:.2f}/{h2.mean()*100:.2f}")
print('全部可买 10日均',round(b.r10.mean()*100,2),'20日均',round(np.nanmean(b.r20f)*100,2))
