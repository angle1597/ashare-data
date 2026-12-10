# 特征分位表 + 同周同强度对照。输出 tables.md
import numpy as np,pandas as pd
df=pd.read_pickle('/workspace/work/ashare/r18w_launch/panel.pkl')
COST=0.0025
df=df[df.r5p.notna()&df.r20p.notna()].copy()
df['cell']=df.t.astype(str)+'_'+(df.r5p*10).clip(0,9.99).astype(int).astype(str)+'_'+(df.r20p*10).clip(0,9.99).astype(int).astype(str)
g=df.groupby('cell')
df['e_top']=g.top30.transform('mean');df['e_bot']=g.bot30.transform('mean')
# 周内分位
cont=['r5','r20','r60','off60','off250','vr5','vr20','vol20','price','ind_r5','fri','clv']
for f in cont: df[f+'_q']=df.groupby('t')[f].rank(pct=True)
df['amt_q']=df.amt_pct
names=dict(r5='前5日涨幅',r20='前20日涨幅',r60='前60日涨幅',lu20='前20日涨停数',first_lu='刚出首个涨停(5日内首板,前115日无)',
 off60='距60日高点',off250='距250日高点',vr5='5日量比(5日/前20日)',vr20='20日量比(20日/前60日)',vol20='20日波动率',price='股价',
 amt='成交额(20日均)分位',ind_r5='所属行业前一周涨幅',ind_lu='行业内上周有涨停的股数',streak='连续强势周数',fri='周五当天涨幅',clv='周五收盘位置')
def bins(f):
    if f=='lu20': return pd.cut(df.lu20,[-1,0,1,2,99],labels=['0','1','2','3+'])
    if f=='first_lu': return df.first_lu.map({0:'否',1:'是'})
    if f=='ind_lu': return pd.cut(df.ind_lu,[-1,0,2,5,999],labels=['0','1-2','3-5','6+'])
    if f=='streak': return pd.cut(df.streak,[-1,0,1,2,3,99],labels=['0','1','2','3','4+'])
    col=f+'_q' if f!='amt' else 'amt_q'
    return pd.cut(df[col],[0,.2,.4,.6,.8,1.0001],labels=['Q1低','Q2','Q3','Q4','Q5高'])
base_t=df.top30.mean();base_b=df.bot30.mean()
out=['# 特征分位表（主板，周五收盘买→下周五收盘卖，2021-04～2026-11，%d周，%d样本）'%(df.t.nunique(),len(df)),
 '基准：进前30 %.3f%%，进后30 %.3f%%，下周均值 %.2f%% 中位 %.2f%%'%(base_t*100,base_b*100,df.fwd.mean()*100,df.fwd.median()*100),
 '列：前30%=进前30概率；倍=相对基准；强度调后=相对"同周同5日/20日涨幅十分位"期望的倍数；后30同理；均/中=下周收益(未扣费)；超额=减同周等权；两段=2021-23/2024-26 均值','']
summ=[]
for f,nm in names.items():
    b=bins(f);out.append('## '+nm);out.append('|分组|n|前30%|倍|强度调后|后30%|倍|强度调后|前300%|均%|中%|超额均%|21-23均|24-26均|');out.append('|'+'---|'*14)
    for k,s in df.groupby(b,observed=True):
        e1=s.yr<=2023
        r=[k,len(s),s.top30.mean()*100,s.top30.mean()/base_t,s.top30.sum()/s.e_top.sum(),s.bot30.mean()*100,s.bot30.mean()/base_b,s.bot30.sum()/s.e_bot.sum(),
           s.top300.mean()*100,s.fwd.mean()*100,s.fwd.median()*100,s.exc.mean()*100,s[e1].fwd.mean()*100,s[~e1].fwd.mean()*100]
        out.append('|%s|%d|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f|%.1f|%.2f|%.2f|%.2f|%.2f|%.2f|'%tuple(r))
        summ.append((nm,k,len(s),r[3],r[4],r[6],r[7],r[9],r[10],r[11]))
    out.append('')
# 同周同强度对照：前30 vs 对照(权重=格内前30数/格内非前30数)
out.append('## 同周同强度对照（cell=同周×5日涨幅十分位×20日涨幅十分位）')
out.append('|特征|前30均值|对照加权均值|前30中位|对照中位|标准化差|');out.append('|---|---|---|---|---|---|')
nt=df.groupby('cell').top30.transform('sum');nc=df.groupby('cell').top30.transform(lambda x:(~x).sum())
w=np.where(df.top30,0,nt/np.maximum(nc,1))
feats=['r5','r20','r60','lu20','first_lu','off60','off250','vr5','vr20','vol20','price','amt_pct','ind_r5','ind_lu','streak','fri','clv']
def wq(x,w,q):
    o=np.argsort(x);cw=np.cumsum(w[o]);return x[o][np.searchsorted(cw,q*cw[-1])]
sd=[]
for f in feats:
    x=df[f].values.astype(float);m=np.isfinite(x)
    if f in('vr5','vr20','vol20','price'): x=np.log(np.where(x>0,x,np.nan));m=np.isfinite(x)
    a=x[m&df.top30.values];cm=m&~df.top30.values;bw=w[cm];bx=x[cm]
    mu=np.average(bx,weights=bw);sdv=np.sqrt(np.average((bx-mu)**2,weights=bw))
    z=(a.mean()-mu)/sdv;sd.append((f,z))
    out.append('|%s|%.4f|%.4f|%.4f|%.4f|%+.2f|'%(names.get(f.replace('_pct',''),f)+('(log)' if f in('vr5','vr20','vol20','price') else ''),a.mean(),mu,np.median(a),wq(bx,bw,.5),z))
# 同样对后30
out.append('');out.append('## 同周同强度对照：后30 vs 对照（看同一特征是否也推高后30）')
out.append('|特征|标准化差(前30)|标准化差(后30)|');out.append('|---|---|---|')
nb=df.groupby('cell').bot30.transform('sum');nc2=df.groupby('cell').bot30.transform(lambda x:(~x).sum())
w2=np.where(df.bot30,0,nb/np.maximum(nc2,1))
for (f,z) in sd:
    x=df[f].values.astype(float)
    if f in('vr5','vr20','vol20','price'): x=np.log(np.where(x>0,x,np.nan))
    m=np.isfinite(x);a=x[m&df.bot30.values];cm=m&~df.bot30.values;bw=w2[cm];bx=x[cm]
    mu=np.average(bx,weights=bw);sdv=np.sqrt(np.average((bx-mu)**2,weights=bw))
    out.append('|%s|%+.2f|%+.2f|'%(names.get(f.replace('_pct',''),f),z,(a.mean()-mu)/sdv))
open('/workspace/work/ashare/r18w_launch/tables.md','w').write('\n'.join(out))
pd.DataFrame(summ,columns=['feat','bin','n','top_x','top_adj','bot_x','bot_adj','mean','med','exc']).to_csv('/workspace/work/ashare/r18w_launch/bins_summary.csv',index=False)
df.to_pickle('/workspace/work/ashare/r18w_launch/panel_q.pkl')
print('\n'.join(out))
