# 对 B/F（以及其余型作对照）：同日超额、同日同波动十分位期望下的前30/后30倍数；B/F 子条件小网格（21-23筛，24-26验）。输出 refine.md
import numpy as np, pandas as pd, itertools
df=pd.read_pickle('panel_daily.pkl');df=df[df.fut_ok].reset_index(drop=True)
tp=pd.read_pickle('panel_typed.pkl');df['typ']=tp.typ.values
for k in 'ABCDEF': df['is'+k]=tp['is'+k].values
df['exc']=df.f5b-df.groupby('t').f5b.transform('mean')
df['volq']=df.groupby('t').vol20.rank(pct=True)
df['amtq']=df.groupby('t').amt20.rank(pct=True)
df['cell']=df.t.astype(np.int64)*10+(df.volq.fillna(0.5)*10).clip(0,9.99).astype(int)
g=df.groupby('cell');df['e_top']=g.top30.transform('mean');df['e_bot']=g.bot30.transform('mean')
out=['# 细化：去掉"同日大盘"和"波动大小"后的分型表现','',
 '调后倍数 = 实际命中数 / 同日同20日波动十分位的期望命中数；超额 = f5b − 同日全体候选f5b均值（未扣费）','',
 '|分组|n|前30调后|后30调后|超额均%|超额中%|按日等权超额%|超额>0的年数/6|']
out.append('|---|---|---|---|---|---|---|---|')
def row(nm,s):
    yrs=s.groupby('yr').exc.mean()
    return '|%s|%d|%.2f|%.2f|%.2f|%.2f|%.2f|%d|'%(nm,len(s),s.top30.sum()/s.e_top.sum(),s.bot30.sum()/s.e_bot.sum(),s.exc.mean()*100,s.exc.median()*100,s.groupby('t').exc.mean().mean()*100,(yrs>0).sum())
for k in 'ABCDEFO': out.append(row('型'+k,df[df.typ==k]))
for k in 'ABCDEF': out.append(row('条件'+k,df[df['is'+k]]))
# 子网格
out.append('\n## B（深跌V反）子条件网格：2021-23筛选（按日等权超额>0 且 前30调后>后30调后），再看2024-26')
grid=dict(dd=[-0.30,-0.35,-0.45,-0.55],reb=[0.05,0.08,0.12,0.20,0.30],amt=[1.0,0.5,0.3],lu=[99,0],r5=['any','pos','neg'])
res=[]
base=df[(df.off_hi120<=-0.25)]
for dd,reb,amt,lu,r5 in itertools.product(*grid.values()):
    m=(base.dd120<=dd)&(base.reb20>=reb)&(base.amtq<=amt)&(base.lu20<=lu)
    if r5=='pos': m&=base.r5>0
    if r5=='neg': m&=base.r5<=0
    s=base[m.values]
    if len(s)<3000: continue
    r={'dd':dd,'reb':reb,'amt':amt,'lu':lu,'r5':r5}
    for p,ss in [('a',s[s.yr<=2023]),('b',s[s.yr>=2024])]:
        r[p+'n']=len(ss);r[p+'top']=ss.top30.sum()/ss.e_top.sum();r[p+'bot']=ss.bot30.sum()/ss.e_bot.sum()
        r[p+'ptop']=ss.top30.mean()*100;r[p+'pbot']=ss.bot30.mean()*100
        r[p+'exd']=ss.groupby('t').exc.mean().mean()*100;r[p+'raw']=ss.groupby('t').f5b.mean().mean()*100;r[p+'med']=ss.f5b.median()*100
    res.append(r)
R=pd.DataFrame(res);R.to_csv('refine_B.csv',index=False)
sel=R[(R.aexd>0)&(R.atop>R.abot)].sort_values('aexd',ascending=False)
out.append('网格 %d 个，21-23过筛 %d 个，其中24-26也过 %d 个'%(len(R),len(sel),((sel.bexd>0)&(sel.btop>sel.bbot)).sum()))
out.append('|dd|reb|成交额分位≤|20日涨停≤|r5|21-23 n|前30%/后30%|超额(日)|24-26 n|前30%/后30%|超额(日)|f5b日均(24-26)|')
out.append('|'+'---|'*12)
for _,r in sel.head(15).iterrows():
    out.append('|%.2f|%.2f|%.1f|%s|%s|%d|%.2f/%.2f|%.2f|%d|%.2f/%.2f|%.2f|%.2f|'%(r.dd,r.reb,r.amt,r.lu,r.r5,r.an,r.aptop,r.apbot,r.aexd,r.bn,r.bptop,r.bpbot,r.bexd,r.braw))
# F 子网格
out.append('\n## F（板块跟风）子条件网格')
res=[]
for rk,lu,lag_,amt,vol in itertools.product([3,5,8],[3,5,8],['lag','any','lead'],[1.0,0.5],[1.0,0.5]):
    m=(df.ind_rk<=rk)&(df.ind_lu>=lu)&(df.amtq<=amt)&(df.volq<=vol)&(df.lu5==0)
    if lag_=='lag': m&=df.r5<df.ind_r5
    if lag_=='lead': m&=df.r5>=df.ind_r5
    s=df[m.values]
    if len(s)<3000: continue
    r={'rk':rk,'lu':lu,'lag':lag_,'amt':amt,'vol':vol}
    for p,ss in [('a',s[s.yr<=2023]),('b',s[s.yr>=2024])]:
        r[p+'n']=len(ss);r[p+'top']=ss.top30.sum()/ss.e_top.sum();r[p+'bot']=ss.bot30.sum()/ss.e_bot.sum()
        r[p+'ptop']=ss.top30.mean()*100;r[p+'pbot']=ss.bot30.mean()*100
        r[p+'exd']=ss.groupby('t').exc.mean().mean()*100;r[p+'raw']=ss.groupby('t').f5b.mean().mean()*100
    res.append(r)
R=pd.DataFrame(res);R.to_csv('refine_F.csv',index=False)
sel=R[(R.aexd>0)&(R.atop>R.abot)].sort_values('aexd',ascending=False)
out.append('网格 %d 个，21-23过筛 %d 个，其中24-26也过 %d 个'%(len(R),len(sel),((sel.bexd>0)&(sel.btop>sel.bbot)).sum()))
out.append('|行业排名≤|行业涨停股≥|相对行业|成交额分位≤|波动分位≤|21-23 n|前30%/后30%|超额(日)|24-26 n|前30%/后30%|超额(日)|f5b日均(24-26)|')
out.append('|'+'---|'*12)
for _,r in sel.head(15).iterrows():
    out.append('|%d|%d|%s|%.1f|%.1f|%d|%.2f/%.2f|%.2f|%d|%.2f/%.2f|%.2f|%.2f|'%(r.rk,r.lu,r.lag,r.amt,r.vol,r.an,r.aptop,r.apbot,r.aexd,r.bn,r.bptop,r.bpbot,r.bexd,r.braw))
open('refine.md','w').write('\n'.join(out));print('\n'.join(out))
