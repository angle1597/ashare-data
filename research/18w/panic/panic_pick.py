# 线索1：恐慌日（主板非ST跌停>=thr家）个股选择 事件研究
import numpy as np,json,sys
from common import *
r20=kret(20);r10=kret(10);r5=kret(5);r60L=lag(kret(60),10)
vol60=np.sqrt(rmean(Rc**2,60))
V5=rmean(V,5);V60=rmean(V,60);vr=V5/V60
def qrank(X,mask):  # 截面分位 0..1
    out=np.full(N,np.nan);idx=np.where(mask&np.isfinite(X))[0]
    if len(idx): out[idx]=(np.argsort(np.argsort(X[idx]))+0.5)/len(idx)
    return out
def groups(t):
    U=UNIV[t]&np.isfinite(r20[t])&np.isfinite(A20[t])
    q20=qrank(r20[t],U);qA=qrank(A20[t],U);q10=qrank(r10[t],U);qv=qrank(vr[t],U);qR=qrank(R[t],U)
    q60=qrank(r60L[t],U);qvol=qrank(vol60[t],U);q5=qrank(r5[t],U)
    g={'ALL':U,
       'LD跌停非ST':U&LD[t],
       '20日跌幅最大10%':q20<=0.1,
       '5日跌幅最大10%':q5<=0.1,
       '成交额最低20%':qA<=0.2,
       '成交额最低20%且20日跌幅大30%':(qA<=0.2)&(q20<=0.3),
       '大盘低波(成交额前10%且波动低30%)':(qA>=0.9)&(qvol<=0.3),
       '前强回调(前60日涨前20%,近10日跌后20%)':(q60>=0.8)&(q10<=0.2),
       '缩量下跌(10日跌后30%,5/60量比低30%)':(q10<=0.3)&(qv<=0.3),
       '放量下跌(10日跌后30%,量比高30%)':(q10<=0.3)&(qv>=0.7),
       '当日抗跌(当日涨幅前20%)':qR>=0.8,
       '跌停且成交额低50%':U&LD[t]&(qA<=0.5),
       '跌停且20日跌幅大30%':U&LD[t]&(q20<=0.3),
    }
    return {k:np.where(v&U)[0] for k,v in g.items()}
def exit_idx(e,h,i):
    x=e+h
    while x<T-1 and (LD[x,i] or not np.isfinite(C[x,i])): x+=1
    if x>=T: return None
    if not np.isfinite(C[x,i]):
        v=np.where(np.isfinite(C[:x+1,i]))[0];x=v[-1]
    return x
def trade(t,i,entry,h):
    if entry=='open':
        e=t+1
        if e>=T or not np.isfinite(O[e,i]): return None
        if O[e,i]>=C[t,i]*(1+LIM[t,i]-0.003) or O[e,i]<=C[t,i]*(1-LIM[t,i]+0.003): return None
        x=exit_idx(e,h,i)
        if x is None or x+0>=T: return None
        pass
        return C[x,i]/O[e,i]-1 if np.isfinite(C[x,i]) else None
    else:
        if LU[t,i]: return None
        x=exit_idx(t,h,i)
        if x is None: return None
        pass
        return C[x,i]/C[t,i]-1
start=np.where(days>='2021-01-01')[0][0]
res={}
GCACHE={}
for th in (30,50,80):
    D_=[t for t in range(start,T-1) if nDN[t]>=th]
    ep=set(t for t in D_ if (t-1) not in D_ and (t-2) not in D_)
    for entry in ('open','close'):
        for h in (3,5,10,20):
            per={}
            for t in D_:
                if t+h+1>=T: continue
                if t not in GCACHE: GCACHE[t]=groups(t)
                G=GCACHE[t]
                for k,idx in G.items():
                    rr=[trade(t,i,entry,h) for i in idx];rr=[z for z in rr if z is not None]
                    per.setdefault(k,[]).append((t,len(rr),np.mean(rr) if rr else np.nan,np.median(rr) if rr else np.nan,rr))
            for k,lst in per.items():
                base={t:m for t,n,m,_,_ in per['ALL']}
                L_=[(t,n,m,md,rr) for t,n,m,md,rr in lst if n>0]
                if not L_: continue
                m=np.array([z[2] for z in L_]);ex=np.array([z[2]-base[z[0]] for z in L_]);tt=np.array([z[0] for z in L_])
                allr=np.concatenate([z[4] for z in L_])
                yy=yrs[tt];h1=yy<='2023'
                epm=np.array([z[0] in ep for z in L_])
                res[f'{th}|{entry}|{h}|{k}']=dict(th=th,entry=entry,h=h,g=k,days=len(L_),eps=int(epm.sum()),avgn=float(np.mean([z[1] for z in L_])),
                  daymean=float(m.mean()),daymed=float(np.median(m)),daywin=float((m>0).mean()),stkmed=float(np.median(allr)),stkwin=float((allr>0).mean()),
                  exmean=float(ex.mean()),exwin=float((ex>0).mean()),epmean=float(m[epm].mean()) if epm.any() else None,
                  h1=float(m[h1].mean()) if h1.any() else None,h2=float(m[~h1].mean()) if (~h1).any() else None,
                  exh1=float(ex[h1].mean()) if h1.any() else None,exh2=float(ex[~h1].mean()) if (~h1).any() else None,
                  yr={y:float(m[yy==y].mean()) for y in sorted(set(yy))},exyr={y:float(ex[yy==y].mean()) for y in sorted(set(yy))})
    print('done',th,flush=True)
json.dump(res,open('panic_pick.json','w'),ensure_ascii=False)
