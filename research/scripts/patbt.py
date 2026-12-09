import numpy as np,pandas as pd
d=np.load('cache/full.npz',allow_pickle=True);O,C,H,L,V=[d[k].astype(float) for k in 'OCHLV'];syms=[str(s) for s in d['syms']];days=[str(x) for x in d['days']]
T,N=C.shape
main=np.array([s[-6:].startswith(('600','601','603','605','000','001','002','003')) for s in syms])
z=np.load('cache/cyq.npz');PR=z['PR']
R=lambda k:pd.DataFrame(k)
with np.errstate(all='ignore'):
    ma5=R(C).rolling(5).mean().values;ma10=R(C).rolling(10).mean().values;ma20=R(C).rolling(20).mean().values;ma60=R(C).rolling(60).mean().values
    v5=R(V).rolling(5).mean().values;v20=R(V).rolling(20).mean().values
    pc=np.roll(C,1,0);ret=C/pc-1
    r5=C/np.roll(C,5,0)-1;r20=C/np.roll(C,20,0)-1;r60=C/np.roll(C,60,0)-1
    hh20=R(H).rolling(20).max().shift(1).values;ll20=R(L).rolling(20).min().shift(1).values
    lim=ret>0.095
    lim20=R(lim.astype(float)).rolling(20).sum().values
    idx=np.nanmean(np.where(main,ret,np.nan),1)[:,None]
    idxC=np.cumprod(1+np.nan_to_num(idx[:,0]));im20=pd.Series(idxC).rolling(20).mean().values
    weak=(idxC<im20)[:,None]
    ok=(r20<0.3)&(lim20<3)&(r5<0.15)&main[None,:]&np.isfinite(C)&~lim&(C>3)
def fwd(hold,tp,sl):
    Rr=np.full((T,N),np.nan)
    for t in range(1,T-hold):
        o=O[t+1];okb=np.isfinite(o)&(o<C[t]*1.095)
        res=np.full(N,np.nan);done=np.zeros(N,bool)
        for j in range(t+1,t+1+hold):
            lo_=L[j] if j>t+1 else np.full(N,np.inf)  # T+1: 买入当天不能卖
            stop=(~done)&(lo_<=o*(1-sl));res[stop]=-sl;done|=stop
            win=(~done)&(H[j]>=o*(1+tp))&(j>t+1);res[win]=tp;done|=win
        res[~done]=C[t+hold,~done]/o[~done]-1;res=res-0.003;res[~okb]=np.nan;Rr[t]=res
    return Rr
h=T//2+125
def rep(name,S,Rr):
    S=S&ok&np.isfinite(Rr);S[:250]=False
    base=np.nanmean(np.where(ok,Rr,np.nan),1)
    ts,ii=np.where(S);x=Rr[ts,ii];e=x-base[ts]
    if len(x)<40: print(name,'n',len(x));return
    yr=np.array([days[t][:4] for t in ts]);nd=len(set(ts))
    w=lambda m:(x[m]>0).mean()*100
    print(f'{name:26s} n{len(x):5d}/{nd:3d}日 胜{w(np.ones(len(x),bool)):3.0f}% 每笔{x.mean()*100:+.2f}% 超额{e.mean()*100:+.2f}% 前胜{w(ts<h):3.0f}/{x[ts<h].mean()*100:+.1f} 后胜{w(ts>=h):3.0f}/{x[ts>=h].mean()*100:+.1f} | '+' '.join(f'{y[2:]}胜{w(yr==y):.0f}' for y in['2024','2025','2026']))
with np.errstate(all='ignore'):
    sig={
    '强势缩量回踩MA10':(r20>0.10)&(C>ma20)&(ma10>ma20)&(np.abs(C/ma10-1)<0.02)&(V<0.6*v5)&(ret<0.01),
    '回踩MA20缩量+60日上行':(ma20>ma60)&(np.abs(L/ma20-1)<0.015)&(C>ma20)&(V<0.7*v20)&(r60>0.1),
    '平台放量突破':((hh20/ll20-1)<0.15)&(C>hh20)&(V>2*v20)&(ret>0.03),
    '低位平台突破(PR跳升)':((hh20/ll20-1)<0.15)&(C>hh20)&(V>2*v20)&(np.roll(PR,1,0)<0.5),
    '弱市逆势放量':(idx<-0.01)&(ret>0.03)&(V>1.5*v20)&(C>ma20),
    '大盘跌日抗跌站稳':(idx<-0.015)&(ret>0)&(C>ma10)&(ma10>ma20),
    '首板次日不破':np.roll(lim,1,0)&(L>pc*0.98)&(ret>-0.02)&(ret<0.05)&(V<np.roll(V,1,0)*1.2),
    '老鸭头再起':(r20>0.10)&(np.roll(C,1,0)<np.roll(ma5,1,0))&(C>ma5)&(V>1.3*np.roll(v5,1,0))&(C>ma20)&(ret>0.02)&(ret<0.07),
    '缩量十字星在MA10上':(np.abs(C/O-1)<0.005)&(V<0.5*v5)&(C>ma10)&(ma10>ma20)&(r20>0.05),
    '均线多头+量价齐升':(ma5>ma10)&(ma10>ma20)&(ma20>ma60)&(ret>0.02)&(ret<0.06)&(V>1.2*v5)&(r20<0.15),
    }
for hold,tp,sl in [(5,0.06,0.05),(10,0.10,0.07)]:
    Rr=fwd(hold,tp,sl);print(f'=== 持{hold}日 止盈{tp*100:.0f}% 止损{sl*100:.0f}% (基准=同日全部合格主板)')
    rep('基准:全部',np.ones((T,N),bool),Rr)
    for k,s in sig.items():
        rep(k,s,Rr); 
        if k in('强势缩量回踩MA10','平台放量突破','老鸭头再起','均线多头+量价齐升','弱市逆势放量'): rep(' └弱市下',s&weak,Rr)
