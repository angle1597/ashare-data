import numpy as np, pandas as pd
df=pd.read_pickle('cache/big50.pkl'); z=np.load('cache/full.npz',allow_pickle=True); C,H,L=z['C'],z['H'],z['L']; days=z['days']
df['hit']=df.gain>=0.5
b=df[df.ret_t<0.095].copy()
def sim(sub,tp=0.5,sl=0.08):
    out=[]
    for t,j in zip(sub.t.values,sub.j.values):
        p=C[t,j]; r=None
        for k in range(1,11):
            if L[t+k,j]<=p*(1-sl): r=-sl; break
            if H[t+k,j]>=p*(1+tp): r=tp; break
        if r is None: r=C[t+10,j]/p-1
        out.append(r-0.003)
    return np.array(out)
rules={
 '全部可买':b,
 '20日≥2涨停':b[b.lu20>=2],
 '20日≥3涨停':b[b.lu20>=3],
 '20日涨30-60%':b[(b.r20>0.3)&(b.r20<=0.6)],
 '≥2涨停+量比>2+近新高':b[(b.lu20>=2)&(b.vr>2)&(b.dhi>-0.05)],
 '≥3涨停+近新高':b[(b.lu20>=3)&(b.dhi>-0.05)],
 '20日涨>30%+量比>2':b[(b.r20>0.3)&(b.vr>2)],
}
half=b.t.median()
for k,s in rules.items():
    s2=s if len(s)<40000 else s.sample(40000,random_state=1)
    r=sim(s2); h1=r[s2.t.values<half]; h2=r[s2.t.values>=half]
    print(f"{k}: n={len(s)} 命中率{s.hit.mean()*100:.2f}% 10日均值{s.r10.mean()*100:.2f}% | 交易(止盈50止损8) 均{r.mean()*100:.2f}% 胜率{(r>0).mean()*100:.0f}% 止盈占{(r>=0.49).mean()*100:.1f}% t={r.mean()/r.std()*np.sqrt(len(r)):.1f} 前/后{h1.mean()*100:.2f}/{h2.mean()*100:.2f}")
print('half date',days[int(half)])
