import numpy as np,pandas as pd,glob,bisect,warnings;warnings.filterwarnings('ignore')
d=np.load('cache/full5.npz',allow_pickle=True);O,C,H,L=[d[k].astype(float) for k in 'OCHL'];syms=[str(s) for s in d['syms']];days=[str(x) for x in d['days']]
T,N=C.shape;c2i={s[-6:]:i for i,s in enumerate(syms)}
main=np.array([s[-6:].startswith(('600','601','603','605','000','001','002','003')) for s in syms])
HZ=(60,120);base={}
def b(t0,hz):
    k=(t0,hz)
    if k not in base:
        te=t0+hz;r=C[te]/O[t0]-1;m=np.nanmax(H[t0:te+1],0)/O[t0]-1
        base[k]=(np.nanmean(r[main]),np.nanmean((m>=0.5)[main]),np.nanmean((m>=1)[main]))
    return base[k]
rows=[]
for f in sorted(glob.glob('cache/gdhs/*.pkl')):
    g=pd.read_pickle(f)
    for code,name,n,chg,mv,ad in zip(g['代码'],g['名称'],g['股东户数-本次'],g['股东户数-增减比例'],g['总市值'],g['公告日期']):
        i=c2i.get(code)
        if i is None or not main[i] or 'ST' in str(name): continue
        t0=bisect.bisect_right(days,str(ad)[:10])
        if t0<20 or t0>=T or not np.isfinite(O[t0,i]): continue
        rec=dict(rp=f[-12:-4],code=code,n=n,chg=chg,mv=mv,y=days[t0][:4])
        for hz in HZ:
            if t0+hz<T:
                br,bp,bd=b(t0,hz);m=np.nanmax(H[t0:t0+hz+1,i])/O[t0,i]-1
                rec[f'r{hz}']=C[t0+hz,i]/O[t0,i]-1-br;rec[f'p{hz}']=m>=0.5;rec[f'd{hz}']=m>=1;rec[f'bp{hz}']=bp;rec[f'bd{hz}']=bd
        rows.append(rec)
R=pd.DataFrame(rows).drop_duplicates(['rp','code']);R.to_pickle('cache/gdhs_res.pkl')
def show(x,lab):
    s=f'{lab}: n={len(x)}'
    for hz in HZ:
        y=x[x[f'r{hz}'].notna()]
        if len(y)>30: s+=f' | {hz}日 超额{y[f"r{hz}"].mean()*100:+.1f}% 中位{y[f"r{hz}"].median()*100:+.1f}% 涨50%{y[f"p{hz}"].mean()*100:.1f}%(基{y[f"bp{hz}"].mean()*100:.1f}) 翻倍{y[f"d{hz}"].mean()*100:.1f}%(基{y[f"bd{hz}"].mean()*100:.1f})'
    print(s)
show(R,'全部')
for lo,hi in [(0,1e4),(1e4,2e4),(2e4,4e4),(4e4,1e5),(1e5,1e9)]: show(R[(R.n>=lo)&(R.n<hi)],f'户数{int(lo)}-{int(hi)}')
S=R[R.n<1e4]
show(S[S.chg<-10],'<1万 且户数降>10%');show(S[S.chg>10],'<1万 且户数升>10%')
for y,x in S.groupby('y'): show(x,f'<1万 {y}')
# market-cap control: within <30亿
sm=R[R.mv<3e9];show(sm,'市值<30亿 全部');show(sm[sm.n<1e4],'市值<30亿 且<1万');show(sm[sm.n>=2e4],'市值<30亿 且≥2万')
