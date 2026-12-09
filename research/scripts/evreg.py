exec(open('evbt2.py').read().split("h=T//2+125")[0])
h=T//2+125
import pandas as pd
ma20=pd.DataFrame(C).rolling(20).mean().values
with np.errstate(all='ignore'):
    br=np.nanmean(C>ma20,1)          # breadth
    eq=np.nanmean(C[1:]/C[:-1]-1,1);eq=np.r_[0,eq];idx=np.cumprod(1+np.nan_to_num(eq));im=pd.Series(idx).rolling(20).mean().values
def go(name,cond,types=('buyback','zengchi'),tp=0.2,sl=0.08,hold=20):
    x=[];ts=[]
    for t_,i,t in rows:
        if t_ not in types or t<250: continue
        with np.errstate(all='ignore'):
            if not C[t-1,i]/np.nanmax(H[t-250:t,i])-1<-0.3: continue
        if not cond(t,i): continue
        r=sim(i,t,tp,sl,hold)
        if r: x.append(r[0]);ts.append(t)
    x=np.array(x);ts=np.array(ts)
    if len(x)<20: print(name,len(x));return
    print(f'{name:28s} n{len(x):4d} 每笔{x.mean()*100:5.2f}% 胜{(x>0).mean()*100:4.1f}% 前{x[ts<h].mean()*100:5.2f} 后{x[ts>=h].mean()*100:5.2f} 最差连续?')
go('base',lambda t,i:True)
go('breadth<0.4 (弱市)',lambda t,i:br[t-1]<0.4)
go('breadth>0.6 (强市)',lambda t,i:br[t-1]>0.6)
go('指数>MA20',lambda t,i:idx[t-1]>im[t-1])
go('指数<MA20',lambda t,i:idx[t-1]<im[t-1])
go('公告日跌>2%',lambda t,i:C[t-1,i]/C[t-2,i]-1<-0.02)
go('公告日涨>2%',lambda t,i:C[t-1,i]/C[t-2,i]-1>0.02)
go('20日跌>10%',lambda t,i:C[t-1,i]/C[t-21,i]-1<-0.10)
go('小盘(成交额后半)',lambda t,i:np.nanmean(V[t-20:t,i]*C[t-20:t,i])<np.nanmedian(np.nanmean(V[t-20:t]*C[t-20:t],0)))
go('大盘(成交额前半)',lambda t,i:np.nanmean(V[t-20:t,i]*C[t-20:t,i])>=np.nanmedian(np.nanmean(V[t-20:t]*C[t-20:t],0)))
for tp,sl,hd in [(0.1,0.05,10),(0.15,0.08,20),(0.3,0.1,20),(9,9,5),(9,9,10)]:
    go(f'TP{tp} SL{sl} 持{hd}',lambda t,i:True,tp=tp,sl=sl,hold=hd)
