# 第4步：滚动样本外——前两年选参数（按0.5%成本下随机抽样终值中位），下一年检验
import core,numpy as np,pandas as pd,json,itertools,sys
F=core.load()
lvl=np.cumprod(1+F['mret']);ma=pd.Series(lvl).rolling(20).mean().values;above=lvl>ma
masks={(a,b,c):core.cand_mask(F,a=a,b=b,c=c) for a in (.3,.4,.5) for b in (.15,.2,.25) for c in (.15,.2,.25)}
grid=list(itertools.product(('0','1','2','3','4','all'),(5,10),(5,),list(masks),(False,True)))
TEST=[int(x) for x in sys.argv[1:]] or [2023,2024,2025,2026]
OUT='wf_'+'_'.join(sys.argv[1:])+'.json';res={}
for y in TEST:
    tr0,tr1=f'{y-2}-01-01',f'{y-1}-12-31';te0,te1=f'{y}-01-01',(f'{y}-12-31' if y<2026 else '2026-11-30')
    sc=[]
    for en,H,K,mk,g in grid:
        o=core.run(F,masks[mk],K=K,Hd=H,entry=en,allow=({'and':above} if g else None),nsim=10,seed=5,start=tr0,end=tr1)
        sc.append((np.median(o['fin'][:,1]),en,H,K,mk,g))
    sc.sort(key=lambda x:-x[0]);best=sc[0]
    en,H,K,mk,g=best[1:]
    o=core.run(F,masks[mk],K=K,Hd=H,entry=en,allow=({'and':above} if g else None),nsim=200,seed=6,start=te0,end=te1)
    s=core.summ(o,1)
    # 固定主口径（K5,H10,每日滚动,0.4/0.2/0.2）同年对照
    o2=core.run(F,masks[(.4,.2,.2)],K=5,Hd=10,entry='all',nsim=200,seed=6,start=te0,end=te1);s2=core.summ(o2,1)
    o3=core.run(F,masks[(.4,.2,.2)],K=5,Hd=10,entry='all',allow={'and':above},nsim=200,seed=6,start=te0,end=te1);s3=core.summ(o3,1)
    top5=[dict(train=round(x[0],2),entry=x[1],H=x[2],K=x[3],abc=x[4],gate=x[5]) for x in sc[:5]]
    res[y]=dict(chosen=dict(entry=en,H=H,K=K,abc=mk,gate=g,train=round(best[0],2)),test_med=round(s['med'],3),test_p10=round(s['p10'],3),test_mdd=round(s['mdd_med'],3),
                fixed_med=round(s2['med'],3),fixed_p10=round(s2['p10'],3),fixedgate_med=round(s3['med'],3),fixedgate_p10=round(s3['p10'],3),top5=top5,
                train_median_of_all=round(float(np.median([x[0] for x in sc])),2))
    print(y,res[y],flush=True)
    json.dump(res,open(OUT,'w'),ensure_ascii=False,indent=1,default=str)
