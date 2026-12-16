#!/usr/bin/env python3
"""4966 632熊段剔簇后残余审计（续4959）。
机制一句：剔掉2024-02反弹簇后熊段余8笔若仍显著为正且强于震荡段，632才有簇外残余证据；若残余塌到震荡水平或靠2022-04另一簇，则证据实为两簇红利。
只审计不调参、不改候选状态，formal_pass=0，纸面0/30。
数据源：4953 regime_trades.csv（candidate_id,code,entry_date,r60,regime,net_ret_05），筛632。
周t口径同4953：段内按入场ISO周等权平均net，周t=周均值/(周sd/sqrt(周数))，ddof=1，周数<3未核实。
成本档：632加法 net(c)=net05+0.005-c（4953口径）。
"""
import csv, collections, statistics, math
from datetime import date
from pathlib import Path
SRC=Path.home()/"workspace/goals/goal-4/hidden_files/helper-1007-1216/4953_regime_ledger_rerun/regime_trades.csv"
rows=list(csv.DictReader(open(SRC,newline="")))
print(f"source={SRC}\nheader={list(rows[0].keys())} total_rows={len(rows)}")
sub=[r for r in rows if r["candidate_id"]=="632"]
for r in sub: r["net"]=float(r["net_ret_05"]); r["r60f"]=float(r["r60"])
sub.sort(key=lambda r:r["entry_date"])
bear=[r for r in sub if r["regime"]=="bear"]; side=[r for r in sub if r["regime"]=="sideways"]; bull=[r for r in sub if r["regime"]=="bull"]
print(f"632 total n={len(sub)} bear={len(bear)} sideways={len(side)} bull={len(bull)}")
assert len(sub)==35 and len(bear)==13 and len(side)==22 and len(bull)==0
cluster=[r for r in bear if r["entry_date"][:7]=="2024-02"]
resid=[r for r in bear if r["entry_date"][:7]!="2024-02"]
assert len(cluster)==5 and len(resid)==8
def stats(name,g):
    nets=[r["net"] for r in g]; n=len(nets)
    bywk=collections.defaultdict(list)
    for r in g:
        y,w,_=date.fromisoformat(r["entry_date"]).isocalendar(); bywk[(y,w)].append(r["net"])
    wk=[statistics.mean(v) for v in bywk.values()]; nw=len(wk)
    wm=statistics.mean(wk) if wk else float('nan')
    wt=wm/(statistics.stdev(wk)/math.sqrt(nw)) if nw>=3 and statistics.stdev(wk)>0 else None
    # 单笔t（描述性，簇相关未校正）
    t1=statistics.mean(nets)/(statistics.stdev(nets)/math.sqrt(n)) if n>=2 else None
    print(f"{name} n={n} sum={sum(nets):+.6f} mean@0.5%={statistics.mean(nets):+.6f} median={statistics.median(nets):+.6f} "
          f"win={sum(x>0 for x in nets)}/{n} win_rate={sum(x>0 for x in nets)/n:.4f} min={min(nets):+.6f} max={max(nets):+.6f} sd={statistics.stdev(nets):.6f} "
          f"trade_t={t1:+.3f} weeks={nw} week_mean={wm:+.6f} week_t={'unverified' if wt is None else f'{wt:+.3f}'} "
          f"mean@0.25%={statistics.mean(nets)+0.0025:+.6f} mean@1%={statistics.mean(nets)-0.005:+.6f} "
          f"entry_range={g[0]['entry_date']}..{g[-1]['entry_date']} entry_months={len(set(r['entry_date'][:7] for r in g))}")
    return dict(n=n,mean=statistics.mean(nets),median=statistics.median(nets),wt=wt,nw=nw,wm=wm)
print("\n== 并列统计 ==")
s_bear=stats("bear_all13",bear); s_clu=stats("cluster_2024-02_5",cluster); s_res=stats("bear_residual_ex202402_8",resid); s_side=stats("sideways22",side); s_all=stats("all35",sub)
exclu_all=[r for r in sub if not(r["regime"]=="bear" and r["entry_date"][:7]=="2024-02")]
s_ex=stats("all_ex_cluster30",exclu_all)
# 残余再剔2022-04簇敏感性（描述，非调参）
resid2=[r for r in resid if r["entry_date"][:7]!="2022-04"]
s_res2=stats("bear_residual_ex202402_ex202204_6",resid2)
late=[r for r in resid if r["entry_date"]>="2024-07-01"]
s_late=stats("bear_residual_entry>=2024-07-01",late)
print("\n== 残余8笔逐笔（按入场日）==")
rsum=sum(r["net"] for r in resid)
for i,r in enumerate(resid,1):
    print(f"{i} {r['entry_date']} {r['code']} r60={r['r60f']:+.6f} net@0.5%={r['net']:+.6f} share_of_residual_sum={r['net']/rsum:+.4f}")
print("\n== 震荡22笔逐笔 ==")
for i,r in enumerate(side,1):
    print(f"{i} {r['entry_date']} {r['code']} r60={r['r60f']:+.6f} net@0.5%={r['net']:+.6f}")
print("\n== 残余逐年/逐月 ==")
for key in ["entry_date"]:
    by=collections.defaultdict(list)
    for r in resid: by[r[key][:4]].append(r)
    for y in sorted(by): g=by[y]; print(f"year {y} n={len(g)} sum={sum(r['net'] for r in g):+.6f} mean={statistics.mean([r['net'] for r in g]):+.6f}")
    bym=collections.defaultdict(list)
    for r in resid: bym[r[key][:7]].append(r)
    for ym in sorted(bym): g=bym[ym]; print(f"month {ym} n={len(g)} codes={','.join(r['code'] for r in g)} sum={sum(r['net'] for r in g):+.6f} mean={statistics.mean([r['net'] for r in g]):+.6f} share_resid={sum(r['net'] for r in g)/rsum:+.4f}")
print(f"\nresidual_top1_share={max(r['net'] for r in resid)/rsum:.4f} residual_pos_n={sum(r['net']>0 for r in resid)} pos_sum={sum(r['net'] for r in resid if r['net']>0):+.6f} neg_sum={sum(r['net'] for r in resid if r['net']<0):+.6f}")
print(f"mean_diff_residual_minus_sideways={s_res['mean']-s_side['mean']:+.6f} mean_ratio_residual/sideways={s_res['mean']/s_side['mean']:.2f}" if s_side['mean']!=0 else "")
print("formal_pass=0 audit_only=1 no_param_change=1 candidate_status_unchanged=1 paper=0/30")
