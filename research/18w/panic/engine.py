# 组合回测引擎：收盘/开盘成交，T+1，涨停买不进、跌停卖不出顺延，按往返成本 cost 扣费（买卖各一半）
import numpy as np
from common import *
OPENX=np.where(np.isfinite(O)&np.isfinite(C)&~bad,O/C,np.nan)  # 开盘相对收盘
S0=np.where(days>='2021-01-04')[0][0]
E0=np.where(days<='2026-11-30')[0][-1]
class Pos:
    __slots__=('i','u','e','tag','hold','kind')
def simulate(strat,slots,cost,seed=0,start=S0,end=E0):
    rng=np.random.default_rng(seed)
    cash=1.0;pos={};curve=np.zeros(end-start+1);ntr=0;trlog=[]
    pend_open=[]   # 次日开盘买单 (i,tag,hold)
    for k,t in enumerate(range(start,end+1)):
        # ---- 开盘：执行挂单买入
        if pend_open:
            free=slots-len(pos)
            eqv=cash+sum(p.u*LI[t-1,p.i] for p in pos.values())
            for (i,tag,hold) in pend_open:
                if free<=0: break
                if i in pos or not np.isfinite(OPENX[t,i]): continue
                o=O[t,i];pc=C[t-1,i]
                if not np.isfinite(pc) or o>=pc*(1+LIM[t-1,i]-0.003) or o<=pc*(1-LIM[t-1,i]+0.003): continue
                amt=min(cash,eqv/slots)
                if amt<=1e-9: break
                px=LI[t,i]*OPENX[t,i]
                p=Pos();p.i=i;p.u=amt*(1-cost/2)/px;p.e=t;p.tag=tag;p.hold=hold;p.kind='open'
                cash-=amt;pos[i]=p;free-=1;ntr+=1
            pend_open=[]
        # ---- 收盘：卖出
        want=strat.exits(t,pos)
        for i in list(want):
            p=pos.get(i)
            if p is None or p.e>=t: continue          # T+1
            if LD[t,i] or not np.isfinite(C[t,i]):
                # 停牌>60天：按最后值强平
                if not np.isfinite(C[t,i]) and t-p.e>60 and not np.isfinite(C[t-20:t+1,i]).any(): pass
                else: continue
            v=p.u*LI[t,i];cash+=v*(1-cost/2);trlog.append((p.tag,p.i,p.e,t,v/(p.u)/ (LI[p.e,i]*(OPENX[p.e,i] if p.kind=='open' else 1))-1));del pos[i]
        # ---- 收盘：买入 / 挂次日开盘单
        cl,op=strat.buys(t,pos,slots,rng)
        free=slots-len(pos)
        if cl and free>0:
            eqv=cash+sum(p.u*LI[t,p.i] for p in pos.values())
            for (i,tag,hold) in cl:
                if free<=0: break
                if i in pos or not np.isfinite(C[t,i]) or LU[t,i]: continue
                amt=min(cash,eqv/slots)
                if amt<=1e-9: break
                p=Pos();p.i=i;p.u=amt*(1-cost/2)/LI[t,i];p.e=t;p.tag=tag;p.hold=hold;p.kind='close'
                cash-=amt;pos[i]=p;free-=1;ntr+=1
        pend_open=op or []
        curve[k]=cash+sum(p.u*LI[t,p.i] for p in pos.values())
    return curve,ntr,trlog
def stats(curve,start=S0):
    d=days[start:start+len(curve)];y=np.array([x[:4] for x in d])
    n=len(curve)/243;ann=curve[-1]**(1/n)-1
    dd=np.min(curve/np.maximum.accumulate(curve)-1)
    by={};prev=1.0
    for yy in sorted(set(y)):
        m=y==yy;by[yy]=curve[m][-1]/prev-1;prev=curve[m][-1]
    i23=np.where(y<='2023')[0][-1];p1=curve[i23];p2=curve[-1]/curve[i23]
    return dict(final=float(curve[-1]),ann=float(ann),mdd=float(dd),yr={k:float(v) for k,v in by.items()},h1=float(p1),h2=float(p2))
