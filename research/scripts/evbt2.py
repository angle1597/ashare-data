import numpy as np,pickle,datetime as dt,sys,collections
d=np.load('cache/full.npz',allow_pickle=True);O,C,H,L,V=[d[k] for k in 'OCHLV'];syms=d['syms'];days=d['days']
T,N=C.shape
code2i={str(s)[-6:]:i for i,s in enumerate(syms)}
dstr=[str(x)[:10].replace('-','') for x in days]
ev=pickle.load(open(sys.argv[1] if len(sys.argv)>1 else 'cache/events.pkl','rb'))
import bisect
def cls(k,t):
    if k in('buyback','buyback2'): return 'buyback' if ('方案' in t or '预案' in t) and '实施' not in t and '进展' not in t and '完成' not in t else None
    if k=='dingzeng': return 'dingzeng' if '预案' in t and '修订' not in t and '摘要' not in t else None
    if k in('chongzu','faxinggou'): return 'chongzu' if ('预案' in t or '草案' in t) and '修订' not in t and '摘要' not in t else ('tingpai' if '停牌' in t else None)
    if k=='kongzhi': return 'kongzhi' if ('变更' in t or '拟发生变更' in t) and '进展' not in t and '完成' not in t else None
    if k=='tingpai': return 'tingpai' if '停牌' in t and '复牌' not in t and '进展' not in t else ('fupai' if '复牌' in t else None)
    if k in('yuzeng','niukui'): return k if ('预告' in t or '预增' in t or '扭亏' in t) and '更正' not in t and '修正' not in t else None
    if k in('zhongbiao','hetong'): return 'order' if '进展' not in t and '提示' in t or '中标' in t or '签订' in t else None
    if k=='zengchi': return 'zengchi' if '计划' in t and '实施' not in t and '进展' not in t and '完成' not in t and '结果' not in t else None
    if k=='jili': return 'jili' if '草案' in t and '摘要' not in t and '修订' not in t else None
seen=set();rows=[]
for c,n,ts,k,t in ev:
    if 'ST' in (n or ''): continue
    ty=cls(k,t)
    if not ty or c not in code2i: continue
    day=(dt.datetime.utcfromtimestamp(ts/1000)+dt.timedelta(hours=8)).strftime('%Y%m%d')
    ti=bisect.bisect_right(dstr,day)  # first trading day strictly after announce day -> buy at its open
    if ti>=T-1: continue
    key=(c,ti,ty)
    if key in seen: continue
    seen.add(key);rows.append((ty,code2i[c],ti))
print('events',len(rows),collections.Counter(r[0] for r in rows))
def sim(i,t,tp,sl,hold=20):
    pc=C[t-1,i];o=O[t,i]
    if not np.isfinite(o) or not np.isfinite(pc) or o>=pc*1.095: return None  # 一字/涨停开不可买
    hit50=np.nanmax(H[t:t+20,i])/o-1>=0.5 if t+20<=T else np.nan
    for j in range(t,min(t+hold,T)):
        if j>t and L[j,i]<=o*(1-sl): return -sl-0.003,hit50
        if j>t and H[j,i]>=o*(1+tp): return tp-0.003,hit50
    seg=C[t:min(t+hold,T),i];seg=seg[np.isfinite(seg)]
    if len(seg)==0: return None
    return seg[-1]/o-1-0.003,hit50
h=T//2+125
for tp,sl in[(0.2,0.08)]:
    print('==TP',tp,'SL',sl)
    for filt in ['all','low','lowcalm']:
        out=collections.defaultdict(list)
        for ty,i,t in rows:
            if t<250: continue
            with np.errstate(all='ignore'):
                lowv=C[t-1,i]/np.nanmax(H[t-250:t,i])-1<-0.3
                calm=C[t-1,i]/C[t-21,i]-1<0.15
            if filt=='low' and not lowv: continue
            if filt=='lowcalm' and not(lowv and calm): continue
            r=sim(i,t,tp,sl)
            if r: out[ty].append((t,r[0],r[1]))
        print('--',filt)
        for ty,v in sorted(out.items()):
            a=np.array(v,float);x=a[:,1]
            if len(x)<30: continue
            hh=a[:,2];hh=hh[np.isfinite(hh)]
            yrs={y:np.nanmean(x[np.array([dstr[int(tt)][:4]==y for tt in a[:,0]])]) for y in ['2024','2025','2026']}
            print(f'{ty:9s} n{len(x):5d} 每笔{x.mean()*100:6.2f}% 胜{(x>0).mean()*100:5.1f}% t{x.mean()/x.std()*len(x)**.5:6.2f} 前{a[a[:,0]<h,1].mean()*100:6.2f}% 后{a[a[:,0]>=h,1].mean()*100:6.2f}% 月内+50%命中{hh.mean()*100:5.2f}% 年:'+' '.join(f'{k}{v*100:+.1f}' for k,v in yrs.items()))
