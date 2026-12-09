import numpy as np
z=np.load('cache/xsq.npz',allow_pickle=True);O,C,V,days=z['O'],z['C'],z['V'],z['days']
T,N=C.shape
amt20=np.full_like(V,np.nan)
for i in range(20,T): amt20[i]=np.nanmean(V[i-19:i+1],axis=0)
def run(off,top,hold=20,fee=0.003,lo=0):
    ex=[];navs=[1]
    for i in range(70+off,T-hold-1,hold):
        s=amt20[i];e=O[i+1];x=O[i+1+hold]
        ok=~np.isnan(s)&~np.isnan(e)&~np.isnan(x)&(e<C[i]*1.095)
        idx=np.where(ok)[0]; o=idx[np.argsort(s[idx])]; pick=o[lo:lo+top]
        r=x/e-1; p=r[pick].mean()-fee; b=r[ok].mean(); ex.append(p-b); navs.append(navs[-1]*(1+p))
    ex=np.array(ex); n=np.array(navs)
    return ex.mean()*100, ex.mean()/ex.std()*np.sqrt(len(ex)), (ex>0).mean()*100, n[-1], ((n/np.maximum.accumulate(n))-1).min()*100
for top in (5,10,30):
    R=np.array([run(o,top) for o in range(0,20,2)])
    print("top",top,"月超额均值 %.2f%% t均值 %.2f 胜率 %.0f%% 净值 %.2f 最差回撤 %.1f%%"%(R[:,0].mean(),R[:,1].mean(),R[:,2].mean(),R[:,3].mean(),R[:,4].min()))
R=np.array([run(o,30,lo=30) for o in range(0,20,2)]);print("次小30只",R[:,0].mean(),R[:,1].mean())
# daily drawdown of top30 monthly, off 0
print(days[70],days[-1],N)
