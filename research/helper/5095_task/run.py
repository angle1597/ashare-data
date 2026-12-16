import csv, math
from collections import defaultdict
# 5095 滑点临界逐年审计(续5090): seed0临界s按入场年拆分终值贡献,只审计
# 沿5090/5064口径: 基准0.5%每笔往返总成本; 单边滑点s额外,双边2s,total=0.005+2s
# 终值贡献分解(精确可加): 每槽 cap_final-0.125 = sum_i cap_ent_i(tc)*(factor_i-1)
#   closed factor-1=gross-tc; open factor-1=gross(引擎市值标记,不扣退出成本)
#   故 1+sum_年 contrib_年(tc)=terminal(tc), contrib按入场年归集
# 拖累分解: contrib_年(tc_crit)-contrib_年(0.005) 精确加总=T_crit-T_base(含复利交互)
# 交叉核: Aumann-Shapley路径积分 dT/dtc按入场年分摊,数值积分应≈同一拖累
LEDGER="/home/hatch/workspace/goals/goal-4/hidden_files/helper-1147/5017_62_ledger_export/ledger_62_seed0.csv"
rows=list(csv.DictReader(open(LEDGER)))
closed=[r for r in rows if r['status']=='closed']; openr=[r for r in rows if r['status']!='closed']
for r in rows:
    r['gross']=float(r['gross_r']); r['cap']=float(r['cap_ent']); r['year']=int(r['entry_date'][:4])
print(f"LEDGER rows={len(rows)} closed={len(closed)} open={len(openr)} open_entry_years={[r['year'] for r in openr]}")
print(f"ENTRY days={len(set(r['entry_date'] for r in rows))} codes={len(set(r['code'] for r in rows))} range={min(r['entry_date'] for r in rows)}..{max(r['exit_date'] for r in rows)}")
free=[(0.125,i) for i in range(8)]; chains=defaultdict(list); pending=[]; maxerr=0; unmatched=0
for idx,r in enumerate(rows):
    still=[]
    for ed,ca,slot in pending:
        (free.append((ca,slot)) if ed<=r['entry_date'] else still.append((ed,ca,slot)))
    pending=still
    j=min(range(len(free)),key=lambda k:abs(free[k][0]-r['cap'])); err=abs(free[j][0]-r['cap']); maxerr=max(maxerr,err)
    if err>1e-5: unmatched+=1
    slot=free.pop(j)[1]; r['slot']=slot; chains[slot].append(idx)
    if r['status']=='closed': pending.append((r['exit_date'],r['cap']*(1+r['gross']-0.005),slot))
print(f"CHAINS lens={[len(chains[i]) for i in sorted(chains)]} max_match_err={maxerr:.2e} unmatched={unmatched}")

def contrib_by_year(tc):
    """返回 (terminal, {year:contrib}, {year:cap_ent_sum_closed})"""
    term=0.0; contrib=defaultdict(float); capsum=defaultdict(float)
    for slot,idxs in chains.items():
        cap=0.125
        for idx in idxs:
            r=rows[idx]
            if r['status']=='closed':
                contrib[r['year']]+=cap*(r['gross']-tc); capsum[r['year']]+=cap
                cap*=(1+r['gross']-tc)
            else:
                contrib[r['year']]+=cap*r['gross']; cap*=(1+r['gross'])
        term+=cap
    return term,dict(contrib),dict(capsum)

def terminal(tc): return contrib_by_year(tc)[0]
base=terminal(0.005)
print(f"RECONCILE seed0@0.5%={base:.6f} target5090=2.167650 diff={base-2.167650:+.6f}")
def solve_s(target):
    lo,hi=-0.0025,0.02
    for _ in range(80):
        mid=(lo+hi)/2
        if terminal(0.005+2*mid)>target: lo=mid
        else: hi=mid
    return (lo+hi)/2

years=sorted(set(r['year'] for r in rows))
n_by={y:(sum(1 for r in closed if r['year']==y),sum(1 for r in openr if r['year']==y)) for y in years}
gross_by={y:sum(r['gross'] for r in closed if r['year']==y) for y in years}
print("\n== 入场年样本 ==")
for y in years:
    nc,no=n_by[y]
    print(f"YEAR {y} closed={nc} open={no} share_closed={nc/len(closed):.2%} sum_gross_closed={gross_by[y]:+.4f} mean_gross={gross_by[y]/nc:+.4%}")

def shapley_drag(tc1,steps=400):
    """积分_{0.005}^{tc1} dT/dtc dtc 按入场年分摊; dT/dtc_i=-cap_ent_i(tc)*suffix_prod_i(tc)"""
    drag=defaultdict(float); tc0=0.005; h=(tc1-tc0)/steps
    for k in range(steps+1):
        tc=tc0+k*h; w=h*(0.5 if k in (0,steps) else 1.0)  # trapezoid
        for slot,idxs in chains.items():
            caps=[]; cap=0.125
            for idx in idxs:
                caps.append(cap); r=rows[idx]
                cap*=(1+r['gross']-tc) if r['status']=='closed' else (1+r['gross'])
            suffix=1.0
            for pos in range(len(idxs)-1,-1,-1):
                r=rows[idxs[pos]]
                if r['status']=='closed':
                    drag[r['year']]+=w*(-caps[pos]*suffix)
                    suffix*=(1+r['gross']-tc)
                else:
                    suffix*=(1+r['gross'])
    return dict(drag)

_,contrib_base,capsum_base=contrib_by_year(0.005)
print(f"\n== 基准 s=0 total=0.50% terminal={base:.4f} 逐年贡献(1+sum={1+sum(contrib_base.values()):.6f}) ==")
for y in years:
    print(f"CONTRIB_BASE {y} contrib={contrib_base[y]:+.4f} share_of_profit={contrib_base[y]/(base-1):+.2%} cap_ent_sum={capsum_base.get(y,0):.4f}")

for tgt in (1.44,1.0):
    s=solve_s(tgt); tc=0.005+2*s
    term,contrib,capsum=contrib_by_year(tc)
    drag={y:contrib[y]-contrib_base[y] for y in years}
    shap=shapley_drag(tc)
    print(f"\n== 临界 target={tgt} s_one_sided={s:.4%} total_cost={tc:.4%} terminal={term:.6f} (5090复现) ==")
    print(f"CHECK 1+sum_contrib={1+sum(contrib.values()):.6f} sum_drag_vs_base={sum(drag.values()):+.6f} T_crit-T_base={term-base:+.6f} shapley_sum={sum(shap.values()):+.6f}")
    for y in years:
        share=f"{contrib[y]/(term-1):+.2%}" if abs(term-1)>0.01 else "n/a(终值=1)"
        print(f"YEARCRIT tgt={tgt} {y} closed={n_by[y][0]} contrib={contrib[y]:+.4f} share_of_profit={share} "
              f"contrib_base={contrib_base[y]:+.4f} drag={drag[y]:+.4f} drag_share={drag[y]/sum(drag.values()):.2%} shapley_drag={shap[y]:+.4f} cap_ent_sum={capsum.get(y,0):.4f}")
    for label,ys in (("2021-23",[y for y in years if y<=2023]),("2024-26",[y for y in years if y>=2024])):
        print(f"SEG tgt={tgt} {label} closed={sum(n_by[y][0] for y in ys)} contrib={sum(contrib[y] for y in ys):+.4f} contrib_base={sum(contrib_base[y] for y in ys):+.4f} drag={sum(drag[y] for y in ys):+.4f} drag_share={sum(drag[y] for y in ys)/sum(drag.values()):.2%}")
    # 反事实: 仅某年按临界成本、其余基准; 及某年豁免(基准)、其余临界
    def terminal_mixed(tc_crit_years):
        t=0.0
        for slot,idxs in chains.items():
            cap=0.125
            for idx in idxs:
                r=rows[idx]
                if r['status']=='closed':
                    cap*=(1+r['gross']-(tc if r['year'] in tc_crit_years else 0.005))
                else: cap*=(1+r['gross'])
            t+=cap
        return t
    for y in years:
        print(f"COUNTERFACT tgt={tgt} {y} only_this_year_at_crit={terminal_mixed({y}):.4f} this_year_exempt_others_crit={terminal_mixed(set(years)-{y}):.4f}")

print("\nNOTE contrib为入场年归集的精确可加分解(cap_ent(tc)加权),含复利路径;非该年独立组合终值,不可跨年连乘")
print("NOTE 未平仓3笔不扣退出成本(引擎口径,沿5090),其贡献计入入场年;临界s略偏乐观(量级未核实)")
print("NOTE 只seed0一本台账;30种子逐年临界未实测,未核实")
print("formal_pass=0")
