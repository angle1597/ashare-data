import numpy as np
z=np.load('cache/bs_arr.npz',allow_pickle=True)
O,C,H,L,RC,ST=z['O'],z['C'],z['H'],z['L'],z['RC'],z['ST'];days=z['days']
T,N=C.shape
r=np.full((T,N),np.nan);r[1:]=C[1:]/C[:-1]-1
ew=np.nanmean(r,1)
def ma(k):
    out=np.full((T,N),np.nan);cs=np.nancumsum(np.nan_to_num(C),0)
    out[k:]=(cs[k:]-cs[:-k])/k;return out
m5,m10,m20=ma(5),ma(10),ma(20)
def sim(i,j,stop=.06,tgt=.10,hold=5):
    p=O[i+1,j]
    if not p>0: return None
    # limit-up open skip
    if O[i+1,j]/C[i,j]>1.095: return None
    for k in range(i+1,min(i+1+hold,T)):
        if L[k,j]<=p*(1-stop): return -stop
        if H[k,j]>=p*(1+tgt): return tgt
    k=min(i+hold,T-1);return C[k,j]/p-1
def run(name,cond,topn=3,wk=True):
    res=[]
    for i in range(25,T-7):
        if wk and not ew[i]<-0.003: continue
        if not wk and ew[i]<-0.003: continue
        ok=cond(i)&(ST[i]!=1)&~np.isnan(C[i])
        idx=np.where(ok)[0]
        if len(idx)==0: continue
        idx=idx[np.argsort(-r[i,idx])][:topn]
        for j in idx:
            x=sim(i,j)
            if x is not None: res.append((str(days[i])[:4],x-0.004))
    ys=sorted(set(a for a,_ in res));v=np.array([b for _,b in res]);v=v[~np.isnan(v)]
    print(name,'n',len(v),'mean%.2f%% win%.0f%%'%(np.nanmean(v)*100,(v>0).mean()*100),' '.join('%s:%.1f(%d)'%(y,np.nanmean([b for a,b in res if a==y])*100,sum(1 for a,_ in res if a==y)) for y in ys))
# baseline: any stock next day buy, random
def base(i): return ~np.isnan(C[i])&(RC[i]<15)
run('随机(弱日,价<15,取涨幅前3 无均线)',lambda i:base(i)&(r[i]>0.02))
run('逆势+低价+多头',lambda i:base(i)&(r[i]>0.03)&(RC[i]<10)&(m5[i]>m10[i])&(m10[i]>m20[i]))
run('逆势+低价+多头 弱日外对照',lambda i:base(i)&(r[i]>0.03)&(RC[i]<10)&(m5[i]>m10[i])&(m10[i]>m20[i]),wk=False)
run('逆势涨幅>5%+低价+多头',lambda i:base(i)&(r[i]>0.05)&(RC[i]<10)&(m5[i]>m10[i])&(m10[i]>m20[i]))
run('逆势+低价+多头 取10只',lambda i:base(i)&(r[i]>0.03)&(RC[i]<10)&(m5[i]>m10[i])&(m10[i]>m20[i]),topn=10)
