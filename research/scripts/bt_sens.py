import pickle, statistics as st, collections
import backtest as B
ev,days,reg=pickle.load(open("ev_regime.pkl","rb"))
def rep(name,fn):
    v=[e for e in ev if fn(e)]
    if len(v)<5: print(name,"n<5");return
    s=B.stats(v); nd=len(set(e["d"] for e in v))
    m=collections.defaultdict(list)
    for e in v: m[e["d"][:7]].append(e["ret"])
    mm=" ".join(f"{k[5:]}:{st.mean(x)*100:+.1f}({len(x)})" for k,x in sorted(m.items()))
    print(name,s,"days",nd,"\n    ",mm)
for th in (-6,-8,-10,-12,-15):
    rep(f"dd<{th} ret20<-20",lambda e,th=th:e["dd"]<th and e["ret20"]<-20)
# dd band
rep("-10>dd>=-6 ret20<-20",lambda e:-10<=e["dd"]<-6 and e["ret20"]<-20)
rep("-12>dd>=-15",lambda e:-15<=e["dd"]<-12 and e["ret20"]<-20)
# 市场当日止跌：m1>0 / m5>0
rep("dd<-10 ret20<-20 m1>0",lambda e:e["dd"]<-10 and e["ret20"]<-20 and e["m1"]>0)
rep("dd<-10 ret20<-20 m1<=0",lambda e:e["dd"]<-10 and e["ret20"]<-20 and e["m1"]<=0)
rep("dd<-10 ret20<-20 m5>0",lambda e:e["dd"]<-10 and e["ret20"]<-20 and e["m5"]>0)
rep("dd<-10 ret20<-20 m5<=0",lambda e:e["dd"]<-10 and e["ret20"]<-20 and e["m5"]<=0)
rep("dd<-10 ret20<-20 dn5>.6",lambda e:e["dd"]<-10 and e["ret20"]<-20 and e["dn5"]>0.6)
rep("dd<-10 ret20<-20 dn5<=.6",lambda e:e["dd"]<-10 and e["ret20"]<-20 and e["dn5"]<=0.6)
