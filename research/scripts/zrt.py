exec(open('patbt.py').read().split("for hold,tp,sl in")[0])
with np.errstate(all='ignore'):
    h60=R(H).rolling(60).max().shift(1).values
    near=R((H>=h60*0.97).astype(float)).rolling(60).sum().shift(1).values  # 遇阻次数
    v20=R(V).rolling(20).mean().shift(1).values
    brk=(C>h60)&(V>2*v20)&(ret<0.095)
    limt=ret>0.095
    ok=main[None,:]&np.isfinite(C)&(C>3)&~limt
    # 突破后第3日：两日缩量且守住地平线
    b3=np.roll(brk,2,0); lvl=np.roll(h60,2,0); bv=np.roll(V,2,0)
    hold_ok=(C>=lvl)&(np.roll(C,1,0)>=lvl)&(V<0.6*bv)&(np.roll(V,1,0)<0.8*bv)
    istrong=(R(np.repeat(idx,N,1)).rolling(20).sum().values>0)
    for hold,tp,sl in [(5,0.08,0.05),(10,0.15,0.07)]:
        Rr=fwd(hold,tp,sl);print('=== 持',hold,tp,sl)
        rep('基准',np.ones((T,N),bool),Rr)
        rep('放量攻破地平线(当日)',brk,Rr)
        rep('攻破后两日缩量守住(举重若轻)',b3&hold_ok,Rr)
        rep('…+遇阻≥3次',b3&hold_ok&(np.roll(near,2,0)>=3),Rr)
        rep('…+大盘20日向上',b3&hold_ok&istrong,Rr)
