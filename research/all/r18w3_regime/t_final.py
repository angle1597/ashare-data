from engine import *
from rules import *
rows=[]
cfg=[('A 冷门反弹 全时持股 1只×5批 H10',lambda t:1.0,dict(k=1,H=10,ntr=5)),
     ('B 冷门反弹 5只单批 H10 全时持股',lambda t:1.0,dict(k=5,H=10,ntr=1)),
     ('C 1只×5批 H10 择时:涨停-跌停非0~30且波动非50~80%，不利时50%',mk('涨停-跌停非0~30且波动非50~80%',1,0.5),dict(k=1,H=10,ntr=5)),
     ('D 1只×5批 H10 择时:同上，不利时0%（全换主板等权）',mk('涨停-跌停非0~30且波动非50~80%',1,0.0),dict(k=1,H=10,ntr=5)),
     ('E 1只×5批 H10 择时:同C 不利时换低波大盘',mk('涨停-跌停非0~30且波动非50~80%',1,0.0),dict(k=1,H=10,ntr=5,alt='lv')),
     ('F 1只×5批 H10 固定50%+恐慌加仓',lambda t:0.5,dict(k=1,H=10,ntr=5,overlay=True)),
     ('G 1只单批 H10 全时持股',lambda t:1.0,dict(k=1,H=10,ntr=1)),
     ('H 3只单批 H10 全时持股',lambda t:1.0,dict(k=3,H=10,ntr=1)),
     ('I 主板等权',lambda t:1.0,dict(k=1,H=10,ntr=1,pool='idx',alt='lv',sims=1))]
for lab,r,kw in cfg:
    kw.setdefault('sims',60);st,_,_=evaluate(r,**kw);d=fmt(st);rows.append(dict(版本=lab,**d));print(rows[-1],flush=True)
pd.DataFrame(rows).to_csv('final.csv',index=False)
