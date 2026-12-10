import numpy as np,pandas as pd
z=np.load('cache/bs_arr.npz',allow_pickle=True);O,C,V,days=z['O'],z['C'],z['V'],z['days']
dt=pd.to_datetime(days);wd=dt.dayofweek.values;yr=dt.year.values
cc=C[1:]/C[:-1]-1;cc=np.vstack([np.full((1,C.shape[1]),np.nan),cc])
oc=C/O-1
ov=O[1:]/C[:-1]-1;ov=np.vstack([np.full((1,C.shape[1]),np.nan),ov])
def clip(x):return np.where(np.abs(x)>0.11,np.nan,x)
cc,oc,ov=clip(cc),clip(oc),clip(ov)
m_cc=np.nanmean(cc,1);m_oc=np.nanmean(oc,1);m_ov=np.nanmean(ov,1)
df=pd.DataFrame({'wd':wd,'yr':yr,'cc':m_cc*100,'oc':m_oc*100,'ov':m_ov*100})
df=df[df.yr>=2019]
print(df.groupby('wd')[['cc','oc','ov']].mean().round(3))
print(df.groupby(['yr','wd']).cc.mean().unstack().round(3))
# 小盘等权 (最小20%真实市值代理: RC低价) 
