exec(open('patbt.py').read().split("for hold,tp,sl in")[0])
import pickle
fl=pickle.load(open('cache/float.pkl','rb'));F=np.array([fl.get(s[-6:],np.nan) for s in syms])
with np.errstate(all='ignore'):
    tr=V*100/F
    tp_=(H+L+C)/3
    cost13=R(tp_*V).rolling(13).sum().values/R(V).rolling(13).sum().values
    cys=C/cost13-1
    icys=np.nanmedian(np.where(main,cys,np.nan),1)[:,None]
    hi250=R(H).rolling(250,min_periods=120).max().values;lo250=R(L).rolling(250,min_periods=120).min().values
    rpy=(C-lo250)/(hi250-lo250)
    dPR=PR-np.roll(PR,1,0)
    limt=ret>0.095
    ok=main[None,:]&np.isfinite(C)&(C>3)&~limt
    for hold,tp,sl in [(10,0.10,0.10),(20,0.10,0.10)]:
        Rr=fwd(hold,tp,sl);print('=== 持',hold,'止盈',tp,'止损',sl)
        rep('基准',np.ones((T,N),bool),Rr)
        rep('R8 超跌CYS13<-15%',cys<-0.15,Rr)
        rep('R8 + 大盘也超跌(中位CYS<-8%)',(cys<-0.15)&(icys<-0.08),Rr)
        rep('R8 + 个股崩大盘正常(排除项)',(cys<-0.15)&(icys>-0.03),Rr)
        rep('R8 + 大盘超跌 + 获利盘<5%',(cys<-0.15)&(icys<-0.08)&(PR<0.05),Rr)
        rep('R3 获利盘日增>18%且换手<3%',(dPR>0.18)&(tr<3),Rr)
        rep('R3 + 低位RPY<28%',(dPR>0.18)&(tr<3)&(rpy<0.28),Rr)
        rep('R4 90比3(高风险)',(PR>0.9)&(tr<3),Rr)
