#!/usr/bin/env python3
"""4219 W4参数邻域稳健性: 中心格±1档共9格终值/周t热力表, 判断平台还是尖峰(formal_pass=0)。
口径复用4209: t涨停>=9.8%近似且t-1,t-2无涨停(首板), rp60=(C-60日低)/(60日高-低), PIT非ST(isST[t]==0), C[t]>=3, 主板;
 t+1开盘买、t+2收盘卖(T+1可执行), 扣0.5%往返成本, net=C[t+2]/O[t+1]-1-0.005。
中心格 gap[-4%,-3%] x rp60<=0.5; 邻域9格预先写死: gap三档[-5%,-4%]/[-4%,-3%]/[-3%,-2%] x rp60上限0.4/0.5/0.6, 其余不变。
 gap分档为无重叠划分: [-5%,-4%) / [-4%,-3%] / (-3%,-2%](中心格与4209逐字一致, 边界点归中心)。
每格报 n、净均值、周t(入场日ISO年-周分组、周内等权平均net的t统计)、终值(逐笔等权复利=按入场日/代码序连乘(1+net_i),
 非组合模拟: 同日多笔/持仓重叠未做资金约束, 仅作量级对照)、2026H2子段(入场日2026-07起)净均值与n。
只描述平台/尖峰, 不挑最优格、不据此改规格、不跑五线与奇偶分半; 试验计数=9格。
注意: rp60上限嵌套(0.4子集⊂0.5⊂0.6), 同一gap档三格样本重叠、非独立; gap三档互斥。
数据源仅本地 ~/workspace/data-3y 日线。"""
import pathlib, datetime
import numpy as np, pandas as pd
from collections import defaultdict
SRC=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(SRC,usecols=["date","code","open","close","isST"],dtype={"code":str})
df["code"]=df["code"].str.zfill(6); days=sorted(df["date"].unique())
print(f"DATA rows={len(df)} days={len(days)} {days[0]}..{days[-1]} codes={df['code'].nunique()} src=data-3y csv.gz")
print("CENTER 同4209 首板(limit>=9.8% & t-1,t-2无涨停) & rp60<=0.5 & PIT非ST & C>=3 & gap[-4%,-3%] 买t+1开盘卖t+2收盘 cost=0.5%")
print("GRID9 gap档[-5%,-4%)/[-4%,-3%]/(-3%,-2%] x rp60上限0.4/0.5/0.6 预先写死, 其余规则不变, trial_count=9")
print("METRIC 每格 n/净均值/周t(入场ISO周分组周内等权net均值的t)/终值(逐笔等权复利连乘(1+net), 非组合模拟)/2026H2净均值")
print("OVERLAP rp60嵌套: 0.4格样本⊂0.5格⊂0.6格, 同gap档三格非独立; gap三档互斥")
print("NOTE 涨停>=9.8%近似; prev_close/除权口径未核实(4184样本pc_mismatch=0经4209转引); 竞价以开盘代理滑点未核实")
def piv(c): return df.pivot(index="date",columns="code",values=c).reindex(days)
C,O,ISST=piv("close"),piv("open"),piv("isST"); codes=list(C.columns)
ret=C/C.shift(1)-1; limit=(ret>=0.098).fillna(False)
lo60=C.rolling(60,min_periods=60).min(); hi60=C.rolling(60,min_periods=60).max()
rp60=(C-lo60)/(hi60-lo60).replace(0,np.nan); Cv,Ov=C.values,O.values
# 一次收集全部候选(gap有限且在[-5%,-2%]、rp60<=0.6), 再按9格过滤; 中心漏斗与4209同法计数
cand=[]; funnel=defaultdict(int)
for ti in range(2,len(days)-2):
    entry=days[ti+1]
    lim=limit.iloc[ti].values & ~limit.iloc[ti-1].values & ~limit.iloc[ti-2].values
    funnel["limit_first"]+=int(lim.sum())
    ok=lim & (ISST.iloc[ti].values==0) & (Cv[ti]>=3); funnel["nonST_price3"]+=int(ok.sum())
    rp=rp60.iloc[ti].values; ok2=ok & np.isfinite(rp) & (rp<=0.5); funnel["rp60_le_0.5"]+=int(ok2.sum())
    gap=Ov[ti+1]/Cv[ti]-1; ok3=ok2 & np.isfinite(gap); funnel["gap_finite_cand"]+=int(ok3.sum())
    band=ok3 & (gap>=-0.04) & (gap<=-0.03); funnel["band"]+=int(band.sum())
    wide=ok & np.isfinite(rp) & (rp<=0.6) & np.isfinite(gap) & (gap>=-0.05) & (gap<=-0.02)
    for j in np.where(wide)[0]:
        c1,c2=Ov[ti+1,j],Cv[ti+2,j]
        if not all(np.isfinite(x) and x>0 for x in (c1,c2)): continue
        cand.append(dict(entry=entry,code=codes[j],gap=float(gap[j]),rp=float(rp[j]),
                         net=float(c2/c1-1)-0.005))
cand.sort(key=lambda x:(x["entry"],x["code"]))
print(f"FUNNEL_CENTER limit_first={funnel['limit_first']} nonST_price3={funnel['nonST_price3']} rp60_le_0.5={funnel['rp60_le_0.5']} gap_finite_cand={funnel['gap_finite_cand']} band={funnel['band']} (须复现4209 band=110)")
GAPS=[("[-5%,-4%)",lambda g:-0.05<=g<-0.04),("[-4%,-3%]",lambda g:-0.04<=g<=-0.03),("(-3%,-2%]",lambda g:-0.03<g<=-0.02)]
RPS=[0.4,0.5,0.6]
def stats(rows):
    net=np.array([r["net"] for r in rows]); n=len(rows)
    byw=defaultdict(list)
    for r in rows: byw[datetime.date.fromisoformat(r["entry"]).isocalendar()[:2]].append(r["net"])
    m=np.array([np.mean(v) for v in byw.values()]); W=len(m)
    wt=float(m.mean()/(m.std(ddof=1)/np.sqrt(W))) if W>1 and m.std(ddof=1)>0 else float("nan")
    term=float(np.prod(1+net)) if n else float("nan")
    h2=[r["net"] for r in rows if r["entry"]>="2026-07-01" and r["entry"][:4]=="2026"]
    return dict(n=n,mean=float(net.mean()) if n else float("nan"),W=W,week_mean=float(m.mean()) if W else float("nan"),
                week_t=wt,term=term,h2n=len(h2),h2mean=float(np.mean(h2)) if h2 else float("nan"),
                win=float((net>0).mean()) if n else float("nan"))
cells={}
print("GRID_TABLE gap_band rp60_cap n net_mean% weeks week_mean% week_t terminal_x win% h2_n h2_net_mean%")
for glab,gf in GAPS:
    for cap in RPS:
        rows=[r for r in cand if gf(r["gap"]) and r["rp"]<=cap]
        s=stats(rows); cells[(glab,cap)]=s
        tag=" CENTER" if glab=="[-4%,-3%]" and cap==0.5 else ""
        print(f"CELL gap={glab} rp60<={cap} n={s['n']} net_mean%={s['mean']*100:+.3f} weeks={s['W']} week_mean%={s['week_mean']*100:+.3f} week_t={s['week_t']:+.3f} terminal={s['term']:.4f}x win%={s['win']*100:.1f} h2_n={s['h2n']} h2_net_mean%={s['h2mean']*100:+.3f}{tag}")
cen=cells[("[-4%,-3%]",0.5)]
print(f"RECON center_n={cen['n']} vs4209_band=110 diff={cen['n']-110} center_h2_n={cen['h2n']} vs4209_h2=53 diff={cen['h2n']-53}")
# 热力表三张(行=gap档, 列=rp60上限)
for name,key,fmt in [("HEAT_NET_MEAN%","mean",lambda v:f"{v*100:+.3f}"),
                     ("HEAT_WEEK_T","week_t",lambda v:f"{v:+.3f}"),
                     ("HEAT_TERMINAL_X","term",lambda v:f"{v:.4f}"),
                     ("HEAT_N","n",lambda v:f"{v}"),
                     ("HEAT_H2_NET_MEAN%","h2mean",lambda v:f"{v*100:+.3f}")]:
    print(name+" rows=gap[-5,-4)/[-4,-3]/(-3,-2] cols=rp60<=0.4/0.5/0.6")
    for glab,_ in GAPS:
        print("  "+glab+" "+" ".join(fmt(cells[(glab,cap)][key]) for cap in RPS))
# 一致性描述计数: 9格符号
means=[cells[(g,c)]["mean"] for g,_ in GAPS for c in RPS]
wts=[cells[(g,c)]["week_t"] for g,_ in GAPS for c in RPS]
h2s=[cells[(g,c)]["h2mean"] for g,_ in GAPS for c in RPS]
terms=[cells[(g,c)]["term"] for g,_ in GAPS for c in RPS]
print(f"SIGN net_mean_pos={sum(1 for v in means if v>0)}/9 week_t_pos={sum(1 for v in wts if v>0)}/9 h2_mean_pos={sum(1 for v in h2s if v>0)}/9 terminal_gt1={sum(1 for v in terms if v>1)}/9")
print(f"RANGE net_mean% min={min(means)*100:+.3f} max={max(means)*100:+.3f} center={cen['mean']*100:+.3f} | week_t min={min(wts):+.3f} max={max(wts):+.3f} center={cen['week_t']:+.3f} | terminal min={min(terms):.4f} max={max(terms):.4f} center={cen['term']:.4f} | h2_mean% min={min(h2s)*100:+.3f} max={max(h2s)*100:+.3f} center={cen['h2mean']*100:+.3f}")
# 中心格在9格中的名次(只描述位置, 不挑最优)
for lab,vals,cv in [("net_mean",means,cen["mean"]),("week_t",wts,cen["week_t"]),("terminal",terms,cen["term"]),("h2_mean",h2s,cen["h2mean"])]:
    rank=1+sum(1 for v in vals if v>cv)
    print(f"CENTER_RANK {lab} rank={rank}/9 (1=最高, 只描述不挑最优)")
print("NOTE 只描述平台/尖峰: 未挑最优格/未改规格/未跑五线与奇偶分半, 不报过线; 终值为逐笔连乘非组合模拟(同日多笔与重叠持仓未做资金约束), 跨格n不同终值不可直接比优劣")
print("formal_pass=0")
