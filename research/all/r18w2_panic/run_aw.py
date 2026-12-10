import numpy as np,sys,json
from strats import *
def fmt(name,R_):
    f=np.array([r['final'] for r in R_]);dd=np.array([r['mdd'] for r in R_])
    return f"{name:56s} 终值中位{np.median(f):.2f} p10 {np.quantile(f,.1):.2f} 年化{np.median([r['ann'] for r in R_])*100:+.1f}% 回撤中位{np.median(dd)*100:.0f}% 21-23 {np.median([r['h1'] for r in R_]):.2f}(p10 {np.quantile([r['h1'] for r in R_],.1):.2f}) 24-26 {np.median([r['h2'] for r in R_]):.2f}(p10 {np.quantile([r['h2'] for r in R_],.1):.2f}) | "+' '.join(f"{y[2:]}:{np.median([r['yr'][y] for r in R_])*100:+.0f}" for y in R_[0]['yr'])
# cfg: normal,amt,th,kind,H,sel,switch,slots,cost
out={}
for cfg in sys.argv[1].split(';'):
    parts=cfg.split(',');nm,amt,th,kind,H,sel,sw,sl,cost=parts[:9];lag=int(parts[9]) if len(parts)>9 else 0
    amt=None if amt=='-' else amt;nm=None if nm=='-' else nm
    P=None if th=='-' else dict(th=int(th),kind=kind,H=int(H),entry='open',sel=sel,switch=sw=='1',lag=lag)
    seeds=int(sys.argv[2]) if (nm or sel=='rand') else 1
    R_=[stats(simulate(Strat(nm,amt=amt,panic=P),int(sl),float(cost),sd)[0]) for sd in range(seeds)]
    out[cfg]=R_
    print(fmt(cfg,R_),flush=True)
json.dump(out,open('aw_'+str(abs(hash(sys.argv[1]))%10**8)+'.json','w'))
