import json,os,numpy as np
z=np.load('cache/xsq.npz',allow_pickle=True);days=list(z['days']);syms=list(z['syms'])
T,N=len(days),len(syms);di={d:i for i,d in enumerate(days)}
L=np.full((T,N),np.nan)
for j,s in enumerate(syms):
    for x in json.load(open(f'cache/q_{s}.json')):
        if x['d'] in di: L[di[x['d']],j]=x['l']
O,C,H=z['O'],z['C'],z['H']
np.save('cache/xsq_L.npy',L)
COST=0.003
def roll(a,w,fn):
    o=np.full_like(a,np.nan)
    for i in range(w-1,T): o[i]=fn(a[i-w+1:i+1],axis=0)
    return o
rng=H-L; IBS=np.where(rng>0,(C-L)/rng,np.nan)
pc=np.vstack([np.full((1,N),np.nan),C[:-1]]); ph=np.vstack([np.full((1,N),np.nan),H[:-1]])
chg=C/pc-1
hh10=roll(H,10,np.nanmax); ar25=roll(rng,25,np.nanmean)
ma5=roll(C,5,np.nanmean); ma200=roll(C,200,np.nanmean)
d=np.diff(C,axis=0,prepend=np.nan); up=np.where(d>0,d,0); dn=np.where(d<0,-d,0)
au=roll(up,2,np.nanmean); ad=roll(dn,2,np.nanmean); RSI2=np.where(au+ad>0,100*au/(au+ad),50)
lu=chg>=0.095; ld=chg<=-0.095
# 基准：同池等权 close->next open 与 close->close 收益
on=np.vstack([O[1:]/C[:-1]-1,np.full((1,N),np.nan)])
def stats(name,ev):  # ev: list of (day, ret, bench)
    if not ev: print(name,'无信号');return
    a=np.array(ev); byd={}
    for dd,r,b in a: byd.setdefault(dd,[]).append(r-b)
    x=np.array([np.mean(v) for v in byd.values()])
    half=len(a)//2; a1=a[np.argsort(a[:,0])]
    e1=(a1[:half,1]-a1[:half,2]).mean(); e2=(a1[half:,1]-a1[half:,2]).mean()
    res=dict(n=len(a),days=len(x),avg=round(a[:,1].mean()*100,2),excess=round((a[:,1]-a[:,2]).mean()*100,2),
             win=round((a[:,1]>0).mean()*100,1),t=round(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))),2),h1=round(e1*100,2),h2=round(e2*100,2))
    print(name,res);R[name]=res
R={}
def overnight(name,mask):
    ev=[]
    for i in range(210,T-1):
        m=mask[i]&~lu[i]&~np.isnan(on[i])
        b=np.nanmean(on[i])
        for j in np.where(m)[0]: ev.append((i,on[i,j]-COST,b))
    stats(name,ev)
def swing(name,mask,exitf,maxh=10):
    ev=[];HOLD.clear()
    for i in range(210,T-maxh-1):
        m=mask[i]&~lu[i]&~np.isnan(C[i])
        for j in np.where(m)[0]:
            for k in range(i+1,i+maxh+1):
                if np.isnan(C[k,j]): continue
                if exitf(k,j) or k==i+maxh: break
            r=C[k,j]/C[i,j]-1-COST; b=np.nanmean(C[k]/C[i]-1)
            if np.isfinite(r) and np.isfinite(b): ev.append((i,r,b)); HOLD.append(k-i)
    stats(name,ev); print('  平均持有',round(np.mean(HOLD),1),'天')
HOLD=[]
overnight('A1 IBS<0.1 收盘买-次日开盘卖',IBS<0.1)
overnight('A2 IBS<0.2 且当日跌>3% 收盘买-次日开盘卖',(IBS<0.2)&(chg<-0.03))
overnight('A3 跌停收盘买-次日开盘卖',ld)
overnight('A4 日内跌>5%(收/开) 收盘买-次日开盘卖',C/O-1<-0.05)
ex_prevhigh=lambda k,j: C[k,j]>H[k-1,j]
import builtins
swing('B1 Reddit vaanam: C<10日高-2.5×均幅 且 IBS<0.3，收>前高卖',(C<hh10-2.5*ar25)&(IBS<0.3),ex_prevhigh)
swing('B2 IBS<0.2 收>前高卖',IBS<0.2,ex_prevhigh)
swing('C1 Connors RSI2<5 且 C>MA200，收>MA5卖',(RSI2<5)&(C>ma200),lambda k,j: C[k,j]>ma5[k,j])
swing('C2 Connors RSI2<5（不加MA200），收>MA5卖',RSI2<5,lambda k,j: C[k,j]>ma5[k,j])
# 月末效应：等权池在月末最后1日+月初前3日 vs 其他日
r=np.nanmean(C[1:]/C[:-1]-1,axis=1); mon=[x[:7] for x in days]
tom=[];oth=[]
for i in range(1,T):
    idx=i  # return on day i
    m=mon[i]; first=[k for k in range(T) if mon[k]==m]
    pos=first.index(i); last=(i+1<T and mon[i+1]!=m)
    (tom if pos<3 or last else oth).append(r[i-1])
tom=np.array(tom);oth=np.array(oth)
R['D 月末+月初4天 等权池日均']=dict(tom=round(tom.mean()*100,3),other=round(oth.mean()*100,3),n_tom=len(tom),t=round((tom.mean()-oth.mean())/np.sqrt(tom.var()/len(tom)+oth.var()/len(oth)),2))
print(R['D 月末+月初4天 等权池日均'])
json.dump(R,open('us_forum_results.json','w'),ensure_ascii=False,indent=1)
