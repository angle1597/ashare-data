# 分型 + 每型"可见条件"统计 + 简单k均值对照。输出 types.md、types_stats.json、panel_typed.pkl(仅需要的列)
import numpy as np, pandas as pd, json
df=pd.read_pickle('panel_daily.pkl');df=df[df.fut_ok].reset_index(drop=True)
days=np.load('arr.npz')['days']
def typ(x):
    D=(x.lu5>=2)|((x.lu10>=1)&(x.r20>=0.30))
    E=(x.gap>=0.03)
    F=(x.ind_rk<=5)&(x.ind_lu>=5)&(x.r5<x.ind_r5)
    B=(x.dd120<=-0.35)&(x.off_hi120<=-0.25)&(x.reb20>=0.08)
    A=(x.rng_pre<=0.45)&(x.lu_pre==0)&(x.amtr5>=1.8)&(x.r5>=0.02)
    Cc=(x.r60.between(0.15,0.8))&(x.r120>=0.10)&(x.trend==1)&(x.off_hi120>=-0.08)&(x.lu20<=1)&(x.r5>=0.03)
    raw=dict(A=A,B=B,C=Cc,D=D,E=E,F=F)
    lab=np.full(len(x),'O',dtype='<U1')
    for k in ['C','A','F','B','E','D']:   # 后写优先：D>E>B>F>A>C
        lab[raw[k].values]=k
    return lab,raw
lab,raw=typ(df)
df['typ']=lab
for k,v in raw.items(): df['is'+k]=v.values
df['Epost']=df.gapmax>=0.07       # 事后：未来5日内有>=7%的跳空高开（多为公告/消息）
NAMES=dict(A='A 长期横盘后首次放量',B='B 深跌后V形反转',C='C 稳涨趋势中加速',D='D 已连板/高位接力',E='E 入场日跳空高开≥3%',F='F 强势板块中的跟风股',O='O 其他（无明显形态）')
out=['# 分型统计（主板日度候选，%s～%s，%d个交易日，%d个"股票×日"）'%(days[df.t.min()],days[df.t.max()],df.t.nunique(),len(df)),
     '基准：每日进未来5日前30概率 %.3f%%（=后30）。f5=t收盘→t+5收盘；f5b=t+1收盘→t+6收盘（T+1可交易版）。成本为往返。'%(df.top30.mean()*100),'']
T=df[df.top30]
out.append('## 1. 前30爆发股的入场前分型占比（互斥，优先级 D>E>B>F>A>C>O）')
ct=pd.crosstab(T.yr,T.typ,normalize='index')*100
tot=T.typ.value_counts(normalize=True)*100
out.append('|型|全期占比%|'+'|'.join(str(y) for y in ct.index)+'|其中事后跳空≥7%占比|');out.append('|'+'---|'*(3+len(ct.index)))
for k in 'ABCDEFO':
    out.append('|%s|%.1f|'%(NAMES[k],tot.get(k,0))+'|'.join('%.1f'%ct.loc[y].get(k,0) for y in ct.index)+'|%.0f|'%(T[T.typ==k].Epost.mean()*100))
out.append('\n非互斥（每个条件单独命中率，前30 vs 全体候选）：')
out.append('|条件|前30中命中%|全体候选中命中%|富集倍数|');out.append('|---|---|---|---|')
for k in 'ABCDEF':
    a=T['is'+k].mean()*100;b=df['is'+k].mean()*100;out.append('|%s|%.1f|%.2f|%.2f|'%(NAMES[k],a,b,a/b))
out.append('|事后跳空≥7%%（不可见）|%.1f|%.2f|%.2f|'%(T.Epost.mean()*100,df.Epost.mean()*100,T.Epost.mean()/df.Epost.mean()))
# 2. 可见条件统计
def st(s):
    r=dict(n=len(s),perday=len(s)/df.t.nunique(),ptop=s.top30.mean()*100,pbot=s.bot30.mean()*100)
    r['ratio']=r['ptop']/max(r['pbot'],1e-9)
    for c in ['f5','f10','f5b','f10b']:
        r[c+'_mean']=s[c].mean()*100;r[c+'_med']=s[c].median()*100
    r['f5b_net25']=r['f5b_mean']-0.25;r['f5b_net50']=r['f5b_mean']-0.5
    r['f5b_mednet50']=r['f5b_med']-0.5
    # 按日等权（避免某几天扎堆）
    g=s.groupby('t').f5b.mean();r['day_mean']=g.mean()*100;r['day_med']=g.median()*100
    return r
res={}
groups={**{'型'+k:(df.typ==k) for k in 'ABCDEFO'},**{'条件'+k:df['is'+k] for k in 'ABCDEF'},'全体':pd.Series(True,index=df.index)}
for nm,m in groups.items():
    s=df[m.values];res[nm]=st(s)
    res[nm]['by_period']={p:st(s[(s.yr<=2023) if p=='21-23' else (s.yr>=2024)]) for p in ['21-23','24-26']}
    res[nm]['by_year']={int(y):{'ptop':g.top30.mean()*100,'pbot':g.bot30.mean()*100,'f5b_mean':g.f5b.mean()*100,'f5b_med':g.f5b.median()*100,'n':len(g)} for y,g in s.groupby('yr')}
out.append('\n## 2. 可见条件下（入场日收盘即可判断）全体候选的表现')
out.append('|分组|n|日均只数|进前30%|进后30%|前/后|f5均|f5中|f10均|f10中|f5b均|f5b中|f5b扣0.25|f5b扣0.5|f10b均|按日等权f5b均/中|')
out.append('|'+'---|'*16)
for nm,r in res.items():
    out.append('|%s|%d|%.1f|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f/%.2f|'%(nm,r['n'],r['perday'],r['ptop'],r['pbot'],r['ratio'],
        r['f5_mean'],r['f5_med'],r['f10_mean'],r['f10_med'],r['f5b_mean'],r['f5b_med'],r['f5b_net25'],r['f5b_net50'],r['f10b_mean'],r['day_mean'],r['day_med']))
out.append('\n分段（进前30%/进后30%/f5b均/f5b中）：')
out.append('|分组|2021-23|2024-26|');out.append('|---|---|---|')
for nm,r in res.items():
    a,b=r['by_period']['21-23'],r['by_period']['24-26']
    out.append('|%s|%.2f/%.2f/%.2f/%.2f|%.2f/%.2f/%.2f/%.2f|'%(nm,a['ptop'],a['pbot'],a['f5b_mean'],a['f5b_med'],b['ptop'],b['pbot'],b['f5b_mean'],b['f5b_med']))
out.append('\n逐年 前/后30比 与 f5b均值：')
yrs=sorted(df.yr.unique())
out.append('|分组|'+'|'.join(map(str,yrs))+'|');out.append('|'+'---|'*(1+len(yrs)))
for nm,r in res.items():
    out.append('|%s|'%nm+'|'.join('%.2f / %+.2f'%(r['by_year'][y]['ptop']/max(r['by_year'][y]['pbot'],1e-9),r['by_year'][y]['f5b_mean']) for y in yrs)+'|')
# 3. k均值（numpy）：在2021-23的前30上拟合，全体候选按最近中心归类
KF=['r5','r20','r60','r120','vol20','amtr5','off_hi120','reb20','lu20','rng_pre','gap','lu_pre']
def prep(x):
    z=x[KF].astype(float).copy()
    z['amtr5']=np.log(z.amtr5.clip(0.05,50));z['rng_pre']=np.log1p(z.rng_pre.clip(0,20));z['vol20']=np.log(z.vol20.clip(1e-3,1))
    return z
samp=prep(df.sample(400000,random_state=1));mu=samp.median();sd=(samp.quantile(.75)-samp.quantile(.25))/1.35
def Z(x): return ((prep(x)-mu)/sd).clip(-4,4).fillna(0).values
Xtr=Z(T[T.yr<=2023]);rng=np.random.default_rng(0);K=6;best=None
for init in range(10):
    c=Xtr[rng.choice(len(Xtr),K,replace=False)]
    for it in range(100):
        dist=((Xtr[:,None,:]-c[None])**2).sum(2);a=dist.argmin(1)
        nc=np.array([Xtr[a==k].mean(0) if (a==k).any() else c[k] for k in range(K)])
        if np.allclose(nc,c): break
        c=nc
    inertia=dist.min(1).sum()
    if best is None or inertia<best[0]: best=(inertia,c)
cent=best[1]
def assign(x,ch=500000):
    Xa=Z(x);out_=np.empty(len(Xa),int);dmin=np.empty(len(Xa))
    for s in range(0,len(Xa),ch):
        dd=((Xa[s:s+ch,None,:]-cent[None])**2).sum(2);out_[s:s+ch]=dd.argmin(1);dmin[s:s+ch]=dd.min(1)
    return out_,dmin
df['km'],df['kmd']=assign(df)
T=df[df.top30]
# 核心区：距离小于该簇前30(2021-23)距离中位数
core_thr={k:np.median(T[(T.km==k)&(T.yr<=2023)].kmd) for k in range(K)}
df['kmcore']=df.kmd<=df.km.map(core_thr)
out.append('\n## 3. k均值自动分型（k=6，2021-23的前30上拟合，标准化后特征；所有候选按最近中心归类）')
out.append('中心（标准化单位，0=全体中位）：')
out.append('|簇|'+'|'.join(KF)+'|');out.append('|'+'---|'*(1+len(KF)))
for k in range(K): out.append('|K%d|'%k+'|'.join('%.1f'%v for v in cent[k])+'|')
out.append('\n与人工分型交叉（前30中，行=簇，列=人工型，%）：')
ctk=pd.crosstab(T.km,T.typ,normalize='index')*100
out.append('|簇|前30占比%|'+'|'.join(ctk.columns)+'|');out.append('|'+'---|'*(2+len(ctk.columns)))
sh=T.km.value_counts(normalize=True)*100
for k in ctk.index: out.append('|K%d|%.1f|'%(k,sh[k])+'|'.join('%.0f'%v for v in ctk.loc[k])+'|')
out.append('\n各簇在全体候选（可见）上的表现（全期 / 2024-26样本外）：')
out.append('|簇|范围|n|进前30%|进后30%|前/后|f5b均|f5b中|f5b扣0.5|样本外 前30/后30/f5b均/中|')
out.append('|'+'---|'*10)
kres={}
for k in range(K):
    for nm,m in [('全簇',df.km==k),('核心区',(df.km==k)&df.kmcore)]:
        s=df[m.values];r=st(s);o=st(s[s.yr>=2024]);kres['K%d%s'%(k,nm)]=dict(all=r,oos=o)
        out.append('|K%d|%s|%d|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f/%.2f/%.2f/%.2f|'%(k,nm,r['n'],r['ptop'],r['pbot'],r['ratio'],r['f5b_mean'],r['f5b_med'],r['f5b_net50'],o['ptop'],o['pbot'],o['f5b_mean'],o['f5b_med']))
open('types.md','w').write('\n'.join(out))
json.dump(dict(types=res,km=kres,cent=cent.tolist(),KF=KF),open('types_stats.json','w'),ensure_ascii=False,indent=1,default=float)
df[['t','i','typ','km','kmcore','top30','bot30','f5','f5b','yr']+['is'+k for k in 'ABCDEF']].to_pickle('panel_typed.pkl')
print('\n'.join(out))
