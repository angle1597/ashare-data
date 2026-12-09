exec(open('patbt.py').read().split("for hold,tp,sl in")[0])
with np.errstate(all='ignore'):
    L1=R(L).rolling(36).min().shift(25).values      # t-60..t-25
    L2=R(L).rolling(18).min().shift(3).values       # t-20..t-3
    neck=R(H).rolling(26).max().shift(5).values     # t-30..t-5
    hi250=R(H).rolling(250,min_periods=120).max().values
    W=(np.abs(L2/L1-1)<0.05)&(C/hi250<0.7)&(np.roll(C,1,0)<=neck)
    fakebrk=L2<L1
    up=(ret>0);vu=R(np.where(up,V,0)).rolling(20).sum().values/R(up.astype(float)).rolling(20).sum().values
    vd=R(np.where(~up,V,0)).rolling(20).sum().values/R((~up).astype(float)).rolling(20).sum().values
    vp=vu>1.3*vd
    idxr20=(idxC/np.roll(idxC,20))[:,None]-1;rs=r20>idxr20
    limt=ret>0.095;first=np.roll(lim20,1,0)==0
    ok=main[None,:]&np.isfinite(C)&(C>3)   # 允许涨停日为信号日，次日开盘买（买不进去的已剔除）
    for hold,tp,sl in [(5,0.08,0.05),(10,0.15,0.07)]:
        Rr=fwd(hold,tp,sl);print('=== 持',hold,'止盈',tp,'止损',sl)
        rep('基准',np.ones((T,N),bool)&~limt,Rr)
        rep('W底+突破颈线(非涨停)',W&(C>neck)&~limt,Rr)
        rep('W底+首板突破颈线',W&(C>neck)&limt&first,Rr)
        rep('W底假跌破+首板',W&fakebrk&(C>neck)&limt&first,Rr)
        rep('W底+首板+量价配合',W&(C>neck)&limt&first&vp,Rr)
        rep('W底+首板+量价+强于大盘',W&(C>neck)&limt&first&vp&rs,Rr)
        rep('W底假跌破+首板+量价+强于大盘',W&fakebrk&(C>neck)&limt&first&vp&rs,Rr)
        rep('任意首板(低位<0.7)',limt&first&(C/hi250<0.7),Rr)
