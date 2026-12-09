import numpy as np,pandas as pd,warnings,random;warnings.filterwarnings('ignore')
from czsc import CZSC,RawBar,Freq
from loguru import logger
try: logger.remove()
except: pass
d=np.load('cache/full.npz',allow_pickle=True);O,C,H,L,V=[d[k] for k in 'OCHLV'];days=pd.to_datetime([str(x) for x in d['days']]);syms=[s[-6:] for s in d['syms']]
main=[j for j,s in enumerate(syms) if s[:2] in('60','00') and not s.startswith('688')]
random.seed(1);pick=random.sample(main,700)
eq=np.nanmean(C[1:]/C[:-1]-1,1)
res=[]
for j in pick:
    ok=np.isfinite(C[:,j]);idx=np.where(ok)[0]
    if len(idx)<200: continue
    bars=[RawBar(symbol=syms[j],id=k,freq=Freq.D,dt=days[t],open=O[t,j],close=C[t,j],high=H[t,j],low=L[t,j],vol=V[t,j],amount=0) for k,t in enumerate(idx)]
    bl=CZSC(bars).bi_list
    for i in range(4,len(bl)):
        b=bl[i-4:i+1]
        if b[4].direction.value!='向下': continue
        zg=min(x.high for x in b[0:3]);zd=max(x.low for x in b[0:3])
        if zg<=zd: continue
        if b[3].high>zg and b[4].low>zg:
            tend=idx[[k for k,t in enumerate(idx) if days[t]==b[4].edt][0]]
            s=tend+4  # 底分型确认后再等，次日开盘买
            for hold in (10,20):
                e=s+hold
                if e<len(C) and np.isfinite(O[s,j]) and np.isfinite(C[e,j]):
                    r=C[e,j]/O[s,j]-1-0.003; m=np.prod(1+eq[s:e])-1
                    res.append((hold,str(days[s].date()),r,r-m,C[s-1,j]<b[4].low*1.0))
df=pd.DataFrame(res,columns=['hold','date','r','ex','held'])
df['yr']=df.date.str[:4]
for h,g in df.groupby('hold'):
    print('持',h,'n',len(g),'胜',f"{(g.r>0).mean():.0%}",'每笔',f"{g.r.mean():+.2%}",'超额',f"{g.ex.mean():+.2%}",{y:f"{(x.r>0).mean():.0%}/{x.ex.mean():+.1%}" for y,x in g.groupby('yr')})
    gg=g[g.held];print('   买时仍守在三买低点上',len(gg),f"{(gg.r>0).mean():.0%}",f"{gg.ex.mean():+.2%}")
