import numpy as np,json
d=np.load('cache/bs_arr.npz',allow_pickle=True)
RC=d['RC'];days=d['days'];syms=list(d['syms'])
names={x['code']:x['name'] for x in json.load(open('cache/main_universe.json'))}
want=['光线传媒','华策影视','慈文传媒','博纳影业','万达电影','横店影视','中国电影','上海电影','幸福蓝海','欢瑞世纪','唐德影视','北京文化','华谊兄弟','金逸影视','中视传媒','印纪传媒','长城影视','捷成股份','当代东方','ST 唐德']
idx=[]
for i,s in enumerate(syms):
    n=names.get(s[-6:],'')
    if any(w in n for w in want[:-1]) or n in('幸福蓝海','万达电影'): idx.append(i);print(s,n)
print(len(idx),days[0],days[-1],RC.shape)
R=RC[:,idx]
ret=np.diff(np.log(R),axis=0)  # nan ok
ret=np.nan_to_num(ret,nan=0.0)
valid=~np.isnan(np.log(R))
cnt=valid[1:]&valid[:-1]
ew=np.where(cnt.sum(1)>0,(ret*cnt).sum(1)/np.maximum(cnt.sum(1),1),0)
ix=np.exp(np.cumsum(ew));ix=np.r_[1,ix]
T=len(ix);yr=np.array([str(x)[:4] for x in days])
print('start',days[0])
ma20=np.array([ix[max(0,t-19):t+1].mean() for t in range(T)])
dd=np.full(T,np.nan);dd[20:]=ix[20:]/ix[:-20]-1
res={h:[] for h in(5,10,20,60)};ev=[];last=-99
for t in range(250,T-1):
    if dd[t]<-0.15 and t-last>=20:
        last=t;ev.append(t)
print('events',len(ev))
rows=[]
for t in ev:
    r=[ix[min(t+h,T-1)]/ix[t]-1 if t+h<T else np.nan for h in(5,10,20,60)]
    hit=next((k for k in range(1,61) if t+k<T and ix[t+k]>=ma20[t+k]),None)
    rows.append((yr[t],days[t],r,hit));print(yr[t],str(days[t])[:10],['%.1f'%(x*100) for x in r],hit)
A=np.array([r for _,_,r,_ in rows],float)
print('median',np.nanmedian(A,0),'pos',np.nanmean(A>0,0),'n',len(A))
# all days baseline
b=[np.nanmedian(ix[h:]/ix[:-h]-1) for h in(5,10,20,60)];print('base median',b)
# individual stocks 20d<-35% (27)
