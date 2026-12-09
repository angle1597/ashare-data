exec(open('etf_mom.py').read().split('res=[]')[0])
V=pd.DataFrame({s:pd.Series({x['d']:float(x['v']) for x in json.load(open(f'cache/etf/{s}.json'))}) for s in N}).sort_index(); V.index=pd.to_datetime(V.index)
V=V.reindex(R.index)
ratio=V.rolling(20).mean()/V.rolling(250,min_periods=120).mean()
def run3(L,K,thr,start,mode,freq=20,skip=5,cost=0.001):
    r=R[pool]; px=(1+r.fillna(0)).cumprod().where(r.notna())
    mom=px.shift(skip)/px.shift(skip+L)-1
    days=list(R.index[R.index>=start]); w={}; out=[]
    for i,t in enumerate(days):
        tc=0
        if i%freq==0:
            m=mom.loc[t].dropna()
            if mode=='cap':   # exclude crowded
                ok=ratio.loc[t].reindex(m.index); m=m[~(ok>thr)]
            elif mode=='need': # require rising volume
                ok=ratio.loc[t].reindex(m.index); m=m[ok>thr]
            pick=list(m.sort_values(ascending=False).index[:K])
            nw={s:1/K for s in pick}
            keys=set(nw)|set(w); tc=sum(abs(nw.get(k,0)-w.get(k,0)) for k in keys)/2*cost*2; w=nw
        out.append(sum(R.loc[t,k]*v for k,v in w.items() if pd.notna(R.loc[t,k]))-tc)
    return pd.Series(out,index=days)
for L in [60,80]:
 for K in [2,3]:
  for mode,thr in [('none',0),('cap',1.5),('cap',2.0),('need',1.0)]:
    A=[];D=[];S=[];F=[];B=[]
    for off in range(0,20,4):
        st=R.index[R.index>='2019-07-01'][off]
        s=run3(L,K,thr,str(st.date()),mode);a=stats(s);h=len(s)//2
        A.append(a[0]);D.append(a[1]);S.append(a[2]);F.append(stats(s.iloc[:h])[0]);B.append(stats(s.iloc[h:])[0])
    print(L,K,mode,thr,'ann',np.median(A),f'({min(A)}~{max(A)})','dd',np.median(D),'sh',np.median(S),'前/后',np.median(F),np.median(B))
