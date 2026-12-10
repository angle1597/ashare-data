# 稳涨：对照组、ST过滤作用、参数±一档
import numpy as np,sys
import strats
from strats import *
def rep(name,mk,slots,seeds=30):
    for cost in (0.005,):
        R_=[stats(simulate(mk(),slots,cost,sd)[0]) for sd in range(seeds)]
        f=np.array([r['final'] for r in R_]);dd=np.array([r['mdd'] for r in R_])
        print(f"{name:34s} {slots:2d}只 费0.5%: 终值中位{np.median(f):.2f} p10 {np.quantile(f,.1):.2f} 年化{np.median([r['ann'] for r in R_])*100:+.1f}% 回撤中位{np.median(dd)*100:.0f}% 21-23 {np.median([r['h1'] for r in R_]):.2f} 24-26 {np.median([r['h2'] for r in R_]):.2f} | "+' '.join(f"{y[2:]}:{np.median([r['yr'][y] for r in R_])*100:+.0f}" for y in R_[0]['yr']),flush=True)
part=sys.argv[1]
if part=='a':
    for sl in (3,10):
        rep('对照:成交额低1/3随机(无稳涨条件)',lambda:Strat('ctrl'),sl)
        rep('稳涨低成交额·不做ST/低价过滤',lambda:Strat('slowraw'),sl)
else:
    base=strats.SIG.copy()
    for g,mxv in ((0.25,0.07),(0.35,0.07),(0.3,0.06),(0.3,0.08)):
        strats.SIG=make_sig(g,mxv)
        for sl in (3,10):
            rep(f'稳涨低成交额 g60>={g} 单日<{mxv}',lambda:Strat('slow',amt='low'),sl)
    strats.SIG=base
