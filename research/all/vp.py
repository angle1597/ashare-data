import numpy as np,pandas as pd,pickle,warnings;warnings.filterwarnings('ignore')
d=np.load('cache/full5.npz',allow_pickle=True);O,C,H,L,V=[d[k].astype(float) for k in 'OCHLV'];days=d['days'];sy=d['syms']
main=np.array([s[-6:-3] in('600','601','603','605','000','001','002','003') for s in sy]);T=len(days)
fl=pickle.load(open('cache/float.pkl','rb'));fv=np.array([fl.get(s[-6:],np.nan) for s in sy])
print('V nan frac',np.isnan(V[:,main]).mean(),days[0],days[-1])
Vn=np.nan_to_num(V);cs=np.vstack([np.zeros((1,V.shape[1])),np.cumsum(Vn,0)])
def ma(n,t):return (cs[t]-cs[t-n])/n   # mean of t-n..t-1
H250=lambda t:np.nanmax(C[max(0,t-250):t],0)
rows=[]
for t in range(65,T-125):
    va=ma(20,t);v60=np.nanmin(np.where(Vn[t-60:t]>0,Vn[t-60:t],np.nan),0);m60=ma(60,t)
    off=C[t]/H250(t)-1;ret=C[t]/C[t-1]-1
    cap=fv*C[t];ok=main&~np.isnan(cap)&(Vn[t]>0)
    thr=np.nanpercentile(cap[ok],20);small=cap<=thr
    # a: dry-up in last 10 days (V<=0.35*m60 on some day) then today yang V>=2*va
    dry=np.zeros(V.shape[1],bool)
    for k in range(1,11): dry|=(Vn[t-k]>0)&(Vn[t-k]<=0.35*m60)
    A=dry&(Vn[t]>=2*va)&(C[t]>O[t])&(ret>0.02)
    # b: heavy volume stall at high
    B=(Vn[t]>=3*va)&(abs(ret)<0.015)&(off>-0.10)
    # c: 3 days gentle rising volume at low
    v1,v2,v3=Vn[t-2],Vn[t-1],Vn[t];va3=ma(20,t-2)
    Cc=(off<-0.3)&(v1>1.3*va3)&(v3>v2)&(v2>v1)&(v3<2.5*va3)&(C[t]>O[t])&(C[t-1]>O[t-1])&(C[t-2]>O[t-2])
    if t+1+120>=T: pass
    b=O[t+1]
    for h in (20,60,120):
        e=t+1+h
        if e<T: pass
    base={h:(np.nanmean((C[t+1+h]/O[t+1]-1)[ok]) if t+1+h<T else np.nan) for h in (20,60,120)}
    for nm,M in (('A',A),('B',B),('C',Cc)):
        for i in np.where(M&ok&(O[t+2-1]>0))[0]:
            r=[nm,days[t],small[i]]
            for h in (20,60,120):
                e=t+1+h;r.append(C[e,i]/b[i]-1-base[h] if e<T else np.nan)
            rows.append(r)
E=pd.DataFrame(rows,columns=['k','d','small','r20','r60','r120']);E['y']=E.d.astype(str).str[:4]
E.to_pickle('cache/vp.pkl')
f=lambda g:pd.Series({'n':len(g),'20':g.r20.mean()*100,'60':g.r60.mean()*100,'120':g.r120.mean()*100,'120中位':g.r120.median()*100})
for k in 'ABC':
    g=E[E.k==k];print(k,'全部',f(g).round(1).to_dict());print(' 小市值20%',f(g[g.small]).round(1).to_dict())
    print(g.groupby('y').apply(f).round(1))
