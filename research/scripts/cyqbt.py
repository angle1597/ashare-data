import numpy as np
d=np.load('cache/full.npz',allow_pickle=True);O,C,H,L,V=[d[k].astype(float) for k in 'OCHLV'];syms=[str(s) for s in d['syms']];days=[str(x) for x in d['days']]
z=np.load('cache/cyq.npz');PR,CONC,PEAK=z['PR'],z['CONC'],z['PEAK'];T,N=C.shape
main=np.array([s[-6:].startswith(('600','601','603','605','000','001','002','003')) for s in syms])
with np.errstate(all='ignore'):
    import pandas as pd
    hi250=pd.DataFrame(H).rolling(250,min_periods=120).max().values
    low=C/hi250-1<-0.3
    r20=C/np.roll(C,20,0)-1;r5=C/np.roll(C,5,0)-1
    vma=pd.DataFrame(V).rolling(20).mean().values
    lim=C/np.roll(C,1,0)-1>0.095
def fwd(hold,tp=None,sl=None):
    R=np.full((T,N),np.nan)
    for t in range(1,T-hold):
        o=O[t+1];ok=np.isfinite(o)&(o<C[t]*1.095)
        if tp is None:
            R[t]=np.where(ok,C[t+hold]/o-1-0.003,np.nan)
        else:
            res=np.full(N,np.nan);done=np.zeros(N,bool)
            for j in range(t+2,t+1+hold):
                stop=(~done)&(L[j]<=o*(1-sl));res[stop]=-sl-0.003;done|=stop
                win=(~done)&(H[j]>=o*(1+tp));res[win]=tp-0.003;done|=win
            res[~done]=C[t+hold,~done]/o[~done]-1-0.003;res[~ok]=np.nan;R[t]=res
    return R
h=T//2+125
def rep(name,S,R):
    S=S&main[None,:]&np.isfinite(R);S[:250]=False
    base=np.nanmean(np.where(main[None,:]&low,R,np.nan),1)
    ts,ii=np.where(S);x=R[ts,ii];e=x-base[ts]
    if len(x)<30: print(name,len(x));return
    yr=np.array([days[t][:4] for t in ts])
    print(f'{name:34s} n{len(x):5d} 每笔{x.mean()*100:5.2f}% 胜{(x>0).mean()*100:4.0f}% 超低位基准{e.mean()*100:+.2f}% t{e.mean()/e.std()*len(e)**.5:5.2f} 前{e[ts<h].mean()*100:+.2f} 后{e[ts>=h].mean()*100:+.2f} | '+' '.join(f'{y}{x[yr==y].mean()*100:+.1f}' for y in['2024','2025','2026']))
for hold in [10,20]:
    R=fwd(hold);print('== 持',hold,'天，无止损')
    with np.errstate(all='ignore'):
        dense=CONC<0.10
        brk=(C>PEAK*1.03)&(np.roll(C,1,0)<=np.roll(PEAK,1,0)*1.03)
        volx=V>1.5*vma
        rep('低位+单峰密集(<10%)',low&dense,R)
        rep('低位+单峰密集+放量突破峰',low&dense&brk&volx&~lim,R)
        rep('单峰密集+放量突破峰(任意位置)',dense&brk&volx&~lim,R)
        rep('低位+密集<15%+突破峰',low&(CONC<0.15)&brk&~lim,R)
        rep('获利盘<3%(套牢极致)',(PR<0.03)&low,R)
        rep('获利盘由<10%升到>80%(一日)',(np.roll(PR,1,0)<0.1)&(PR>0.8)&~lim,R)
        rep('获利盘>90%+密集<10%(控盘)',(PR>0.9)&dense&(r20<0.3)&~lim,R)
        rep('v2.6 低位密集突破+5日<15%',low&(CONC<0.12)&brk&volx&~lim&(r5<0.15),R)
