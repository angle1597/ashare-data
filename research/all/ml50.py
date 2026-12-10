# 机器学习排序：预测未来20日内最高涨幅>=50%，每日选概率最高的1只（可买入），样本外测试
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
d=np.load('cache/full.npz',allow_pickle=True);O,C,H,L,V=[d[k] for k in 'OCHLV'];syms=d['syms'];days=d['days']
T,N=C.shape
main=np.array([s[-6:].startswith(('600','601','603','605','000','001','002','003')) for s in syms])
def f(t):
    c=C[t];pc=C[t-1]
    with np.errstate(all='ignore'):
        X=np.stack([c/pc-1, c/C[t-5]-1, c/C[t-20]-1, c/C[t-60]-1, c/np.nanmax(H[t-250:t],0)-1, c/np.nanmin(L[t-250:t],0)-1,
          V[t]/np.nanmean(V[t-5:t],0), V[t]/np.nanmean(V[t-60:t],0), (H[t]-c)/c, (c-L[t])/c, (c-O[t])/O[t],
          np.nanstd(C[t-20:t+1]/C[t-21:t]-1,0), np.nansum(C[t-20:t+1]/C[t-21:t]-1>0.095,0), np.log(c), np.log(np.nanmean(V[t-20:t]*C[t-20:t],0)),
          np.nanmax(H[t-60:t],0)/np.nanmin(L[t-60:t],0)],1)
    return X
H20=20
Xs,ys,ts,ids=[],[],[],[]
for t in range(260,T-H20,1):
    X=f(t);c=C[t]
    with np.errstate(all='ignore'):
        fut=np.nanmax(H[t+1:t+H20+1],0)/c-1
        ok=main&np.isfinite(c)&(c>0)&(c/C[t-1]-1<0.095)&np.all(np.isfinite(X),1)&np.isfinite(fut)&(c/C[t-20]-1<=0.3)&~((c/C[t-60]-1>0.8))
    i=np.where(ok)[0]
    Xs.append(X[i]);ys.append(fut[i]>=0.5);ts.append(np.full(len(i),t));ids.append(i)
X=np.vstack(Xs);y=np.concatenate(ys);tt=np.concatenate(ts);ii=np.concatenate(ids)
print('samples',len(y),'base',y.mean())
def sim(t,i):
    e=C[t,i];
    for k in range(1,H20+1):
        if L[t+k,i]<=e*0.9: return -0.10-0.003
        if H[t+k,i]>=e*1.5: return 0.5-0.003
        # 移动止盈：盈利>20%后跌回+10%走
    return C[t+H20,i]/e-1-0.003
ut=np.unique(tt)
# 滚动：每次用之前数据训练（间隔20日避免泄漏），测后续120日
res=[]
starts=list(range(ut[0]+300,ut[-1],120))
for s in starts:
    tr=tt<s-H20; te=(tt>=s)&(tt<s+120)
    if te.sum()==0: continue
    m=HistGradientBoostingClassifier(max_iter=200,learning_rate=0.05,max_leaf_nodes=31,class_weight='balanced').fit(X[tr],y[tr])
    p=m.predict_proba(X[te])[:,1]
    for t in np.unique(tt[te]):
        k=np.where(tt[te]==t)[0]; j=k[np.argsort(-p[k])[:3]]
        top=ii[te][j]
        res.append((t,[y[te][jj] for jj in j],sim(t,top[0]),np.mean([sim(t,x) for x in top])))
r=res
hit1=np.mean([x[1][0] for x in r]);hit3=np.mean([np.mean(x[1]) for x in r])
pt=np.array([x[2] for x in r]);p3=np.array([x[3] for x in r])
n=len(r);h=n//2
print('days',n,'top1 hit',round(hit1,4),'top3 hit',round(hit3,4))
print('top1 每笔',pt.mean(),'t',pt.mean()/pt.std()*n**.5,'前',pt[:h].mean(),'后',pt[h:].mean(),'胜率',(pt>0).mean())
print('top3 每笔',p3.mean(),'前',p3[:h].mean(),'后',p3[h:].mean())
print('test from',days[r[0][0]],'to',days[r[-1][0]])
