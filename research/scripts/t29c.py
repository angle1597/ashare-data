import pandas as pd,numpy as np,bisect
src=open('gdhs_port.py').read().split("def sim(")[0]
exec(src)
V=np.load("cache/full5.npz",allow_pickle=True)["V"].astype(float)
A=np.where(np.isfinite(V*C),V*C,np.nan)
amt20=pd.DataFrame(A).rolling(20,min_periods=15).mean().values
def stat(df,label):
    out=[]
    for _,r in df.iterrows():
        i,t0=r.i,r.t0
        if t0+21>=T or not np.isfinite(O[t0,i]) or O[t0,i]>=C[t0-1,i]*1.095: continue
        px=O[t0,i];res=None
        for t in range(t0,min(t0+20,T)):
            if L[t,i]<=px*0.92: res=-0.08;f='sl';break
            if H[t,i]>=px*1.2: res=0.2;f='tp';break
        if res is None: res=C[t0+19,i]/px-1;f='to'
        out.append((days[t0][:4],res-0.004,f))
    d=pd.DataFrame(out,columns=['y','r','f'])
    if len(d)==0: print(label,'n=0');return
    print(label,f'n={len(d)} 均{d.r.mean()*100:+.2f}% 中位{d.r.median()*100:+.2f}% 先+20 {(d.f=="tp").mean()*100:.0f}% 先-8 {(d.f=="sl").mean()*100:.0f}%',d.groupby('y').r.agg(['mean','count']).round(3).T.to_dict())
def ap(df):
    df=df.copy();df['amt']=[amt20[t-1,i] for t,i in zip(df.t0,df.i)]
    df['ap']=[(amt20[t-1][main & np.isfinite(amt20[t-1])]<a).mean() for t,a in zip(df.t0,df.amt)]
    return df
S=ap(S);print('S',len(S))
stat(S,'冷门池全体')
stat(S[S.ap<0.2],'冷门∩成交额后20%')
stat(S[S.ap<0.1],'冷门∩成交额后10%')
stat(S[S.ap>=0.2],'冷门∩成交额非后20%')
base=ap(R.sample(6000,random_state=1))
stat(base[base.ap<0.2],'基线:公告期成交额后20%')
stat(base,'基线:公告期随机')
