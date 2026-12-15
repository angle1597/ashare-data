#!/usr/bin/env python3
"""4224 涨停封死买不进成交可行性审计(formal_pass=0,只审计不改规格)。
本地面板 data-3y 日线(2023-12-12..2026-12-14)。两条主线信号:
 62候选: elig(主板宇宙/有成交/上市>=120日/C>=3/PIT非ST/近61日无|ret|>25%/特征有限)
   中 r20截面分位>0.6 & amt20分位<=0.2 & off60(C/60日最高-1)分位<=0.2;
   另报爆发日变体(当日候选数>20整日不进,候选数<=20)。
 W4: t首板涨停(收盘涨幅>=9.8%且t-1,t-2无涨停)&rp60<=0.5&非ST&C>=3 的带前候选池,
   及中心格 band(gap[-4%,-3%],n=110对账4221)。
封死定义(入场日en=t+1): 主口径 开盘封涨停 O[en]/C[t]-1>=9.5%;
 严格一字 = 主口径且 (H[en]-L[en])/C[t]<=0.1%; 附 >=9.8% 计数。
收益(T+1可执行,扣0.5%往返): 62 en开盘买 en+10收盘卖; W4 en开盘买 t+2收盘卖。
三处理: naive=封死也按开盘价假装买入; excl_cash=封死槽位现金0收益(权重保留);
 excl_renorm=剔除封死后当日篮子内等权再归一; defer=顺延至en..en+5内首个非封死开盘买入
 (持有期自实际入场日起算同长),5日内无可买则剔除再归一。
终值=信号日篮子(当日候选等权net)逐日连乘 prod(1+basket_net),重叠持有未建模资金占用,
 非组合模拟;另报逐事件net均值/中位。试验计数=1(审计口径预固定,不扫阈值/不设门)。
参考4095/4153的62候选封涨停2.22%口径未核实(本地无该两号文件),本项只报本地实测并单列信号日收盘封板占比对照。
"""
import pathlib
import numpy as np, pandas as pd
from collections import defaultdict, Counter
SRC=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(SRC,usecols=["date","code","open","high","low","close","volume","amount","isST"],dtype={"code":str})
df["code"]=df["code"].str.zfill(6); days=sorted(df["date"].unique()); T=len(days)
def piv(c): return df.pivot(index="date",columns="code",values=c).reindex(days)
C,O,H,L,ISST,AMT,V=[piv(c) for c in ["close","open","high","low","isST","amount","volume"]]
Cv,Ov,Hv,Lv=C.values,O.values,H.values,L.values; codes=list(C.columns)
print(f"DATA rows={len(df)} days={T} {days[0]}..{days[-1]} codes={len(codes)} src=data-3y csv.gz")
print("SEALED 主口径 O[en]/C[t]-1>=9.5%; 严格一字=主口径&(H-L)[en]/C[t]<=0.1%; 附>=9.8%")
print("HOLD 62: en=t+1开盘买 en+10收盘卖; W4: en=t+1开盘买 t+2收盘卖; net=gross-0.5%往返")
print("TREAT naive假装买入/excl_cash封死槽现金0/excl_renorm剔除再归一/defer顺延<=5日首个非封死开盘(持有同长,无则剔除)")
print("TERMINAL 信号日篮子等权net逐日连乘(重叠未建模,非组合模拟); trial_count=1 只审计")
ret=(C/C.shift(1)-1); retv=ret.values
gap=np.full_like(Cv,np.nan); gap[:-1]=Ov[1:]/Cv[:-1]-1          # gap[t]=次日开盘跳空
rng_next=np.full_like(Cv,np.nan); rng_next[:-1]=(Hv[1:]-Lv[1:])/Cv[:-1]
sealed_next=(gap>=0.095); oneword_next=sealed_next&(rng_next<=0.001); sealed98_next=(gap>=0.098)

# ---- 62候选 ----
amt20=AMT.rolling(20).mean(); r20=C/C.shift(20)-1
off60=C/H.rolling(60).max()-1
traded=np.isfinite(Cv)&(np.nan_to_num(V.values)>0)
nhist=np.cumsum(traded,0)
bad60=pd.DataFrame((ret.abs()>0.25).values).rolling(61).sum().values
elig=traded&(nhist>=120)&(Cv>=3)&(ISST.values==0)&(bad60==0)&np.isfinite(r20.values)&np.isfinite(off60.values)&(amt20.values>0)
def pct(x,el):
    P=np.full(x.shape,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
cand62=elig&(pct(r20.values,elig)>0.6)&(pct(amt20.values,elig)<=0.2)&(pct(off60.values,elig)<=0.2)
cnt62=cand62.sum(1)
cand62_burst=cand62&(cnt62<=20)[:,None]
print(f"FUNNEL62 elig_day_median={int(np.median(elig.sum(1)[200:]))} cand_total={int(cnt62.sum())} cand_days={int((cnt62>0).sum())} burst_days_gt20={int((cnt62>20).sum())} burst_cand={int(cand62_burst.sum())}")

# ---- W4 ----
limit=(ret>=0.098).fillna(False).values
lim=limit.copy(); lim[1:]&=~limit[:-1]; lim[2:]&=~limit[:-2]; lim[:2]=False
lo60=C.rolling(60).min(); hi60c=C.rolling(60).max()
rp60=((C-lo60)/(hi60c-lo60).replace(0,np.nan)).values
w4cand=lim&(ISST.values==0)&(Cv>=3)&np.isfinite(rp60)&(rp60<=0.5)
w4band=w4cand&(gap>=-0.04)&(gap<=-0.03)
print(f"FUNNEL_W4 cand_pool={int(w4cand.sum())} band={int(w4band.sum())} band_vs4221_diff={int(w4band.sum())-110}")

def audit(name,mask,hold):
    """hold: 入场en到出场收盘的交易日数(62=10,W4=1即t+2)。只纳入en与naive出场价有限的事件。"""
    ev=[]  # (t,j,sealed,oneword,net_naive,net_defer or nan,delay or -1)
    n_raw=int(mask.sum()); n_noentry=0; n_noexit=0
    for t in range(T-1):
        for j in np.where(mask[t])[0]:
            en=t+1
            if not (np.isfinite(Ov[en,j]) and Ov[en,j]>0): n_noentry+=1; continue
            ex=en+hold
            if ex>=T or not (np.isfinite(Cv[ex,j]) and Cv[ex,j]>0): n_noexit+=1; continue
            net=float(Cv[ex,j]/Ov[en,j]-1-0.005)
            # defer: en..en+5 首个非封死开盘(gap vs 前收<9.5%)
            net_d=np.nan; delay=-1
            for d in range(0,6):
                e2=en+d
                if e2>=T or e2+hold>=T: break
                if not (np.isfinite(Ov[e2,j]) and Ov[e2,j]>0 and np.isfinite(Cv[e2-1,j]) and Cv[e2-1,j]>0): continue
                if Ov[e2,j]/Cv[e2-1,j]-1>=0.095: continue
                if not (np.isfinite(Cv[e2+hold,j]) and Cv[e2+hold,j]>0): continue
                net_d=float(Cv[e2+hold,j]/Ov[e2,j]-1-0.005); delay=d; break
            ev.append((t,int(j),bool(sealed_next[t,j]),bool(oneword_next[t,j]),bool(sealed98_next[t,j]),net,net_d,delay))
    n=len(ev); ns=sum(e[2] for e in ev); no=sum(e[3] for e in ev); n98=sum(e[4] for e in ev)
    sig_close_sealed=int((mask&(retv>=0.095)).sum())
    print(f"AUDIT {name} raw={n_raw} no_entry_open={n_noentry} no_exit={n_noexit} events={n} "
          f"sealed_open={ns} sealed_share%={100*ns/n:.4f} oneword={no} oneword_share%={100*no/n:.4f} "
          f"sealed98={n98} sealed98_share%={100*n98/n:.4f} signal_close_sealed_share%={100*sig_close_sealed/max(n_raw,1):.4f}")
    if ev:
        print(f"RANGE {name} signal {days[ev[0][0]]}..{days[ev[-1][0]]} signal_days={len(set(e[0] for e in ev))}")
    # 分年封死占比
    byy=defaultdict(lambda:[0,0])
    for e in ev:
        y=days[e[0]][:4]; byy[y][0]+=1; byy[y][1]+=e[2]
    print(f"YEAR {name} "+" ".join(f"{y}:n={v[0]},sealed={v[1]}({100*v[1]/v[0]:.2f}%)" for y,v in sorted(byy.items())))
    # 封死 vs 非封死 naive net
    for lab,sel in [("sealed",[e for e in ev if e[2]]),("nonsealed",[e for e in ev if not e[2]])]:
        if sel:
            a=np.array([e[5] for e in sel])
            print(f"NET {name} {lab} n={len(sel)} mean%={100*a.mean():+.4f} median%={100*np.median(a):+.4f} win%={100*(a>0).mean():.2f}")
    delays=Counter(e[7] for e in ev if e[2])
    print(f"DEFER {name} sealed_delay_dist={dict(sorted(delays.items()))} (delay=-1为5日内无可买/无出场)")
    # 篮子终值四处理
    byd=defaultdict(list)
    for e in ev: byd[e[0]].append(e)
    terms={}
    for treat in ["naive","excl_cash","excl_renorm","defer"]:
        prod=1.0; used_days=0; used_ev=0
        for t in sorted(byd):
            g=byd[t]
            if treat=="naive": vals=[e[5] for e in g]
            elif treat=="excl_cash": vals=[0.0 if e[2] else e[5] for e in g]
            elif treat=="excl_renorm": vals=[e[5] for e in g if not e[2]]
            else: vals=[e[6] if e[2] else e[5] for e in g if not (e[2] and not np.isfinite(e[6]))]
            if not vals: continue
            prod*=1.0+float(np.mean(vals)); used_days+=1; used_ev+=len(vals)
        terms[treat]=prod
        print(f"TERM {name} {treat} terminal={prod:.6f} basket_days={used_days} events_used={used_ev}")
    # 非重叠终值: 贪心取间隔>=hold+1的信号日篮子连乘(消除重叠杠杆伪影)
    for treat in ["naive","excl_cash","excl_renorm","defer"]:
        prod=1.0; last=-10**9; used=0
        for t in sorted(byd):
            if t-last<hold+1: continue
            g=byd[t]
            if treat=="naive": vals=[e[5] for e in g]
            elif treat=="excl_cash": vals=[0.0 if e[2] else e[5] for e in g]
            elif treat=="excl_renorm": vals=[e[5] for e in g if not e[2]]
            else: vals=[e[6] if e[2] else e[5] for e in g if not (e[2] and not np.isfinite(e[6]))]
            if not vals: continue
            prod*=1.0+float(np.mean(vals)); last=t; used+=1
        print(f"TERM_NO {name} {treat} terminal_nonoverlap={prod:.6f} basket_days={used}")
    a=np.array([e[5] for e in ev])
    print(f"EVENT {name} naive_mean%={100*a.mean():+.4f} naive_median%={100*np.median(a):+.4f} "
          f"term_excl_cash_vs_naive%={100*(terms['excl_cash']/terms['naive']-1):+.4f} "
          f"term_excl_renorm_vs_naive%={100*(terms['excl_renorm']/terms['naive']-1):+.4f} "
          f"term_defer_vs_naive%={100*(terms['defer']/terms['naive']-1):+.4f}")
    return ev

audit("62_all",cand62,10)
audit("62_burst_le20",cand62_burst,10)
audit("W4_candpool",w4cand,1)
evb=audit("W4_band",w4band,1)
# W4 band 逐笔复利对账4221(顺序复利1.018906)
prod=float(np.prod([1+e[5] for e in evb]))
print(f"RECON W4_band sequential_prod={prod:.6f} vs4221=1.018906 diff={prod-1.018906:+.6f}")
print("NOTE 4095/4153的62候选封涨停2.22%本地无文件、口径未核实; 本地信号日收盘封板占比见AUDIT行signal_close_sealed_share")
print("NOTE 开盘封涨停为日线代理: 竞价排队/封单量/盘中开板后可买性未核实; 顺延5日为审计假设非规格")
print("formal_pass=0")
