import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
d=np.load('cache/full5.npz',allow_pickle=True);O,C,H,L,V=[d[k].astype(float) for k in 'OCHLV'];days=d['days'];sy=d['syms']
main=np.array([s[2:5] in('600','601','603','605','000','001','002','003') for s in sy]);T=len(days)
va=np.full_like(V,np.nan);cs=np.nancumsum(np.nan_to_num(V),0)
va[20:]=(cs[19:-1]-np.vstack([np.zeros((1,V.shape[1])),cs[:-20]])[:T-20])/20
mret={h:None for h in (1,2,3,20)}
COST=0.004
rows=[]
for t in range(21,T-2):
    m=main&(V[t]>=3*va[t])&(C[t]>O[t])&(C[t]/C[t-1]-1>=0.05)&(O[t+1]>H[t])&(O[t+2]>H[t+1])
    for i in np.where(m)[0]:
        mid=(O[t,i]+C[t,i])/2;op=O[t,i]
        # short versions: buy O[t+2] (if not limit open), hold 1/2/3 days, sell at close
        if O[t+2,i]<C[t+1,i]*1.095:
            b=O[t+2,i]
            for h in (1,2,3):
                e=t+2+h-1
                if e<T: rows.append(['追买持有%d天'%h,days[t][:4],C[e,i]/b-1-COST,C[e,i]/b-1-COST-np.nanmean((C[e]/O[t+2]-1)[main])])
        # pullback variants within 20 days after t+2: touch level, buy at level (limit), hold 20 days
        for nm,lvl in (('回踩实体中位',mid),('回踩阳线开盘价',op)):
            for k in range(t+3,min(t+23,T-20)):
                if C[k-1,i]<lvl*0.97: break   # broke below -> invalid
                if L[k,i]<=lvl:
                    b=min(O[k,i],lvl);e=k+19
                    rows.append([nm+'持有20天',days[t][:4],C[e,i]/b-1-COST,C[e,i]/b-1-COST-np.nanmean((C[e]/C[k-1]-1)[main])]);break
E=pd.DataFrame(rows,columns=['v','y','r','ex'])
for v,g in E.groupby('v'):
    yr=g.groupby('y').ex.mean()
    print(f"{v}: n={len(g)} 平均{g.r.mean()*100:+.2f}% 超额{g.ex.mean()*100:+.2f}% 中位{g.r.median()*100:+.2f}% 胜率{(g.r>0).mean()*100:.0f}% 超额正年份{(yr>0).sum()}/{len(yr)}",dict(yr.mul(100).round(1)))
