import numpy as np,pickle
d=np.load('cache/full5.npz',allow_pickle=True);C=d['C'].astype(float)
syms=[str(s) for s in d['syms']];days=[str(x)[:10] for x in d['days']];T,N=C.shape
main=np.array([s[-6:][:3] in('600','601','603','605','000','001','002','003') for s in syms])
fl=pickle.load(open('cache/float.pkl','rb'));FL=np.array([fl.get(s[-6:],np.nan) for s in syms])
R=np.vstack([np.full((1,N),np.nan),C[1:]/C[:-1]-1]);LU=R>0.095
for F in (20,60):
 out={}
 for t in range(130,T-F-2,5):
  fr=C[t+1+F]/C[t+1]-1
  ok=main&np.isfinite(C[t-60])&np.isfinite(fr)&(C[t]>=3)&~LU[t]
  idx=np.where(ok)[0];base=np.mean(fr[idx]);g=C[t,idx]/C[t-60,idx]-1
  nlu=LU[t-59:t+1,idx].sum(0);mx=np.nanmax(R[t-59:t+1,idx],0);cap=FL[idx]*C[t,idx];big=cap>np.nanmedian(cap)
  for k,m in {'60日涨≥30% 无涨停 单日最大<7%':(g>=0.3)&(nlu==0)&(mx<0.07),
              '  其中大市值一半':(g>=0.3)&(nlu==0)&(mx<0.07)&big,
              '  其中小市值一半':(g>=0.3)&(nlu==0)&(mx<0.07)&~big,
              '60日涨≥30% 涨停≥3次':(g>=0.3)&(nlu>=3)}.items():
    for i in np.where(m)[0]: out.setdefault(k,[]).append((fr[idx[i]]-base,fr[idx[i]],days[t][:4]))
 print(f'== 之后{F}日（每5日抽样，次日收盘买，未扣成本）')
 for k,v in out.items():
  ex=np.array([a for a,_,_ in v]);ab=np.array([b for _,b,_ in v]);yr=np.array([y for *_,y in v])
  print(f"{k:22s} 笔{len(ex)} 超额均{ex.mean()*100:+.1f}% 超额中位{np.median(ex)*100:+.1f}% 绝对中位{np.median(ab)*100:+.1f}% 跑赢率{np.mean(ex>0)*100:.0f}% |"," ".join(f"{y[2:]}:{ex[yr==y].mean()*100:+.1f}({(yr==y).sum()})" for y in sorted(set(yr))))
