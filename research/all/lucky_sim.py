# 18万倍模拟器：“运气好的交易者”——每周五收盘随机买入下周真实涨幅前N(买得进的主板股)之一，下周五收盘卖出，满仓不空仓。
# 输出：资金曲线、逐笔记录、每笔入场前可见特征（供第2步找共同点）。只用收盘价，粗略复权，含退市股。
import numpy as np,csv,sys
TOPN=int(sys.argv[1]) if len(sys.argv)>1 else 300; START=sys.argv[2] if len(sys.argv)>2 else '2021-12-01'
d=np.load('cache/full5.npz',allow_pickle=True);C=d['C'].astype(float);V=d['V'].astype(float)
syms=[str(s) for s in d['syms']];days=[str(x)[:10] for x in d['days']];T,N=C.shape
main=np.array([s[-6:][:3] in('600','601','603','605','000','001','002','003') for s in syms])
t0=days.index(next(x for x in days if x>=START));R=np.vstack([np.full((1,N),np.nan),C[1:]/C[:-1]-1])
rng=np.random.default_rng(7);cost=0.0025;e=1.0;pk=1.0;out=[]
for t in range(max(t0,61),T-6,5):
  ok=main&np.isfinite(C[t])&np.isfinite(C[t+5])&(C[t]>=3)&(R[t]<0.095)
  f=C[t+5]/C[t]-1;ok&=(f<0.62)&(f>-0.5);idx=np.where(ok)[0]
  i=rng.choice(idx[np.argsort(-f[idx])[:TOPN]])
  e*=1+f[i]-cost;pk=max(pk,e)
  c=C[t-60:t+1,i];v=V[t-20:t+1,i]
  out.append(dict(买入日=days[t],卖出日=days[t+5],代码=syms[i][-6:],周涨幅=round(f[i]*100,1),资金倍数=round(e,3),回撤=round((e/pk-1)*100,1),
    前5日涨幅=round((c[-1]/c[-6]-1)*100,1),前20日涨幅=round((c[-1]/c[-21]-1)*100,1),前60日涨幅=round((c[-1]/c[0]-1)*100,1),
    前20日涨停数=int(np.nansum(R[t-19:t+1,i]>0.095)),距60日高点=round((c[-1]/np.nanmax(c)-1)*100,1),
    量比5_20=round(np.nanmean(v[-5:])/max(np.nanmean(v),1),2),买入价=round(C[t,i],2)))
fn=f'lucky_top{TOPN}.csv';w=csv.DictWriter(open(fn,'w',newline='',encoding='utf-8-sig'),fieldnames=out[0].keys());w.writeheader();w.writerows(out)
print(f'前{TOPN}名随机挑，{out[0]["买入日"]}起{len(out)}周，最终{e:.3g}倍；翻倍用时',next((k+1 for k,r in enumerate(out) if r['资金倍数']>=2),None),'周；已写',fn)
