#!/usr/bin/env python3
"""4986 632簇外剔top1后27笔逐年残余（续4981）。
机制一句：若剔两簇、再剔2026 top1后余27仍有某年（尤其n>=4年）在三档成本下
普遍为正，簇外才留有可重复残余；若正年只剩小样本年或成本一升即翻负、周t近0，
则簇外无正残余、证据仍只在两簇内。
只审计不调参、不改候选状态，formal_pass=0，纸面0/30，试验数1。
统一标准：主板、含退市、剔真实ST（点时isST，缺失fail-closed）、T+1、
涨跌停成交限制、0.25/0.5/1%成本、按周等权t值、两段、对照组——本项沿用
4953台账口径不重筛，独立完整性未核实；过线须先代码末位奇偶分半两半各五线，
本项非过线判定、formal_pass=0。
数据源：4953 regime_trades.csv（299行），筛632共35，剔2024-02簇5+2022-04簇2
余28，再剔2026年top1（4981：600487,2026-11-05,+0.080279）余27，net@0.5%。
成本加法：mean@0.25%=mean05+0.0025，mean@1%=mean05-0.005（4976/4981口径）。
周t：入场ISO周等权平均net，t=周均值/(周sd/sqrt(周数))，ddof=1，周数<3未核实。
锚点复现4981：余27 sum-0.026488 mean-0.000981 周t+0.041；2026剔top1余4
sum+0.014864 mean+0.003716（断言）。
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
resid28=[r for r in sub if r["entry_date"][:7] not in ("2024-02","2022-04")]
assert len(clu)==7 and len(resid28)==28
assert sum(1 for r in clu if r["entry_date"][:7]=="2024-02")==5
assert sum(1 for r in clu if r["entry_date"][:7]=="2022-04")==2
y2026=[r for r in resid28 if r["entry_date"][:4]=="2026"]
top1=max(y2026,key=lambda r:r["net"])
assert top1["code"]=="600487" and top1["entry_date"]=="2026-11-05" and abs(top1["net"]-0.080279)<5e-7
resid27=sorted([r for r in resid28 if r is not top1],key=lambda r:r["entry_date"])
assert len(resid27)==27
print(f"funnel: all632=35 clusters7(2024-02:5,2022-04:2) residual28=28 top1_2026={top1['code']}@{top1['entry_date']} net={top1['net']:+.6f} residual27=27")

def stats(name,g):
    g=sorted(g,key=lambda r:r["entry_date"])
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

print("\n== 锚点复现4981 ==")
s28=stats("residual28",resid28)
s27=stats("residual27_ex_top1",resid27)
s26x=stats("year_2026_ex_top1_4",[r for r in y2026 if r is not top1])
assert abs(s27["sum"]-(-0.026488))<5e-7 and abs(s27["mean"]-(-0.000981))<5e-7 and abs(s27["wt"]-0.041)<5e-4
assert abs(s26x["sum"]-0.014864)<5e-7 and abs(s26x["mean"]-0.003716)<5e-7
assert abs(s27["sum"]+top1["net"]-s28["sum"])<1e-9
print("anchor_4981=OK (residual27 sum-0.026488 mean-0.000981 week_t+0.041; 2026_ex_top1 sum+0.014864 mean+0.003716)")

print("\n== 余27逐年 ==")
years=sorted(set(r["entry_date"][:4] for r in resid27))
ys={}
for y in years:
    ys[y]=stats(f"year_{y}",[r for r in resid27 if r["entry_date"][:4]==y])
assert sum(ys[y]["n"] for y in years)==27
assert abs(sum(ys[y]["sum"] for y in years)-s27["sum"])<1e-9
print("yearly_reconcile=OK (n sum=27, sum of yearly sums=residual27 sum)")

print("\n== 正年计数（mean>0，三档成本）==")
for label,adj in [("cost_0.25%",0.0025),("cost_0.5%",0.0),("cost_1%",-0.005)]:
    pos=[y for y in years if ys[y]["mean"]+adj>0]; neg=[y for y in years if ys[y]["mean"]+adj<=0]
    print(f"{label} positive_years={len(pos)}/{len(years)} pos={','.join(pos) or 'none'} neg={','.join(neg) or 'none'}")
    pos4=[y for y in years if ys[y]["n"]>=4 and ys[y]["mean"]+adj>0]
    tot4=sum(1 for y in years if ys[y]["n"]>=4)
    print(f"{label}_n_ge4 positive_years={len(pos4)}/{tot4} pos={','.join(pos4) or 'none'}")

print("\n== 逐年贡献与累计（余27净和为负，份额不作解释）==")
cum=0.0
for y in years:
    cum+=ys[y]["sum"]
    print(f"year {y} n={ys[y]['n']} sum={ys[y]['sum']:+.6f} cum_sum_through_{y}={cum:+.6f}")
pos_sum=sum(ys[y]["sum"] for y in years if ys[y]["sum"]>0)
neg_sum=sum(ys[y]["sum"] for y in years if ys[y]["sum"]<=0)
print(f"positive_years_sum={pos_sum:+.6f} negative_years_sum={neg_sum:+.6f} net={s27['sum']:+.6f}")

print("\n== 两段与剔正年残余 ==")
stats("segment_2021_2023",[r for r in resid27 if r["entry_date"][:4]<="2023"])
stats("segment_2024_2026",[r for r in resid27 if r["entry_date"][:4]>="2024"])
pos_years_05=[y for y in years if ys[y]["mean"]>0]
print(f"positive_years_at_0.5pct={','.join(pos_years_05)}")
stats("residual27_ex_positive_years",[r for r in resid27 if r["entry_date"][:4] not in pos_years_05])
stats("residual27_ex_2021_n1",[r for r in resid27 if r["entry_date"][:4]!="2021"])
stats("residual27_ex_2026",[r for r in resid27 if r["entry_date"][:4]!="2026"])
stats("residual27_ex_2025_2026",[r for r in resid27 if r["entry_date"][:4] not in ("2025","2026")])

print("\n== 判定量 ==")
for y in years:
    print(f"year {y} n={ys[y]['n']} mean@0.5%={ys[y]['mean']:+.6f} mean@1%={ys[y]['mean']-0.005:+.6f} "
          f"median={ys[y]['median']:+.6f} win={ys[y]['win']}/{ys[y]['n']} week_t={'unverified' if ys[y]['wt'] is None else f'{ys[y][chr(119)+chr(116)]:+.3f}'}")
print(f"residual27 mean@0.5%={s27['mean']:+.6f} week_t={s27['wt']:+.3f} sum={s27['sum']:+.6f} breakeven_cost={0.005+s27['mean']:.6f}")
print("formal_pass=0 audit_only=1 trials=1 no_param_change=1 candidate_status_unchanged=1 paper=0/30")
