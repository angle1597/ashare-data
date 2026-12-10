from engine import *
import sys
rows=[]
always=lambda t:1.0
for pool,k in [('idx',0),('cold',1),('cold',3),('cold',5),('cold',10)]:
    for H in [5,10,20]:
        if pool=='idx' and H!=20: continue
        p,d,_=run(always,k=k,H=H,pool=pool,alt='idx' if pool=='cold' else 'lv',sims=300 if k==1 else 150)
        r=fmt(stats(p,d));rows.append(dict(池=pool,k=k,H=H,**r));print(rows[-1],flush=True)
# 低波动大盘自身
p,d,_=run(lambda t:0.0,pool='idx',alt='lv',sims=1);rows.append(dict(池='lv',k=0,H=20,**fmt(stats(p,d))));print(rows[-1])
pd.DataFrame(rows).to_csv('base.csv',index=False)
