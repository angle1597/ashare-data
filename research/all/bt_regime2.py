import json, statistics as st, collections, os
from concurrent.futures import ThreadPoolExecutor
import backtest as B
os.environ['OFFSET']='0'; u1=B.universe(400); os.environ['OFFSET']='400'; u2=B.universe(400)
U=u1+u2
with ThreadPoolExecutor(8) as ex: ks=list(ex.map(lambda s:B.kline_cached(s["symbol"],250),U))
# 等权市场指数 + 宽度
dr=collections.defaultdict(list)
for k in ks:
    for j in range(1,len(k)): dr[k[j]["d"]].append(k[j]["c"]/k[j-1]["c"]-1)
days=sorted(d for d in dr if len(dr[d])>500)
mr={d:st.mean(dr[d]) for d in days}
dn={d:sum(x<0 for x in dr[d])/len(dr[d]) for d in days}
idx={}; nav=1
for d in days: nav*=1+mr[d]; idx[d]=nav
reg={}
for i,d in enumerate(days):
    if i<20: continue
    reg[d]={"m1":mr[d]*100,"m5":(idx[d]/idx[days[i-5]]-1)*100,"m20":(idx[d]/idx[days[i-20]]-1)*100,
            "dn5":st.mean(dn[days[j]] for j in range(i-4,i+1)),"dn1":dn[d],
            "dd":(idx[d]/max(idx[days[j]] for j in range(max(0,i-60),i+1))-1)*100}
ev=[]
for s,k in zip(U,ks):
    if len(k)<80: continue
    for i in range(60,len(k)-6):
        f=B.features(k,i,s["code"])
        if not f or not f["base_ok"]: continue
        o=B.outcome(k,i,f["lim"])
        if not o or k[i]["d"] not in reg: continue
        ev.append({**o,**f,**reg[k[i]["d"]],"d":k[i]["d"],"exit_d":k[i+5]["d"],"sym":s["symbol"]})
print(len(ev), "days",len(reg))

import pickle; pickle.dump((ev,days,reg),open("ev_regime.pkl","wb"))
def rep(name,fn,keys=None):
    v=[e for e in ev if fn(e)]
    if len(v)<5: print(name,"n<5");return
    s=B.stats(v)
    m=collections.defaultdict(list)
    for e in v: m[e["d"][:7]].append(e["ret"])
    mm=" ".join(f"{k[5:]}:{st.mean(x)*100:+.1f}({len(x)})" for k,x in sorted(m.items()))
    ndays=len(set(e["d"] for e in v))
    out=[]
    for kn,kf in (keys or {"deep":lambda e:-e["ret20"],"pct":lambda e:e["pct"],"vr":lambda e:e["vr"],"smart":lambda e:e["smart"],"pos":lambda e:-e["pos"]}).items():
        r=B.rotation(v,kf); out.append(f"{kn}:{r['trades']}笔/nav{r['nav']}/dd{r['max_dd']}")
    print(name,s,"days",ndays,"\n   ",mm,"\n   ","  ".join(out))
G=lambda e:e["dd"]<-10
rep("rev15&dd<-10",lambda e:G(e) and e["ret20"]<-15)
rep("rev15&dd<-10&pct>=3",lambda e:G(e) and e["ret20"]<-15 and e["pct"]>=3)
rep("rev15&dd<-10&pct>=4",lambda e:G(e) and e["ret20"]<-15 and e["pct"]>=4)
rep("rev15&dd<-10&m1>1",lambda e:G(e) and e["ret20"]<-15 and e["m1"]>1)
rep("rev15&dd<-10&m1>1&pct>=3",lambda e:G(e) and e["ret20"]<-15 and e["m1"]>1 and e["pct"]>=3)
rep("rev15&dd<-10&atr<=5",lambda e:G(e) and e["ret20"]<-15 and e["atrp"]<=5)
rep("rev15&dd<-10&smart>0",lambda e:G(e) and e["ret20"]<-15 and e["smart"]>0)
rep("rev20&dd<-10",lambda e:G(e) and e["ret20"]<-20)
rep("rev10&dd<-10&pct>=3",lambda e:G(e) and e["ret20"]<-10 and e["pct"]>=3)
rep("dd<-15 rev15",lambda e:e["dd"]<-15 and e["ret20"]<-15)
rep("dd<-15 any base",lambda e:e["dd"]<-15)
rep("dd<-10 any base",lambda e:G(e))
rep("dd<-10 ret20>=-15",lambda e:G(e) and e["ret20"]>=-15)
# 分段: 前半/后半
dl=sorted(set(e["d"] for e in ev)); mid=dl[len(dl)//2]
rep("rev15&dd<-10 前半",lambda e:G(e) and e["ret20"]<-15 and e["d"]<mid)
rep("rev15&dd<-10 后半",lambda e:G(e) and e["ret20"]<-15 and e["d"]>=mid)
# 市场dd<-10 的天数与分段
dd_days=[d for d in days if d in reg and reg[d]["dd"]<-10]
print("dd<-10 days",len(dd_days),"of",len(reg)); 
import itertools
print([d for d in dd_days][:3],[d for d in dd_days][-3:])
