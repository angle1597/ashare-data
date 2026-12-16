#!/usr/bin/env python3
"""5538 K1随机命中率复核:10日+50%应约0.22%;解释0.221% vs 0.217%.
复用5400口径/面板 cache_full5_v2(T=1500,N=3446,2020-09-28..2026-12-08)+bs_aligned_v2 PIT isST.
K1原口径:周五收盘t入场,Cf[t+10]/Cf[t]-1>=50%;可买=入/离场收盘有限&价>=3&PIT非ST&入场日R<9.5%.
T+1可执行:周五信号,t+1开盘买(开盘有限&开盘涨幅<9.5%&信号日价>=3&PIT非ST),t+11收盘卖.
本项新增:243->283->295周桥分解(增量周命中率)+逐项开关对照(价/ST/涨停/分母)定位差来源.
formal_pass=0(基准率审计,非策略)."""
import hashlib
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
Cf=C.copy()
for t in range(1,T):
    mm=~np.isfinite(Cf[t]); Cf[t,mm]=Cf[t-1,mm]
R=np.zeros_like(Cf); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
fri=[t for t,x in enumerate(days) if datetime.strptime(x,"%Y-%m-%d").weekday()==4]

def run(entries,mode="k1",price=True,st=True,limit=True):
    fun=np.zeros(6,dtype=np.int64); weekly=[]; rets=[]
    for t in entries:
        if mode=="k1":
            g=t+10
            m=np.isfinite(C[t])&np.isfinite(C[g]); fun[1]+=m.sum()
            if price: m&=C[t]>=3
            fun[2]+=m.sum()
            if st: m&=~isST[t]
            fun[3]+=m.sum()
            if limit: m&=R[t]<0.095
            fun[4]+=m.sum(); r=Cf[g]/Cf[t]-1
        else:
            e,g=t+1,t+11
            m=np.isfinite(C[t])&np.isfinite(O[e])&np.isfinite(C[g]); fun[1]+=m.sum()
            m&=C[t]>=3; fun[2]+=m.sum(); m&=~isST[t]; fun[3]+=m.sum()
            gap=np.where(np.isfinite(O[e])&(Cf[t]>0),O[e]/Cf[t]-1,9); m&=gap<0.095; fun[4]+=m.sum()
            r=np.where(np.isfinite(O[e])&(O[e]>0),Cf[g]/np.where(O[e]>0,O[e],1)-1,-9)
        h=int((m&(r>=0.5)).sum()); fun[5]+=h
        weekly.append((days[t],int(m.sum()),h)); rets.append(r[m])
    fun[0]=len(entries)*N; rets=np.concatenate(rets)
    return dict(weeks=len(entries),first=days[entries[0]],last=days[entries[-1]],fun=fun,
                buy=int(fun[4]),hit=int(fun[5]),rate=fun[5]/fun[4]*100,weekly=weekly,rets=rets)

def show(tag,p):
    f=p["fun"]
    print(f"{tag}: 周数={p['weeks']} 信号{p['first']}..{p['last']}")
    print(f"  漏斗 总={f[0]} ->价有限={f[1]} ->价>=3={f[2]} ->非ST={f[3]} ->未涨停可买={f[4]} ->命中={f[5]}")
    print(f"  pooled={p['hit']}/{p['buy']}={p['rate']:.6f}% mean={p['rets'].mean()*100:.4f}% med={np.median(p['rets'])*100:.4f}%")
    for y in sorted({d[:4] for d,_,_ in p["weekly"]}):
        n=sum(n for d,n,h in p["weekly"] if d[:4]==y); h=sum(h for d,n,h in p["weekly"] if d[:4]==y)
        wk=sum(1 for d,n,h in p["weekly"] if d[:4]==y)
        print(f"  逐年 {y}: 周={wk} n={n} hit={h} rate={h/n*100:.6f}%")
    for seg,cond in [("2021-23",lambda y:y<=2023),("2024-26",lambda y:y>=2024)]:
        n=sum(n for d,n,h in p["weekly"] if cond(int(d[:4]))); h=sum(h for d,n,h in p["weekly"] if cond(int(d[:4])))
        print(f"  两段 {seg}: n={n} hit={h} rate={h/n*100:.6f}%")
    for cost in (0.0025,0.005,0.01):
        h=int((p["rets"]>=0.5+cost).sum()); print(f"  扣成本{cost*100:.2f}%后仍>=50%: hit={h} rate={h/p['buy']*100:.6f}%")
    sh=np.array([h/n for _,n,h in p["weekly"]])
    print(f"  周share均值={sh.mean()*100:.6f}% 周t(重叠未修正)={sh.mean()/(sh.std(ddof=1)/np.sqrt(len(sh))):.2f} 去重叠隔周={sum(h for _,n,h in p['weekly'][::2])/sum(n for _,n,h in p['weekly'][::2])*100:.6f}%")

e243=[t for t in fri if t>=250 and t+20<T]   # 5338的0.221%出处(5400锚C)
e283=[t for t in fri if t>=60 and t+10<T]    # 5400锚D
emax=[t for t in fri if t>=1 and t+10<T]     # 最大窗295周
C243,D283,K=run(e243),run(e283),run(emax)
show("锚C 243周(0.221%出处)",C243); show("锚D 283周",D283); show("K1最大窗295周(0.217%)",K)
assert (C243["buy"],C243["hit"])==(687993,1519) and (D283["buy"],D283["hit"])==(794831,1762)
assert (K["buy"],K["hit"])==(826048,1795)
print("复现门PASS: C=1519/687993 D=1762/794831 K=1795/826048")
P=run([t for t in fri if t>=1 and t+11<T],"t1"); show("T+1可执行295周",P)
assert (P["buy"],P["hit"])==(837161,2216)
# 桥分解:集合嵌套 C243 subset D283 subset K,增量=新增周
assert set(e243)<set(e283)<set(emax)
for tag,a,b_ in [("C243->D283",C243,D283),("D283->K295",D283,K),("C243->K295",C243,K)]:
    dn,dh=b_["buy"]-a["buy"],b_["hit"]-a["hit"]
    print(f"桥 {tag}: 新增周={b_['weeks']-a['weeks']} 新增n={dn} 新增hit={dh} 增量率={dh/dn*100:.6f}% "
          f"pooled {a['rate']:.6f}%->{b_['rate']:.6f}% 差={b_['rate']-a['rate']:+.6f}pp")
# 新增周区间
for tag,added in [("D283新增(相对C243)",sorted(set(e283)-set(e243))),("K295新增(相对D283)",sorted(set(emax)-set(e283)))]:
    q=run(added); print(f"{tag}: 周={q['weeks']} {q['first']}..{q['last']} n={q['buy']} hit={q['hit']} rate={q['rate']:.6f}%")
# 逐项开关对照(最大窗295周,同一区间只关一项;证明0.221 vs 0.217不是过滤/分母口径差)
for tag,kw in [("全过滤(基准)",{}),("关价>=3",dict(price=False)),("关PIT非ST",dict(st=False)),
               ("关未涨停R<9.5%",dict(limit=False)),("三过滤全关(分母=价有限)",dict(price=False,st=False,limit=False))]:
    q=run(emax,**kw)
    print(f"开关 {tag}: n={q['buy']} hit={q['hit']} rate={q['rate']:.6f}% 与基准差={q['rate']-K['rate']:+.6f}pp")
# 同开关在243周(验证过滤口径两区间一致方向)
for tag,kw in [("243周全过滤",{}),("243周三过滤全关",dict(price=False,st=False,limit=False))]:
    q=run(e243,**kw); print(f"开关 {tag}: n={q['buy']} hit={q['hit']} rate={q['rate']:.6f}%")
print(f"结论数字: 0.221%出处=锚C243周 {C243['hit']}/{C243['buy']}={C243['rate']:.6f}%(四舍五入0.221%); "
      f"锚D283周={D283['rate']:.6f}%; 最大窗295周 {K['hit']}/{K['buy']}={K['rate']:.6f}%(四舍五入0.217%); "
      f"差={K['rate']-C243['rate']:+.6f}pp全由区间扩容(新增52周增量率见桥)解释; T+1可执行={P['rate']:.6f}%")
print("formal_pass=0")
