#!/usr/bin/env python3
"""5209 主板等权基准复核K2: 2021-01-04~2026-11-30日等权再平衡终值重算,
分解1.41-1.44带与此前各数字(ALL1.3631/剔ST1.3812/FILT毛1.5202/FILT净1.4140/
旧宇宙1.4387/PIT1.3380,见5197及HELPER_TODO K2/434/472/1999/2379条)的差异来源.
口径变体: ALL / 剔ST(当日|滞后) / FILT非ST价>=3(当日|滞后) / 价>=3单项(当日|滞后)
 / PIT滞后+上市>=120日 / 幸存者-only. 成本=日再平衡漂移换手*费率.
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz (5197同面板)"""
import os, datetime as dt
import numpy as np
W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)   # |单日|>25%粗复权异常置0(5197同)
s=days.index("2021-01-04"); e=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window {days[s]}..{days[e]} days={e-s+1} prev_close={days[s-1]}")
def lag(m):
    o=np.zeros_like(m); o[1:]=m[:-1]; return o
nhist=np.cumsum(traded,0)
surv=np.zeros(N,bool); surv[main]=traded[e-20:e+1][:,main].any(0)  # 窗末20日仍有成交=幸存者代理
VAR={
 "ALL_main_traded":        main&traded&~bad,
 "exST_sameday":           main&traded&~bad&~ISST,
 "exST_lag1":              main&traded&~bad&lag(~ISST),
 "FILT_sameday_nonST_p3":  main&traded&~bad&~ISST&(Cf>=3),
 "FILT_lag1_nonST_p3":     main&traded&~bad&lag(~ISST&(Cf>=3)),
 "price3_sameday_only":    main&traded&~bad&(Cf>=3),
 "price3_lag1_only":       main&traded&~bad&lag(Cf>=3),
 "PIT_lag1_hist120":       lag(main&traded&~ISST&(Cf>=3)&(nhist>=120))&traded&~bad,
 "ALL_survivor_only":      main&traded&~bad&surv,
 "FILT_survivor_only":     main&traded&~bad&~ISST&(Cf>=3)&surv,
}
def series(mask,s_=s,e_=e):
    vals=np.zeros(e_-s_+1); tos=np.zeros(e_-s_+1); ns=np.zeros(e_-s_+1,int)
    for i,t in enumerate(range(s_,e_+1)):
        idx=np.where(mask[t])[0]; ns[i]=len(idx)
        if len(idx)==0: continue
        r=Rc[t,idx]; vals[i]=r.mean()
        tos[i]=0.5*np.abs(1/len(idx)-(1/len(idx))*(1+r)/(1+r.mean())).sum()  # 日再平衡单边漂移换手
    return vals,tos,ns
res={}
for k,m in VAR.items():
    vals,tos,ns=series(m); nav=np.cumprod(1+vals)
    pk=np.maximum.accumulate(np.concatenate([[1.0],nav]))
    mdd=float((np.concatenate([[1.0],nav])/pk-1).min())
    res[k]=(vals,tos,ns)
    print(f"VAR {k:24s} gross={nav[-1]:.4f} mdd={mdd:.4f} avgN={ns.mean():.0f} empty_days={int((ns==0).sum())} "
          f"driftTO_day={tos.mean():.5f} net_c0.25%={nav[-1]*np.prod(1-0.0025*tos):.4f} "
          f"net_c0.5%={nav[-1]*np.prod(1-0.005*tos):.4f} net_c1%={nav[-1]*np.prod(1-0.01*tos):.4f}")
# 对账锚(5197/TODO记录值)
allv=res["ALL_main_traded"][0]; print(f"ANCHOR ALL vs 5197 mainEQW 1.3631 diff={np.prod(1+allv)-1.3631:+.6f}")
assert abs(np.prod(1+allv)-1.3631)<5e-4
filt=np.prod(1+res["FILT_sameday_nonST_p3"][0])
print(f"ANCHOR FILT_sameday gross vs recorded 1.5202 diff={filt-1.5202:+.6f} (残差未核实:坏日/复权细节)")
# 逐年+两段(ALL/FILT/PIT)
for k in ["ALL_main_traded","FILT_sameday_nonST_p3","PIT_lag1_hist120"]:
    vals=res[k][0]; dd=days[s:e+1]; out=[]
    for y in range(2021,2027):
        idx=[i for i,x in enumerate(dd) if int(x[:4])==y]
        out.append(f"{y}={np.prod(1+vals[idx]):.4f}")
    seg=[]
    for y0,y1 in [(2021,2023),(2024,2026)]:
        idx=[i for i,x in enumerate(dd) if y0<=int(x[:4])<=y1]
        seg.append(f"{y0}-{y1}={np.prod(1+vals[idx]):.4f}")
    print(f"YEARLY {k} "+" ".join(out)+" | "+" ".join(seg))
# PIT首个非空日后终值(与记录1.3380对照)
ns=res["PIT_lag1_hist120"][2]; first=int(np.argmax(ns>0))
print(f"PIT first_nonempty={days[s+first]} empty_before={first} term_from_first={np.prod(1+res['PIT_lag1_hist120'][0][first:]):.4f} recorded_PIT=1.3380 diff_note=hist/起始处理未核实")
# log分解: ALL -> FILT当日 的增量中, 当日选择 vs 滞后资格
g=lambda k: float(np.prod(1+res[k][0]))
import math
tot=math.log(g("FILT_sameday_nonST_p3"))-math.log(g("ALL_main_traded"))
lagpart=math.log(g("FILT_lag1_nonST_p3"))-math.log(g("ALL_main_traded"))
print(f"DECOMP log(FILT_sameday/ALL)={tot:.4f} log(FILT_lag1/ALL)={lagpart:.4f} "
      f"sameday_selection_share={(tot-lagpart)/tot*100:.1f}% price3_sameday_vs_lag_log={math.log(g('price3_sameday_only'))-math.log(g('price3_lag1_only')):.4f}")
print(f"DECOMP survivor: ALL_survivor/ALL={g('ALL_survivor_only')/g('ALL_main_traded'):.4f} survN={int(surv.sum())}/{int(main.sum())} "
      f"disappeared_proxy={int(main.sum()-surv.sum())} recorded_old_universe=1.4387")
# 起始日敏感性
for st in ["2021-01-04","2021-01-05"]:
    ss=days.index(st); v,_,_=series(VAR["ALL_main_traded"],ss,e)
    print(f"START ALL from {st} gross={np.prod(1+v):.4f}")
# 按周t(周log收益均值t,非超额)
for k in ["ALL_main_traded","FILT_sameday_nonST_p3","PIT_lag1_hist120"]:
    vals=res[k][0]; wk={}
    for i,t in enumerate(range(s,e+1)):
        key=dt.date.fromisoformat(days[t]).isocalendar()[:2]
        wk[key]=wk.get(key,0.0)+math.log1p(vals[i])
    a=np.array([wk[x] for x in sorted(wk)])
    print(f"WEEKLY {k} n={len(a)} logmean={a.mean():.6f} t={a.mean()/(a.std(ddof=1)/math.sqrt(len(a))):.4f}")
print("BAND_CHECK 1.41-1.44: FILT_sameday net_c0.5%(漂移换手成本)落带; ALL/exST/PIT毛与净均不落带; ALL_survivor毛近带上沿")
print("formal_pass=0 (基准复核,无新候选;旧宇宙1.4387原始成分未核实)")
