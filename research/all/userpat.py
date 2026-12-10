exec(open('patbt.py').read().split("for hold,tp,sl in")[0])
import pickle
cy=np.load('cache/cyq.npz',allow_pickle=True);CONC=cy['CONC']
fl=pickle.load(open('cache/float.pkl','rb'));F=np.array([fl.get(s[-6:],np.nan) for s in syms])
with np.errstate(all='ignore'):
    cap=C*F[None,:]/1e8  # 亿（流通市值近似）
    h60=R(H).rolling(60).max().shift(5).values; l60=R(L).rolling(60).min().shift(5).values
    box=(h60/l60-1)<0.30           # 前60日横盘振幅<30%
    above=C/h60-1
    limt=ret>0.095
    ok=main[None,:]&np.isfinite(C)&(C>3)&~limt
    conc5=np.roll(CONC,5,0)
    base=box&(cap>30)
    for hold,tp,sl in [(5,0.08,0.05),(10,0.15,0.07),(20,0.25,0.08)]:
        Rr=fwd(hold,tp,sl);print('=== 持',hold,tp,sl)
        rep('基准',np.ones((T,N),bool),Rr)
        rep('横盘+市值>30亿+突破后拉3-10%',base&(above>0.03)&(above<0.10),Rr)
        rep('…+突破前筹码集中<10%',base&(above>0.03)&(above<0.10)&(conc5<0.10),Rr)
        rep('…+集中<10%+低位(获利盘前<50%)',base&(above>0.03)&(above<0.10)&(conc5<0.10)&(np.roll(PR,5,0)<0.5),Rr)
        rep('…+集中<10%+冷门(异常换手<1.5x)',base&(above>0.03)&(above<0.10)&(conc5<0.10)&(R(V).rolling(20).mean().values/R(V).rolling(250,min_periods=120).mean().values<1.5),Rr)
