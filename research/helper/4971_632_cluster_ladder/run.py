#!/usr/bin/env python3
"""4971 632全样本簇剔除阶梯（续4966）。
机制一句：若632全样本证据在逐级剔掉2024-02与2022-04两簇后仍明显为正，才有簇外可重复证据；若阶梯塌到震荡段水平，则全样本高mean只是两簇红利。
只审计不调参、不改候选状态，formal_pass=0，纸面0/30。
数据源：4953 regime_trades.csv（candidate_id,code,entry_date,r60,regime,net_ret_05），筛632共35笔。
阶梯：全35 -> 剔2024-02簇(5笔,熊段)余30 -> 再剔2022-04簇(2笔)余28；与震荡22笔并列。
周t口径同4953/4966：按入场ISO周等权平均net，周t=周均值/(周sd/sqrt(周数))，ddof=1，周数<3未核实。
成本档：632加法 net(c)=net05+0.005-c（4953口径），即mean@0.25%=mean05+0.0025，mean@1%=mean05-0.005。
对账：全35/剔2024-02余30/震荡22须与4966 output.txt一致（断言容差1e-6）。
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

clu1=[r for r in sub if r["entry_date"][:7]=="2024-02"]
clu2=[r for r in sub if r["entry_date"][:7]=="2022-04"]
print(f"cluster_2024-02 n={len(clu1)} regimes={collections.Counter(r['regime'] for r in clu1)} codes={','.join(r['code'] for r in clu1)}")
print(f"cluster_2022-04 n={len(clu2)} regimes={collections.Counter(r['regime'] for r in clu2)} codes={','.join(r['code'] for r in clu2)}")
assert len(clu1)==5 and all(r["regime"]=="bear" for r in clu1)
assert len(clu2)==2 and all(r["regime"]=="bear" for r in clu2)

step30=[r for r in sub if r["entry_date"][:7]!="2024-02"]
step28=[r for r in step30 if r["entry_date"][:7]!="2022-04"]
assert len(step30)==30 and len(step28)==28
# 余28构成对账：震荡22 + 熊残余再剔两簇6（4966 bear_residual_ex202402_ex202204_6）
bear_resid6=[r for r in bear if r["entry_date"][:7] not in ("2024-02","2022-04")]
assert len(bear_resid6)==6 and len(side)+len(bear_resid6)==28
assert set(id(r) for r in step28)==set(id(r) for r in side+bear_resid6)
print(f"step28_composition sideways={len(side)} bear_residual_ex_both={len(bear_resid6)}")

def stats(name,g):
    nets=[r["net"] for r in g]; n=len(nets)
    bywk=collections.defaultdict(list)
    for r in g:
        y,w,_=date.fromisoformat(r["entry_date"]).isocalendar(); bywk[(y,w)].append(r["net"])
    wk=[statistics.mean(v) for v in bywk.values()]; nw=len(wk)
    wm=statistics.mean(wk) if wk else float('nan')
    wt=wm/(statistics.stdev(wk)/math.sqrt(nw)) if nw>=3 and statistics.stdev(wk)>0 else None
    m=statistics.mean(nets)
    print(f"{name} n={n} sum={sum(nets):+.6f} mean@0.5%={m:+.6f} median={statistics.median(nets):+.6f} "
          f"win={sum(x>0 for x in nets)}/{n} win_rate={sum(x>0 for x in nets)/n:.4f} min={min(nets):+.6f} max={max(nets):+.6f} sd={statistics.stdev(nets):.6f} "
          f"weeks={nw} week_mean={wm:+.6f} week_t={'unverified' if wt is None else f'{wt:+.3f}'} "
          f"mean@0.25%={m+0.0025:+.6f} mean@1%={m-0.005:+.6f} "
          f"entry_range={g[0]['entry_date']}..{g[-1]['entry_date']} entry_months={len(set(r['entry_date'][:7] for r in g))}")
    return dict(n=n,sum=sum(nets),mean=m,median=statistics.median(nets),wt=wt,nw=nw,wm=wm,
                win=sum(x>0 for x in nets))

print("\n== 簇剔除阶梯 + 震荡并列 ==")
s35=stats("step_all35",sub)
s30=stats("step_ex202402_30",step30)
s28=stats("step_ex202402_ex202204_28",step28)
s_side=stats("sideways22",side)
print("\n== 被剔簇本身（对照）==")
s_c1=stats("cluster_2024-02_5",clu1)
s_c2=stats("cluster_2022-04_2",clu2)
s_br6=stats("bear_residual_ex_both_6",bear_resid6)

# 与4966对账（4966 output.txt：all35 mean+0.040815 median+0.008321 win21/35 week_mean+0.023582 week_t+1.645；
# all_ex_cluster30 mean+0.014109 median+0.003990 win16/30 week_mean+0.017009 week_t+1.287；
# sideways22 mean+0.003296 median+0.006520 win13/22 week_mean+0.005711 week_t+0.482；
# cluster_2024-02_5 mean+0.201051；bear_residual_ex_both_6 mean-0.003121）
def close(a,b): assert abs(a-b)<5e-7, (a,b)
close(s35["mean"],0.040815); close(s35["median"],0.008321); assert s35["win"]==21
close(s35["wm"],0.023582); assert abs(s35["wt"]-1.645)<5e-4
close(s30["mean"],0.014109); close(s30["median"],0.003990); assert s30["win"]==16
close(s30["wm"],0.017009); assert abs(s30["wt"]-1.287)<5e-4
close(s_side["mean"],0.003296); close(s_side["median"],0.006520); assert s_side["win"]==13
close(s_side["wm"],0.005711); assert abs(s_side["wt"]-0.482)<5e-4
close(s_c1["mean"],0.201051); close(s_br6["mean"],-0.003121)
print("reconcile_4966=OK (all35/ex202402_30/sideways22/cluster202402/bear_resid6)")

print("\n== 阶梯落差与簇占全样本净和 ==")
print(f"mean_drop_35_to_30={s30['mean']-s35['mean']:+.6f} mean_drop_30_to_28={s28['mean']-s30['mean']:+.6f} mean_drop_35_to_28={s28['mean']-s35['mean']:+.6f}")
print(f"cluster202402_sum_share_of_all35={s_c1['sum']/s35['sum']:+.4f} cluster202204_sum_share_of_all35={s_c2['sum']/s35['sum']:+.4f} "
      f"both_clusters_sum={s_c1['sum']+s_c2['sum']:+.6f} both_share_of_all35={(s_c1['sum']+s_c2['sum'])/s35['sum']:+.4f} both_n=7/35")
print(f"step28_sum_share_of_all35={s28['sum']/s35['sum']:+.4f}")
print(f"mean_diff_step28_minus_sideways={s28['mean']-s_side['mean']:+.6f} mean_diff_step30_minus_sideways={s30['mean']-s_side['mean']:+.6f} mean_diff_all35_minus_sideways={s35['mean']-s_side['mean']:+.6f}")
print(f"week_t_ladder all35={s35['wt']:+.3f} ex202402_30={s30['wt']:+.3f} ex_both_28={s28['wt']:+.3f} sideways22={s_side['wt']:+.3f}")

print("\n== 被剔7笔逐笔 ==")
for r in clu2+clu1:
    print(f"{r['entry_date']} {r['code']} regime={r['regime']} r60={r['r60f']:+.6f} net@0.5%={r['net']:+.6f}")
print("\n== 余28逐年 ==")
by=collections.defaultdict(list)
for r in step28: by[r["entry_date"][:4]].append(r)
for y in sorted(by):
    g=by[y]; print(f"year {y} n={len(g)} sum={sum(r['net'] for r in g):+.6f} mean={statistics.mean([r['net'] for r in g]):+.6f}")
print("formal_pass=0 audit_only=1 no_param_change=1 candidate_status_unchanged=1 paper=0/30")
