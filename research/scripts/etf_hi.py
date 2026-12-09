exec(open('etf_mom.py').read().split('res=[]')[0])
import json
import numpy as np
def run(sc,K,start,freq=20,cost=0.001):
    r=R[pool]; px=(1+r.fillna(0)).cumprod().where(r.notna())
    S=sc(px).shift(1)
    days=list(R.index[R.index>=start]); w={}; out=[]
    for i,t in enumerate(days):
        tc=0
        if i%freq==0:
            m=S.loc[t].dropna().sort_values(ascending=False)
            pick=list(m.index[:K]); nw={s:1/K for s in pick}
            keys=set(nw)|set(w); tc=sum(abs(nw.get(k,0)-w.get(k,0)) for k in keys)/2*cost*2; w=nw
        out.append(sum(r.loc[t,k]*v for k,v in w.items() if pd.notna(r.loc[t,k]))-tc)
    return pd.Series(out,index=days)
def mom(L,sk=5): return lambda px: px.shift(sk)/px.shift(sk+L)-1
def hi(N): return lambda px: px/px.rolling(N).max()
def comb(px): return mom(60)(px).rank(axis=1)+mom(120)(px).rank(axis=1)
cands={'mom80':mom(80),'high120':hi(120),'high250':hi(250),'mom60+120':comb}
for n,f in cands.items():
  for K in [2,3]:
    A=[];D=[];S=[];F=[];B=[]
    for off in range(0,20,4):
        st=R.index[R.index>='2019-07-01'][off]
        s=run(f,K,str(st.date())); a=stats(s);h=len(s)//2
        A.append(a[0]);D.append(a[1]);S.append(a[2]);F.append(stats(s.iloc[:h])[0]);B.append(stats(s.iloc[h:])[0])
    print(n,K,'ann',np.median(A),f'({min(A)}~{max(A)})','dd',np.median(D),'sh',np.median(S),'前/后',np.median(F),np.median(B))
print('---grid')
for N in [40,60,90,120,150,200]:
  for fq in [10,20]:
    A=[];D=[];F=[];B=[]
    for off in range(0,20,4):
        st=R.index[R.index>='2019-07-01'][off]
        s=run(hi(N),2,str(st.date()),freq=fq); a=stats(s);h=len(s)//2
        A.append(a[0]);D.append(a[1]);F.append(stats(s.iloc[:h])[0]);B.append(stats(s.iloc[h:])[0])
    print(N,fq,np.median(A),f'({min(A)}~{max(A)})',np.median(D),np.median(F),np.median(B))
px=(1+R[pool].fillna(0)).cumprod(); h=hi(120)(px).iloc[-1].sort_values(ascending=False)
nm=json.load(open('cache/etf/names.json'))
print([(nm.get(k,k),round(v,3)) for k,v in h.head(5).items()])
