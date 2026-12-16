#!/usr/bin/env python3
"""5276 K2复核: 主板等权2021-01~2026-11终值逐口径重算对账.
锚: 5217/5222 ALL含退市毛1.3631; 旧锚约1.44/1.41-1.44带.
维度: 宇宙(主板3446/PIT isST/价>=3当日vs滞后/含退市vs幸存者)、
再平衡频率(日均值收益版锚 + 日/周/月/季/年/买入持有之持有版)、
毛/净成本(漂移换手0.25/0.5/1%)、起止日. 打印漏斗与逐年.
formal_pass=0 只审计. 依赖本地面板 cache_full5_v2 + bs_aligned_v2."""
import os, datetime as dt, math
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
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
s=days.index("2021-01-04"); e=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window {days[s]}..{days[e]} days={e-s+1} prev_close={days[s-1]}")
def lag(m):
    o=np.zeros_like(m); o[1:]=m[:-1]; return o
nhist=np.cumsum(traded,0)
# 幸存者: 窗末20日有成交 (5209同代理)
surv=np.zeros(N,bool); surv[np.where(traded[e-19:e+1].any(0))[0]]=True
VAR={
 "ALL_incl_delisted": main&traded&~bad,
 "exST_sameday": main&traded&~bad&~ISST,
 "exST_lag1_PIT": main&traded&~bad&lag(~ISST),
 "price3_sameday": main&traded&~bad&(Cf>=3),
 "price3_lag1_PIT": main&traded&~bad&lag(Cf>=3),
 "FILT_sameday_nonST_p3": main&traded&~bad&~ISST&(Cf>=3),
 "FILT_lag1_nonST_p3_PIT": main&traded&~bad&lag(~ISST&(Cf>=3)),
 "PIT_lag1_hist120": lag(main&traded&~ISST&(Cf>=3)&(nhist>=120))&traded&~bad,
 "ALL_survivor_only": main&traded&~bad&surv[None,:],
 "FILT_survivor_only": main&traded&~bad&~ISST&(Cf>=3)&surv[None,:],
}
def series(mask,a=s,b=e):
    vals=np.zeros(b-a+1); tos=np.zeros(b-a+1); ns=np.zeros(b-a+1,int)
    for i,t in enumerate(range(a,b+1)):
        idx=np.where(mask[t])[0]; ns[i]=len(idx)
        if len(idx)==0: continue
        r=Rc[t,idx]; vals[i]=r.mean()
        tos[i]=0.5*np.abs(1/len(idx)-(1/len(idx))*(1+r)/(1+r.mean())).sum()
    return vals,tos,ns
# 漏斗
win=slice(s,e+1)
print(f"FUNNEL panel_syms={N} main_prefix={int(main.sum())} nonmain={int((~main).sum())}")
print(f"FUNNEL avg_daily main_traded={ (main&traded)[win].sum(1).mean():.1f} "
      f"bad_absR25_excluded_avg={ (main&traded&bad)[win].sum(1).mean():.2f} "
      f"ALL_avgN={VAR['ALL_incl_delisted'][win].sum(1).mean():.1f}")
print(f"FUNNEL avg_daily ST_among_ALL={(VAR['ALL_incl_delisted']&ISST)[win].sum(1).mean():.1f} "
      f"price_lt3_among_ALL={(VAR['ALL_incl_delisted']&(Cf<3))[win].sum(1).mean():.1f} "
      f"FILT_sameday_avgN={VAR['FILT_sameday_nonST_p3'][win].sum(1).mean():.1f} "
      f"PIT_hist120_avgN={VAR['PIT_lag1_hist120'][win].sum(1).mean():.1f}")
print(f"FUNNEL survivor_last20d_traded_main={int((main&surv).sum())}/{int(main.sum())} "
      f"disappeared_proxy_main={int((main&~surv).sum())} (窗末20日无成交代理,非官方退市名单)")
res={}
for k,m in VAR.items():
    vals,tos,ns=series(m); nav=np.cumprod(1+vals)
    pk=np.maximum.accumulate(np.concatenate([[1.0],nav]))
    mdd=float((np.concatenate([[1.0],nav])/pk-1).min()); res[k]=(vals,tos,ns,float(nav[-1]),mdd)
    nets=[float(nav[-1]*np.prod(1-c*tos)) for c in (0.0025,0.005,0.01)]
    print(f"VAR {k:26s} gross={nav[-1]:.4f} net025/05/1={nets[0]:.4f}/{nets[1]:.4f}/{nets[2]:.4f} "
          f"mdd={mdd:.4f} avgN={ns.mean():.0f} empty={int((ns==0).sum())} driftTO={tos.mean():.5f} "
          f"diff_vs_ALL_pp={(nav[-1]-res.get('ALL_incl_delisted',(0,0,0,nav[-1]))[3])*100:+.2f}")
allg=res["ALL_incl_delisted"][3]
print(f"ANCHOR ALL gross={allg:.4f} vs5217/5222记录1.3631 diff={allg-1.3631:+.6f}")
assert abs(allg-1.3631)<5e-4
filt=res["FILT_sameday_nonST_p3"]; filt_net05=filt[3]*float(np.prod(1-0.005*filt[1]))
print(f"ANCHOR FILT_sameday gross={filt[3]:.4f} net05={filt_net05:.4f} vs记录1.5205/1.4320 "
      f"diff_gross={filt[3]-1.5205:+.6f} diff_net05={filt_net05-1.4320:+.6f}")
assert abs(filt_net05-1.4320)<5e-4
survg=res["ALL_survivor_only"][3]
print(f"ANCHOR ALL_survivor gross={survg:.4f} vs5209记录1.4497 diff={survg-1.4497:+.6f} old_anchor~1.44 diff_pp={(survg-1.44)*100:+.2f}")
# 分解 log
print(f"DECOMP log(FILT_sameday/ALL)={math.log(filt[3]/allg):.4f} log(FILT_lag1/ALL)={math.log(res['FILT_lag1_nonST_p3_PIT'][3]/allg):.4f} "
      f"log(price3_sameday/price3_lag1)={math.log(res['price3_sameday'][3]/res['price3_lag1_PIT'][3]):.4f} "
      f"log(exST_sameday/ALL)={math.log(res['exST_sameday'][3]/allg):.4f} log(survivor/ALL)={math.log(survg/allg):.4f}")
print(f"DECOMP band141_144_gap_vs_ALL_pp low={(1.41-allg)*100:+.2f} high={(1.44-allg)*100:+.2f} "
      f"FILT_net05_in_band={1.41<=filt_net05<=1.44} survivor_gross_in_band={1.41<=survg<=1.44} "
      f"ALL_gross_in_band={1.41<=allg<=1.44} PIT_gross={res['PIT_lag1_hist120'][3]:.4f}_in_band={1.41<=res['PIT_lag1_hist120'][3]<=1.44}")
# 再平衡频率: 持有版(期初前收盘资格=主板&当日traded,等权买入,期内漂移,停牌/退市Cf冻结,|日|>25%不做截断处理注)
# 注: 与锚的日均值版差别=资格时点(前日vs当日)+bad截断; 单列daily_hold对齐量级
def periodic(period):
    # rebalance closes: s-1, then first close of each new period-1
    bounds=[s-1]
    for t in range(s,e+1):
        if period=="daily": key=t
        elif period=="weekly": key=dt.date.fromisoformat(days[t]).isocalendar()[:2]
        elif period=="monthly": key=days[t][:7]
        elif period=="quarterly": key=(days[t][:4],(int(days[t][5:7])-1)//3)
        elif period=="yearly": key=days[t][:4]
        elif period=="buyhold": key=0
        prev_t=t-1
        if t>s:
            if period=="daily": pkey=prev_t
            elif period=="weekly": pkey=dt.date.fromisoformat(days[prev_t]).isocalendar()[:2]
            elif period=="monthly": pkey=days[prev_t][:7]
            elif period=="quarterly": pkey=(days[prev_t][:4],(int(days[prev_t][5:7])-1)//3)
            elif period=="yearly": pkey=days[prev_t][:4]
            else: pkey=0
            if key!=pkey: bounds.append(t-1)
    bounds=sorted(set(bounds)); nav=1.0; tos=[]; ns=[]
    daily=np.zeros(e-s+1)
    for bi,b0 in enumerate(bounds):
        b1=bounds[bi+1] if bi+1<len(bounds) else e
        idx=np.where(main&traded[b0]&np.isfinite(Cf[b0])&(Cf[b0]>0))[0]; ns.append(len(idx))
        if len(idx)==0: continue
        rel=Cf[b0+1:b1+1][:,idx]/Cf[b0,idx]  # 冻结价=>停牌/消失后收益0,非清仓回收
        seg=rel.mean(1); prev=np.concatenate([[1.0],seg[:-1]])
        daily[b0+1-s:b1+1-s]=seg/prev-1
        nav*=float(seg[-1])
        w_end=(rel[-1]/rel[-1].sum()) if bi+1<len(bounds) else None
        if w_end is not None:
            nb=bounds[bi+1]; idx2=np.where(main&traded[nb]&np.isfinite(Cf[nb])&(Cf[nb]>0))[0]
            w_new=np.zeros(N); w_new[idx2]=1/len(idx2); w_old=np.zeros(N); w_old[idx]=w_end
            tos.append(0.5*np.abs(w_new-w_old).sum())
    return nav,daily,np.mean(ns),len(bounds),(float(np.mean(tos)) if tos else 0.0),float(np.sum(tos))
for p in ["daily","weekly","monthly","quarterly","yearly","buyhold"]:
    nav,daily,avgN,nb,to_mean,to_sum=periodic(p)
    net05=nav*(1-0.005)**(to_sum)  # 近似: 总单边换手*0.5%复利拖累(持有版,非锚口径)
    yr={y:float(np.prod(1+daily[[i for i,x in enumerate(days[s:e+1]) if int(x[:4])==y]])) for y in range(2021,2027)}
    print(f"REBAL {p:9s} gross_hold={nav:.4f} approx_net05_turnover={net05:.4f} rebal_closes={nb} avgN_at_rebal={avgN:.0f} "
          f"turnover_per_rebal={to_mean:.4f} turnover_total={to_sum:.4f} yearly="+" ".join(f"{y}={yr[y]:.4f}" for y in yr))
print("REBAL_NOTE 持有版资格=再平衡前收盘traded、无bad截断、消失股冻结价;与锚日均值版(当日traded&~bad)口径不同,daily_hold仅对齐量级,不替代1.3631锚")
# 起止日敏感性 (ALL日均值版)
for a_lab,a in [("2021-01-04含首日",s),("2021-01-05",days.index("2021-01-05")),("2021-02-01",days.index("2021-02-01"))]:
    for b_lab,b in [("2026-11-30",e),("2026-10-30",max(i for i,x in enumerate(days) if x<="2026-10-30")),
                    ("2026-12-08面板末",T-1)]:
        v,_,_=series(VAR["ALL_incl_delisted"],a,b)
        print(f"WINDOW ALL {a_lab}..{b_lab} days={b-a+1} gross={float(np.prod(1+v)):.4f}")
# 逐年/两段/周t 主变体
for k in ["ALL_incl_delisted","FILT_sameday_nonST_p3","PIT_lag1_hist120","ALL_survivor_only"]:
    vals=res[k][0]; dd=days[s:e+1]
    yr={y:float(np.prod(1+vals[[i for i,x in enumerate(dd) if int(x[:4])==y]])) for y in range(2021,2027)}
    seg=[float(np.prod(1+vals[[i for i,x in enumerate(dd) if a<=int(x[:4])<=b]])) for a,b in [(2021,2023),(2024,2026)]]
    wk={}
    for i,t in enumerate(range(s,e+1)):
        key=dt.date.fromisoformat(days[t]).isocalendar()[:2]; wk[key]=wk.get(key,0.0)+math.log1p(vals[i])
    a=np.array([wk[x] for x in sorted(wk)])
    print(f"YEARLY {k} "+" ".join(f"{y}={yr[y]:.4f}" for y in yr)+
          f" | 2021-23={seg[0]:.4f} 2024-26={seg[1]:.4f} weekly_n={len(a)} t={a.mean()/(a.std(ddof=1)/math.sqrt(len(a))):.4f}")
print("CAVEAT 粗复权|单日|>25%置0(锚版)、分红未精确复权、消失代理非官方退市名单、旧锚1.44原始成分未核实;净成本为漂移换手模型非真实成交")
print("formal_pass=0 (K2基准复核,无新候选,不报过线)")
