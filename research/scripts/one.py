import numpy as np
z=np.load('cache/xsq.npz',allow_pickle=True);O,C,V,days=z['O'],z['C'],z['V']*100,z['days']
T,N=C.shape
a20=np.full_like(V,np.nan)
for i in range(20,T): a20[i]=np.nanmean(V[i-19:i+1],axis=0)
print("最近一日 20日均额<1000万 的只数:",np.sum(a20[-1]<1e7),"中位数(万):",np.nanmedian(a20[-1])/1e4)
def run(off,hold,cap=1e7,top=1,fee=0.003):
    ex=[];n=[1];emp=0
    for i in range(70+off,T-hold-1,hold):
        s=a20[i];e=O[i+1];x=O[i+1+hold]
        ok=~np.isnan(s)&~np.isnan(e)&~np.isnan(x)&(e<C[i]*1.095)
        cand=np.where(ok&(s<cap))[0]
        r=x/e-1;b=r[ok].mean()
        if len(cand)==0: emp+=1; n.append(n[-1]); continue
        pick=cand[np.argsort(s[cand])[:top]]
        p=r[pick].mean()-fee; ex.append(p-b); n.append(n[-1]*(1+p))
    ex=np.array(ex);n=np.array(n)
    return ex.mean()*100,ex.mean()/ex.std()*np.sqrt(len(ex)),(ex>0).mean()*100,n[-1],((n/np.maximum.accumulate(n))-1).min()*100,emp
for hold in (5,20):
  for cap in (1e7,3e7,1e12):
    R=np.array([run(o,hold,cap) for o in range(0,hold,max(1,hold//5))])
    print(f"持{hold}日 均额<{cap/1e4:.0f}万 单票: 超额{R[:,0].mean():.2f}% t{R[:,1].mean():.2f} 胜率{R[:,2].mean():.0f}% 净值{R[:,3].mean():.2f} 最差回撤{R[:,4].min():.1f}% 空仓期{R[:,5].mean():.0f}")
