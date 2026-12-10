# 组合：持1/3只，信号日开盘随机挑候选买入，持h日收盘卖；扣往返成本；逐日盯市
from core import *
import json,sys
S=dict(np.load('sig.npz'))
Cf=pd_ff=None
import pandas as pd
Cf=pd.DataFrame(C).ffill().values
pidx=np.where(period)[0];t0,t1=pidx[0],pidx[-1]
iy23=np.where(days<='2023-12-29')[0][-1]
def sim(M,h,K,cost,seed):
    rng=np.random.default_rng(seed)
    cand=[np.where(M[t])[0] for t in range(T)]
    cash=1.0;pos=[]  # (i,shares,exit_t)
    eq=[]
    for t in range(t0,t1+1):
        # 开盘买
        if len(pos)<K and len(cand[t]):
            held={p[0] for p in pos};c=[i for i in cand[t] if i not in held]
            n=min(K-len(pos),len(c))
            if n>0:
                pick=rng.choice(c,n,replace=False);alloc=cash/(K-len(pos))
                for i in pick:
                    sh=alloc*(1-cost/2)/O[t,i];cash-=alloc;pos.append((i,sh,min(t+h,T-1)))
        # 收盘卖
        keep=[]
        for (i,sh,te) in pos:
            if t>=te: cash+=sh*Cf[t,i]*(1-cost/2)
            else: keep.append((i,sh,te))
        pos=keep
        eq.append(cash+sum(sh*Cf[t,i] for i,sh,_ in pos))
    eq=np.array(eq);dd=(eq/np.maximum.accumulate(eq)-1).min()
    a=eq[iy23-t0];return eq[-1],dd,a,eq[-1]/a
def run(name,M,h,K,cost,nsim=200):
    M=M&buy
    if M.sum()==0: return None
    R=np.array([sim(M,h,K,cost,s) for s in range(nsim)])
    nd=int(M.any(1).sum())
    r=dict(rule=name,h=h,K=K,cost=cost,days=nd,med=float(np.median(R[:,0])),p10=float(np.percentile(R[:,0],10)),p90=float(np.percentile(R[:,0],90)),
           dd=float(np.median(R[:,1])),seg1=float(np.median(R[:,2])),seg2=float(np.median(R[:,3])))
    r['翻倍']=bool(r['med']>=2 and r['seg1']>1 and r['seg2']>1) if cost==0.005 else None
    print(f"{name}|持{h}|{K}只|成本{cost*100:.2f}%|信号日{nd}|终值中位{r['med']:.2f} p10 {r['p10']:.2f} p90 {r['p90']:.2f}|回撤中位{r['dd']*100:.0f}%|21-23 {r['seg1']:.2f} 24-26 {r['seg2']:.2f}|翻倍{r['翻倍']}",flush=True)
    return r
ALL=np.ones((T,N),bool)
pan=lambda k:(nDNy>=k)[:,None]&ALL
gl=lambda lo,hi:(G>=lo)&(G<hi)
rules=[('对照:全主板随机',ALL,5),
 ('P1 恐慌≥50+低开<-2%',pan(50)&gl(-1,-.02),5),
 ('P1 恐慌≥50+低开<-2%',pan(50)&gl(-1,-.02),3),
 ('P1± 恐慌≥30+低开<-2%',pan(30)&gl(-1,-.02),5),
 ('P1± 恐慌≥80+低开<-2%',pan(80)&gl(-1,-.02),5),
 ('P1± 恐慌≥50+低开<-1%',pan(50)&gl(-1,-.01),5),
 ('P1± 恐慌≥50+低开<-3%',pan(50)&gl(-1,-.03),5),
 ('P1对照 恐慌≥50任意开盘',pan(50),5),
 ('P1对照 恐慌≥50+高开2-5%',pan(50)&gl(.02,.05),5),
 ('P1' +"' 恐慌≥50+竞价情绪≥0+低开<-2%",pan(50)&(aucS>=0)[:,None]&gl(-1,-.02),5),
 ('P3 冷门R6+平低开(-2~0)',S['cold_y']&gl(-.02,0),5),
 ('P3± 冷门R6+平低开(-2~0)',S['cold_y']&gl(-.02,0),3),
 ('P3± 冷门R6+开盘(-3~0)',S['cold_y']&gl(-.03,0),5),
 ('P3± 冷门R6+开盘(-1~0)',S['cold_y']&gl(-.01,0),5),
 ('P3对照 冷门R6任意开盘',S['cold_y'],5),
 ('P4 昨大阴+高开4-9.5%',S['dayin_y']&gl(.04,.095),5),
 ('P5 昨首板+高开2-5%(超预期)',S['first_y']&gl(.02,.05),1),
 ('P6 昨炸板+高开2-5%(弱转强)',S['zhaban_y']&gl(.02,.05),1),
]
import sys
sel=[int(x) for x in sys.argv[1].split(',')]
res=[]
for j,(nm,M,h) in enumerate(rules):
    if j not in sel: continue
    for K in (1,3):
        for cost in (0.0025,0.005):
            r=run(nm,M,h,K,cost,nsim=int(sys.argv[2]) if len(sys.argv)>2 else 200);res.append(r)
json.dump(res,open(f'port_{sys.argv[1]}.json','w'),ensure_ascii=False,indent=1)
