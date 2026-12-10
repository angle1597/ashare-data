import sys, json, statistics
sys.path.insert(0,'.')
from backtest import *
def wy(k,i):
    if i < 45: return {}
    box=k[i-35:i-5]; bh=max(y["h"] for y in box); bl=min(y["l"] for y in box)
    width=(bh/bl-1)*100
    c=k[i]["c"]
    sos = width<30 and c>bh
    rec=k[i-10:i]
    spring = any(y["l"]<bl*0.99 and y["c"]>bl for y in rec) and c>bl*1.03
    v1=statistics.mean(y["v"] for y in box[:15]); v2=statistics.mean(y["v"] for y in box[15:])
    dry = v2 < v1*0.8
    return {"width":width,"sos":sos,"spring":spring,"dry":dry}
RULES2={
 "base":lambda f:f["base_ok"],
 "v2+smart>0 (基线)":lambda f:f["base_ok"] and f["score"]>=70 and f["smart"]>0,
 "SOS:box<30%突破":lambda f:f["base_ok"] and f["sos"],
 "SOS+vr>=1.5":lambda f:f["base_ok"] and f["sos"] and f["vr"]>=1.5,
 "SOS+dry":lambda f:f["base_ok"] and f["sos"] and f["dry"],
 "SOS+smart>0":lambda f:f["base_ok"] and f["sos"] and f["smart"]>0,
 "SOS+dry+smart>0":lambda f:f["base_ok"] and f["sos"] and f["dry"] and f["smart"]>0,
 "spring":lambda f:f["base_ok"] and f["spring"],
 "spring+vr>=1.5":lambda f:f["base_ok"] and f["spring"] and f["vr"]>=1.5,
 "spring+smart>0":lambda f:f["base_ok"] and f["spring"] and f["smart"]>0,
 "box<20%突破+smart>0":lambda f:f["base_ok"] and f["sos"] and f["width"]<20 and f["smart"]>0,
}
n=int(sys.argv[1]) if len(sys.argv)>1 else 400
u=universe(n)
with ThreadPoolExecutor(8) as ex: ks=list(ex.map(lambda s:kline_cached(s["symbol"],250),u))
ev={r:[] for r in RULES2}
for s,k in zip(u,ks):
    if len(k)<80: continue
    for i in range(60,len(k)-6):
        f=features(k,i,s["code"])
        if not f or not f["base_ok"]: continue
        f.update(wy(k,i))
        o=outcome(k,i,f["lim"])
        if not o: continue
        for r,fn in RULES2.items():
            if fn(f): ev[r].append({**o,**f,"d":k[i]["d"],"exit_d":k[i+5]["d"]})
for r,v in ev.items():
    st=stats(v); ro=rotation(v,lambda e:(e["score"],e["smart"])) if v else None
    print(r,st,ro)
