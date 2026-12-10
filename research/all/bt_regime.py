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
# 市场状态下游：各 regime 后所有 base 信号表现
R={
 "base":lambda f:True,
 "v2.2":lambda f:f["score"]>=70 and f["smart"]>0,
 "v2.2 & m20<-5":lambda f:f["score"]>=70 and f["smart"]>0 and f["m20"]<-5,
 "v2.2 & m20>=-5":lambda f:f["score"]>=70 and f["smart"]>0 and f["m20"]>=-5,
 "v2.2 & dd<-10":lambda f:f["score"]>=70 and f["smart"]>0 and f["dd"]<-10,
 "v2.2 & dd>=-10":lambda f:f["score"]>=70 and f["smart"]>0 and f["dd"]>=-10,
 "rev15":lambda f:f["ret20"]<-15,
 "rev15 & dd<-10":lambda f:f["ret20"]<-15 and f["dd"]<-10,
 "rev15 & dd>=-10":lambda f:f["ret20"]<-15 and f["dd"]>=-10,
 "rev15 & m20<-8":lambda f:f["ret20"]<-15 and f["m20"]<-8,
 "rev15 & m20>=-8":lambda f:f["ret20"]<-15 and f["m20"]>=-8,
 "rev15 & dn5>0.6":lambda f:f["ret20"]<-15 and f["dn5"]>0.6,
 "rev15 & dn5<=0.6":lambda f:f["ret20"]<-15 and f["dn5"]<=0.6,
 "rev15 & m1>1(市场当日反弹)":lambda f:f["ret20"]<-15 and f["m1"]>1,
 "rev15 & m1<=1":lambda f:f["ret20"]<-15 and f["m1"]<=1,
 "all & m5<-5":lambda f:f["m5"]<-5,
 "all & m5>=-5":lambda f:f["m5"]>=-5,
 "all & m5<-5 & ret20<-10":lambda f:f["m5"]<-5 and f["ret20"]<-10,
 "all & dd<-10 & ret20<-10 & pct>=3":lambda f:f["dd"]<-10 and f["ret20"]<-10 and f["pct"]>=3,
}
for name,fn in R.items():
    v=[e for e in ev if fn(e)]
    if len(v)<5: print(name,"n<5"); continue
    s=B.stats(v)
    m=collections.defaultdict(list)
    for e in v: m[e["d"][:7]].append(e["ret"])
    mm=" ".join(f"{k[5:]}:{st.mean(x)*100:+.1f}({len(x)})" for k,x in sorted(m.items()))
    r=B.rotation(v,lambda e:-e["ret20"] if e["ret20"]<0 else e["score"])
    print(name,s,"\n   ",mm,"\n    rot",r["trades"],r["nav"],r["max_dd"])
# 市场层面：regime 状态本身
print("最近20日 regime:")
for d in days[-8:]: print(d,{k:round(v,2) for k,v in reg[d].items()})
