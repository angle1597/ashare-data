import numpy as np,collections
from strats import *
for sl in (2,3):
    P=dict(th=50,kind='r20vr',H=10,entry='open',sel='rank',switch=True,lag=1)
    cu,n,tl=simulate(Strat('slow',amt='low',panic=P),sl,0.005,0)
    st=stats(cu);print(f'\n== 推荐版 {sl}只 seed0',{k:(round(v,3) if isinstance(v,float) else v) for k,v in st.items() if k!='yr'},{k:round(v,3) for k,v in st['yr'].items()})
    for tag in ('slow','panic'):
        r=np.array([x[4] for x in tl if x[0]==tag]);h=np.array([x[3]-x[2] for x in tl if x[0]==tag])
        yy=collections.Counter(days[x[2]][:4] for x in tl if x[0]==tag)
        print(tag,'笔',len(r),'均',round(r.mean()*100,2),'中',round(np.median(r)*100,2),'胜',round((r>0).mean()*100),'平均持',round(h.mean(),1),'分年笔数',dict(sorted(yy.items())))
    # 持仓天数占比
    inpos=np.zeros(len(cu));
    for tag,i,e,x,r in tl:
        inpos[e-S0:x-S0]+=1
    print('平均持仓只数/槽',round(inpos.mean()/sl,2))
    # 恐慌信号日（lag1触发）列表
pd=[days[t] for t in range(S0,E0) if nDN[t]>=50];print('阈50恐慌日数',len(pd))
