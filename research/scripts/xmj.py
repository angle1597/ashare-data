exec(open('patbt.py').read().split("for hold,tp,sl in")[0])
with np.errstate(all='ignore'):
    dn=(idx<-0.005)
    beat=np.where(dn,(ret-idx>0.01).astype(float),np.nan)
    cy=R(np.nan_to_num(beat)).rolling(20).sum().values/R(np.repeat(dn,N,1).astype(float)).rolling(20).sum().values  # 测压: 大盘下跌日跑赢比例
    gx=(ma5>ma10)&(np.roll(ma5,1,0)<=np.roll(ma10,1,0))
    sup=(L<=ma20*1.02)&(C>ma20)
    limt=ret>0.095;first=np.roll(lim20,1,0)==0
    ok=main[None,:]&np.isfinite(C)&(C>3)&(r20<0.3)
    for hold,tp,sl in [(5,0.08,0.05),(10,0.15,0.07)]:
        Rr=fwd(hold,tp,sl);print('=== 持',hold,tp,sl)
        rep('基准',~limt,Rr)
        rep('测压强(跌日跑赢≥70%)',(cy>=0.7)&~limt,Rr)
        rep('测压强+均线支撑',(cy>=0.7)&sup&~limt,Rr)
        rep('测压强+金叉',(cy>=0.7)&gx&(C>ma20)&~limt,Rr)
        rep('测压强+均线支撑+金叉',(cy>=0.7)&gx&(L<=ma20*1.03)&(C>ma20)&~limt,Rr)
        rep('测压强+首板(次日买)',(cy>=0.7)&limt&first,Rr)
        rep('测压强+缩量',(cy>=0.7)&(V<0.7*v5)&(C>ma20)&~limt,Rr)
