exec(open('etf_mom.py').read().split('res=[]')[0])
def run2(L,K,buf,iv,start,freq=20,skip=5,cost=0.001):
    r=R[pool]; px=(1+r.fillna(0)).cumprod().where(r.notna())
    mom=px.shift(skip)/px.shift(skip+L)-1
    vol=r.rolling(60).std()
    days=list(R.index[R.index>=start]); w={}; out=[]
    for i,t in enumerate(days):
        tc=0
        if i%freq==0:
            m=mom.loc[t].dropna().sort_values(ascending=False)
            rank=list(m.index)
            keep=[h for h in w if h in rank and rank.index(h)<K+buf]
            pick=keep[:K]
            for s in rank:
                if len(pick)>=K: break
                if s not in pick: pick.append(s)
            if iv:
                x=pd.Series({s:1/vol.loc[t,s] for s in pick}); nw=(x/x.sum()).to_dict()
            else: nw={s:1/K for s in pick}
            keys=set(nw)|set(w); turn=sum(abs(nw.get(k,0)-w.get(k,0)) for k in keys)/2
            tc=turn*cost*2; w=nw
        g=sum(R.loc[t,k]*v for k,v in w.items() if pd.notna(R.loc[t,k])) if True else 0
        out.append(g-tc)
    return pd.Series(out,index=days)
import numpy as np
for L in [60,80]:
  for K in [2,3]:
    for buf,iv in [(0,0),(2,0),(0,1),(2,1)]:
        A=[];D=[];S=[];F=[];B=[]
        for off in range(0,20,4):
            st=R.index[R.index>='2019-07-01'][off]
            s=run2(L,K,buf,iv,str(st.date())); a=stats(s);h=len(s)//2
            A.append(a[0]);D.append(a[1]);S.append(a[2]);F.append(stats(s.iloc[:h])[0]);B.append(stats(s.iloc[h:])[0])
        print(L,K,'buf',buf,'iv',iv,'ann',np.median(A),f'({min(A)}~{max(A)})','dd',np.median(D),'sh',np.median(S),'前/后',np.median(F),np.median(B))
