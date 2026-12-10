import json, os, statistics, sys
import backtest as B
from concurrent.futures import ThreadPoolExecutor
ev=[]
for off in (0,400):
    os.environ['OFFSET']=str(off)
    u=B.universe(400)
    with ThreadPoolExecutor(8) as ex: ks=list(ex.map(lambda s:B.kline_cached(s["symbol"],250),u))
    for s,k in zip(u,ks):
        if len(k)<80: continue
        for i in range(60,len(k)-6):
            f=B.features(k,i,s["code"])
            if not f or not f["base_ok"] or not f["ret20"]<-15: continue
            o=B.outcome(k,i,f["lim"])
            if not o: continue
            ev.append({**o,**f,"d":k[i]["d"],"exit_d":k[i+5]["d"],"sym":s["symbol"]})
print(len(ev), B.stats(ev))
keys={"score,smart":lambda e:(e["score"],e["smart"]),"-ret20":lambda e:-e["ret20"],"vr":lambda e:e["vr"],"smart":lambda e:e["smart"],"pct":lambda e:e["pct"],
 "-pos":lambda e:-e["pos"],"amt20":lambda e:e["amt20"],"-atr":lambda e:-e["atrp"],"vr*pct":lambda e:e["vr"]*e["pct"], "sym":lambda e:e["sym"]}
for n,kf in keys.items(): print(n,B.rotation(ev,kf))
for name,fn in {"smart>0":lambda e:e["smart"]>0,"vr>=1.5":lambda e:e["vr"]>=1.5,"upper<1":lambda e:e["upper"]<1,"pct>=3":lambda e:e["pct"]>=3,"mom5>-5":lambda e:e["mom5"]>-5}.items():
    sub=[e for e in ev if fn(e)]
    print(name,B.stats(sub), B.rotation(sub,lambda e:(e["vr"])) if sub else "")
from collections import defaultdict
m=defaultdict(list)
for e in ev: m[e["d"][:7]].append(e["ret"])
print({k:(len(v),round(statistics.mean(v)*100,2),round(sum(x>0 for x in v)/len(v)*100)) for k,v in sorted(m.items())})
