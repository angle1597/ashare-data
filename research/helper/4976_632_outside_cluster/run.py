#!/usr/bin/env python3
"""4976 632簇外28笔逐年与成本敏感（续4971）。
机制一句：若剔两簇余28的微正mean来自多个年份普遍为正，簇外才有可重复残余；若只靠单一年份（尤其小样本年）撑正、其余年份为负且成本一升即翻负，则簇外残余仍是噪声。
只审计不调参、不改候选状态，formal_pass=0，纸面0/30，试验数1。
数据源：4953 regime_trades.csv，筛632共35，剔2024-02簇5+2022-04簇2余28，net@0.5%。
成本加法：mean@0.25%=mean05+0.0025，mean@1%=mean05-0.005（4971口径）。
周t：入场ISO周等权平均net，t=周均值/(周sd/sqrt(周数))，ddof=1，周数<3未核实。
锚点复现4971：余28 mean+0.001921 周t+0.367、两簇占全样本净和96.23%（断言）。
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

print("\n== 锚点复现4971 ==")
s_all=stats("all35",sub)
s_clu=stats("both_clusters7",clu)
s28=stats("residual28",resid)
share=s_clu["sum"]/s_all["sum"]
print(f"both_clusters_share_of_all35_sum={share:+.4f} ({share*100:.2f}%) residual28_share={s28['sum']/s_all['sum']:+.4f}")
assert abs(s28["mean"]-0.001921)<5e-7 and abs(s28["wt"]-0.367)<5e-4 and abs(share-0.9623)<5e-5
print("anchor_4971=OK (residual28 mean+0.001921 week_t+0.367 both_share 96.23%)")

print("\n== 簇外28逐年 ==")
by=collections.defaultdict(list)
for r in resid: by[r["entry_date"][:4]].append(r)
years={}
for y in sorted(by):
    years[y]=stats(f"year_{y}",by[y])
# 逐年和对账
assert sum(v["n"] for v in years.values())==28
assert abs(sum(v["sum"] for v in years.values())-s28["sum"])<1e-9
print("yearly_reconcile=OK (n sum=28, sum of yearly sums=residual28 sum)")

print("\n== 正年计数（mean>0，三档成本）==")
for label,adj in [("0.25%",0.0025),("0.5%",0.0),("1%",-0.005)]:
    pos=[y for y in sorted(years) if years[y]["mean"]+adj>0]
    neg=[y for y in sorted(years) if years[y]["mean"]+adj<=0]
    print(f"cost_{label} positive_years={len(pos)}/{len(years)} pos={','.join(pos) if pos else '-'} neg={','.join(neg) if neg else '-'}")
# n>=4 的年份正负（剔2021单笔年看）
big={y:v for y,v in years.items() if v["n"]>=4}
for label,adj in [("0.25%",0.0025),("0.5%",0.0),("1%",-0.005)]:
    pos=[y for y in sorted(big) if big[y]["mean"]+adj>0]
    print(f"cost_{label}_n_ge4 positive_years={len(pos)}/{len(big)} pos={','.join(pos) if pos else '-'}")

print("\n== 剔最大正年残余 ==")
pos_years={y:v for y,v in years.items() if v["sum"]>0}
max_sum_year=max(pos_years,key=lambda y:pos_years[y]["sum"])
max_mean_year=max(pos_years,key=lambda y:pos_years[y]["mean"])
print(f"max_positive_year_by_sum={max_sum_year} n={years[max_sum_year]['n']} sum={years[max_sum_year]['sum']:+.6f} mean@0.5%={years[max_sum_year]['mean']:+.6f} share_of_residual28_sum={years[max_sum_year]['sum']/s28['sum']:+.4f}")
print(f"max_positive_year_by_mean={max_mean_year} n={years[max_mean_year]['n']} sum={years[max_mean_year]['sum']:+.6f} mean@0.5%={years[max_mean_year]['mean']:+.6f}")
ex_max_sum=[r for r in resid if r["entry_date"][:4]!=max_sum_year]
s_ex=stats(f"residual28_ex_{max_sum_year}",ex_max_sum)
if max_mean_year!=max_sum_year:
    ex_max_mean=[r for r in resid if r["entry_date"][:4]!=max_mean_year]
    stats(f"residual28_ex_{max_mean_year}_maxmean",ex_max_mean)
    ex_both=[r for r in resid if r["entry_date"][:4] not in (max_sum_year,max_mean_year)]
    stats(f"residual28_ex_{max_sum_year}_and_{max_mean_year}",ex_both)

print("\n== 逐年贡献与累计 ==")
cum=0.0
for y in sorted(years):
    v=years[y]; cum+=v["sum"]
    print(f"year {y} sum={v['sum']:+.6f} share_of_residual28_sum={v['sum']/s28['sum']:+.4f} cum_sum_through_{y}={cum:+.6f}")
neg_sum=sum(v["sum"] for v in years.values() if v["sum"]<0)
pos_sum=sum(v["sum"] for v in years.values() if v["sum"]>0)
print(f"positive_years_sum={pos_sum:+.6f} negative_years_sum={neg_sum:+.6f} net={pos_sum+neg_sum:+.6f}")
print("formal_pass=0 audit_only=1 trials=1 no_param_change=1 candidate_status_unchanged=1 paper=0/30")
