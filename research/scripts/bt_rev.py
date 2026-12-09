import json, statistics as st, collections
from concurrent.futures import ThreadPoolExecutor
import backtest as B
u = B.universe(800) if False else None
import os
os.environ['OFFSET']='0'; u1=B.universe(400); os.environ['OFFSET']='400'; u2=B.universe(400)
U=u1+u2
with ThreadPoolExecutor(8) as ex: ks=list(ex.map(lambda s:B.kline_cached(s["symbol"],250),U))
ev=[]
for s,k in zip(U,ks):
    if len(k)<80: continue
    for i in range(60,len(k)-6):
        f=B.features(k,i,s["code"])
        if not f or not f["base_ok"]: continue
        o=B.outcome(k,i,f["lim"])
        if not o: continue
        ev.append({**o,**f,"d":k[i]["d"],"exit_d":k[i+5]["d"],"sym":s["symbol"]})
print(len(ev))
R={
 "base":lambda f:True,
 "v2.2":lambda f:f["score"]>=70 and f["smart"]>0,
 "rev15":lambda f:f["ret20"]<-15,
 "rev15+smart>0":lambda f:f["ret20"]<-15 and f["smart"]>0,
 "rev15+score>=60":lambda f:f["ret20"]<-15 and f["score"]>=60,
 "rev15+atr<=5":lambda f:f["ret20"]<-15 and f["atrp"]<=5,
 "rev15+pos<0.3":lambda f:f["ret20"]<-15 and f["pos"]<0.3,
 "rev20":lambda f:f["ret20"]<-20,
 "rev10":lambda f:f["ret20"]<-10,
 "rev15+vr>=1.5":lambda f:f["ret20"]<-15 and f["vr"]>=1.5,
 "rev15+pct>=4":lambda f:f["ret20"]<-15 and f["pct"]>=4,
}
for name,fn in R.items():
    v=[e for e in ev if fn(e)]
    if not v: continue
    s=B.stats(v)
    # month breakdown
    m=collections.defaultdict(list)
    for e in v: m[e["d"][:7]].append(e["ret"])
    mm=" ".join(f"{k[5:]}:{st.mean(x)*100:+.1f}({len(x)})" for k,x in sorted(m.items()))
    keys={"byscore":lambda e:(e["score"],e["smart"]),"byvr":lambda e:e["vr"],"bydeep":lambda e:-e["ret20"],"bysmart":lambda e:e["smart"]}
    rots={k:B.rotation(v,f) for k,f in keys.items()}
    print(name,s,"\n  ",mm,"\n  ",{k:(r["trades"],r["nav"],r["max_dd"]) for k,r in rots.items()})
