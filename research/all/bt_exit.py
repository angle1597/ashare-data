import pickle, statistics as st, json, os
import backtest as B
ev,days,reg=pickle.load(open("ev_regime.pkl","rb"))
sel=[e for e in ev if e["dd"]<-10 and e["ret20"]<-20]
print("events",len(sel),"days",len({e['d'] for e in sel}))
K={}
def kl(s):
    if s not in K: K[s]=B.kline_cached(s,250)
    return K[s]
def sim(e,hold,stop,tp,trail=None):
    k=kl(e["sym"]); idx={x["d"]:i for i,x in enumerate(k)}
    i=idx.get(e["d"]); 
    if i is None or i+hold>=len(k): return None
    b=k[i+1]["o"]; peak=b; 
    for j in range(1,hold+1):
        y=k[i+j]
        if j>1 or True:
            # T+1: day j=0 is buy day; j index here starts at buy day=1 -> sellable from j>=2
            pass
        seg=k[i+j]
        if j>=2:
            if stop is not None and seg["l"]/b-1<=stop: return min(stop,seg["o"]/b-1)
        if tp is not None and seg["h"]/b-1>=tp and j>=2: return max(tp,seg["o"]/b-1) if seg["o"]/b-1>=tp else tp
        if trail and j>=2 and peak/b-1>=trail[0] and seg["l"]<=peak*(1-trail[1]): return peak*(1-trail[1])/b-1
        peak=max(peak,seg["h"])
    return k[i+hold]["c"]/b-1
def rep(name,**kw):
    r=[x for x in (sim(e,**kw) for e in sel) if x is not None]
    # single-ticker rotation by score? just stats
    print(f"{name:34s} n={len(r)} avg={st.mean(r)*100:+.2f}% med={st.median(r)*100:+.2f}% win={sum(x>0 for x in r)/len(r)*100:.1f}% worst={min(r)*100:.1f}%")
for hold in (3,5,8,10):
    for stop in (None,-0.05,-0.07,-0.10):
        rep(f"hold{hold} stop{stop}",hold=hold,stop=stop,tp=None)
rep("hold5 stop-7 tp+20",hold=5,stop=-0.07,tp=0.20)
rep("hold5 stop-7 tp+12",hold=5,stop=-0.07,tp=0.12)
rep("hold10 stop-7 tp+20",hold=10,stop=-0.07,tp=0.20)
rep("hold10 stop-7 trail+8/-5",hold=10,stop=-0.07,tp=None,trail=(0.08,0.05))
rep("hold10 stop-7 trail+10/-6",hold=10,stop=-0.07,tp=None,trail=(0.10,0.06))
rep("hold8 stop-7 trail+8/-5",hold=8,stop=-0.07,tp=None,trail=(0.08,0.05))
print("--- day5 -> day10 continuation (no stop), by day-5 return bucket")
import collections
bk=collections.defaultdict(list)
for e in sel:
    k=kl(e["sym"]); idx={x["d"]:i for i,x in enumerate(k)}; i=idx.get(e["d"])
    if i is None or i+10>=len(k): continue
    b=k[i+1]["o"]; r5=k[i+5]["c"]/b-1; r10=k[i+10]["c"]/k[i+5]["c"]-1
    key="<-5%" if r5<-0.05 else "-5~0" if r5<0 else "0~5" if r5<0.05 else "5~10" if r5<0.10 else ">10"
    bk[key].append((r5,r10,e["d"][:7]))
for key in ["<-5%","-5~0","0~5","5~10",">10"]:
    v=bk[key]; 
    if v: print(key,len(v),"next5 avg %+.2f%% win %.0f%%"%(st.mean(x[1] for x in v)*100,sum(x[1]>0 for x in v)/len(v)*100))
