import numpy as np, pickle, glob, pandas as pd, sys
d=np.load('cache/full.npz',allow_pickle=True)
O,C,H,L,days,syms=d['O'],d['C'],d['H'],d['L'],[str(x)[:10] for x in d['days']],[str(s) for s in d['syms']]
sidx={s[-6:]:i for i,s in enumerate(syms)}; didx={x:i for i,x in enumerate(days)}
ev=pd.concat([pickle.load(open(f,'rb')) for f in sorted(glob.glob('cache/ev/*.pkl'))])
def typ(r):
    t=r['公告标题']
    if '终止' in t or '澄清' in t or '提示' in t: return None
    if '重大资产重组' in t or '重组' in t: return '重组'
    if '控制权' in t or '实际控制人' in t and '变更' in t: return '控制权'
    if '预增' in t or '扭亏' in t: return '预增'
    if '中标' in t or '重大合同' in t or '合同' in t: return '合同'
    if '回购' in t: return '回购'
    if '增持' in t: return '增持'
    return None
ev['t']=ev.apply(typ,axis=1); ev=ev.dropna(subset=['t']).drop_duplicates(['代码','公告日期','t'])
print(len(ev),ev.t.value_counts().to_dict())
def run(tp,sl,hold=20,low=False,cost=.003):
    rows=[]
    for _,r in ev.iterrows():
        i=sidx.get(r['代码']); 
        if i is None: continue
        dd=str(r['公告日期'])[:10]
        # first trading day strictly after announcement (announce after close conservative)
        j=next((k for k in range(didx.get(dd,-1)+1,len(days)) if True),None) if dd in didx else None
        if j is None or j+hold+1>=len(days) or j<250: continue
        if np.isnan(O[j,i]) or C[j-1,i]<=0: continue
        if O[j,i]>=C[j-1,i]*1.095: continue  # limit-up open not buyable
        if low and C[j-1,i]/np.nanmax(C[j-250:j,i])-1>-0.30: continue
        e=O[j,i]*1.0; ret=None
        for k in range(j,j+hold):
            if L[k,i]<=e*(1-sl): ret=-sl;break
            if H[k,i]>=e*(1+tp): ret=tp;break
        if ret is None: ret=C[j+hold-1,i]/e-1
        mx=np.nanmax(H[j:j+hold,i])/e-1
        rows.append((r.t,j,ret-cost,mx>=.5))
    return pd.DataFrame(rows,columns=['t','j','ret','hit'])
for tp,sl in [(.5,.1),(.2,.08)]:
  for low in [False,True]:
    df=run(tp,sl,low=low)
    for t,g in list(df.groupby('t'))+[('全部',df)]:
        n=len(g)
        if n<30: continue
        h=g.j.median(); a,b=g[g.j<=h].ret.mean(),g[g.j>h].ret.mean()
        print(f'TP{tp} SL{sl} low={low} {t} n={n} hit50={g.hit.mean():.2%} avg={g.ret.mean():.2%} win={(g.ret>0).mean():.0%} t={g.ret.mean()/(g.ret.std()/n**.5):.1f} half={a:.2%}/{b:.2%}')
