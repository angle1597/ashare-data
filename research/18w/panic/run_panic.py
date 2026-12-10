import numpy as np,sys,json
from strats import *
def fmt(name,R_):
    f=np.array([r['final'] for r in R_]);dd=np.array([r['mdd'] for r in R_])
    return f"{name:44s} 终值中位{np.median(f):.2f} p10 {np.quantile(f,.1):.2f} 年化{np.median([r['ann'] for r in R_])*100:+.1f}% 回撤{np.median(dd)*100:.0f}% 21-23 {np.median([r['h1'] for r in R_]):.2f} 24-26 {np.median([r['h2'] for r in R_]):.2f} | "+' '.join(f"{y[2:]}:{np.median([r['yr'][y] for r in R_])*100:+.0f}" for y in R_[0]['yr'])
mode=sys.argv[1]
if mode=='rank':
    for th in (30,50,80):
      for kind in ('r20','r20vr'):
        for H in (5,10,20):
          for sl in (1,2,3,5):
            for entry in ('open','close'):
              P=dict(th=th,kind=kind,H=H,entry=entry,sel='rank')
              R_=[stats(simulate(Strat(None,panic=P),sl,0.005)[0])]
              print(fmt(f'仅恐慌 阈{th} {kind} 持{H} {sl}只 {entry} 排序 0.5%',R_),flush=True)
elif mode=='rand':
    for th in (30,50,80):
      for H in (5,10,20):
        for sl in (2,5):
            P=dict(th=th,kind='r20',H=H,entry='open',sel='rand')
            R_=[stats(simulate(Strat(None,panic=P),sl,0.005,sd)[0]) for sd in range(30)]
            print(fmt(f'仅恐慌 阈{th} 20日跌幅前10%随机 持{H} {sl}只 open 0.5%',R_),flush=True)
