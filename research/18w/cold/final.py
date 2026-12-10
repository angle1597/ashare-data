# 终选候选：分年/分段/回撤/终值分布（200次随机抽样，0.5%与0.25%成本）
import core,numpy as np,pandas as pd,json,sys
F=core.load();days=F['days']
lvl=np.cumprod(1+F['mret']);ma=pd.Series(lvl).rolling(20).mean().values;above=lvl>ma
m=core.cand_mask(F)
C={'A 每日滚动5只持10日':dict(entry='all'),'B A+大盘20日线上才入场':dict(entry='all',allow={'and':above}),
   'C 每周五入场5只持10日':dict(entry='4'),'D A但8只':dict(entry='all',K=8)}
which=sys.argv[1].split(',');lag=int(sys.argv[2]);res={}
for k in which:
    name=[x for x in C if x.startswith(k)][0];p=dict(K=5,Hd=10,lag=lag,nsim=200,seed=7,curve=True);p.update(C[name])
    o=core.run(F,m,**p);r={'全期0.5%':core.summ(o,1),'全期0.25%':core.summ(o,0)}
    cur=o['curves'][:,:,1];d=np.array(days[o['s']:o['e']+1]);yr={}
    for y in range(2021,2027):
        idx=np.where([x[:4]==str(y) for x in d])[0];i0=max(idx[0]-1,0);i1=idx[-1]
        rr=cur[:,i1]/cur[:,i0]-1 if y>2021 else cur[:,i1]-1
        yr[y]=(round(float(np.median(rr)),3),round(float(np.percentile(rr,10)),3))
    r['分年(中位,p10)']=yr
    for seg,kw in (('2021-23',dict(end='2023-12-29')),('2024-26',dict(start='2024-01-02'))):
        q=dict(p);q.update(kw);q['curve']=False;r[seg]=core.summ(core.run(F,m,**q),1)
    r={a:({kk:(round(float(v),3) if not isinstance(v,tuple) else v) for kk,v in b.items()} if isinstance(b,dict) else b) for a,b in r.items()}
    res[f'{name}|lag{lag}']=r;print(name,lag,r,flush=True)
json.dump(res,open(f'final_{sys.argv[1]}_lag{lag}.json','w'),ensure_ascii=False,indent=1)
