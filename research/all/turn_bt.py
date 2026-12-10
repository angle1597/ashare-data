import numpy as np,pandas as pd,glob,bisect,warnings;warnings.filterwarnings('ignore')
z=np.load('cache/bs_arr.npz',allow_pickle=True);O,C,H,RC=[z[k] for k in ('O','C','H','RC')];days=[str(x) for x in z['days']];syms=[str(s) for s in z['syms']]
T,N=C.shape;c2i={s[-6:]:i for i,s in enumerate(syms)}
d=pd.read_parquet('cache/daily_bs.parquet',columns=['date','code','turn','tradestatus'])
d=d[d.tradestatus==1];di={x:i for i,x in enumerate(days)};si={x:i for i,x in enumerate(syms)}
d=d[d.code.isin(si)&d.date.isin(di)]
TU=np.full((T,N),np.nan);TU[d.date.map(di).values,d.code.map(si).values]=d.turn.values
tu20=pd.DataFrame(TU).rolling(20,min_periods=10).mean().values
main=np.ones(N,bool);bs={}
def base(t0,hz):
    k=(t0,hz)
    if k not in bs:bs[k]=np.nanmean(C[t0+hz]/O[t0]-1)
    return bs[k]
rows=[]
for f in sorted(glob.glob('cache/gdhs/*.pkl')):
    g=pd.read_pickle(f)
    for code,name,n,chg,sh,ad in zip(g['代码'],g['名称'],g['股东户数-本次'],g['股东户数-增减比例'],g['总股本'],g['公告日期']):
        i=c2i.get(code)
        if i is None or 'ST' in str(name):continue
        t0=bisect.bisect_right(days,str(ad)[:10])
        if t0<30 or t0>=T or not np.isfinite(O[t0,i]):continue
        r=dict(rp=f[-12:-4],code=code,n=n,chg=chg,mv=sh*RC[t0-1,i],tu=tu20[t0-1,i],y=days[t0][:4])
        for hz in (20,60,120):
            if t0+hz<T:
                r[f'r{hz}']=C[t0+hz,i]/O[t0,i]-1-base(t0,hz)
        rows.append(r)
R=pd.DataFrame(rows).drop_duplicates(['rp','code']).dropna(subset=['mv','tu'])
R['q']=R.groupby('rp').mv.transform(lambda v:pd.qcut(v,5,labels=False,duplicates='drop'))
R['tq']=R.groupby('rp').tu.transform(lambda v:pd.qcut(v,3,labels=False,duplicates='drop'))
def show(x,lab):
    s=f'{lab}: n={len(x)}'
    for hz in (20,60,120):
        y=x[f'r{hz}'].dropna()
        if len(y)>20:s+=f' | {hz}日 {y.mean()*100:+.1f}% 中{y.median()*100:+.1f}%'
    print(s)
S=R[(R.q==0)&(R.n<1e4)&(R.chg<-10)];show(S,'冷门池基线')
S['tq']=S.tq
for t in range(3):show(S[S.tq==t],f'  换手分位{t}(0低)')
lo=S[S.tu<S.tu.median()];show(lo,'  低于池内中位换手')
for y,x in lo.groupby('y'):show(x,f'    低换手 {y}')
for y,x in S[S.tu>=S.tu.median()].groupby('y'):show(x,f'    高换手 {y}')
A=R[(R.q==0)&(R.n<1e4)];
for t in range(3):show(A[A.tq==t],f'最小市值+<1万(无降幅) 换手分位{t}')
print('池内换手中位',S.tu.median())
