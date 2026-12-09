import json,os,urllib.request,time
from concurrent.futures import ThreadPoolExecutor
import sys
U=json.load(open(sys.argv[1] if len(sys.argv)>1 and sys.argv[1].endswith('.json') else 'cache/long_universe.json'))
def g(sym,a,b):
    for t in range(3):
        try:
            u=f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={sym},day,{a},{b},640,qfq"
            d=json.loads(urllib.request.urlopen(u,timeout=15).read())['data'][sym]
            return d.get('qfqday') or d.get('day') or []
        except Exception: time.sleep(1)
    return []
def f(s):
    sym=s['symbol'];fn=f"cache/q_{sym}.json"
    if os.path.exists(fn): return
    m={}
    for a,b in [('2023-01-01','2024-07-31'),('2024-06-01','2026-12-31')]:
        for x in g(sym,a,b): m[x[0]]={"d":x[0],"o":float(x[1]),"c":float(x[2]),"h":float(x[3]),"l":float(x[4]),"v":float(x[5])}
    json.dump([m[d] for d in sorted(m)],open(fn,'w'))
with ThreadPoolExecutor(16) as ex: list(ex.map(f,U))
print("done",sum(os.path.exists(f"cache/q_{s['symbol']}.json") for s in U))
