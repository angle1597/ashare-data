import numpy as np,json,sys
from strats import *
out={}
seeds=range(int(sys.argv[2]) if len(sys.argv)>2 else 30)
for cfg in sys.argv[1].split(','):
    amt,slots=cfg.split(':');slots=int(slots);amt=None if amt=='all' else amt
    for cost in (0.0025,0.005):
        R_=[stats(simulate(Strat('slow',amt=amt),slots,cost,seed)[0]) for seed in seeds]
        f=np.array([r['final'] for r in R_]);an=np.array([r['ann'] for r in R_]);dd=np.array([r['mdd'] for r in R_])
        h1=np.array([r['h1'] for r in R_]);h2=np.array([r['h2'] for r in R_])
        yr={y:float(np.median([r['yr'][y] for r in R_])) for y in R_[0]['yr']}
        out[f'{amt}|{slots}|{cost}']=dict(fmed=float(np.median(f)),f10=float(np.quantile(f,.1)),f90=float(np.quantile(f,.9)),ann=float(np.median(an)),mdd=float(np.median(dd)),mdd10=float(np.quantile(dd,.1)),h1=float(np.median(h1)),h2=float(np.median(h2)),h1p10=float(np.quantile(h1,.1)),h2p10=float(np.quantile(h2,.1)),yr=yr)
        o=out[f'{amt}|{slots}|{cost}']
        print(f"稳涨 成交额{amt} {slots}只 费{cost*100:.2f}%: 终值中位{o['fmed']:.2f} p10 {o['f10']:.2f} p90 {o['f90']:.2f} 年化{o['ann']*100:+.1f}% 回撤中位{o['mdd']*100:.0f}% (p10 {o['mdd10']*100:.0f}%) 21-23 {o['h1']:.2f}(p10 {o['h1p10']:.2f}) 24-26 {o['h2']:.2f}(p10 {o['h2p10']:.2f}) | "+' '.join(f"{k[2:]}:{v*100:+.0f}" for k,v in yr.items()),flush=True)
json.dump(out,open(f'slow_{sys.argv[1].replace(":","_").replace(",","-")}.json','w'))
