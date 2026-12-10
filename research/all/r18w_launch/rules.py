# 组合规则搜索（≤3条件）。发现段2021-23，验证段2024-26；最终要求两段及各年 扣费后均值&中位>0。
import numpy as np,pandas as pd,itertools,json
df=pd.read_pickle('/workspace/work/ashare/r18w_launch/panel_q.pkl').reset_index(drop=True)
COST=0.0025;net=df.fwd.values-COST;yr=df.yr.values;A=yr<=2023;B=~A
top=df.top30.values;bot=df.bot30.values;t=df.t.values
conds={};G={}
qf=dict(r5='前5日涨幅',r20='前20日涨幅',r60='前60日涨幅',off60='距60日高',off250='距250日高',vr5='5日量比',vr20='20日量比',vol20='波动率',
        price='股价',amt='成交额',ind_r5='行业上周涨幅',fri='周五涨幅',clv='周五收盘位置')
for f,nm in qf.items():
    q=df[(f+'_q') if f!='amt' else 'amt_q'].values
    for lo,hi,lab in [(0,.2,'最低20%'),(0,.4,'低40%'),(.2,.8,'中间60%'),(.6,1.01,'高40%'),(.8,1.01,'最高20%')]:
        conds[f'{nm}{lab}']=(q>lo)&(q<=hi);G[f'{nm}{lab}']=f
conds['20日无涨停']=df.lu20.values==0;conds['20日涨停≥1']=df.lu20.values>=1;conds['20日涨停≥2']=df.lu20.values>=2
conds['刚出首板']=df.first_lu.values==1
conds['行业上周无涨停']=df.ind_lu.values==0;conds['行业上周涨停≥6']=df.ind_lu.values>=6;conds['行业上周涨停1-5']=(df.ind_lu.values>=1)&(df.ind_lu.values<=5)
conds['连续强势0周']=df.streak.values==0;conds['连续强势≥2周']=df.streak.values>=2
conds['周五收阳']=df.fri.values>0;conds['周五收阴']=df.fri.values<0
grp={k:G.get(k,('lu' if '涨停' in k and '行业' not in k else 'indlu' if '行业上周' in k else 'streak' if '强势' in k else 'fri' if '周五收' in k else k)) for k in conds}
keys=list(conds);M={k:conds[k] for k in keys}
def quick(m):
    n=m.sum()
    if n<1500: return None
    a=m&A;b=m&B
    if a.sum()<500 or b.sum()<500: return None
    return net[a].mean(),net[b].mean()
def full(m):
    r=dict(n=int(m.sum()),mean=net[m].mean(),med=float(np.median(net[m])),win=float((net[m]>0).mean()),
           top30=float(top[m].mean()),bot30=float(bot[m].mean()),weeks=int(len(np.unique(t[m]))))
    for s,mm in [('A',m&A),('B',m&B)]: r[s+'mean']=net[mm].mean();r[s+'med']=float(np.median(net[mm]))
    ys={}
    for y in range(2021,2027):
        mm=m&(yr==y);ys[y]=(int(mm.sum()),round(net[mm].mean()*100,2),round(float(np.median(net[mm]))*100,2)) if mm.sum() else (0,0,0)
    r['years']=ys
    # 周组合（每周等权持有所有命中股）
    s=pd.Series(net[m]).groupby(t[m]).mean();r['wk_mean']=s.mean();r['wk_med']=s.median();r['wk_win']=(s>0).mean()
    return r
res=[]
# 单条件、双条件、三条件(从发现段均值最好的双条件扩展)
for k in keys:
    q=quick(M[k])
    if q: res.append(((k,),q))
pairs=[]
for k1,k2 in itertools.combinations(keys,2):
    if grp[k1]==grp[k2]: continue
    m=M[k1]&M[k2];q=quick(m)
    if q: res.append(((k1,k2),q));pairs.append(((k1,k2),q))
pairs.sort(key=lambda x:-x[1][0])
seen=set()
for (k1,k2),_ in pairs[:300]:
    m12=M[k1]&M[k2]
    for k3 in keys:
        if grp[k3] in(grp[k1],grp[k2]): continue
        key=tuple(sorted((k1,k2,k3)))
        if key in seen: continue
        seen.add(key);q=quick(m12&M[k3])
        if q: res.append((key,q))
print('评估组合数',len(res))
# 发现段筛选：A段均值>0
cand=[r for r in res if r[1][0]>0];cand.sort(key=lambda x:-x[1][0])
out=[]
for key,_ in cand[:3000]:
    m=np.ones(len(df),bool)
    for k in key: m&=M[k]
    if np.median(net[m&A])<=0: continue
    r=full(m);r['rule']=' & '.join(key)
    r['pass_A']=r['Amean']>0 and r['Amed']>0
    r['pass_all']=r['pass_A'] and r['Bmean']>0 and r['Bmed']>0 and all(v[0]>=100 and v[1]>0 and v[2]>0 for v in r['years'].values())
    out.append(r)
print('发现段均值、中位都>0的组合',len(out),'；两段+各年全过',sum(r['pass_all'] for r in out))
passed=[r for r in out if r['pass_all']];passed.sort(key=lambda r:-min(r['Amed'],r['Bmed']))
cols=['rule','n','weeks','mean','med','win','top30','bot30','Amean','Amed','Bmean','Bmed','wk_mean','wk_med','wk_win','years']
pd.DataFrame(out)[cols].sort_values('Amean',ascending=False).to_csv('/workspace/work/ashare/r18w_launch/rules_all.csv',index=False)
pd.DataFrame(passed)[cols].to_csv('/workspace/work/ashare/r18w_launch/rules_pass.csv',index=False) if passed else None
for r in passed[:25]:
    print(f"{r['rule']} n={r['n']} 周{r['weeks']} 均{r['mean']*100:.2f} 中{r['med']*100:.2f} 胜{r['win']*100:.0f}% 前30率{r['top30']*100:.2f}% 后30率{r['bot30']*100:.2f}% A{r['Amean']*100:.2f}/{r['Amed']*100:.2f} B{r['Bmean']*100:.2f}/{r['Bmed']*100:.2f} 周组合均{r['wk_mean']*100:.2f}中{r['wk_med']*100:.2f} {r['years']}")
# 也看：前30概率最高、且均值中位>0的规则（爆发导向）
print('--- 前30率最高且两段扣费均值中位>0 ---')
alt=[r for r in out if r['Amean']>0 and r['Amed']>0 and r['Bmean']>0 and r['Bmed']>0];alt.sort(key=lambda r:-r['top30'])
for r in alt[:10]:
    print(f"{r['rule']} n={r['n']} 均{r['mean']*100:.2f} 中{r['med']*100:.2f} 前30率{r['top30']*100:.2f}% 后30率{r['bot30']*100:.2f}% {r['years']}")
json.dump(dict(n_eval=len(res),n_A=len(out),n_pass=len(passed)),open('/workspace/work/ashare/r18w_launch/rules_meta.json','w'))
