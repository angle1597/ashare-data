exec(open('patbt.py').read().split("for hold,tp,sl in")[0])
with np.errstate(all='ignore'):
    limt=ret>0.095
    ok=main[None,:]&np.isfinite(C)&(C>3)&~limt
    abt=R(V).rolling(20).mean().values/R(V).rolling(250,min_periods=120).mean().values  # 异常换手（LSY情绪因子）
    vol20=R(ret).rolling(20).std().values
    r20b=r20
    def dec(X,lo=True,q=0.1):
        Y=np.where(ok,X,np.nan);th=np.nanquantile(Y,q if lo else 1-q,axis=1,keepdims=True)
        return (Y<=th) if lo else (Y>=th)
    every5=np.zeros((T,N),bool);every5[::5]=True
    for hold in [10,20]:
        Rr=fwd(hold,9,9);print('=== 持',hold,'日（无止盈止损）')
        rep('基准',every5,Rr)
        rep('异常换手最低10%',dec(abt)&every5,Rr)
        rep('异常换手最高10%',dec(abt,False)&every5,Rr)
        rep('20日波动最低10%',dec(vol20)&every5,Rr)
        rep('20日跌幅最大10%(反转)',dec(r20b)&every5,Rr)
        rep('低异常换手+低波动',dec(abt,q=0.2)&dec(vol20,q=0.2)&every5,Rr)
        rep('低异常换手+低波动+20日跌幅大',dec(abt,q=0.3)&dec(vol20,q=0.3)&dec(r20b,q=0.3)&every5,Rr)
