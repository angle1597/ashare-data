import numpy as np, pandas as pd
z=np.load('cache/full.npz',allow_pickle=True)
O,C,H,L,V=[z[k] for k in 'OCHLV']; days=z['days']; syms=z['syms']
T,N=C.shape
amt=V*100*C
ret=np.full_like(C,np.nan); ret[1:]=C[1:]/C[:-1]-1
lu=(ret>0.095)&(np.abs(C-H)<1e-6+0.001*C)   # limit-up close (main board 10%; ST ignored)
def roll(a,w,f):
    return pd.DataFrame(a).rolling(w,min_periods=w).agg(f).values
fwdmax=np.full_like(C,np.nan)
Hdf=pd.DataFrame(H)
fm=Hdf[::-1].rolling(10,min_periods=10).max()[::-1].shift(-1).values  # max high t+1..t+10
fc10=pd.DataFrame(C).shift(-10).values
r5=C/pd.DataFrame(C).shift(5).values-1; r20=C/pd.DataFrame(C).shift(20).values-1; r60=C/pd.DataFrame(C).shift(60).values-1
lu20=roll(lu.astype(float),20,'sum')
vr=roll(amt,5,'mean')/roll(amt,60,'mean')
amt20=roll(amt,20,'mean')
hi250=roll(C,250,'max'); dhi=C/hi250-1
lo60=roll(C,60,'min'); dlo=C/lo60-1
gain=fm/C-1
start=np.where(days>='2024-12-04')[0][0]; end=T-10
rows=[]
for t in range(start,end):
    for j in range(N):
        if not np.isfinite(gain[t,j]) or not np.isfinite(r60[t,j]) or C[t,j]<=0: continue
        rows.append((t,j,gain[t,j],fc10[t,j]/C[t,j]-1,ret[t,j],lu[t,j],r5[t,j],r20[t,j],r60[t,j],lu20[t,j],vr[t,j],amt20[t,j]/1e8,C[t,j],dhi[t,j],dlo[t,j]))
df=pd.DataFrame(rows,columns='t j gain r10 ret_t lu_t r5 r20 r60 lu20 vr amt20 px dhi dlo'.split())
df.to_pickle('cache/big50.pkl')
print(len(df), df.j.nunique(), days[start], days[end-1])
df['hit']=df.gain>=0.5
print('base rate (intraday high +50% in 10d):', df.hit.mean())
