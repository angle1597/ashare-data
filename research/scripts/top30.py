import numpy as np
d=np.load('cache/full.npz',allow_pickle=True);O,C=d['O'],d['C'];days=[str(x) for x in d['days']];syms=[s[-6:] for s in d['syms']]
main=np.array([s[:2] in('60','00') for s in syms]);T=len(C)
eq=np.nanmean(C[1:]/C[:-1]-1,1)
with np.errstate(all='ignore'):
  for look in (10,20):
    rl=C/np.roll(C,look,0)-1
    for hold in (10,20):
        rs=[];ex=[];dbl=0;win=0;yrs={}
        for t in range(260,T-hold-1,5):
            x=np.where(main&np.isfinite(rl[t]),rl[t],-9);top=np.argsort(-x)[:30]
            r=C[t+1+hold,top]/O[t+1,top]-1-0.003;r=r[np.isfinite(r)]
            m=np.prod(1+eq[t+1:t+1+hold])-1
            mx=np.nanmax(C[t+1:t+2+hold,top]/O[t+1,top],axis=0)-1
            rs+=list(r);ex+=list(r-m);dbl+=(np.nanmax(mx)>=1)
            yrs.setdefault(days[t][:4],[]).extend(list(r))
        n=len(range(260,T-hold-1,5))
        print(f"前{look}日涨幅前30，次日买持{hold}日：胜{np.mean(np.array(rs)>0):.0%} 每笔{np.mean(rs):+.2%} 超额{np.mean(ex):+.2%} | 期内有翻倍股的批次 {dbl}/{n}",{y:f"{np.mean(np.array(v)>0):.0%}/{np.mean(v):+.1%}" for y,v in yrs.items()})
  # 20日翻倍股：起涨前是否在前30
  r20=C/np.roll(C,20,0)-1;hits=0;tot=0
  for t in range(280,T-20,5):
      fut=np.where(main,C[t+20]/C[t]-1,np.nan);ids=np.where(fut>=1)[0]
      x=np.where(main&np.isfinite(r20[t]),r20[t],-9);top=set(np.argsort(-x)[:30])
      tot+=len(ids);hits+=sum(i in top for i in ids)
  print('未来20日翻倍的主板股',tot,'只次，其中起点时已在前20日涨幅前30的',hits)
