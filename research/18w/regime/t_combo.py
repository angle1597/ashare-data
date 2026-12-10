from engine import *
from rules import *
import sys
rows=[]
cfg=[('全时持股',False),('全时持股',True),('涨停-跌停非0~30',True),('波动分位非50~80%',True),('涨停-跌停非0~30且波动非50~80%',False),('涨停-跌停非0~30且波动非50~80%',True),('涨停-跌停非0~30或波动非50~80%',True)]
for k,H,ntr in [(5,10,1),(1,10,1),(3,10,1),(5,20,1),(1,10,5),(1,20,5)]:
    for name,pn in cfg:
        st,_,_=evaluate(mk(name,1,0),k=k,H=H,ntr=ntr,sims=30,panic=pn)
        rows.append(dict(k=k,H=H,批数=ntr,规则=name,恐慌加仓=pn,**fmt(st)));d=rows[-1]
        print(k,H,ntr,name,pn,d['终值中位'],d['终值p10'],d['翻倍率'],d['年化中位'],d['回撤中位'],d['段1中位'],d['段2中位'],d['两段都赚比例'],d['平均持股仓位'],flush=True)
pd.DataFrame(rows).to_csv('combo.csv',index=False)
