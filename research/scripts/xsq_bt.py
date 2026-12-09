import json,numpy as np,os
U=json.load(open('cache/long_universe.json'))
K={}
for s in U:
    f=f"cache/q_{s['symbol']}.json"
    if os.path.exists(f):
        k=json.load(open(f))
        if len(k)>300: K[s['symbol']]=k
days=sorted({x['d'] for k in K.values() for x in k}); di={d:i for i,d in enumerate(days)}
T,N=len(days),len(K); syms=list(K)
O=np.full((T,N),np.nan);C=O.copy();H=O.copy();V=O.copy()
for j,s in enumerate(syms):
    for x in K[s]:
        i=di[x['d']];O[i,j]=x['o'];C[i,j]=x['c'];H[i,j]=x['h'];V[i,j]=x['v']*x['c']
V[V==0]=np.nan
r=C[1:]/C[:-1]-1; r=np.vstack([np.full((1,N),np.nan),r])
np.savez('cache/xsq.npz',O=O,C=C,H=H,V=V,days=np.array(days),syms=np.array(syms))
def roll(a,w,fn):
    out=np.full_like(a,np.nan)
    for i in range(w,len(a)): out[i]=fn(a[i-w+1:i+1],axis=0)
    return out
vol20=roll(r,20,np.nanstd); max20=roll(r,20,np.nanmax)
rev5=np.full_like(C,np.nan); rev5[5:]=C[5:]/C[:-5]-1
rev20=np.full_like(C,np.nan); rev20[20:]=C[20:]/C[:-20]-1
amt5=roll(V,5,np.nanmean); amt60=roll(V,60,np.nanmean); abn=amt5/amt60
amt20=roll(V,20,np.nanmean)
def rk(a):  # cross-sectional pct rank, low value -> low rank
    out=np.full_like(a,np.nan)
    for i in range(len(a)):
        x=a[i];m=~np.isnan(x)
        if m.sum()>100: out[i,m]=x[m].argsort().argsort()/m.sum()
    return out
F={'低波动':-vol20,'反彩票(低最大涨幅)':-max20,'5日反转':-rev5,'20日反转':-rev20,'低异常成交':-abn,'小成交额':-np.log(amt20)}
R={k:rk(v) for k,v in F.items()}
R['组合(低波+反彩票+5日反转+低异常成交+小成交额)']=np.nanmean([R[k] for k in ['低波动','反彩票(低最大涨幅)','5日反转','低异常成交','小成交额']],axis=0)
R['组合(低波+反彩票+5日反转+低异常成交)']=np.nanmean([R[k] for k in ['低波动','反彩票(低最大涨幅)','5日反转','低异常成交']],axis=0)
fee=0.003
def bt(score,hold,top):
    res=[]
    for i in range(70,T-hold-1,hold):
        s=score[i].copy(); ent=O[i+1]; ex=O[i+1+hold]
        ok=~np.isnan(s)&~np.isnan(ent)&~np.isnan(ex)&(ent<C[i]*1.095)&~np.isnan(C[i])
        if ok.sum()<200: continue
        ret=ex/ent-1; base=np.nanmean(ret[ok])
        idx=np.where(ok)[0]; pick=idx[np.argsort(-s[idx])[:top]]
        res.append((days[i],np.mean(ret[pick])-fee,base))
    a=np.array([(x[1],x[2]) for x in res]); ex_=a[:,0]-a[:,1]
    yrs={}
    for (d,p,b) in res: yrs.setdefault(d[:4],[]).append(p-b)
    nav=np.prod(1+a[:,0]); bnav=np.prod(1+a[:,1])
    t=ex_.mean()/ex_.std()*np.sqrt(len(ex_))
    navs=np.cumprod(1+a[:,0]); mdd=(navs/np.maximum.accumulate(navs)-1).min()
    return dict(n=len(res),avg_ret=round(a[:,0].mean()*100,2),avg_ex=round(ex_.mean()*100,2),t=round(t,2),win=round((ex_>0).mean()*100),nav=round(nav,2),base_nav=round(bnav,2),mdd=round(mdd*100,1),yr={y:round(np.mean(v)*100,2) for y,v in sorted(yrs.items())})
out={}
print("区间",days[70],days[-1],"股票",N)
for name,sc in R.items():
    for hold,top in [(5,1),(5,10),(5,30),(20,30)]:
        o=bt(sc,hold,top); out[f"{name}|h{hold}|top{top}"]=o
        print(name,f"持{hold}日 前{top}",o)
json.dump(out,open('xsq_results.json','w'),ensure_ascii=False,indent=1)
