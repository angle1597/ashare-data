# B*（深跌V反·冷门版）可见条件统计 + 与相邻参数/对照组比较。输出 bstar.md
import numpy as np, pandas as pd
cols=['t','i','fut_ok','top30','bot30','f5','f10','f5b','f10b','yr','off_hi120','dd120','reb20','amt20','r5','lu20']
df=pd.read_pickle('panel_daily.pkl')[cols];df=df[df.fut_ok]
df['amtq']=df.groupby('t').amt20.rank(pct=True)
df['exc']=df.f5b-df.groupby('t').f5b.transform('mean')
def B(dd=-0.55,reb=0.08,amt=0.3): return (df.off_hi120<=-0.25)&(df.dd120<=dd)&(df.reb20>=reb)&(df.amtq<=amt)
out=['# B*（深跌≥55%后反弹≥8%、成交额处同日最低30%）可见条件统计','',
 '|分组|n|有信号天数|进前30%|进后30%|前/后|f5均|f5中|f5b均|f5b中|f5b扣0.5均|f5b扣0.5中|f10b均|f10b中|按日等权f5b|按日超额|']
out.append('|'+'---|'*16)
def row(nm,s):
    return '|%s|%d|%d|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f|'%(nm,len(s),s.t.nunique(),s.top30.mean()*100,s.bot30.mean()*100,s.top30.mean()/max(s.bot30.mean(),1e-9),
        s.f5.mean()*100,s.f5.median()*100,s.f5b.mean()*100,s.f5b.median()*100,s.f5b.mean()*100-0.5,s.f5b.median()*100-0.5,s.f10b.mean()*100,s.f10b.median()*100,
        s.groupby('t').f5b.mean().mean()*100,s.groupby('t').exc.mean().mean()*100)
groups=[('B* 主参数',B()),('B* 2021-23',B()&(df.yr<=2023)),('B* 2024-26',B()&(df.yr>=2024))]
groups+=[('B* %d'%y,B()&(df.yr==y)) for y in range(2021,2027)]
groups+=[('邻: 深跌≥45%',B(-0.45)),('邻: 深跌≥65%',B(-0.65)),('邻: 反弹≥5%',B(reb=0.05)),('邻: 反弹≥12%',B(reb=0.12)),('邻: 成交额≤20%',B(amt=0.2)),('邻: 成交额≤40%',B(amt=0.4)),
         ('对照: 只深跌反弹(不限成交额)',B(amt=1.0)),('对照: 只成交额≤30%',df.amtq<=0.3),('对照: 全体',df.amtq>=0)]
for nm,m in groups: out.append(row(nm,df[m.values]))
open('bstar.md','w').write('\n'.join(out));print('\n'.join(out))
