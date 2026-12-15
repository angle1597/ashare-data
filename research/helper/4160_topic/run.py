#!/usr/bin/env python3
"""4160 退市股覆盖审计: 样本退市股数量与遇退市处理. paper only, formal_pass=0.
面板=cache_full5_v2(3446只主板含退市,2020-09-28..2026-12-08)+bs_aligned_v2 isST.
退市代理(无官方退市日字段,未核实): last_traded=最后 traded 日; 分档: 全程无交易 /
last<2021-01-04(回测窗前已停) / 窗内last后>=60交易日无交易至面板末(疑退市/长停) /
面板末60日内仍交易. 长停与退市不可分, 标疑似.
遇退市处理(4010引擎逐字): Cf前向填充,R缺失=0,P=cumprod(1+Rc)冻结于最后价;
elig要求traded故停牌/退市后不新入选; 持仓到期日若未traded或封跌停则顺延,
至窗末e强制以冻结价平仓扣0.5%成本, 无-100%核销. 量化: 62交易中入场后
last_traded<计划离场日/实际离场被顺延/窗末强制平仓且末段无交易的笔数与收益贡献."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path.home()/".local/lib/python3.12/site-packages"))
import numpy as np
W = pathlib.Path.home()/"workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV'); ISST=bs['isST'].astype(float).copy()
T,N=C.shape; print(f"DATA T={T} N={N} {days[0]}..{days[-1]} official_delist_field=absent_UNVERIFIED")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
print(f"UNIVERSE N={N} main={int(main.sum())} nonmain={int((~main).sum())}")
last=np.full(N,-1); first=np.full(N,-1); ntr_days=traded.sum(0)
for i in range(N):
    ii=np.where(traded[:,i])[0]
    if len(ii): first[i]=ii[0]; last[i]=ii[-1]
s=days.index(next(x for x in days if x>='2021-01-04')); e=max(i for i,x in enumerate(days) if x<='2026-11-30')
print(f"WINDOW {days[s]}..{days[e]} panel_end={days[-1]}")
never=last<0; pre=~never&(last<s); suspect=~never&(last>=s)&(last<T-60); active=~never&(last>=T-60)
for lab,m in [('NEVER_TRADED',never),('LAST_BEFORE_WINDOW',pre),('SUSPECT_DELIST_OR_LONGHALT_last<T-60',suspect),('ACTIVE_last60d',active)]:
    print(f"{lab} n={int(m.sum())} share={m.mean():.4f} main_n={int((m&main).sum())}")
print(f"LAST_TRADED_YEAR " + " ".join(f"{y}={int(((last>=0)&np.array([days[t][:4]==y if t>=0 else False for t in last])).sum())}" for y in ['2020','2021','2022','2023','2024','2025','2026']))
# 疑似退市股 isST/价格特征(最后交易日)
si=np.where(suspect)[0]
if len(si):
    lst=ISST[last[si],si]; lpx=C[last[si],si]
    print(f"SUSPECT lastday isST>=0.5 n={int((lst>=0.5).sum())}/{len(si)} share={(lst>=0.5).mean():.4f} lastpx<3 n={int((lpx<3).sum())} lastpx_med={np.median(lpx):.4f}")
    print("SUSPECT_SAMPLE " + ",".join(f"{syms[i]}@{days[last[i]]}" for i in si[:15]))
# ---- 62引擎(4010逐字) ----
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        ii=np.where(elig[t])[0]
        if len(ii)<300: continue
        o=np.argsort(np.argsort(x[t,ii])); P_[t,ii]=(o+0.5)/len(ii)
    return P_
mask=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P=np.cumprod(1+Rc,axis=0)
cands={}
for t in range(s,e):
    if int(mask[t-1].sum())>20: continue
    ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
    if len(ii): cands[t]=ii
cand_stockdays=sum(len(v) for v in cands.values()); cand_uniq=len(set(i for v in cands.values() for i in v))
cand_suspect=sum(int(suspect[i]) for v in cands.values() for i in v)
print(f"CAND stockdays={cand_stockdays} uniq={cand_uniq} suspect_delist_stockdays={cand_suspect} share={cand_suspect/max(cand_stockdays,1):.4f}")
def run(seed,cost=0.005,Hd=10):
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    eq=np.zeros(e-s+1); trades=[]
    for t in range(s,e+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
                r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-cost); hold[j]=-1
                trades.append((ent[j],t,int(i),r-cost,exd[j]))
        if t<e and t in cands:
            free=[j for j in range(K) if hold[j]<0]; held=set(h for h in hold if h>=0)
            cl=[i for i in cands[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
        eq[t-s]=v.sum()
    return eq,trades
terms=[]; all_tr=[]
for sd in range(30):
    eq,tr=run(sd); terms.append(eq[-1]); all_tr+=tr
print(f"REPLICA med={np.median(terms):.4f} target=2.7307 seed_trades={len(all_tr)}")
assert abs(np.median(terms)-2.7307)<0.00005
n=len(all_tr)
deferred=[tr for tr in all_tr if tr[1]>tr[4]]
forced_end=[tr for tr in all_tr if tr[1]==e and not traded[e,tr[2]]]
halt_at_plan=[tr for tr in all_tr if not traded[min(tr[4],e),tr[2]]]
sus_tr=[tr for tr in all_tr if suspect[tr[2]]]
last_before_exit=[tr for tr in all_tr if last[tr[2]]<tr[1]]
for lab,sub in [('EXIT_DEFERRED_beyond_plan',deferred),('FORCED_END_NOT_TRADED',forced_end),
                ('NOT_TRADED_AT_PLAN_EXIT',halt_at_plan),('SUSPECT_DELIST_STOCK',sus_tr),
                ('LAST_TRADE_BEFORE_EXIT',last_before_exit)]:
    if sub:
        rr=np.array([tr[3] for tr in sub])
        print(f"{lab} n={len(sub)}/{n} share={len(sub)/n:.4f} net_ret_mean={rr.mean():.6f} med={np.median(rr):.6f} min={rr.min():.6f}")
    else:
        print(f"{lab} n=0/{n} share=0.0000")
if deferred:
    dd=np.array([tr[1]-tr[4] for tr in deferred])
    print(f"DEFER_DAYS med={np.median(dd):.0f} p90={np.percentile(dd,90):.0f} max={dd.max()}")
# 反事实敏感性(仅描述): 若疑似退市交易按-100%核销, 单笔均值变化
if sus_tr:
    rr=np.array([tr[3] for tr in all_tr]); print(f"ALL_TRADES net_mean={rr.mean():.6f} med={np.median(rr):.6f}")
print("HANDLING Cf前向填充/缺失收益0/elig要求traded不新入/到期未交易顺延/窗末冻结价强制平仓扣0.5%/无-100%核销")
print("VERDICT 退市股在宇宙内未删历史,但官方退市日缺失仅代理分档,长停不可分;遇退市按冻结价处理偏乐观,formal_pass=0")
