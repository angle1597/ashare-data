exec(open('cyqbt.py').read().split("for hold in")[0])
import pickle,bisect,datetime as dt
ev=pickle.load(open('cache/events.pkl','rb'));dstr=[x[:10].replace('-','') for x in days];c2i={s[-6:]:i for i,s in enumerate(syms)}
E=np.zeros((T,N),bool)
for c,n,ts,k,t in ev:
    if k not in('buyback','buyback2','zengchi') or c not in c2i or 'ST' in (n or ''): continue
    if k!='zengchi' and not(('方案' in t or '预案' in t) and not any(w in t for w in['实施','进展','完成'])): continue
    if k=='zengchi' and any(w in t for w in['实施','进展','完成','结果']): continue
    day=(dt.datetime.utcfromtimestamp(ts/1000)+dt.timedelta(hours=8)).strftime('%Y%m%d')
    ti=bisect.bisect_right(dstr,day)-1   # signal day = last trading day <= announce day; buy next open
    if 0<=ti<T: E[ti,c2i[c]]=True
for hold in [5,10]:
    R=fwd(hold);print('== 持',hold)
    with np.errstate(all='ignore'):
        rep('回购/增持+低位',E&low,R)
        rep('回购/增持+获利盘<10%',E&(PR<0.10),R)
        rep('回购/增持+获利盘<3%',E&(PR<0.03),R)
        rep('回购/增持+获利盘>50%',E&(PR>0.5)&low,R)
