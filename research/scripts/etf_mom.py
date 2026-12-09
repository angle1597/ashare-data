import json,numpy as np,pandas as pd,itertools
N=json.load(open('cache/etf/names.json'))
drop={'sh512000','sh512710','sz159995','sh512070'}
C={}
for s in N:
    d=json.load(open(f'cache/etf/{s}.json'))
    C[s]=pd.Series({x['d']:x['c'] for x in d})
P=pd.DataFrame(C).sort_index(); P.index=pd.to_datetime(P.index)
R=P.pct_change()
R=R.mask(R.abs()>0.11,0.0)  # splits/corporate actions
bench=R['sh510300']
pool=[s for s in N if s not in drop and s!='sh510300']
def run(L,skip,K,freq,filt,gold=True,start='2019-07-01',cost=0.001):
    cols=[s for s in pool if gold or s!='sh518880']
    r=R[cols]; idx=R.index
    px=(1+r.fillna(0)).cumprod().where(r.notna())
    mom=px.shift(skip)/px.shift(skip+L)-1
    ma=px.rolling(60).mean()
    bpx=(1+bench.fillna(0)).cumprod(); bma=bpx.rolling(120).mean()
    pos=pd.Series(0.0,index=idx); hold=[]; out=[]; prev=set()
    days=list(idx[idx>=start])
    for i,t in enumerate(days):
        if i%freq==0:
            m=mom.loc[t].dropna()
            if filt=='abs': m=m[m>0]
            if filt=='ma': m=m[px.loc[t,m.index]>ma.loc[t,m.index]]
            pick=list(m.sort_values(ascending=False).index[:K])
            if filt=='mkt' and bpx.loc[t]<bma.loc[t]: pick=[]
            new=set(pick); turn=len(new^prev)/max(K,1)/2 if (new or prev) else 0
            hold_next=pick; tc=turn*cost*2/1  # round trip share
            prev=new
        else: tc=0; hold_next=None
        out.append((t,hold,tc))
        if hold_next is not None: hold=hold_next
    # returns: holdings decided at t applied from t+1
    rets=[]
    for t,h,tc in out:
        g=R.loc[t,h].fillna(0).mean() if h else 0.0
        rets.append(g-tc)
    s=pd.Series(rets,index=[o[0] for o in out])
    return s
def stats(s):
    ann=(1+s).prod()**(250/len(s))-1; vol=s.std()*np.sqrt(250)
    eq=(1+s).cumprod(); dd=(eq/eq.cummax()-1).min()
    return round(ann*100,1),round(dd*100,1),round(ann/vol if vol>0 else 0,2)
res=[]
for L,skip,K,freq,filt in itertools.product([20,60,120],[0,5],[1,2,3],[5,20],['none','abs','ma','mkt']):
    s=run(L,skip,K,freq,filt); h=len(s)//2
    a=stats(s); a1=stats(s.iloc[:h]); a2=stats(s.iloc[h:])
    res.append(dict(L=L,skip=skip,K=K,freq=freq,filt=filt,ann=a[0],dd=a[1],sh=a[2],ann1=a1[0],ann2=a2[0]))
df=pd.DataFrame(res)
b=bench[bench.index>='2019-07-01']; ew=R[pool][R.index>='2019-07-01'].mean(axis=1)
print('沪深300',stats(b),stats(b.iloc[:len(b)//2]),stats(b.iloc[len(b)//2:]))
print('等权全部',stats(ew),stats(ew.iloc[:len(ew)//2]),stats(ew.iloc[len(ew)//2:]))
print('half split date',b.index[len(b)//2].date())
pd.set_option('display.width',200)
print(df.sort_values('sh',ascending=False).head(20).to_string())
print('share of configs with ann > ew ann:', (df.ann>stats(ew)[0]).mean(), 'median ann',df.ann.median(),'median sh',df.sh.median())
print(df.groupby('L')[['ann','sh']].median()); print(df.groupby('filt')[['ann','dd','sh']].median()); print(df.groupby('K')[['ann','dd','sh']].median()); print(df.groupby('freq')[['ann','sh']].median())
df.to_csv('etf_mom_grid.csv',index=False)
