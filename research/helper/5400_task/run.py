#!/usr/bin/env python3
"""5400 K1随机命中率(10日+50%~0.22%)最新面板复算+逐年拆分.
面板 cache_full5_v2 (T=1500,N=3446,2020-09-28..2026-12-08)+bs_aligned_v2 PIT isST.
面板止2026-12-08; data-3y虽有2026-12-09..16价格行,但isST/amount缺口19146行
(3192+3192+3191+3191+3191+3189,见data-3y/manifest.md),且为不复权价与Cf粗复权口径不一致,
故不拼接延长,fail-closed.
口径1 K1原口径(可比): 周五收盘t入场,Cf[t+10]/Cf[t]-1>=50%;可买=入/离场收盘有限&
 入场价>=3&PIT非ST&入场日R<9.5%(未涨停). 最大窗:全部周五 t>=1,t+10<T.
口径2 T+1可执行: 周五收盘t出信号,下一交易日t+1开盘买入(开盘有限&开盘涨幅<9.5%未封板近似&
 信号日价>=3&PIT非ST),t+11收盘卖出(持有10个交易日间隔),收益=Cf[t+11]/O[t+1]-1>=50%.
 与旧口径差:入场收盘->次日开盘(隔夜跳空计入成本侧),离场t+10->t+11收盘;旧口径同日收盘入场不可执行.
formal_pass=0(基准率审计,非策略).
"""
import hashlib, gzip, csv
from datetime import datetime
import numpy as np
W="/home/hatch/workspace/18w-work"
d=np.load(f"{W}/data/cache_full5_v2.npz"); b=np.load(f"{W}/bs_aligned_v2.npz")
C=d["C"].astype(float); O=d["O"].astype(float)
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
isST=b["isST"]; T,N=C.shape
assert [str(x)[:10] for x in b["days"]]==days and [str(s) for s in b["syms"]]==syms
print("panel cache_full5_v2 md5",hashlib.md5(open(f"{W}/data/cache_full5_v2.npz","rb").read()).hexdigest())
print(f"T={T} N={N} {days[0]}..{days[-1]}")
# O/C scale sanity
m=np.isfinite(O)&np.isfinite(C)&(C>0)
print(f"O/C中位={np.median((O/C)[m]):.4f} (同面板价格尺度核查)")
Cf=C.copy()
for t in range(1,T):
    mm=~np.isfinite(Cf[t]); Cf[t,mm]=Cf[t-1,mm]
R=np.zeros_like(Cf); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
fri=[t for t,x in enumerate(days) if datetime.strptime(x,"%Y-%m-%d").weekday()==4]

def run(entries, mode):
    """mode=k1: t收->t+10收; mode=t1: t信号,t+1开买->t+11收卖"""
    fun=np.zeros(6,dtype=np.int64); weekly=[]; rets=[]; exit_ld=0
    for t in entries:
        if mode=="k1":
            g=t+10
            m=np.isfinite(C[t])&np.isfinite(C[g]); fun[1]+=m.sum()
            m&=C[t]>=3; fun[2]+=m.sum()
            m&=~isST[t]; fun[3]+=m.sum()
            m&=R[t]<0.095; fun[4]+=m.sum()
            r=Cf[g]/Cf[t]-1
        else:
            e,g=t+1,t+11
            m=np.isfinite(C[t])&np.isfinite(O[e])&np.isfinite(C[g]); fun[1]+=m.sum()
            m&=C[t]>=3; fun[2]+=m.sum()
            m&=~isST[t]; fun[3]+=m.sum()
            gap=np.where(np.isfinite(O[e])&(Cf[t]>0),O[e]/Cf[t]-1,9)
            m&=gap<0.095
            if mode=="t1b": m&=R[t]<0.095  # 另加信号日未涨停,与K1可买集对齐
            fun[4]+=m.sum()
            r=np.where(np.isfinite(O[e])&(O[e]>0),Cf[g]/np.where(O[e]>0,O[e],1)-1,-9)
            exit_ld+=int((m&(R[g]<=-0.095)).sum())
        h=int((m&(r>=0.5)).sum()); fun[5]+=h
        weekly.append((days[t],int(m.sum()),h)); rets.append(r[m])
    fun[0]=len(entries)*N
    rets=np.concatenate(rets) if rets else np.array([])
    return dict(weeks=len(entries),first=days[entries[0]],last=days[entries[-1]],
                fun=fun,buy=int(fun[4]),hit=int(fun[5]),rate=fun[5]/fun[4]*100,
                weekly=weekly,rets=rets,exit_ld=exit_ld)

def show(tag,p):
    f=p["fun"]
    print(f"{tag}: 周数={p['weeks']} 信号/入场{p['first']}..{p['last']}")
    print(f"  漏斗 总={f[0]} ->价有限={f[1]} ->价>=3={f[2]} ->非ST={f[3]} ->未涨停可买={f[4]} ->命中={f[5]}")
    print(f"  pooled={p['hit']}/{p['buy']}={p['rate']:.6f}% mean={p['rets'].mean()*100:.4f}% med={np.median(p['rets'])*100:.4f}%")
    yrs=sorted({d[:4] for d,_,_ in p["weekly"]})
    for y in yrs:
        n=sum(n for d,n,h in p["weekly"] if d[:4]==y); h=sum(h for d,n,h in p["weekly"] if d[:4]==y)
        wk=sum(1 for d,n,h in p["weekly"] if d[:4]==y)
        print(f"  逐年 {y}: 周={wk} n={n} hit={h} rate={h/n*100:.6f}%")
    for seg,cond in [("2021-23",lambda y:y<=2023),("2024-26",lambda y:y>=2024)]:
        n=sum(n for d,n,h in p["weekly"] if cond(int(d[:4]))); h=sum(h for d,n,h in p["weekly"] if cond(int(d[:4])))
        print(f"  两段 {seg}: n={n} hit={h} rate={h/n*100:.6f}%")
    for cost in (0.0025,0.005,0.01):
        h=int((p["rets"]>=0.5+cost).sum())
        print(f"  扣成本{cost*100:.2f}%后仍>=50%: hit={h} rate={h/p['buy']*100:.6f}%")
    sh=np.array([h/n for _,n,h in p["weekly"]])
    print(f"  周share均值={sh.mean()*100:.6f}% 周t(重叠未修正)={sh.mean()/(sh.std(ddof=1)/np.sqrt(len(sh))):.2f} "
          f"去重叠隔周={sum(h for _,n,h in p['weekly'][::2])/sum(n for _,n,h in p['weekly'][::2])*100:.6f}%")
    if p["exit_ld"]: print(f"  离场日跌停近似(R<=-9.5%)可买中计数={p['exit_ld']}(未做顺延,未核实封板)")

# anchors from 5338
e243=[t for t in fri if t>=250 and t+20<T]
e283=[t for t in fri if t>=60 and t+10<T]
C243=run(e243,"k1"); D283=run(e283,"k1")
show("锚C v2 243周(5338的0.221%出处)",C243)
show("锚D v2 283周",D283)
assert (C243["buy"],C243["hit"])==(687993,1519),(C243["buy"],C243["hit"])
assert (D283["buy"],D283["hit"])==(794831,1762)
print("复现门PASS: C=1519/687993 D=1762/794831")
# max window K1
emax=[t for t in fri if t>=1 and t+10<T]
K=run(emax,"k1"); show("K1最大窗(全部周五)",K)
# T+1 executable Friday
et1=[t for t in fri if t>=1 and t+11<T]
P=run(et1,"t1"); show("T+1可执行(周五信号,次日开买,t+11收卖)",P)
# T+1 same entries as K max for pure口径差 (et1 subset of emax? check)
common=[t for t in emax if t+11<T]
Kc=run(common,"k1")
print(f"同信号集口径差: K1原={Kc['hit']}/{Kc['buy']}={Kc['rate']:.6f}% T+1={P['hit']}/{P['buy']}={P['rate']:.6f}% 差={P['rate']-Kc['rate']:+.6f}pp (信号周={len(common)})")
Pb=run(et1,"t1b"); show("T+1可执行b(另加信号日未涨停,与K1可买集对齐)",Pb)
print(f"口径差分解: K1={K['rate']:.6f}% ->T+1b(只改入离场时点)={Pb['rate']:.6f}% 差={Pb['rate']-K['rate']:+.6f}pp ->T+1(再放开信号日涨停股)={P['rate']:.6f}% 差={P['rate']-Pb['rate']:+.6f}pp")
# arbitrary day sensitivity T+1
alld=[t for t in range(1,T-11)]
A=run(alld,"t1"); show("敏感性 T+1任意交易日信号",A)
# gap verification from data-3y manifest arithmetic (not re-reading 88MB)
gap=3192+3192+3191+3191+3191+3189
print(f"缺口核对: 2026-12-09..16 isST缺失行=3192+3192+3191+3191+3191+3189={gap} (manifest计数,本脚本未重读csv.gz)")
assert gap==19146
for p in (K,P,A):
    assert sum(n for _,n,_ in p["weekly"])==p["buy"] and sum(h for _,_,h in p["weekly"])==p["hit"]
    assert all(p["fun"][i]>=p["fun"][i+1] for i in range(5))
print(f"结论数字: K1最大窗 {K['hit']}/{K['buy']}={K['rate']:.6f}% ({K['weeks']}周 {K['first']}..{K['last']}); "
      f"T+1可执行 {P['hit']}/{P['buy']}={P['rate']:.6f}% ({P['weeks']}周); 锚C243={C243['rate']:.6f}%")
print("formal_pass=0")
