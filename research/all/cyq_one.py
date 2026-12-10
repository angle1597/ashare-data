# 用法: python cyq_one.py 600000 000001 ...  输出每只的获利盘比例(PR)、离250日高、5日/20日涨幅
import sys,json,urllib.request,numpy as np
def pref(c): return ('sh' if c.startswith(('6',)) else 'sz')+c
def kline(c):
    us=[f'https://proxy.finance.qq.com/ifzqgtimg/appstock/app/newfqkline/get?param={pref(c)},day,,,400,qfq',f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={pref(c)},day,,,400,qfq']
    for u in us:
        try: j=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=20).read());break
        except Exception as e: err=e
    else: raise err
    d=j['data'][pref(c)]
    k=d.get('qfqday') or d.get('day');return np.array([[float(x[1]),float(x[2]),float(x[3]),float(x[4]),float(x[5])] for x in k])
def flt(c):
    f=urllib.request.urlopen('http://qt.gtimg.cn/q='+pref(c),timeout=20).read().decode('gbk','ignore').split('~')
    return float(f[44])*1e8/float(f[3]),f[1]
def pr(c):
    k=kline(c);F,name=flt(c);O,C,H,L,V=k.T;tr=np.clip(V*100/F,0,1)
    g=np.exp(np.linspace(np.log(L.min()*0.95),np.log(H.max()*1.05),200));dist=None
    for t in range(len(C)):
        l,h,cc=L[t],H[t],C[t];a=(l+h+cc)/3
        if h<=l: w=(np.abs(g-cc)==np.abs(g-cc).min()).astype(float)
        else:
            w=np.where(g<=a,(g-l)/max(a-l,1e-9),(h-g)/max(h-a,1e-9));w=np.clip(w,0,None);w[(g<l)|(g>h)]=0
            if w.sum()==0: w=(np.abs(g-cc)==np.abs(g-cc).min()).astype(float)
        w/=w.sum();dist=w if dist is None else dist*(1-tr[t])+w*tr[t]
    p=dist[g<=C[-1]].sum()/dist.sum()
    return dict(code=c,name=name,PR=round(p*100,1),off250h=round((C[-1]/H[-250:].max()-1)*100,1),r5=round((C[-1]/C[-6]-1)*100,1),r20=round((C[-1]/C[-21]-1)*100,1),close=C[-1])
for c in sys.argv[1:]:
    try: print(json.dumps(pr(c),ensure_ascii=False))
    except Exception as e: print(c,'ERR',e)
