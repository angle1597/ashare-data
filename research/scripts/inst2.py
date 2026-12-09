import numpy as np,pandas as pd,glob,re,warnings;warnings.filterwarnings('ignore')
d=np.load('cache/full5.npz',allow_pickle=True);O,C,H,L=[d[k].astype(float) for k in 'OCHL'];syms=[str(s) for s in d['syms']];days=[str(x) for x in d['days']]
T,N=C.shape;c2i={s[-6:]:i for i,s in enumerate(syms)}
main=np.array([s[-6:].startswith(('600','601','603','605','000','001','002','003')) for s in syms])
def grp(name,ty):
    passive=bool(re.search('指数|ETF|交易型开放式|联接',name))
    if ty=='QFII' or re.search('[A-Z]{4}',name): return 'QFII外资',name.split('-')[0]
    if ty in('全国社保基金','基本养老基金','企业年金'): return '社保养老',name
    if ty=='私募基金': return '私募',re.split('-|－',name)[0]
    if ty in('证券投资基金','基金资产管理计划','基金管理公司'): 
        fund=re.split('-|－',name)[-1]
        return ('公募被动' if passive else '公募主动'),fund
    if ty.startswith('保险'): return '保险',name
    return None,None
rows=[]
for f in sorted(glob.glob('cache/holders/*.pkl')):
    h=pd.read_pickle(f);rp=f[-12:-4]
    h=h[h['股票代码'].isin(c2i)]
    dl=pd.to_datetime(h['公告日']).quantile(0.97).strftime('%Y-%m-%d')
    for nm,ty,code,chg in zip(h['股东名称'],h['股东类型'],h['股票代码'],h['期末持股-持股变动']):
        g,k=grp(nm,ty)
        if g: rows.append((rp,dl,g,k,code,chg))
df=pd.DataFrame(rows,columns=['rp','dl','g','inst','code','chg']).drop_duplicates(['rp','g','inst','code'])
print(df.groupby('rp').dl.first().to_dict())
out=[]
for rp,sub in df.groupby('rp'):
    dl=sub.dl.iloc[0];t0=next(i for i,x in enumerate(days) if x>dl)  # buy next open after deadline
    # doubled: max close in past 250d / min before it >=2 (use C[t0-1]/min(C[t0-250:t0]) >=2 OR peak)
    w=C[max(0,t0-250):t0];mn=np.nanmin(w,0);mx=np.nanmax(w,0)
    dbl={syms[i][-6:] for i in range(N) if main[i] and np.isfinite(mn[i]) and mx[i]/mn[i]>=2.0 and np.nanargmax(w[:,i])>np.nanargmin(w[:,i])}
    base={}
    for hz in(20,60,120):
        te=min(T-1,t0+hz)
        if te-t0<hz*0.8: continue
        r=C[te]/O[t0]-1;mx2=np.nanmax(H[t0:te+1],0)/O[t0]-1
        base[hz]=(np.nanmean(r[main]),np.nanmean(mx2[main]>=0.5))
    ninst=sub.groupby('inst').code.nunique()
    for (g,inst),s in sub.groupby(['g','inst']):
        codes=set(s.code);hit=codes&dbl
        if not hit: continue
        for c in codes-dbl:
            i=c2i[c]
            if not main[i] or not np.isfinite(O[t0,i]): continue
            rec=dict(rp=rp,g=g,inst=inst,code=c,n=len(codes),nd=len(hit),chg=s[s.code==c].chg.iloc[0])
            for hz,(br,bp) in base.items():
                te=min(T-1,t0+hz);rec[f'r{hz}']=C[te,i]/O[t0,i]-1-br;rec[f'p{hz}']=float(np.nanmax(H[t0:te+1,i])/O[t0,i]-1>=0.5);rec[f'bp{hz}']=bp
            out.append(rec)
R=pd.DataFrame(out).drop_duplicates(['rp','code','g'])
R.to_pickle('cache/inst_res.pkl')
def show(x,lab):
    s=f'{lab}: n={len(x)}'
    for hz in(20,60,120):
        if f'r{hz}' in x and x[f'r{hz}'].notna().sum()>20:
            y=x[x[f'r{hz}'].notna()];s+=f' | {hz}日超额{y[f"r{hz}"].mean()*100:+.1f}% 跑赢{(y[f"r{hz}"]>0).mean()*100:.0f}% 涨50%概率{y[f"p{hz}"].mean()*100:.1f}%(基准{y[f"bp{hz}"].mean()*100:.1f}%)'
    print(s)

P=R[R.g=='私募']
show(P,'私募全部')
for k,x in P.groupby(P.n.clip(upper=6)): show(x,f'私募 持{k}只')
for k,x in P.groupby('chg'): show(x,f'私募 {k}')
show(P[(P.n<=5)&P.chg.isin(['新进','增加'])],'私募≤5只且新进/增加')
P['y']=P.rp.str[:4]
for k,x in P.groupby('y'): show(x,f'私募 {k}')
for g in ['QFII外资','公募主动']:
    Q=R[R.g==g];show(Q[Q.chg.isin(['新进','增加'])],g+' 新进/增加');show(Q[Q.n<=5],g+' ≤5只')
show(R[R.chg=='新进'],'全部 新进')
import pandas as pd
print(R[R.g=='QFII外资'].groupby('inst').size().sort_values().tail(5))
