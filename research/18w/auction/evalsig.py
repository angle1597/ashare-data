from core import *
import json,pandas as pd
S=dict(np.load('sig.npz'))
# 对照：同日全部可买主板开盘买
CT={k:np.array([np.nanmean(v[t][buy[t]]) if buy[t].any() else np.nan for t in range(T)]) for k,v in EX.items()}
def stat(M,k):
    M=M&buy&np.isfinite(EX[k]);tt,ii=np.where(M);r=EX[k][tt,ii]
    if len(r)<20: return dict(n=int(len(r)))
    ex=r-CT[k][tt];y=yr[tt]
    dd=pd.Series(r).groupby(tt).mean()
    out=dict(n=int(len(r)),days=int(len(dd)),mean=r.mean()*100,med=np.median(r)*100,win=(r>0).mean()*100,
      net25=(r.mean()-.0025)*100,net50=(r.mean()-.005)*100,exc=ex.mean()*100,dmean=dd.mean()*100,
      a=(r[y<=2023].mean()-.005)*100 if (y<=2023).sum()>=10 else np.nan,b=(r[y>=2024].mean()-.005)*100 if (y>=2024).sum()>=10 else np.nan)
    yrs={int(Y):round((r[y==Y].mean()-.005)*100,2) for Y in range(2021,2027) if (y==Y).sum()>=5}
    out['yrs50']=yrs;out['pos50']=f"{sum(v>0 for v in yrs.values())}/{len(yrs)}"
    out['excpos']=f"{sum(ex[y==Y].mean()>0 for Y in yrs)}/{len(yrs)}"
    return out
gb=lambda lo,hi:(G>=lo)&(G<hi)
GB={'低开<-2%':gb(-1,-.02),'平低-2~0':gb(-.02,0),'0~2%':gb(0,.02),'2~5%':gb(.02,.05),'5~9.5%':gb(.05,.095),'≥2%':gb(.02,.095),'≥4%':gb(.04,.095),'全部':gb(-1,.095)}
res={}
def run(name,base,bins,exits=('当日收(参考)','次日开','次日收','持3日收','持5日收')):
    for b in bins:
        for k in exits:
            res[(name,b,k)]=stat(base&GB[b],k)
ALL=np.ones((T,N),bool)
run('对照·全部主板',ALL,['全部','低开<-2%','平低-2~0','0~2%','2~5%','5~9.5%','≥2%','≥4%'])
for nm in ['zhaban_y','dayin_y','chonggao_y']:
    run({'zhaban_y':'弱转强·昨炸板','dayin_y':'弱转强·昨大阴(实体≤-5%)','chonggao_y':'弱转强·昨冲高回落(上影≥4%)'}[nm],S[nm],['全部','低开<-2%','平低-2~0','0~2%','≥2%','≥4%','2~5%','5~9.5%'])
for nm,lab in [('first_y','超预期·昨首板'),('second_y','超预期·昨二板')]:
    run(lab,S[nm],['全部','低开<-2%','平低-2~0','0~2%','2~5%','5~9.5%'])
panic=(nDNy>=50)[:,None]&np.ones((1,N),bool)
run('恐慌·昨跌停≥50',panic,['全部','低开<-2%','平低-2~0','0~2%','≥2%','≥4%','2~5%','5~9.5%'])
run('恐慌·昨跌停≥30',(nDNy>=30)[:,None]&ALL,['全部','低开<-2%','0~2%','≥2%','≥4%'])
run('稳涨池',S['steady_y'],['全部','低开<-2%','平低-2~0','0~2%','2~5%','5~9.5%','≥2%','≥4%'])
run('冷门反弹池R6',S['cold_y'],['全部','低开<-2%','平低-2~0','0~2%','2~5%','5~9.5%','≥2%','≥4%'])
# 一字/开盘涨停比例
for nm in ['first_y','second_y','zhaban_y']:
    m=S[nm]&main[None,:]&period[:,None]&np.isfinite(G)
    res[(nm,'开盘≥9.5%占比','')]={'share':float((G[m]>=0.095).mean()*100),'n':int(m.sum())}
pickle_out={str(k):v for k,v in res.items()}
json.dump(pickle_out,open('evalsig.json','w'),ensure_ascii=False,indent=0,default=float)
# 打印
with open('evalsig.txt','w') as f:
    for k,v in res.items():
        if 'mean' in v:
            f.write(f"{k[0]}|{k[1]}|{k[2]}| n={v['n']} 日{v['days']} 均{v['mean']:+.2f} 中{v['med']:+.2f} 胜{v['win']:.0f} 扣.25 {v['net25']:+.2f} 扣.5 {v['net50']:+.2f} 超额{v['exc']:+.2f} 日均{v['dmean']:+.2f} 21-23(扣.5){v['a']:+.2f} 24-26{v['b']:+.2f} 正年{v['pos50']} 超额正年{v['excpos']} {v['yrs50']}\n")
        else: f.write(f"{k}|{v}\n")
pass
