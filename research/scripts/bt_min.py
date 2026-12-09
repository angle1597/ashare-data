import json, statistics as st, os, collections
from concurrent.futures import ThreadPoolExecutor
import backtest as B
os.environ['OFFSET']='0'; u1=B.universe(400); os.environ['OFFSET']='400'; u2=B.universe(400)
U=u1+u2
with ThreadPoolExecutor(8) as ex: ks=list(ex.map(lambda s:B.kline_cached(s["symbol"],250),U))
ev=[]
for s,k in zip(U,ks):
    if len(k)<130: continue
    for i in range(125,len(k)-6):
        f=B.features(k,i,s["code"])
        if not f: continue
        c=[x["c"] for x in k[:i+1]]
        ma50=st.mean(c[-50:]); ma50p=st.mean(c[-60:-10]); ma120=st.mean(c[-120:])
        hi120=max(x["h"] for x in k[i-119:i+1]); lo120=min(x["l"] for x in k[i-119:i+1])
        hi10=max(c[-10:])
        f.update(tt=(c[-1]>ma50>ma120 and ma50>ma50p and c[-1]>=0.75*hi120 and c[-1]>=1.3*lo120),
                 dd10=(c[-1]/hi10-1)*100, above20=c[-1]>f["ma10"]*0+st.mean(c[-20:]), dist_hi=(c[-1]/hi120-1)*100)
        x=k[i]
        f["ok_any"]=(f["pct"]<f["lim"]-0.5 and x["h"]!=x["l"] and x["v"]*x["c"]/1e8>=2)
        if not f["ok_any"]: continue
        o=B.outcome(k,i,f["lim"])
        if not o: continue
        ev.append({**o,**f,"d":k[i]["d"],"exit_d":k[i+5]["d"],"sym":s["symbol"]})
print(len(ev))
R={
 "v2.2 baseline":lambda f:f["base_ok"] and f["score"]>=70 and f["smart"]>0,
 "ok_any(all)":lambda f:True,
 "TT":lambda f:f["tt"],
 "TT+pullback(dd10<=-5)+pct>0":lambda f:f["tt"] and f["dd10"]<=-5 and f["pct"]>0,
 "TT+pullback+pct>=2":lambda f:f["tt"] and f["dd10"]<=-5 and f["pct"]>=2,
 "TT+dd10<=-8+pct>=2":lambda f:f["tt"] and f["dd10"]<=-8 and f["pct"]>=2,
 "TT+base_ok+score>=70":lambda f:f["tt"] and f["base_ok"] and f["score"]>=70,
 "TT+base_ok+dist_hi>-5":lambda f:f["tt"] and f["base_ok"] and f["dist_hi"]>-5,
 "TT+pullback+vr<1":lambda f:f["tt"] and f["dd10"]<=-5 and f["pct"]>0 and f["vr"]<1,
}
def run(sel):
    out={}
    for r,fn in R.items():
        v=[e for e in sel if fn(e)]
        out[r]={**B.stats(v),"rot":B.rotation(v,lambda e:(e["dd10"]*-1 if "pull" in r else e["score"],e["smart"])) if v else None}
    return out
for name,sel in [("all",ev),("s1",[e for e in ev if e["sym"] in {s["symbol"] for s in u1}]),("s2",[e for e in ev if e["sym"] in {s["symbol"] for s in u2}])]:
    print("==",name)
    for r,o in run(sel).items(): print(r,o)
# monthly for pullback rule
v=[e for e in ev if R["TT+pullback+pct>=2"](e)]
m=collections.defaultdict(list)
for e in v: m[e["d"][:7]].append(e["ret"])
print({k:(len(x),round(st.mean(x)*100,2)) for k,x in sorted(m.items())})
