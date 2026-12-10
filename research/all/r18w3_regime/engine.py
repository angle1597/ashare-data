# 组合引擎：t日收盘定状态与选股，t+1收盘成交；持有H日；三类仓位 S=选股(冷门反弹随机k只) I=主板等权 L=低波动大盘(成交额前300中60日波动最低50只)
# 成本：S 每次换仓按 0.5%×权重 收（视为全换）；I/L 只在权重变动时按 0.1%×|Δw| 收（视为ETF/篮子近似）
import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
P=np.load('prep.npz',allow_pickle=True)
days=P['days'];LI=P['LI'];IDX=P['IDX'];mret=P['mret'];POOL=P['POOL'];LU=P['LU'];LV=P['LV'];nDN=P['nDN'];T=len(days)
F=dict(np.load('feats.npz',allow_pickle=True))
yr=np.array([d[:4] for d in days])
SIGMA=pd.Series(mret).rolling(20).std().values*np.sqrt(250)
def t_of(d): return int(np.searchsorted(days,d))
T0=t_of('2021-01-04')-1; TEND=t_of('2026-11-30')  # 首个信号日=2020-12-31
def lv_path(t,e,L):
    m=LV[t]&np.isfinite(LI[e]);return np.mean(LI[e:e+L+1,m]/LI[e,m],1)
def run(rule,k=1,H=20,pool='cold',alt='idx',sims=300,seed=1,panic=False,panicH=5,t0=None,tend=None,cS=0.005,cI=0.001,overlay=False,ovH=5,ovN=50):
    """rule(t)->stock weight wS in [0,1]; remainder to alt. pool='idx': S sleeve=主板等权(成本按cI) ; alt then must be 'lv'."""
    t0=T0 if t0 is None else t0; tend=TEND if tend is None else tend
    val=np.ones(sims);path=[np.ones(sims)];pdays=[days[t0+1]]
    wprev=np.zeros(3);t=t0;nper=0;expo=[]
    while t+1<tend:
        e=t+1;L=min(H,tend-e);forced=False
        if panic:
            ps=[p for p in range(t+1,t+L) if nDN[p]>=50]  # 期内出现恐慌日则在恐慌日截断
            if ps: L=ps[0]-t
        if panic and nDN[t]>=50: wS=1.0;L=min(L,panicH) if not any(nDN[p]>=50 for p in range(t+1,t+min(panicH,L))) else L
        else: wS=float(rule(t))
        w=np.zeros(3);w[0]=wS;w[1 if alt=='idx' else 2]+=1-wS
        # S 仓路径
        if pool=='idx':
            pS=np.repeat((IDX[e:e+L+1]/IDX[e])[:,None],sims,1);costS=cI*abs(w[0]-wprev[0])
        else:
            m=np.where(POOL[t]&~LU[e]&np.isfinite(LI[e]))[0]
            if len(m)==0 or wS==0:
                pS=np.repeat((IDX[e:e+L+1]/IDX[e])[:,None],sims,1);costS=cI*w[0] if wS>0 else 0
            else:
                rng=np.random.default_rng(seed*100003+t)
                if len(m)<=k: picks=np.repeat(m[None,:],sims,0)
                else: picks=np.array([rng.choice(m,k,replace=False) for _ in range(sims)])
                pp=LI[e:e+L+1][:,picks]/LI[e,picks][None];pS=pp.mean(2);costS=cS*w[0]
        pI=(IDX[e:e+L+1]/IDX[e])[:,None]
        if overlay and wS<1 and alt=='idx':
            # 恐慌日加仓：期内某日p跌停>=ovN，则把主板等权那部分在p+1收盘换成冷门反弹k只，持ovH日（不越过本期末）
            seg=np.ones((L+1,sims));j=0;cst=np.zeros(sims)
            dr=IDX[e+1:e+L+1]/IDX[e:e+L]
            while j<L:
                p=e+j  # 当日收盘
                if nDN[p-1]>=ovN:
                    sig=p-1;m=np.where(POOL[sig]&~LU[p]&np.isfinite(LI[p]))[0]
                    if len(m):
                        J=min(ovH,L-j);rng=np.random.default_rng(seed*7919+p)
                        picks=np.repeat(m[None,:],sims,0) if len(m)<=k else np.array([rng.choice(m,k,replace=False) for _ in range(sims)])
                        pp=(LI[p:p+J+1][:,picks]/LI[p,picks][None]).mean(2)
                        seg[j+1:j+J+1]=seg[j][None]*pp[1:]*(1-cS);j+=J;continue
                seg[j+1]=seg[j]*dr[j];j+=1
            pI=seg
        pL=lv_path(t,e,L)[:,None] if w[2]>0 else pI*0+1
        cost=costS+cI*abs(w[1]-wprev[1])+cI*abs(w[2]-wprev[2])
        port=(w[0]*pS+w[1]*pI+w[2]*pL)
        seg=val[None,:]*(1-cost)*port
        path.extend(list(seg[1:]));pdays.extend(list(days[e+1:e+L+1]))
        val=seg[-1];expo.append((wS,L))
        # 期末权重漂移后近似为原权重（下期重新按规则设定，差额按切换收成本）
        wprev=w;t=t+L;nper+=1
    path=np.array(path);pdays=np.array(pdays)
    return path,pdays,np.array(expo)
def stats(path,pdays):
    fin=path[-1];n=len(pdays)/250
    dd=(path/np.maximum.accumulate(path,0)-1).min(0)
    out=dict(终值中位=np.median(fin),终值p10=np.percentile(fin,10),终值p90=np.percentile(fin,90),翻倍率=(fin>=2).mean(),
             年化中位=np.median(fin)**(1/n)-1,回撤中位=np.median(dd))
    py=np.array([d[:4] for d in pdays])
    for y in ['2021','2022','2023','2024','2025','2026']:
        ix=np.where(py==y)[0]
        if len(ix)==0: continue
        a=ix[0]-1 if ix[0]>0 else 0;out[y]=np.median(path[ix[-1]]/path[a]-1)
    i23=np.where(py<='2023')[0][-1]
    s1=path[i23]/path[0]-1;s2=path[-1]/path[i23]-1
    out['段1中位']=np.median(s1);out['段2中位']=np.median(s2);out['两段都赚比例']=((s1>0)&(s2>0)).mean()
    return out
def fmt(d):
    o={}
    for k,v in d.items():
        if k in('终值中位','终值p10','终值p90'): o[k]=f'{v:.2f}'
        elif isinstance(v,float): o[k]=f'{v*100:+.1f}' if k not in('翻倍率','两段都赚比例') else f'{v*100:.0f}%'
        else: o[k]=v
    return o

# ---- 多起点/分批(梯子)评估 ----
def run_off(rule,o,**kw):
    p,d,ex=run(rule,t0=T0+o,**kw)
    if o>0:
        pre=IDX[T0+1:T0+o+2]/IDX[T0+1]  # 起点前o天先持主板等权
        p=np.vstack([np.repeat(pre[:-1,None],p.shape[1],1),p*pre[-1]]);d=np.concatenate([days[T0+1:T0+o+1],d])
    return p,d,ex
def evaluate(rule,k=5,H=10,ntr=1,sims=60,**kw):
    """ntr=1：单批，结果在所有起点×随机抽样上合并；ntr>1：资金等分ntr批，间隔H/ntr天错开换仓。"""
    paths={};
    for o in range(H):
        p,d,ex=run_off(rule,o,k=k,H=H,sims=sims,**kw);paths[o]=p;D=d
    L=min(len(p) for p in paths.values())
    for o in paths: paths[o]=paths[o][:L]
    D=D[:L]
    if ntr==1:
        allp=np.hstack([paths[o] for o in range(H)])
    else:
        step=H//ntr;allp=[]
        for o in range(step):
            allp.append(np.mean([paths[o+j*step] for j in range(ntr)],0))
        allp=np.hstack(allp)
    st=stats(allp,D);st['期数']=len(ex);st['平均持股仓位']=float(np.sum(ex[:,0]*ex[:,1])/np.sum(ex[:,1]))
    return st,allp,D
