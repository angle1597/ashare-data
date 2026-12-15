#!/usr/bin/env python3
"""4221 W4滑点敏感性: 单边0.25/0.5/1/1.5%下终值与周t, 找盈亏平衡点(只测算, formal_pass=0)。
口径全复用4209/4204/4199/4194/4189: t涨停>=9.8%近似且t-1,t-2无涨停, rp60<=0.5, PIT非ST, C>=3, 主板;
 t+1开盘gap[-4%,-3%]买, t+2收盘卖(T+1可执行), 基准net0=gross-0.5%往返成本, band=110对账。
本项单边滑点s in {0,0.25,0.5,1,1.5}%为0.5%往返之外的额外单边滑点(买+卖各s, 往返2s):
 net_s = gross - 0.005 - 2s = net0 - 2s, 不与基准0.5%双计(s=0即基准)。
分期按入场日: 全期/2024/2025/2026H1(2026-01..06)/2026H2(2026-07起)。
每档报净均值(逐笔等权)、周t(入场日ISO年-周分组, 周内等权平均m_i, t=mean(m)/(sd(m,ddof=1)/sqrt(W)))、
 终值(逐笔等权复利 prod(1+net_s_i), 按入场日/代码顺序逐笔全仓复利, 忽略同周重叠/资金占用, 非组合模拟)。
盈亏平衡: 净均值=0解析解 s_mean=mean(net0)/2; 终值=1数值解 prod(1+net0_i-2s)=1 二分法(单调递减, 区间[-0.5,0.5], 容差1e-12)。
 只测算, 不据此改规格/不设门/不跑五线与奇偶分半, 试验计数=1(5档为预固定敏感性格, 非阈值扫描选优)。
数据源仅本地 ~/workspace/data-3y 日线。"""
import pathlib, datetime, math
import numpy as np, pandas as pd
from collections import defaultdict
SRC=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(SRC,usecols=["date","code","open","close","isST"],dtype={"code":str})
df["code"]=df["code"].str.zfill(6); days=sorted(df["date"].unique())
print(f"DATA rows={len(df)} days={len(days)} {days[0]}..{days[-1]} codes={df['code'].nunique()} src=data-3y csv.gz")
print("CENTER 同4209/4204/4199/4194/4189 limit>=9.8% & t-1,t-2无涨停 & rp60<=0.5 & 非ST & C>=3 & gap[-4%,-3%] 买t+1开盘卖t+2收盘 cost=0.5%往返 trial_count=1(只测算)")
print("SLIP s in {0,0.25,0.5,1,1.5}% 额外单边滑点(买+卖各s,往返2s); net_s=gross-0.005-2s=net0-2s; s=0为基准(已扣0.5%往返), 不双计")
print("PERIOD 按入场日 全期/2024/2025/2026H1(2026-01..06)/2026H2(2026-07起)")
print("METRIC 净均值=逐笔等权mean(net_s); 周t: 入场日ISO年-周分组周内等权m_i, t=mean(m)/(sd(m,ddof=1)/sqrt(W)); 终值=prod(1+net_s_i)逐笔等权复利(忽略重叠,非组合模拟)")
print("BREAKEVEN 净均值=0: s=mean(net0)/2解析解; 终值=1: prod(1+net0_i-2s)=1二分法[-0.5,0.5]容差1e-12; s<0表示基准已亏, 需负滑点(返点)才回本")
print("NOTE 涨停>=9.8%近似; prev_close/除权口径未核实(4184样本pc_mismatch=0,经4209转引); 竞价以开盘代理, 真实滑点未核实, 本项为假定滑点测算")
def piv(c): return df.pivot(index="date",columns="code",values=c).reindex(days)
C,O,ISST=piv("close"),piv("open"),piv("isST"); codes=list(C.columns)
ret=C/C.shift(1)-1; limit=(ret>=0.098).fillna(False)
lo60=C.rolling(60,min_periods=60).min(); hi60=C.rolling(60,min_periods=60).max()
rp60=(C-lo60)/(hi60-lo60).replace(0,np.nan); Cv,Ov=C.values,O.values
trades=[]; funnel=defaultdict(int)
for ti in range(2,len(days)-2):
    entry=days[ti+1]
    lim=limit.iloc[ti].values & ~limit.iloc[ti-1].values & ~limit.iloc[ti-2].values
    funnel["limit_first"]+=int(lim.sum())
    ok=lim & (ISST.iloc[ti].values==0) & (Cv[ti]>=3); funnel["nonST_price3"]+=int(ok.sum())
    rp=rp60.iloc[ti].values; ok2=ok & np.isfinite(rp) & (rp<=0.5); funnel["rp60_le_0.5"]+=int(ok2.sum())
    gap=Ov[ti+1]/Cv[ti]-1; ok3=ok2 & np.isfinite(gap); funnel["gap_finite_cand"]+=int(ok3.sum())
    band=ok3 & (gap>=-0.04) & (gap<=-0.03); funnel["band"]+=int(band.sum())
    for j in np.where(band)[0]:
        c1,c2=Ov[ti+1,j],Cv[ti+2,j]
        if not all(np.isfinite(x) and x>0 for x in (c1,Cv[ti+1,j],c2)): continue
        gross=float(c2/c1-1)
        trades.append(dict(entry=entry,exit=days[ti+2],code=codes[j],gross=gross,net0=gross-0.005))
trades.sort(key=lambda x:(x["entry"],x["code"]))
print(f"FUNNEL limit_first={funnel['limit_first']} nonST_price3={funnel['nonST_price3']} rp60_le_0.5={funnel['rp60_le_0.5']} gap_finite_cand={funnel['gap_finite_cand']} band={funnel['band']} trades={len(trades)}")
print(f"RECON band={funnel['band']} vs4209_band=110 diff={funnel['band']-110} trades={len(trades)} entry_range={trades[0]['entry']}..{trades[-1]['entry']}")

def period_of(e):
    if e[:4]=="2024": return "2024"
    if e[:4]=="2025": return "2025"
    if e[:4]=="2026" and e[5:7]<="06": return "2026H1"
    if e[:4]=="2026": return "2026H2"
    return "OTHER"
periods=["ALL","2024","2025","2026H1","2026H2"]
groups={p:([x for x in trades] if p=="ALL" else [x for x in trades if period_of(x["entry"])==p]) for p in periods}
other=[x for x in trades if period_of(x["entry"])=="OTHER"]
print("PERIOD_N "+" ".join(f"{p}:n={len(groups[p])}" for p in periods)+f" OTHER:n={len(other)}")
for p in periods:
    g=groups[p]
    if g: print(f"PERIOD_RANGE {p} {g[0]['entry']}..{g[-1]['entry']} n={len(g)}")

def week_t(g, s):
    byw=defaultdict(list)
    for x in g: byw[datetime.date.fromisoformat(x["entry"]).isocalendar()[:2]].append(x["net0"]-2*s)
    m=np.array([np.mean(v) for v in byw.values()]); W=len(m)
    if W<2: return W, float(m.mean()) if W else float("nan"), float("nan"), float("nan")
    sd=float(m.std(ddof=1)); t=float(m.mean())/(sd/math.sqrt(W)) if sd>0 else float("nan")
    return W, float(m.mean()), sd, t

def terminal(net0, s):
    return float(np.prod(1.0+net0-2*s))

def be_terminal(net0):
    # f(s)=log prod(1+net0-2s); 单调递减; 二分
    def f(s):
        v=1.0+net0-2*s
        if np.any(v<=0): return -1e18
        return float(np.sum(np.log(v)))
    lo,hi=-0.5,0.5
    flo,fhi=f(lo),f(hi)
    if not (flo>0 and fhi<0): return float("nan")
    for _ in range(200):
        mid=(lo+hi)/2
        if f(mid)>0: lo=mid
        else: hi=mid
        if hi-lo<1e-12: break
    return (lo+hi)/2

slips=[0.0,0.0025,0.005,0.01,0.015]
print("TABLE period s_oneway% roundtrip_extra% n weeks net_mean% week_mean% week_sd% week_t terminal")
for p in periods:
    g=groups[p]; net0=np.array([x["net0"] for x in g])
    for s in slips:
        net=net0-2*s; W,wm,wsd,wt=week_t(g,s); term=terminal(net0,s)
        print(f"ROW {p} s%={s*100:.2f} extra_rt%={2*s*100:.2f} n={len(g)} W={W} net_mean%={net.mean()*100:+.4f} week_mean%={wm*100:+.4f} week_sd%={wsd*100:.4f} week_t={wt:+.4f} terminal={term:.6f}")
print("BREAKEVEN_TABLE period n mean_net0% s_mean_be% terminal0 s_term_be% check_mean_at_be% check_term_at_be")
for p in periods:
    g=groups[p]; net0=np.array([x["net0"] for x in g])
    s_mean=float(net0.mean()/2); s_term=be_terminal(net0)
    print(f"BE {p} n={len(g)} mean_net0%={net0.mean()*100:+.4f} s_mean_be%={s_mean*100:+.4f} terminal0={terminal(net0,0.0):.6f} s_term_be%={s_term*100:+.4f} check_mean%={(net0.mean()-2*s_mean)*100:+.6f} check_term={terminal(net0,s_term):.6f}")
# 增量核对: 相邻档净均值差应恒为-2*ds; 周t分子同步平移
print("CHECK net_mean每档差: s每+0.25pp净均值-0.50pp, +0.5pp档-1.00pp (解析恒等, 见ROW)")
print("NOTE 只测算: 未改规格/未设门/未跑五线与奇偶分半, 不报过线; 终值为逐笔复利忽略同周重叠与资金占用, 非真实组合终值")
print("formal_pass=0")
