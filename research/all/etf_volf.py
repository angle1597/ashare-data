exec(open('etf_mom.py').read().split('res=[]')[0])
def run2(L,K,vmax,mkt,start,freq=20,cost=0.001,skip=5):
    r=R[pool]; idx=R.index
    px=(1+r.fillna(0)).cumprod().where(r.notna())
    mom=px.shift(skip)/px.shift(skip+L)-1
    vol=r.rolling(20).std()*np.sqrt(250)
    bpx=(1+bench.fillna(0)).cumprod(); bma=bpx.rolling(120).mean()
    days=list(idx[idx>=start]); hold=[];prev=set();rets=[]
    for i,t in enumerate(days):
        g=R.loc[t,hold].fillna(0).mean() if hold else 0.0; tc=0
        if i%freq==0:
            m=mom.loc[t].dropna()
            if vmax: m=m[vol.loc[t,m.index]<=vmax]
            pick=list(m.sort_values(ascending=False).index[:K])
            if mkt and bpx.loc[t]<bma.loc[t]: pick=[]
            new=set(pick); tc=len(new^prev)/max(K,1)/2*cost*2; prev=new; hold=pick
        rets.append(g-tc)
    return pd.Series(rets,index=days)
for vmax in [None,0.6,0.5,0.4,0.3]:
  for mkt in [0,1]:
    for K in [2,3]:
        A=[];D=[];S=[];H1=[];H2=[]
        for off in range(0,20,4):
            st=R.index[R.index>='2019-07-01'][off]; s=run2(60,K,vmax,mkt,str(st.date())); a=stats(s);h=len(s)//2
            A.append(a[0]);D.append(a[1]);S.append(a[2]);H1.append(stats(s.iloc[:h])[0]);H2.append(stats(s.iloc[h:])[0])
        print(vmax,'mkt',mkt,'K',K,f"ann med {np.median(A):.1f} [{min(A):.1f},{max(A):.1f}] dd {np.median(D):.1f} sh {np.median(S):.2f} 前半 {np.median(H1):.1f} 后半 {np.median(H2):.1f}")
