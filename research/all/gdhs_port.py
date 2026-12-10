import pandas as pd,numpy as np,bisect
exec(open('gdhs_bt2.py').read().split("rows=[]")[0])
paid={}
for y in range(2020,2026):
    d=pd.read_pickle(f'cache/fhps/{y}.pkl');paid[y]=set(d.loc[d['现金分红-现金分红比例'].fillna(0)>0,'代码'])
rows=[]
import glob
for f in sorted(glob.glob('cache/gdhs/*.pkl')):
    g=pd.read_pickle(f);rp=f[-12:-4]
    for code,name,n,chg,sh,ad in zip(g['代码'],g['名称'],g['股东户数-本次'],g['股东户数-增减比例'],g['总股本'],g['公告日期']):
        i=c2i.get(code)
        if i is None or not main[i] or 'ST' in str(name): continue
        t0=bisect.bisect_right(days,str(ad)[:10])
        if t0<60 or t0>=T or not np.isfinite(O[t0,i]): continue
        rows.append(dict(rp=rp,code=code,i=i,t0=t0,n=n,chg=chg,mv=sh*C[t0-1,i],dd=C[t0-1,i]/np.nanmax(C[t0-250 if t0>=250 else 0:t0,i])-1,fy=int(rp[:4])-1))
R=pd.DataFrame(rows).drop_duplicates(['rp','code'])
R['q']=R.groupby('rp').mv.transform(lambda v:pd.qcut(v,5,labels=False,duplicates='drop'))
R['dv']=[c in paid.get(f,set()) for c,f in zip(R.code,R.fy)]
S=R[(R.q==0)&(R.n<1e4)&(R.chg<-10)&R.dv].copy()
print('信号',len(S),'起止',days[S.t0.min()],days[S.t0.max()])
def sim(slots,tp,sl,mh,rank,win=20,cost=0.003):
    eq=1.0;cash=[1.0/slots]*slots;pos=[None]*slots;trades=[];curve=[]
    t_start=S.t0.min()
    for t in range(t_start,T):
        # exits
        for k in range(slots):
            p=pos[k]
            if p is None: continue
            i,t0,px=p
            if t==t0: continue
            o,h,l,c=O[t,i],H[t,i],L[t,i],C[t,i]
            if not np.isfinite(c): continue
            ex=None
            if sl and l<=px*(1+sl): ex=min(o,px*(1+sl))
            elif tp and h>=px*(1+tp): ex=max(o,px*(1+tp))
            elif t-t0>=mh: ex=c
            if ex is not None:
                r=ex/px-1-cost;cash[k]*=1+r;trades.append((days[t0],r,t-t0));pos[k]=None
        # entries at open
        free=[k for k in range(slots) if pos[k] is None]
        if free:
            held={p[0] for p in pos if p}
            cand=S[(S.t0<=t)&(S.t0>t-win)&(~S.i.isin(held))]
            cand=cand[[np.isfinite(O[t,i]) and O[t,i]<C[t-1,i]*1.095 for i in cand.i]]
            if len(cand):
                cand=cand.sort_values(rank[0],ascending=rank[1])
                for k,(_,r) in zip(free,cand.iterrows()):
                    pos[k]=(r.i,t,O[t,r.i])
        # mark
        v=0
        for k in range(slots):
            p=pos[k]
            v+=cash[k]*(C[t,p[0]]/p[2] if p and np.isfinite(C[t,p[0]]) else 1)
        curve.append(v)
    cu=np.array(curve);yrs=len(cu)/244;dd=(cu/np.maximum.accumulate(cu)-1).min()
    tr=pd.DataFrame(trades,columns=['d','r','h'])
    yr=tr.groupby(tr.d.str[:4]).r.sum().round(2).to_dict()
    return f'年化{(cu[-1]**(1/yrs)-1)*100:+.0f}% 回撤{dd*100:.0f}% 笔{len(tr)} 胜{(tr.r>0).mean()*100:.0f}% 均{tr.r.mean()*100:+.1f}% 持{tr.h.mean():.0f}天 | 年度单笔和{yr}',cu
import itertools
for slots in (1,2):
  for rank in (('chg',True),('mv',True),('dd',True)):
    for tp,sl,mh in ((None,None,120),(0.3,-0.15,120),(0.5,-0.15,120),(0.3,None,120),(0.2,-0.1,60)):
        s,_=sim(slots,tp,sl,mh,rank);print(slots,'只',rank[0],tp,sl,mh,s)
