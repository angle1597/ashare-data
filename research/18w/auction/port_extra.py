import sys;sys.argv=['x','99']
exec(open('port.py').read().split('ALL=np.ones')[0])
gl=lambda lo,hi:(G>=lo)&(G<hi)
which=sys_arg=__import__('os').environ.get('W','a')
if which=='a':
    for nm,M in [('R6+开盘(-1~0)',S['cold_y']&gl(-.01,0)),('R6+平低开(-2~0)',S['cold_y']&gl(-.02,0)),('R6任意开盘',S['cold_y'])]:
        run(nm,M,5,2,0.005,60);run(nm,M,5,3,0.01,60)
else:
    # 分年：中位模拟的年度收益（3只，0.5%）
    M=S['cold_y']&gl(-.02,0)&buy
    import numpy as np
    eqs=[]
    for s in range(40):
        rng=np.random.default_rng(s)
        # 复制 sim 但返回曲线
        cand=[np.where(M[t])[0] for t in range(T)];cash=1.0;pos=[];eq=[]
        for t in range(t0,t1+1):
            if len(pos)<3 and len(cand[t]):
                held={p[0] for p in pos};c=[i for i in cand[t] if i not in held];n=min(3-len(pos),len(c))
                if n>0:
                    pick=rng.choice(c,n,replace=False);alloc=cash/(3-len(pos))
                    for i in pick: pos.append((i,alloc*(1-.0025)/O[t,i],t+5));cash-=alloc
            keep=[]
            for (i,sh,te) in pos:
                if t>=te: cash+=sh*Cf[t,i]*(1-.0025)
                else: keep.append((i,sh,te))
            pos=keep;eq.append(cash+sum(sh*Cf[t,i] for i,sh,_ in pos))
        eqs.append(eq)
    E=np.array(eqs);d=days[t0:t1+1];yrs=np.array([int(x[:4]) for x in d])
    for Y in range(2021,2027):
        idx=np.where(yrs==Y)[0];a=E[:,idx[0]-1] if idx[0]>0 else np.ones(len(E));b=E[:,idx[-1]]
        print(Y,'年收益中位 %+.1f%%  p10 %+.1f%% p90 %+.1f%%'%tuple(np.percentile((b/a-1)*100,[50,10,90])))
