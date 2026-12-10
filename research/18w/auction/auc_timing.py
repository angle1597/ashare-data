# 5. 市场竞价情绪择时：aucS[t]=昨日主板涨停股今日平均竞价涨幅（9:25可得）
from core import *
import pandas as pd
S=dict(np.load('sig.npz'))
sent=np.load('/workspace/work/ashare/r18w_dragon/sentiment.npz',allow_pickle=True)
yLUc=np.r_[np.nan,sent['yLU'][:-1]]   # 昨日的“昨涨停今日收盘表现”（t-1收盘可得）
rows=[]
for k in ['当日收(参考)','次日开','次日收','持3日收','持5日收']:
    X=EX[k]
    mk=np.array([np.nanmean(X[t][buy[t]]) if buy[t].any() else np.nan for t in range(T)])
    fb=np.array([np.nanmean(X[t][buy[t]&S['first_y'][t]]) if (buy[t]&S['first_y'][t]).sum()>=3 else np.nan for t in range(T)])
    rows.append(pd.DataFrame(dict(t=np.arange(T),k=k,mk=mk,fb=fb)))
df=pd.concat(rows);df['auc']=aucS[df.t];df['ylu']=yLUc[df.t];df['yr']=yr[df.t];df['nd']=nDNy[df.t]
df=df[period[df.t]&df.auc.notna()]
bins=[-1,0,0.01,0.02,0.03,0.04,0.05,1];lab=['<0','0-1%','1-2%','2-3%','3-4%','4-5%','≥5%']
df['b']=pd.cut(df.auc,bins,labels=lab,right=False)
out=[]
def seg(g,c):
    a=g[g.yr<=2023][c];b=g[g.yr>=2024][c]
    yrs=g.groupby('yr')[c].mean()
    return f"{len(g):4d}天 均{g[c].mean()*100:+.2f} 中{g[c].median()*100:+.2f} 日胜{(g[c]>0).mean()*100:.0f}% 21-23 {a.mean()*100:+.2f} 24-26 {b.mean()*100:+.2f} 正年{(yrs>0).sum()}/{len(yrs)}"
for k in ['当日收(参考)','次日开','次日收','持3日收','持5日收']:
    g0=df[df.k==k]
    out.append(f"\n== {k}（全主板等权开盘买，未扣费）全部天: "+seg(g0,'mk'))
    for b in lab:
        g=g0[g0.b==b]
        if len(g): out.append(f"  竞价情绪{b}: 全主板 {seg(g,'mk')} | 昨首板 {seg(g.dropna(subset=['fb']),'fb')}")
# 分位(前250日滚动分位，无前视)
au=pd.Series(aucS);q=au.rolling(250,min_periods=120).apply(lambda x:(x[:-1]<x[-1]).mean() if len(x)>1 else np.nan,raw=True)
df['q']=q.values[df.t]
out.append('\n== 竞价情绪的滚动分位（前250日），全主板，持5日收/次日收')
for k in ['次日收','持5日收']:
    g0=df[df.k==k]
    for lo,hi in [(0,.1),(.1,.3),(.3,.7),(.7,.9),(.9,1.01)]:
        g=g0[(g0.q>=lo)&(g0.q<hi)];out.append(f"  {k} 分位{lo:.1f}-{hi:.1f}: {seg(g,'mk')}")
# 与收盘口径情绪的相关
g=df[df.k=='持5日收']
out.append(f"\n竞价情绪 vs 昨日收盘口径(昨涨停今收)相关: {np.corrcoef(g.auc,g.ylu.fillna(g.ylu.mean()))[0,1]:.2f}; 均值 {g.auc.mean()*100:.2f}%  中位 {g.auc.median()*100:.2f}%")
# 竞价情绪与恐慌联合
for k in ['持3日收','持5日收']:
    g0=df[(df.k==k)&(df.nd>=50)]
    for c,lab2 in [(g0.auc<0,'恐慌且竞价情绪<0'),(g0.auc>=0,'恐慌且竞价情绪≥0'),(g0.auc>=0.02,'恐慌且≥2%')]:
        out.append(f"  {k} {lab2}: {seg(g0[c],'mk')}")
# 同期首板开盘可买的 O->C 按竞价情绪（参考）
open('auc_timing.txt','w').write('\n'.join(out));print('\n'.join(out))
