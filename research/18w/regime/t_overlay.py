from engine import *
from rules import *
rows=[]
cfg=[('全时持股',0.5),('涨停-跌停非0~30',0.0),('涨停-跌停非0~30',0.5),('波动分位非50~80%',0.0),('涨停-跌停非0~30且波动非50~80%',0.0),('涨停-跌停非0~30且波动非50~80%',0.5),('均线:>MA20',0.0),('涨跌比>1',0.0)]
for k,H,ntr in [(5,10,1),(1,10,5)]:
    for name,wun in cfg:
        for ov in [False,True]:
            if name=='全时持股': r=lambda t:0.5
            else: r=mk(name,1,wun)
            st,_,_=evaluate(r,k=k,H=H,ntr=ntr,sims=30,overlay=ov)
            rows.append(dict(k=k,H=H,批数=ntr,规则=name if name!='全时持股' else '固定50%',不利时持股=wun,恐慌加仓=ov,**fmt(st)));d=rows[-1]
            print(k,H,ntr,d['规则'],wun,ov,d['终值中位'],d['终值p10'],d['翻倍率'],d['年化中位'],d['回撤中位'],d['段1中位'],d['段2中位'],d['两段都赚比例'],d['平均持股仓位'],flush=True)
pd.DataFrame(rows).to_csv('overlay.csv',index=False)
