import json,os,backtest as B
from concurrent.futures import ThreadPoolExecutor
os.environ['OFFSET']='0'
u=[s for s in B.universe(6000) if s['code'][:3] in ('600','601','603','605','000','001','002','003')][:1500]
def f(s):
    k=B.kline_cached(s['symbol'],900,max_age=10**9)
    return s['symbol'],len(k)
with ThreadPoolExecutor(12) as ex: r=list(ex.map(f,u))
json.dump([s for s in u],open('cache/long_universe.json','w'),ensure_ascii=False)
print(len(u),sum(1 for _,n in r if n>600), r[:3])
