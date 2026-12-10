# 滚动样本外打分：A 岭回归(超额收益) B 逻辑回归 P(前10%)-P(后10%) C 训练期IC加权分位
# 用法: python model.py weekly | daily
import numpy as np,pandas as pd,sys,time,datetime as dt
MODE=sys.argv[1]; t0=time.time()
X=np.load('/tmp/r18w2_X.npy',mmap_mode='r'); b=np.load('base.npz',allow_pickle=True)  # X用本地盘副本
Rc=b['Rc'].astype(float);C=b['C'];elig=b['elig'];buy=b['buy'];days=list(b['days']);names=list(b['names'])
F,T,N=X.shape
CL=np.cumsum(np.log1p(np.nan_to_num(Rc)),0)
alive=np.isfinite(C)
def fwd(t,e): return np.exp(CL[e]-CL[t])-1
def rk(v):  # 截面分位 -0.5~0.5
    return (pd.Series(v).rank().values-0.5)/len(v)-0.5
if MODE=='weekly':
    wk=[dt.date.fromisoformat(x).isocalendar()[:2] for x in days]
    pts=[t for t in range(T-1) if wk[t]!=wk[t+1]]
    pairs=[(pts[k],pts[k+1]) for k in range(len(pts)-1)]+[(pts[-1],None)]
    WIN=104; RETRAIN=13; SUB=1   # 每13周重训
else:
    pairs=[(t,t+5 if t+5<T else None) for t in range(T)]
    WIN=504; RETRAIN=63; SUB=5   # 每63日重训，训练取每5个交易日一个样本（标签不重叠、省算力）
SUF=''
if len(sys.argv)>2: RETRAIN=int(sys.argv[2]); SUF=f'_rt{RETRAIN}'
# 每个样本点的宇宙、标签、IC
samp=[]
for i,(t,e) in enumerate(pairs):
    if t<120: samp.append(None); continue
    m=buy[t]
    if e is not None: m=m&alive[e]
    idx=np.where(m)[0]
    if len(idx)<300: samp.append(None); continue
    y=fwd(t,e)[idx] if e is not None else None
    samp.append((t,e,idx,y,np.where(elig[t])[0]))
def labels(y):
    ex=y-y.mean(); lo,hi=np.percentile(ex,[1,99]); ex=np.clip(ex,lo,hi)
    q=rk(y); return ex,(q>=0.4).astype(float),(q<-0.4).astype(float),q
# 每点每特征的IC（Spearman，特征已是分位）
ICF=np.full((len(pairs),F),np.nan)
for i,s in enumerate(samp):
    if s is None or s[3] is None: continue
    t,e,idx,y,_=s; q=rk(y); Xi=np.asarray(X[:,t,idx]).T.astype(float)
    Xr=np.apply_along_axis(rk,0,Xi) if False else Xi  # 特征已为分位
    Xc=Xr-Xr.mean(0); qc=q-q.mean()
    ICF[i]=(Xc*qc[:,None]).sum(0)/np.sqrt((Xc**2).sum(0)*(qc**2).sum()+1e-12)
print('IC done',round(time.time()-t0),flush=True)
def logit(Xa,y,lam=1.0,it=8):
    w=np.zeros(Xa.shape[1])
    for _ in range(it):
        p=1/(1+np.exp(-(Xa@w))); g=Xa.T@(p-y)+lam*w; W=p*(1-p)
        Hm=(Xa*W[:,None]).T@Xa+lam*np.eye(len(w)); w-=np.linalg.solve(Hm,g)
    return w
S={k:np.full((len(pairs),N),np.nan,np.float32) for k in 'ABC'}
coefs=[];model=None
valid=[i for i,s in enumerate(samp) if s is not None]
for i in valid:
    t=samp[i][0]
    # 可用训练点：标签在 t 已实现（出场日 e<=t）
    tr=[j for j in valid if j<i and samp[j][1] is not None and samp[j][1]<=t]
    if len(tr)<WIN: continue
    tr=tr[-WIN:]
    if model is None or (i-last)>=RETRAIN:
        trs=tr[::SUB]
        Xs=[];E=[];Tp=[];Bt=[]
        for j in trs:
            tj,ej,idx,y,_=samp[j]; Xs.append(np.asarray(X[:,tj,idx]).T); ex,tp,bt,q=labels(y); E.append(ex);Tp.append(tp);Bt.append(bt)
        Xa=np.hstack([np.concatenate(Xs).astype(np.float32),np.ones((sum(len(e) for e in E),1),np.float32)]); del Xs
        E=np.concatenate(E);Tp=np.concatenate(Tp);Bt=np.concatenate(Bt)
        n=len(E); lamr=0.01*n/12
        A=Xa.T@Xa+lamr*np.diag(np.r_[np.ones(F),0]); wA=np.linalg.solve(A,Xa.T@E)
        wT=logit(Xa,Tp);wB=logit(Xa,Bt)
        wC=np.nanmean(ICF[tr],0)
        model=(wA,wT,wB,wC);last=i
        coefs.append(dict(t=days[t],**{f'A_{k}':v for k,v in zip(names,wA[:F])},**{f'T_{k}':v for k,v in zip(names,wT[:F])},
                          **{f'B_{k}':v for k,v in zip(names,wB[:F])},**{f'C_{k}':v for k,v in zip(names,wC)}))
        del Xa; print('retrain',days[t],round(time.time()-t0),flush=True)
    wA,wT,wB,wC=model
    idx=samp[i][4]; Xi=np.asarray(X[:,t,idx]).T.astype(float); Xi1=np.hstack([Xi,np.ones((len(idx),1))])
    S['A'][i,idx]=Xi1@wA
    S['B'][i,idx]=1/(1+np.exp(-(Xi1@wT)))-1/(1+np.exp(-(Xi1@wB)))
    S['C'][i,idx]=Xi@wC
print('models done',round(time.time()-t0),'retrains',len(coefs))
np.savez(f'scores_{MODE}{SUF}.npz',t=np.array([p[0] for p in pairs]),e=np.array([-1 if p[1] is None else p[1] for p in pairs]),ICF=ICF,**S)
pd.DataFrame(coefs).to_csv(f'coefs_{MODE}{SUF}.csv',index=False)
