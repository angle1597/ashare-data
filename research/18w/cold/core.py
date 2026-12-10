# 冷门反弹规则（R6）组合回测核心：日度特征 + 槽位式组合引擎
import numpy as np, datetime as dt, os, pickle
BASE='/workspace/work/ashare'
CACHE='/workspace/work/ashare/r18w2_cold/feat.pkl'
def build():
    d=np.load(BASE+'/cache/full5.npz',allow_pickle=True)
    O,C,H,L,V=[d[k].astype(float) for k in 'OCHLV']
    syms=[str(s) for s in d['syms']];days=[str(x)[:10] for x in d['days']];T,N=C.shape
    main=np.array([s[-6:][:3] in('600','601','603','605','000','001','002','003') for s in syms])
    traded=np.isfinite(C)&(np.nan_to_num(V)>0)
    Cf=C.copy()
    for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
    R=np.zeros_like(C);R[1:]=Cf[1:]/Cf[:-1]-1;R[~np.isfinite(R)]=0;R[0]=0
    bad=np.abs(R)>0.25
    Rc=np.where(bad,0.0,R)                      # 持仓收益里把复权错误日当0
    Hf=np.where(np.isfinite(H),H,Cf);Lf=np.where(np.isfinite(L),L,Cf)
    luS=traded&(R>=0.095)&(Cf>=Hf*0.999)        # 收盘封涨停
    dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)       # 收盘封跌停
    lu=traded&(R>=0.095)
    st5=traded&(np.abs(R)>=0.048)&(np.abs(R)<=0.052)&(((R>0)&(Cf>=Hf*0.999))|((R<0)&(Cf<=Lf*1.001)))
    def rsum(x,w):
        cs=np.cumsum(x,0,dtype=float);out=cs.copy();out[w:]=cs[w:]-cs[:-w];return out
    st_cnt=rsum(st5,250); lu20=rsum(lu,20); bad60=rsum(bad,61)
    AMT=np.where(traded,Cf*np.nan_to_num(V),0.0)
    amt20=rsum(AMT,20)/20
    r20=np.full_like(C,np.nan);r20[20:]=Cf[20:]/Cf[:-20]-1
    hi60=np.full_like(C,np.nan)
    from numpy.lib.stride_tricks import sliding_window_view as sw
    hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
    off60=Cf/hi60-1
    nhist=np.cumsum(traded,0)
    elig=main&traded&(nhist>=120)&(Cf>=3)&(st_cnt<3)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
    def pct(x):
        P=np.full_like(x,np.nan)
        for t in range(T):
            idx=np.where(elig[t])[0]
            if len(idx)<300: continue
            o=np.argsort(np.argsort(x[t,idx]));P[t,idx]=(o+0.5)/len(idx)
        return P
    F=dict(days=days,syms=syms,Cf=Cf,Rc=Rc,traded=traded,luS=luS,dnS=dnS,lu20=lu20,elig=elig,main=main,
           r20p=pct(r20),amtp=pct(amt20),offp=pct(off60),price=Cf,st_cnt=st_cnt,amt20=amt20)
    # 主板等权指数（全部主板可交易、非错误日）
    m=main&traded&~bad&(np.arange(T)[:,None]>0)
    F['mret']=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
    sen=np.load(BASE+'/r18w_dragon/sentiment.npz',allow_pickle=True)
    assert list(sen['days'])==days
    F['nDN']=sen['nDN']
    pickle.dump(F,open(CACHE,'wb'),protocol=4);return F
def load():
    return pickle.load(open(CACHE,'rb')) if os.path.exists(CACHE) else build()

def cand_mask(F,a=0.4,b=0.2,c=0.2,nolu2=False):
    m=F['elig']&(F['r20p']>1-a)&(F['amtp']<=b)&(F['offp']<=c)
    if nolu2: m=m&(F['lu20']<2)
    return m

def run(F,mask,K=2,Hd=5,entry='4',lag=0,costs=(0.0025,0.005),start='2021-01-04',end='2026-11-30',
        nsim=200,seed=0,allow=None,select='random',score=None,curve=False):
    """槽位引擎：K个独立子账户各1/K资金；每个空槽在允许入场日收盘买1只候选（随机/打分），持有Hd个交易日后收盘卖；
    出场日跌停或停牌则顺延；入场日封涨停不买。lag=1：用t-1收盘信号、t收盘买。entry: '0'..'4'=周一..周五，'all'=每日。
    allow: 额外的布尔日序列（如恐慌日）与星期规则取并集；若传 'gate' 字典则与之取交集。"""
    days=F['days'];T=len(days)
    s=days.index(next(d for d in days if d>=start));e=max(i for i,d in enumerate(days) if d<=end)
    wd=np.array([dt.date.fromisoformat(x).weekday() for x in days])
    okday=np.ones(T,bool) if entry=='all' else (wd==int(entry))
    if allow is not None:
        if isinstance(allow,dict):
            if 'or' in allow: okday=okday|allow['or']
            if 'and' in allow: okday=okday&allow['and']
        else: okday=okday|allow
    Cf=F['Cf'];Rc=F['Rc'];luS=F['luS'];dnS=F['dnS'];tr=F['traded']
    cands=[None]*T
    for t in range(s,e):
        if not okday[t]: continue
        mm=mask[t-lag]&tr[t]&~luS[t]
        if lag: mm=mm&F['elig'][t]
        idx=np.where(mm)[0]
        if len(idx):
            if select=='score': idx=idx[np.argsort(score[t-lag,idx])]
            cands[t]=idx
    # 预计算持仓的累计价格（用Rc避免错误日）
    if 'P' not in F: F['P']=np.cumprod(1+Rc,axis=0)
    P=F['P']
    rng=np.random.default_rng(seed)
    nc=len(costs);fin=np.zeros((nsim,nc));mdd=np.zeros((nsim,nc));ntr=np.zeros(nsim)
    curves=[];trades=[]
    for k in range(nsim):
        cap=np.full((K,nc),1.0/K);hold=[-1]*K;ent=[0]*K;exd=[0]*K
        eq=np.zeros((e-s+1,nc));tl=[]
        for t in range(s,e+1):
            # 卖
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and (tr[t,i] and not dnS[t,i] or t==e):
                    r=P[t,i]/P[ent[j],i]-1
                    cap[j]*= (1+r-np.array(costs));hold[j]=-1;tl.append((ent[j],t,i,r))
            # 买
            if t<e and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[i for i in cands[t] if i not in held]
                    if select=='random' and len(cl)>len(free): pick=list(rng.choice(cl,len(free),replace=False))
                    else: pick=cl[:len(free)]
                    for j,i in zip(free,pick):
                        hold[j]=int(i);ent[j]=t;exd[j]=t+Hd
            # 估值
            v=cap.copy()
            for j in range(K):
                i=hold[j]
                if i>=0: v[j]=cap[j]*P[t,i]/P[ent[j],i]
            eq[t-s]=v.sum(0)
        fin[k]=eq[-1];pk=np.maximum.accumulate(eq,0);mdd[k]=(eq/pk-1).min(0);ntr[k]=len(tl)
        if curve: curves.append(eq)
        if k==0: trades=tl
        if select!='random': fin=fin[:1];mdd=mdd[:1];ntr=ntr[:1];break
    yrs=(e-s)/243
    out=dict(fin=fin,mdd=mdd,ntr=ntr,yrs=yrs,s=s,e=e,trades=trades)
    if curve: out['curves']=np.array(curves)
    return out

def summ(o,ci=1):
    f=o['fin'][:,ci];m=o['mdd'][:,ci]
    med=np.median(f);return dict(med=med,p10=np.percentile(f,10),p90=np.percentile(f,90),
        cagr=med**(1/o['yrs'])-1,mdd_med=np.median(m),ntr=np.median(o['ntr']))
