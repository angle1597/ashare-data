import numpy as np
z=np.load('cache/xsq.npz',allow_pickle=True);O,C,H,V,days=z['O'],z['C'],z['H'],z['V'],z['days']
T,N=C.shape
def roll(a,w,fn):
    o=np.full_like(a,np.nan)
    for i in range(w,T): o[i]=fn(a[i-w+1:i+1],axis=0)
    return o
ma20=roll(C,20,np.nanmean);ma60=roll(C,60,np.nanmean);hi60=roll(H,60,np.nanmax)
v5=roll(V,5,np.nanmean);v60=roll(V,60,np.nanmean)
m20=np.full_like(C,np.nan);m20[20:]=C[20:]/C[:-20]-1
m60=np.full_like(C,np.nan);m60[60:]=C[60:]/C[:-60]-1
up=np.full_like(C,np.nan);up[1:]=C[1:]/C[:-1]-1
lu20=roll((up>0.095).astype(float),20,np.nansum)
sigs={
 '全部(基准)':lambda i:np.ones(N,bool),
 '20日涨>30%':lambda i:m20[i]>0.3,
 '60日新高+放量2倍':lambda i:(C[i]>=hi60[i-1])&(v5[i]>2*v60[i]),
 '多头排列 C>MA20>MA60 且20日涨>20%':lambda i:(C[i]>ma20[i])&(ma20[i]>ma60[i])&(m20[i]>0.2),
 '20日内≥2个涨停':lambda i:lu20[i]>=2,
 '20日内≥3个涨停':lambda i:lu20[i]>=3,
 '当日涨停且60日新高':lambda i:(up[i]>0.095)&(C[i]>=hi60[i-1]),
}
for nm,f in sigs.items():
    hits=n=0;rs=[];bs=[];dd=[]
    for i in range(70,T-21):
        e=O[i+1];x=C[i+20]
        ok=~np.isnan(e)&~np.isnan(x)&~np.isnan(C[i])&(e<C[i]*1.095)
        s=f(i)&ok
        r=x/e-1
        if s.sum()==0: continue
        rs.append(np.nanmean(r[s]));bs.append(np.nanmean(r[ok]))
        hits+=np.sum(r[s]>=1.0);n+=s.sum()
    rs=np.array(rs);bs=np.array(bs);ex=rs-bs
    print(f"{nm}: 信号{n} 翻倍{hits} 命中{hits/max(n,1)*100:.2f}% 20日均收益{rs.mean()*100:.2f}% 超额{ex.mean()*100:.2f}%")
