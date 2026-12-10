import sys, json, statistics
from concurrent.futures import ThreadPoolExecutor
from backtest import *
n=int(sys.argv[1]) if len(sys.argv)>1 else 400
u=universe(n)
with ThreadPoolExecutor(8) as ex: ks=list(ex.map(lambda s: kline_cached(s["symbol"],250),u))
# daily breadth
from collections import defaultdict
up=defaultdict(list); lu=defaultdict(int); tot=defaultdict(int)
for s,k in zip(u,ks):
    if len(k)<80: continue
    lim=limit_pct(s["code"])
    for i in range(1,len(k)):
        p=(k[i]["c"]/k[i-1]["c"]-1)*100
        up[k[i]["d"]].append(p); tot[k[i]["d"]]+=1
        if p>=lim-0.3: lu[k[i]["d"]]+=1
days=sorted(up)
br={d:{"mean":statistics.mean(up[d]),"upr":sum(x>0 for x in up[d])/len(up[d]),"lu":lu[d]/tot[d]*100} for d in days}
# eq index & MA20
idx=[];nav=1
for d in days:
    nav*=1+br[d]["mean"]/100; idx.append(nav)
ma20={d:(statistics.mean(idx[max(0,j-19):j+1]) if j>=19 else None) for j,d in enumerate(days)}
ixv={d:idx[j] for j,d in enumerate(days)}
# prev-5d index return (rebound regime)
r5={d:(idx[j]/idx[j-5]-1)*100 if j>=5 else None for j,d in enumerate(days)}
ev=[]
for s,k in zip(u,ks):
    if len(k)<80: continue
    for i in range(60,len(k)-6):
        f=features(k,i,s["code"])
        if not f or not f["base_ok"] or f["score"]<70 or f["smart"]<=0: continue
        o=outcome(k,i,f["lim"])
        if not o: continue
        d=k[i]["d"]; ev.append({**o,**f,"d":d,"exit_d":k[i+5]["d"],"sym":s["symbol"],"br":br[d],"above":ixv[d]>(ma20[d] or 0),"r5":r5[d]})
print("signals",len(ev))
def rep(name,fn):
    v=[e for e in ev if fn(e)]
    print(name, {**stats(v),"rot":rotation(v,lambda e:(e["score"],e["smart"])) if v else None})
rep("all",lambda e:True)
rep("idx>MA20",lambda e:e["above"])
rep("idx<=MA20",lambda e:not e["above"])
rep("lu%>=1",lambda e:e["br"]["lu"]>=1)
rep("lu%<1",lambda e:e["br"]["lu"]<1)
rep("lu%>=2",lambda e:e["br"]["lu"]>=2)
rep("upr>0.5",lambda e:e["br"]["upr"]>0.5)
rep("upr<=0.5",lambda e:e["br"]["upr"]<=0.5)
rep("idx r5<-2 (after drop)",lambda e:e["r5"] is not None and e["r5"]<-2)
rep("idx r5>=2",lambda e:e["r5"] is not None and e["r5"]>=2)
rep("mean>=1",lambda e:e["br"]["mean"]>=1)
rep("mean<1",lambda e:e["br"]["mean"]<1)
