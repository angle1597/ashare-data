exec(open('etf_mom.py').read().split('res=[]')[0])
pw=1.0
def run3(L,K,mkt,start,vt=None,stop=None,freq=20,cost=0.001,skip=5):
    r=R[pool]; idx=R.index
    px=(1+r.fillna(0)).cumprod().where(r.notna())
    mom=px.shift(skip)/px.shift(skip+L)-1
    bpx=(1+bench.fillna(0)).cumprod(); bma=bpx.rolling(120).mean()
    days=list(idx[idx>=start]); pw=1.0;hold=[];prev=set();rets=[];raw=[]
    peak=1;nav=1;out=False
    for i,t in enumerate(days):
        g=R.loc[t,hold].fillna(0).mean() if hold else 0.0; tc=0
        w=1.0
        if vt and len(raw)>=20:
            v=np.std(raw[-20:])*np.sqrt(250); w=min(1.0,vt/v) if v>0 else 1.0
        if out: w=0
        gr=g*w
        tc+=abs(w-pw)*cost
        pw=w
        if i%freq==0:
            m=mom.loc[t].dropna()
            pick=list(m.sort_values(ascending=False).index[:K])
            if mkt and bpx.loc[t]<bma.loc[t]: pick=[]
            new=set(pick); tc+=len(new^prev)/max(K,1)/2*cost*2*w; prev=new; hold=pick
            out=False; peak=nav
        raw.append(g)
        nav*=1+gr-tc; peak=max(peak,nav)
        if stop and nav/peak-1<-stop: out=True
        rets.append(gr-tc)
    return pd.Series(rets,index=days)
for vt,stop in [(None,None),(0.25,None),(0.30,None)]:
  for K in [2,3]:
    A=[];D=[];S=[];H1=[];H2=[]
    for off in range(0,20,4):
        st=R.index[R.index>='2019-07-01'][off]; s=run3(60,K,1,str(st.date()),vt,stop); a=stats(s);h=len(s)//2
        A.append(a[0]);D.append(a[1]);S.append(a[2]);H1.append(stats(s.iloc[:h])[0]);H2.append(stats(s.iloc[h:])[0])
    print(vt,stop,'K',K,f"ann {np.median(A):.1f} [{min(A):.1f},{max(A):.1f}] dd {np.median(D):.1f} sh {np.median(S):.2f} 前 {np.median(H1):.1f} 后 {np.median(H2):.1f}")
