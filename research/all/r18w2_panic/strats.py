import numpy as np
from engine import *
Z=np.load('slow_sig.npz');SIG=Z['SIG'];qA=Z['qA'];qAr=Z['qAr'];SIGR=Z['SIG_RAW']
def make_sig(g=0.3,mxv=0.07,raw=False):
    g60=kret(60);csLU=np.cumsum(LU,0);nlu=np.zeros_like(C);nlu[60:]=csLU[60:]-csLU[:-60]
    from numpy.lib.stride_tricks import sliding_window_view as swv
    Rn=np.where(np.isfinite(R)&~bad,R,-1.0);mx=np.full_like(C,np.nan);mx[59:]=swv(Rn,60,axis=0).max(2)
    csB=np.cumsum(bad,0);nb=np.zeros_like(C);nb[60:]=csB[60:]-csB[:-60]
    S=main[None,:]&(g60>=g)&(nlu==0)&(mx<mxv)&(nb==0)&np.isfinite(C)
    return S if raw else S&~ST&(C>=3)
r20=kret(20);V5=rmean(V,5);V60=rmean(V,60);vr=V5/V60
from numpy.lib.stride_tricks import sliding_window_view as swv
H60=np.full_like(C,np.nan);H60[59:]=swv(np.where(np.isfinite(LI),LI,-1),60,axis=0).max(2)
dist60=LI/H60-1
def xq(X,t,U):
    out=np.full(N,np.nan);idx=np.where(U&np.isfinite(X[t]))[0]
    if len(idx): out[idx]=(np.argsort(np.argsort(X[t,idx]))+0.5)/len(idx)
    return out
# 冷门反弹池 R6（上一轮）：20日涨幅前40%、成交额最低20%、距60日高最远20%
COLD=np.zeros((T,N),bool)
for t in range(260,T):
    U=UNIV[t]&np.isfinite(A20[t])
    a=xq(r20,t,U);b=xq(A20,t,U);c=xq(dist60,t,U)
    COLD[t]=U&(a>=0.6)&(b<=0.2)&(c<=0.2)
PANIC_SCORE={}
def panic_rank(t,kind):
    U=UNIV[t]&np.isfinite(r20[t])&np.isfinite(A20[t])
    if kind=='r20': s=xq(r20,t,U)
    elif kind=='r20vr': s=xq(r20,t,U)+xq(vr,t,U)
    elif kind=='r20A': s=xq(r20,t,U)+0.5*xq(A20,t,U)
    s=np.where(U,s,np.nan);idx=np.where(np.isfinite(s))[0];return idx[np.argsort(s[idx])]
class Strat:
    """normal: None|'slow'|'cold'; panic: None or dict(th,kind,H,entry,sel,switch)"""
    def __init__(s,normal='slow',amt=None,panic=None,cold_hold=5,maxhold=120,ampick=None):
        s.normal=normal;s.amt=amt;s.panic=panic;s.cold_hold=cold_hold;s.maxhold=maxhold
        s.panic_until=-1
    def is_panic(s,t):
        if s.panic is None: return False
        lg=s.panic.get('lag',0)
        return nDN[t-lg]>=s.panic['th']
    def exits(s,t,pos):
        out=[]
        P=s.is_panic(t) and s.panic.get('switch',True)
        for i,p in pos.items():
            if p.tag in('slow','ctrl','slowraw'):
                if (t-p.e>=1 and LUprev[t,i] and np.isfinite(C[t,i]) and not LU[t,i]) or t-p.e>=s.maxhold or P: out.append(i)
            elif p.tag=='cold':
                if t-p.e>=s.cold_hold or P: out.append(i)
            elif p.tag=='panic':
                if t-p.e>=p.hold: out.append(i)
        return out
    def normal_cands(s,t,rng):
        if s.normal=='slow':
            m=SIG[t-1].copy()
            if s.amt=='low': m&=qA[t-1]<=1/3
            elif s.amt=='high': m&=qA[t-1]>=2/3
            elif s.amt=='mid': m&=(qA[t-1]>1/3)&(qA[t-1]<2/3)
            elif s.amt=='low2': m&=qA[t-1]<=0.5
            elif s.amt=='low4': m&=qA[t-1]<=0.25
            c=np.where(m)[0]
        elif s.normal=='ctrl':
            m=UNIV[t-1]&(qA[t-1]<=1/3)&np.isfinite(C[t-1]);c=np.where(m)[0]
        elif s.normal=='slowraw':
            m=SIGR[t-1]&(qA[t-1]<=1/3);c=np.where(m)[0]
        elif s.normal=='cold':
            c=np.where(COLD[t-1])[0]
        else: return []
        rng.shuffle(c);return [(i,s.normal,0) for i in c]
    def buys(s,t,pos,slots,rng):
        cl=[];op=[]
        if s.is_panic(t):
            P=s.panic;s.panic_until=t+P['H']
            lg=P.get('lag',0)
            idx=panic_rank(t-lg,P['kind'])
            if P.get('sel','rank')=='rand':
                top=idx[:max(1,int(len(idx)*0.1))].copy();rng.shuffle(top);idx=top
            L_=[(i,'panic',P['H']) for i in idx[:60]]
            if lg==1:   # 次日确认：t-1收盘出现恐慌，t日收盘卖常规仓并按t-1排序收盘买入（t日涨停的跳过）
                cl=[x for x in L_ if C[t,x[0]]<C[t-1,x[0]]*1.095 or True]
            elif P.get('entry','open')=='open': op=L_
            else: cl=L_
            return cl,op
        if s.panic is not None and s.panic.get('block',False) and t<s.panic_until: return [],[]
        if s.normal and len(pos)<slots: cl=s.normal_cands(t,rng)
        return cl,op
