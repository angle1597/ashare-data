import pickle,numpy as np,collections
data=pickle.load(open('cache/bkflow_hist.pkl','rb'))
dates=sorted(set().union(*[{x['opendate'] for x in v} for v in data.values()]))
names=list(data);D=len(dates);N=len(names);di={d:i for i,d in enumerate(dates)}
R=np.full((D,N),np.nan);F=np.full((D,N),np.nan)
for j,n in enumerate(names):
    for x in data[n]:
        i=di[x['opendate']];R[i,j]=float(x['avg_changeratio']);F[i,j]=float(x['r0_ratio'])
R=np.clip(R,-0.2,0.2)
tot=np.nanprod(1+R,0);bad=[names[j] for j in range(N) if tot[j]>8 or tot[j]<0.1];print('剔除异常板块',bad,[round(tot[names.index(b)],1) for b in bad])
for b in bad:
    j=names.index(b);R[:,j]=np.nan;F[:,j]=np.nan
print('板块累计中位',np.nanmedian(tot))
print(dates[0],dates[-1],D,N)
def roll(A,n):
    out=np.full_like(A,np.nan);c=np.nancumsum(np.nan_to_num(A),0)
    out[n:]=(c[n:]-c[:-n])/n;return out
def mom(n):
    lr=np.log1p(np.nan_to_num(R));c=np.cumsum(lr,0);out=np.full_like(R,np.nan);out[n:]=np.exp(c[n:]-c[:-n])-1;return out
F5,F20,F60=roll(F,5),roll(F,20),roll(F,60)
P5,P20,P60=mom(5),mom(20),mom(60)
POS60=roll((F>0).astype(float),60)
import sys
H=20;K=int(sys.argv[1]) if len(sys.argv)>1 else 3
starts=list(range(80,D-H-2,H))
def fwd(t):  # skip t+1 (signal after close, buy next day close)
    return np.prod(1+np.nan_to_num(R[t+2:t+2+H]),0)-1
strat={
 '20日主力流入前3':lambda t:F20[t],
 '60日主力流入前3':lambda t:F60[t],
 '5日主力流入前3':lambda t:F5[t],
 '三周期都流入(排名和)':lambda t:np.where((F5[t]>0)&(F20[t]>0)&(F60[t]>0),-(np.argsort(np.argsort(-F5[t]))+np.argsort(np.argsort(-F20[t]))+np.argsort(np.argsort(-F60[t]))),-1e9),
 '60日流入天数最多':lambda t:POS60[t],
 '流入前10中价涨(20日)':lambda t:np.where((np.argsort(np.argsort(-F20[t]))<10)&(P20[t]>0),F20[t],-1e9),
 '流入前10中价跌(20日)':lambda t:np.where((np.argsort(np.argsort(-F20[t]))<10)&(P20[t]<0),F20[t],-1e9),
 '流入前10中60日跌最多':lambda t:np.where(np.argsort(np.argsort(-F60[t]))<10,-P60[t],-1e9),
 '20日主力流出最多3个':lambda t:-F20[t],
 '纯价格动量20日前3':lambda t:P20[t],
}
yrs=[dates[t][:4] for t in starts]
print('样本期',dates[starts[0]],'~',dates[starts[-1]],'期数',len(starts),'每期持有20日，等权基准=48板块')
for nm,fn in strat.items():
    ex=[]
    for t in starts:
        s=np.nan_to_num(fn(t),nan=-1e9);fr=fwd(t);ok=np.isfinite(fr)
        top=[j for j in np.argsort(-s) if s[j]>-1e8][:K]
        if not top: ex.append(np.nan);continue
        ex.append(fr[top].mean()-np.nanmean(fr))
    ex=np.array(ex);by=collections.defaultdict(list)
    for y,e in zip(yrs,ex):
        if np.isfinite(e): by[y].append(e)
    ann=np.nanmean(ex)*12.6
    print(f"{nm:16s} 每期超额均{np.nanmean(ex)*100:+.2f}% 年化约{ann*100:+.1f}% 胜率{np.nanmean(ex>0)*100:.0f}% |",' '.join(f"{y}:{np.sum(v)*100:+.0f}" for y,v in sorted(by.items())))
