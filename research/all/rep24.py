import numpy as np,pandas as pd
z=np.load('cache/bs_arr.npz',allow_pickle=True);C,RC,V,ST,days=z['C'],z['RC'],z['V'],z['ST'],z['days']
T,N=C.shape;yr=pd.to_datetime(days).year.values
amt=pd.DataFrame(RC*V).rolling(20,min_periods=16).mean().values
r=np.full_like(C,np.nan);r[1:]=C[1:]/C[:-1]-1
lim=r>0.095
proxy=RC*amt
cost=0.004
def run(lab,minamt,mode,n=30):
    res=[]
    for t in range(260,T-21,20):
        ok=~np.isnan(amt[t])&~np.isnan(C[t])&(ST[t]!=1)&(RC[t]>=3)&~np.isnan(C[t+1])&~np.isnan(C[t+21])&~lim[t]&(amt[t]>=minamt)&~np.isnan(C[t-20])
        if ok.sum()<300:continue
        idx=np.where(ok)[0]
        fr=np.clip(C[t+21]/C[t+1]-1,-0.6,2)
        if mode=='small': sel=idx[np.argsort(proxy[t][idx])[:n]]
        else:
            s=idx[np.argsort(proxy[t][idx])[:200]]
            m20=C[t][s]/C[t-20][s]-1
            sel=s[np.argsort(m20)[:n]]
        res.append((yr[t],fr[sel].mean()-cost,fr[idx].mean()-0))
    d=pd.DataFrame(res,columns=['y','p','b'])
    eq=(1+d.p).cumprod();dd=(eq/eq.cummax()-1).min()
    ann=eq.iloc[-1]**(12/len(d))-1
    print(lab,mode,'期',len(d),'月均净%.2f%% 超额%.2f%% 年化%.1f%% 回撤%.0f%% 正期%.0f%%'%(d.p.mean()*100,(d.p-d.b).mean()*100,ann*100,dd*100,(d.p>0).mean()*100))
    print('  分年净',(d.p.groupby(d.y).mean()*100).round(1).to_dict())
for lab,m in [('无下限',0),('额>5000万',5e7),('额>1.6亿',1.6e8)]:
    for mode in ['small','rev']: run(lab,m,mode)
