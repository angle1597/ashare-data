exec(open('patbt.py').read().split("for hold,tp,sl in")[0])
import pickle,bisect,datetime as dt
ev=pickle.load(open('cache/events.pkl','rb'));dstr=[x[:10].replace('-','') for x in days];c2i={s[-6:]:i for i,s in enumerate(syms)}
E=np.zeros((T,N),bool)
for c,n,ts,k,t in ev:
    if k not in('buyback','buyback2','zengchi') or c not in c2i: continue
    if any(w in t for w in['实施','进展','完成','结果','首次','累计']): continue
    day=(dt.datetime.utcfromtimestamp(ts/1000)+dt.timedelta(hours=8)).strftime('%Y%m%d');ti=bisect.bisect_right(dstr,day)-1
    for k2 in range(3):
        if 0<=ti+k2<T: E[ti+k2,c2i[c]]=True
with np.errstate(all='ignore'):
    ok=main[None,:]&np.isfinite(C)&~lim&(C>3)&(r20<0.3)
    kd=(idx<-0.015)&(ret>0)&(C>ma10)&(ma10>ma20)
    rs=(ret-idx>0.03)&(idx<-0.01)
    for hold,tp,sl in [(5,0.06,0.05),(10,0.10,0.07)]:
        Rr=fwd(hold,tp,sl);print('===',hold,tp,sl)
        rep('抗跌站稳',kd,Rr)
        rep('抗跌站稳+获利盘>70%',kd&(PR>0.7),Rr)
        rep('抗跌站稳+量缩',kd&(V<v20),Rr)
        rep('抗跌站稳+量放',kd&(V>1.5*v20),Rr)
        rep('公告3日内+获利盘<10%',E&(PR<0.10),Rr)
        rep('公告+PR<10%+当日抗跌(超额3%)',E&(PR<0.10)&(ret-idx>0),Rr)
        rep('公告+PR<10%+次日不创新低',E&(PR<0.10)&(L>=np.roll(L,1,0)),Rr)
