exec(open('etf_mom.py').read().split('res=[]')[0])
import numpy as np
cols=pool
r=R[cols]; px=(1+r.fillna(0)).cumprod().where(r.notna())
lp=np.log(px)
def slope_r2(L):
    x=np.arange(L); x=x-x.mean()
    def f(a):
        if np.isnan(a).any(): return np.nan
        b=(x*(a-a.mean())).sum()/(x*x).sum(); ss=((a-a.mean())**2).sum()
        r2=(b*b*(x*x).sum())/ss if ss>0 else 0
        return (np.exp(250*b)-1)*r2
    return lp.rolling(L).apply(f,raw=True)
sig={}
for L in [60,80]:
    base=px.shift(5)/px.shift(5+L)-1
    sig[f'base{L}']=base
    vol=r.rolling(L).std().shift(5)
    sig[f'riskadj{L}']=base/vol
sig['slope60']=slope_r2(60).shift(5)
def run2(S,K,off,freq=20,start='2019-07-01',cost=0.001):
    days=list(R.index[R.index>=start]); days=days[off:]
    hold=[];prev=set();rets=[]
    for i,t in enumerate(days):
        tc=0
        if i%freq==0:
            m=S.loc[t].dropna(); pick=list(m.sort_values(ascending=False).index[:K])
            new=set(pick); tc=len(new^prev)/max(K,1)/2*cost*2; prev=new
            nh=pick
        else: nh=None
        g=R.loc[t,hold].fillna(0).mean() if hold else 0.0
        rets.append(g-tc)
        if nh is not None: hold=nh
    return pd.Series(rets,index=days)
for name,S in sig.items():
    for K in [2,3]:
        A=[];D=[];H1=[];H2=[];Sh=[]
        for off in range(0,20,4):
            s=run2(S,K,off); a=stats(s);h=len(s)//2
            A.append(a[0]);D.append(a[1]);Sh.append(a[2]);H1.append(stats(s.iloc[:h])[0]);H2.append(stats(s.iloc[h:])[0])
        print(name,K,'ann med %.1f [%.1f,%.1f] dd %.1f sh %.2f | H1 %.1f H2 %.1f'%(np.median(A),min(A),max(A),np.median(D),np.median(Sh),np.median(H1),np.median(H2)))
