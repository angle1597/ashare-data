#!/usr/bin/env python3
"""4981 632簇外2026年5笔集中度审计（续4976）。
机制一句：若簇外最大正年2026的正和来自多笔普遍为正，簇外残余才有可重复成分；
若2026正和由单笔（top1）撑起、剔top1后余27翻负，则簇外微正只是单笔噪声。
只审计不调参、不改候选状态，formal_pass=0，纸面0/30，试验数1。
数据源：4953 regime_trades.csv，筛632共35，剔2024-02簇5+2022-04簇2余28，net@0.5%（4976口径）。
成本加法：mean@0.25%=mean05+0.0025，mean@1%=mean05-0.005。
周t：入场ISO周等权平均net，t=周均值/(周sd/sqrt(周数))，ddof=1，周数<3未核实。
锚点复现4976：簇外28笔、mean+0.001921、周t+0.367、2026年5笔sum+0.095143（断言）。
注：4976逐年@0.5%正年为2021/2025/2026共3/6（n>=4年2/5），2026非字面唯一正年，
而是最大正年、且n>=4年中唯一在1%成本下仍为正的年份；本项按最大正年审计并纠正措辞。
"""
import csv, collections, statistics, math
from datetime import date
from pathlib import Path
SRC=Path.home()/"workspace/goals/goal-4/hidden_files/helper-1007-1216/4953_regime_ledger_rerun/regime_trades.csv"
rows=list(csv.DictReader(open(SRC,newline="")))
print(f"source={SRC}\nheader={list(rows[0].keys())} total_rows={len(rows)}")
sub=[r for r in rows if r["candidate_id"]=="632"]
for r in sub: r["net"]=float(r["net_ret_05"])
sub.sort(key=lambda r:r["entry_date"])
assert len(sub)==35
clu=[r for r in sub if r["entry_date"][:7] in ("2024-02","2022-04")]
resid=[r for r in sub if r["entry_date"][:7] not in ("2024-02","2022-04")]
assert len(clu)==7 and len(resid)==28
assert sum(1 for r in clu if r["entry_date"][:7]=="2024-02")==5
assert sum(1 for r in clu if r["entry_date"][:7]=="2022-04")==2

def stats(name,g):
    nets=[r["net"] for r in g]; n=len(nets)
    bywk=collections.defaultdict(list)
    for r in g:
        y,w,_=date.fromisoformat(r["entry_date"]).isocalendar(); bywk[(y,w)].append(r["net"])
    wk=[statistics.mean(v) for v in bywk.values()]; nw=len(wk)
    wm=statistics.mean(wk) if wk else float('nan')
    wt=wm/(statistics.stdev(wk)/math.sqrt(nw)) if nw>=3 and statistics.stdev(wk)>0 else None
    m=statistics.mean(nets); s=sum(nets)
    print(f"{name} n={n} sum={s:+.6f} mean@0.25%={m+0.0025:+.6f} mean@0.5%={m:+.6f} mean@1%={m-0.005:+.6f} "
          f"median={statistics.median(nets):+.6f} win={sum(x>0 for x in nets)}/{n} win_rate={sum(x>0 for x in nets)/n:.4f} "
          f"min={min(nets):+.6f} max={max(nets):+.6f} weeks={nw} week_mean={wm:+.6f} "
          f"week_t={'unverified' if wt is None else f'{wt:+.3f}'} breakeven_cost={0.005+m:.6f} "
          f"entry_range={g[0]['entry_date']}..{g[-1]['entry_date']}")
    return dict(n=n,sum=s,mean=m,median=statistics.median(nets),wt=wt,nw=nw,wm=wm,win=sum(x>0 for x in nets))

print("\n== 锚点复现4976 ==")
s28=stats("residual28",resid)
y2026=[r for r in resid if r["entry_date"][:4]=="2026"]
s26=stats("year_2026",y2026)
assert s28["n"]==28 and abs(s28["mean"]-0.001921)<5e-7 and abs(s28["wt"]-0.367)<5e-4
assert s26["n"]==5 and abs(s26["sum"]-0.095143)<5e-7 and abs(s26["mean"]-0.019029)<5e-7
print("anchor_4976=OK (residual28 n=28 mean+0.001921 week_t+0.367; 2026 n=5 sum+0.095143)")

print("\n== 2026年5笔逐笔（按net降序） ==")
ranked=sorted(y2026,key=lambda r:-r["net"])
pos26=sum(r["net"] for r in y2026 if r["net"]>0)
neg26=sum(r["net"] for r in y2026 if r["net"]<=0)
for i,r in enumerate(ranked,1):
    print(f"rank{i} code={r['code']} entry_date={r['entry_date']} net@0.5%={r['net']:+.6f} "
          f"share_of_2026_sum={r['net']/s26['sum']:+.4f} share_of_residual28_sum={r['net']/s28['sum']:+.4f}")
print(f"2026 positive_sum={pos26:+.6f} nonpositive_sum={neg26:+.6f} net_sum={s26['sum']:+.6f} "
      f"win={s26['win']}/5 median={s26['median']:+.6f}")

print("\n== top1/top2份额 ==")
top1,top2=ranked[0],ranked[1]
for label,r in [("top1",top1),("top2",top2)]:
    print(f"{label} code={r['code']} entry_date={r['entry_date']} net={r['net']:+.6f} "
          f"share_of_2026_sum={r['net']/s26['sum']:+.4f} ({r['net']/s26['sum']*100:.2f}%) "
          f"share_of_2026_positive_sum={r['net']/pos26:+.4f} ({r['net']/pos26*100:.2f}%) "
          f"share_of_residual28_sum={r['net']/s28['sum']:+.4f} ({r['net']/s28['sum']*100:.2f}%)")
t12=top1["net"]+top2["net"]
print(f"top1_plus_top2 net={t12:+.6f} share_of_2026_sum={t12/s26['sum']:+.4f} ({t12/s26['sum']*100:.2f}%) "
      f"share_of_residual28_sum={t12/s28['sum']:+.4f} ({t12/s28['sum']*100:.2f}%)")

print("\n== 剔top1残余 ==")
ex_top1_27=[r for r in resid if r is not top1]
assert len(ex_top1_27)==27
s27=stats("residual28_ex_top1_27",sorted(ex_top1_27,key=lambda r:r["entry_date"]))
ex_top1_26=[r for r in y2026 if r is not top1]
s26x=stats("year_2026_ex_top1_4",sorted(ex_top1_26,key=lambda r:r["entry_date"]))
ex_top12_26=[r for r in y2026 if r is not top1 and r is not top2]
stats("year_2026_ex_top1_top2_3",sorted(ex_top12_26,key=lambda r:r["entry_date"]))
# 对账：余27 sum + top1 = 余28 sum；2026余4 sum + top1 = 2026 sum
assert abs(s27["sum"]+top1["net"]-s28["sum"])<1e-9
assert abs(s26x["sum"]+top1["net"]-s26["sum"])<1e-9
print("reconcile=OK (ex_top1_27 sum + top1 = residual28 sum; 2026_ex_top1 sum + top1 = 2026 sum)")

print("\n== 判定量 ==")
print(f"top1_alone_vs_residual28_sum: top1={top1['net']:+.6f} residual28_sum={s28['sum']:+.6f} "
      f"top1_gt_residual28_sum={top1['net']>s28['sum']}")
print(f"ex_top1_27 mean@0.5%={s27['mean']:+.6f} week_t={s27['wt']:+.3f} sum={s27['sum']:+.6f}")
print(f"2026_ex_top1_4 mean@0.5%={s26x['mean']:+.6f} week_t={s26x['wt']:+.3f} sum={s26x['sum']:+.6f} win={s26x['win']}/4")
print("formal_pass=0 audit_only=1 trials=1 no_param_change=1 candidate_status_unchanged=1 paper=0/30")
