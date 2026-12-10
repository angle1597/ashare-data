# 候选规则稳健性：周五入场(主) vs 周四入场；个股口径 vs 周组合口径；分段、分年；每周随机挑1只的复利。
import numpy as np,pandas as pd,json
COST=0.0025
def prep(p):
    df=pd.read_pickle(p);df=df[df.r5p.notna()&df.r20p.notna()].reset_index(drop=True)
    for f in ['r5','r20','r60','off60','off250','vr5','vr20','vol20','price','ind_r5','fri','clv']: df[f+'_q']=df.groupby('t')[f].rank(pct=True)
    df['amt_q']=df.amt_pct;df['net']=df.fwd-COST;return df
R={
 'R1 周五收阴+成交额最低20%+行业上周涨停≥6':lambda d:(d.fri<0)&(d.amt_q<=.2)&(d.ind_lu>=6),
 'R2 周五涨幅低40%+成交额最低20%+行业上周涨停≥6':lambda d:(d.fri_q<=.4)&(d.amt_q<=.2)&(d.ind_lu>=6),
 'R3 成交额最低20%+股价最低20%+距250日高最低20%':lambda d:(d.amt_q<=.2)&(d.price_q<=.2)&(d.off250_q<=.2),
 'R4 周五收盘位置最低20%+周五收阳+距250日高最低20%':lambda d:(d.clv_q<=.2)&(d.fri>0)&(d.off250_q<=.2),
 'R5 周五收盘位置最低20%+周五收阳+成交额最低20%':lambda d:(d.clv_q<=.2)&(d.fri>0)&(d.amt_q<=.2),
 'R6 前20日涨幅高40%+成交额最低20%+距60日高最低20%':lambda d:(d.r20_q>.6)&(d.amt_q<=.2)&(d.off60_q<=.2),
 'R7 成交额最低20%+行业上周涨停≥6+距60日高低40%':lambda d:(d.amt_q<=.2)&(d.ind_lu>=6)&(d.off60_q<=.4),
 'B1 仅成交额最低20%':lambda d:(d.amt_q<=.2),
 'B0 全主板':lambda d:d.amt_q>-1,
 'X 20日涨停≥3(对照:爆发股池)':lambda d:d.lu20>=3,
}
rng=np.random.default_rng(1)
def stats(d,m):
    s=d[m];w=s.groupby('t').net.mean()
    allw=d.groupby('t').net.mean().reindex(w.index)
    r=dict(n=len(s),weeks=len(w),mean=s.net.mean(),med=s.net.median(),win=(s.net>0).mean(),top30=s.top30.mean(),bot30=s.bot30.mean(),
           wk_mean=w.mean(),wk_med=w.median(),wk_win=(w>0).mean(),wk_t=w.mean()/w.std()*np.sqrt(len(w)),wk_exc=(w-allw).mean())
    for lab,mm in [('A',s.yr<=2023),('B',s.yr>=2024)]:
        ss=s[mm];ww=ss.groupby('t').net.mean();r[lab]=(len(ss),round(ss.net.mean()*100,2),round(ss.net.median()*100,2),round(ww.mean()*100,2),round(ww.median()*100,2))
    r['yrs']={int(y):(len(g),round(g.net.mean()*100,2),round(g.net.median()*100,2),round(g.groupby('t').net.mean().mean()*100,2)) for y,g in s.groupby('yr')}
    # 每周随机挑1只满仓，500次，看复利中位
    grp=[g.values for _,g in s.groupby('t').net]
    sims=[np.prod([1+g[rng.integers(len(g))] for g in grp]) for _ in range(300)]
    r['pick1_med']=float(np.median(sims));r['pick1_p10']=float(np.percentile(sims,10));r['pick1_p90']=float(np.percentile(sims,90))
    return r
res={}
for tag,p in [('周五','panel.pkl'),('周四','panel_off1.pkl')]:
    d=prep('/workspace/work/ashare/r18w_launch/'+p)
    for k,f in R.items():
        r=stats(d,f(d).values);res[f'{tag}|{k}']=r
        print(f"[{tag}] {k}: n={r['n']} 周{r['weeks']} 个股 均{r['mean']*100:.2f} 中{r['med']*100:.2f} 胜{r['win']*100:.1f}% | 周组合 均{r['wk_mean']*100:.2f} 中{r['wk_med']*100:.2f} 胜{r['wk_win']*100:.0f}% t={r['wk_t']:.2f} 超额{r['wk_exc']*100:.2f} | 前30率{r['top30']*100:.2f}% 后30率{r['bot30']*100:.2f}% | A{r['A']} B{r['B']} | 每周挑1只复利 中位{r['pick1_med']:.2f}倍 (p10 {r['pick1_p10']:.2f}, p90 {r['pick1_p90']:.2f})")
        print('    分年(n,均,中,周组合均):',r['yrs'])
json.dump(res,open('/workspace/work/ashare/r18w_launch/validate.json','w'),ensure_ascii=False,default=float,indent=1)
