import pickle, statistics as st, collections
import backtest as B
ev,days,reg=pickle.load(open("ev_regime.pkl","rb"))
base=[e for e in ev if e["dd"]<-10 and e["ret20"]<-20]
K={}
def kl(sym):
    if sym not in K: K[sym]=B.kline_cached(sym,250)
    return K[sym]
def kdj(k,i):
    n=9;K_=D_=50
    Js=[]
    for j in range(max(0,i-60),i+1):
        w=k[max(0,j-n+1):j+1]; hh=max(x["h"] for x in w); ll=min(x["l"] for x in w)
        rsv=(k[j]["c"]-ll)/(hh-ll)*100 if hh>ll else 50
        K_=2/3*K_+rsv/3; D_=2/3*D_+K_/3; Js.append(3*K_-2*D_)
    return Js
for e in base:
    k=kl(e["sym"]); idx={x["d"]:n for n,x in enumerate(k)}; i=idx.get(e["d"])
    if i is None or i<61: e["ok"]=False; continue
    e["ok"]=True
    v=[x["v"] for x in k]
    e["vr560"]=sum(v[i-4:i+1])/5/(sum(v[i-59:i+1])/60)
    e["vrmin"]=min(v[i-2:i+1])/(sum(v[i-59:i+1])/60)
    J=kdj(k,i); e["J"]=J[-1]; e["Jmin5"]=min(J[-6:-1]); e["Jup"]=J[-1]>J[-2]
    e["lowdist"]=(k[i]["c"]/min(x["l"] for x in k[max(0,i-250):i+1])-1)*100
    e["hi60"]=(k[i]["c"]/max(x["h"] for x in k[i-59:i+1])-1)*100
    body=abs(k[i]["c"]-k[i]["o"]); e["low_sh"]=(min(k[i]["o"],k[i]["c"])-k[i]["l"])/(body+1e-9)
base=[e for e in base if e.get("ok")]
def rep(name,fn):
    v=[e for e in base if fn(e)]
    if len(v)<8: print(name,"n<8");return
    s=B.stats(v); r=B.rotation(v,lambda e:-e["ret20"])
    m=collections.defaultdict(list)
    for e in v: m[e["d"][:7]].append(e["ret"])
    mm=" ".join(f"{k[5:]}:{st.mean(x)*100:+.1f}({len(x)})" for k,x in sorted(m.items()))
    print(name,s,f"rot {r['trades']}/{r['nav']}/dd{r['max_dd']}","\n    ",mm)
rep("v2.3 base",lambda e:True)
rep("vr560<0.85",lambda e:e["vr560"]<0.85)
rep("vr560>=0.85",lambda e:e["vr560"]>=0.85)
rep("vr560<0.6",lambda e:e["vr560"]<0.6)
rep("vrmin<0.6",lambda e:e["vrmin"]<0.6)
rep("Jmin5<20",lambda e:e["Jmin5"]<20)
rep("Jmin5<0",lambda e:e["Jmin5"]<0)
rep("Jmin5<0 & Jup",lambda e:e["Jmin5"]<0 and e["Jup"])
rep("Jmin5>=20",lambda e:e["Jmin5"]>=20)
rep("hi60<-30",lambda e:e["hi60"]<-30)
rep("hi60>=-30",lambda e:e["hi60"]>=-30)
rep("lowdist<10",lambda e:e["lowdist"]<10)
rep("lowdist>=10",lambda e:e["lowdist"]>=10)
rep("low_sh>1",lambda e:e["low_sh"]>1)
rep("vr(当日量比)>=1.5",lambda e:e["vr"]>=1.5)
rep("vr<1.5",lambda e:e["vr"]<1.5)
