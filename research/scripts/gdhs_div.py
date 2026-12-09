import pandas as pd,numpy as np
exec(open('gdhs_bt2.py').read().split("R['q']=")[0].replace("R.to_pickle('cache/gdhs_res.pkl')",""))
paid={}
for y in range(2020,2026):
    d=pd.read_pickle(f'cache/fhps/{y}.pkl');paid[y]=set(d.loc[d['现金分红-现金分红比例'].fillna(0)>0,'代码'])
R['q']=R.groupby('rp').mv.transform(lambda v:pd.qcut(v,5,labels=False,duplicates='drop'))
def fy(rp):
    # report period rp; announcement ~ next months; dividend of fiscal year with annual report already out
    y=int(rp[:4]);md=rp[4:]
    return y-1 if md in('0331','0630','0930') else y-1  # Q4 counts announced Apr next year: previous FY y-1 known
R['fy']=R.rp.map(fy)
R['dv']=[c in paid.get(f,set()) for c,f in zip(R.code,R.fy)]
X=R[(R.q==0)&(R.n<1e4)&(R.chg<-10)]
show(X,'组合全部');show(X[X.dv],'组合+上年分红');show(X[~X.dv],'组合+上年未分红')
Y=R[R.q==0];show(Y[Y.dv],'最小市值 分红');show(Y[~Y.dv],'最小市值 未分红')
for y,x in X[X.dv].groupby('y'): show(x,f'组合+分红 {y}')
