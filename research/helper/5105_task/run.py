import csv
from collections import defaultdict
# 5105 2025-08月逐笔贡献审计(续5100): 8月入场逐笔贡献 + 剔top1后临界s,只审计 formal_pass=0
# 沿5100/5095/5090/5064口径: 基准0.5%每笔往返总成本; 单边滑点s额外,双边2s,total=0.005+2s
# 贡献分解(精确可加): cap_final-0.125=sum cap_ent_i(tc)*(factor_i-1); closed factor-1=gross-tc; open factor-1=gross
# 逐笔: 2025-08入场笔,三档tc=基准/临界1.44/临界1.0(临界s沿全样本seed0,5100口径)
# top1界定: 2025-08入场笔中基准(0.5%)贡献最大的一笔(脚本同时打印三档排名核对是否同一笔)
# 剔top1: 该笔不做,槽位资金闲置(factor=1,不付成本),同槽后续笔序/时点不变(同5100剔2025口径);
#   在该反事实路径上重解终值=1.44/1.0的s;s>=0无解则明说,负s仅作量级参考
LEDGER="/home/hatch/workspace/goals/goal-4/hidden_files/helper-1147/5017_62_ledger_export/ledger_62_seed0.csv"
rows=list(csv.DictReader(open(LEDGER)))
closed=[r for r in rows if r['status']=='closed']; openr=[r for r in rows if r['status']!='closed']
for i,r in enumerate(rows):
    r['idx']=i
    r['gross']=float(r['gross_r']); r['cap']=float(r['cap_ent'])
    r['year']=int(r['entry_date'][:4]); r['month']=r['entry_date'][:7]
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

def run_path(tc, skip_idx=frozenset()):
    """返回 (terminal, contrib_by_idx dict, cap_ent_by_idx dict, contrib_by_year, contrib_by_month2025)"""
    term=0.0; ci={}; capi={}; cy=defaultdict(float); cm=defaultdict(float)
    for slot,idxs in chains.items():
        cap=0.125
        for idx in idxs:
            r=rows[idx]
            if idx in skip_idx:
                continue  # 不做该笔:资金闲置,不付成本,后续笔序不变
            capi[idx]=cap
            if r['status']=='closed':
                c=cap*(r['gross']-tc); cap*=(1+r['gross']-tc)
            else:
                c=cap*r['gross']; cap*=(1+r['gross'])
            ci[idx]=c; cy[r['year']]+=c
            if r['year']==2025: cm[r['month']]+=c
        term+=cap
    return term,ci,capi,dict(cy),dict(cm)

def terminal(tc,skip_idx=frozenset()): return run_path(tc,skip_idx)[0]
base=terminal(0.005)
print(f"RECONCILE seed0@0.5%={base:.6f} target5090=2.167650 diff={base-2.167650:+.6f}")
print(f"COSTCOLS full seed0 terminal@total0.25%/0.5%/1% = {terminal(0.0025):.4f}/{terminal(0.005):.4f}/{terminal(0.01):.4f}")

def solve_s(target,skip_idx=frozenset(),lo=-0.02,hi=0.02):
    flo=terminal(0.005+2*lo,skip_idx)-target; fhi=terminal(0.005+2*hi,skip_idx)-target
    if flo<0 or fhi>0: return None
    for _ in range(80):
        mid=(lo+hi)/2
        if terminal(0.005+2*mid,skip_idx)>target: lo=mid
        else: hi=mid
    return (lo+hi)/2

crit={}
for tgt in (1.44,1.0):
    s=solve_s(tgt); crit[tgt]=(s,0.005+2*s)
    print(f"CRIT full target={tgt} s_one_sided={s:.4%} total_cost={0.005+2*s:.4%} terminal={terminal(0.005+2*s):.6f}")

aug=[r for r in rows if r['month']=='2025-08']
augc=[r for r in aug if r['status']=='closed']
print(f"\n== 2025-08入场样本 n={len(aug)} closed={len(augc)} open={len(aug)-len(augc)} "
      f"entry_days={len(set(r['entry_date'] for r in aug))} codes={len(set(r['code'] for r in aug))} ==")
levels=[("base",0.005),("crit1.44",crit[1.44][1]),("crit1.0",crit[1.0][1])]
data={}
for name,tc in levels:
    term,ci,capi,cy,cm=run_path(tc); data[name]=(term,ci,capi,cy,cm)
    aug_sum=sum(ci[r['idx']] for r in aug)
    print(f"CHECK {name} tc={tc:.4%} terminal={term:.6f} 1+sum_year_contrib={1+sum(cy.values()):.6f} "
          f"2025_contrib={cy[2025]:+.6f} aug2025_contrib_sum_trades={aug_sum:+.6f} month2025-08={cm.get('2025-08',0.0):+.6f} "
          f"diff={aug_sum-cm.get('2025-08',0.0):+.2e}")

# top1界定与三档排名核对
rank_by={}
for name,tc in levels:
    ci=data[name][1]
    rank_by[name]=sorted(aug,key=lambda r:-ci[r['idx']])
    print(f"RANK {name} desc_idx={[(r['idx'],r['code'],round(ci[r['idx']],4)) for r in rank_by[name]]}")
top1=rank_by["base"][0]
print(f"TOP1 by_base_contrib idx={top1['idx']} code={top1['code']} entry={top1['entry_date']} exit={top1['exit_date']} "
      f"slot={top1['slot']} gross={top1['gross']:+.4%} same_top1_all_levels={all(rank_by[n][0]['idx']==top1['idx'] for n,_ in levels)}")

print("\n== 2025-08逐笔(按基准贡献降序) ==")
for rank,r in enumerate(rank_by["base"],1):
    line=(f"TRADE rank={rank} idx={r['idx']} code={r['code']} entry={r['entry_date']} exit={r['exit_date']} "
          f"hold={r['hold_days']} defer={r['defer_days']} slot={r['slot']} status={r['status']} gross={r['gross']:+.4%}")
    for name,tc in levels:
        term,ci,capi,cy,cm=data[name]; c=ci[r['idx']]
        share_aug=f"{c/cm['2025-08']:+.2%}" if abs(cm['2025-08'])>1e-9 else "n/a"
        share_profit=f"{c/(term-1):+.2%}" if abs(term-1)>0.01 else "n/a(终值=1)"
        line+=f" | {name} cap_ent={capi[r['idx']]:.4f} contrib={c:+.4f} share_aug={share_aug} share_profit={share_profit}"
    print(line)

# 8月内集中度
for name,tc in levels:
    term,ci,capi,cy,cm=data[name]
    ranked=rank_by[name]; aug_tot=cm['2025-08']
    pos=[r for r in aug if ci[r['idx']]>0]; neg=[r for r in aug if ci[r['idx']]<0]
    print(f"CONC {name} aug_contrib={aug_tot:+.4f} pos_trades={len(pos)} neg_trades={len(neg)} "
          f"pos_sum={sum(ci[r['idx']] for r in pos):+.4f} neg_sum={sum(ci[r['idx']] for r in neg):+.4f} "
          f"mean_gross_closed={sum(r['gross'] for r in augc)/len(augc):+.4%}")
    for k in (1,2,3,5):
        top=sum(ci[r['idx']] for r in ranked[:k])
        sp=f"{top/(term-1):+.2%}" if abs(term-1)>0.01 else "n/a(终值=1)"
        print(f"CONC {name} top{k}_contrib={top:+.4f} share_aug={top/aug_tot:+.2%} share_2025={top/cy[2025]:+.2%} share_profit={sp}")
    bot=ranked[-1]
    print(f"CONC {name} bottom1 idx={bot['idx']} code={bot['code']} contrib={ci[bot['idx']]:+.4f} gross={bot['gross']:+.4%}")

print("\n== 剔top1(资金闲置,后续笔序不变) ==")
skip=frozenset({top1['idx']})
for name,tc in [("total0%",0.0),("total0.25%",0.0025),("base_total0.5%(s=0)",0.005),
                ("crit1.44_tc",crit[1.44][1]),("total1%",0.01),("crit1.0_tc",crit[1.0][1])]:
    term,ci,capi,cy,cm=run_path(tc,skip_idx=skip)
    print(f"EXCLTOP1 {name} tc={tc:.4%} terminal={term:.6f} full_terminal={terminal(tc):.6f} delta={term-terminal(tc):+.6f} "
          f"1+sum_contrib={1+sum(cy.values()):.6f} aug_contrib_excl={cm.get('2025-08',0.0):+.4f} "
          f"contrib_by_year={ {y:round(cy[y],4) for y in sorted(cy)} }")
for name,tc in levels:
    term,ci,capi,cy,cm=data[name]
    print(f"ARITH {name} terminal_minus_top1_contrib={term-ci[top1['idx']]:.4f} vs skip_path_terminal={terminal(tc,skip_idx=skip):.4f} (算术扣非可交易路径)")
for tgt in (1.44,1.0):
    t0=terminal(0.005,skip_idx=skip)
    s=solve_s(tgt,skip_idx=skip)
    exists=t0>=tgt
    if s is None:
        print(f"EXCLCRIT target={tgt} terminal_at_s0={t0:.6f} exists_s_ge_0={exists} s_solution=None(搜索区间[-2%,2%]内无解)")
    else:
        print(f"EXCLCRIT target={tgt} terminal_at_s0={t0:.6f} exists_s_ge_0={exists} "
              f"s_solution_incl_negative={s:.4%} total_cost_at_solution={0.005+2*s:.4%} terminal_check={terminal(0.005+2*s,skip_idx=skip):.6f} "
              f"s_vs_full_crit={s/crit[tgt][0]:+.2%} full_crit_s={crit[tgt][0]:.4%} s_delta_pp={(s-crit[tgt][0])*100:+.4f}")
mono=[terminal(0.005+2*s,skip_idx=skip) for s in (-0.01,-0.005,0.0,0.001819,0.003439,0.01)]
print(f"EXCLMONO terminals@s=-1%,-0.5%,0,0.1819%,0.3439%,1% = {[round(x,4) for x in mono]} strictly_decreasing={all(mono[i]>mono[i+1] for i in range(len(mono)-1))}")

term,ci,capi,cy,cm=data["base"]
for label,ys in (("2021-23",[2021,2022,2023]),("2024-26",[2024,2025,2026])):
    nc=sum(1 for r in closed if r['year'] in ys)
    print(f"SEG base {label} closed={nc} contrib={sum(cy[y] for y in ys):+.4f}")
print(f"YEAR2025 base contrib={cy[2025]:+.4f} aug_share_2025={cm['2025-08']/cy[2025]:+.2%} aug_share_profit={cm['2025-08']/(term-1):+.2%}")

print("\nNOTE 逐笔贡献为入场月归集的精确可加分解(cap_ent(tc)加权),含复利路径;非该笔独立组合终值")
print("NOTE top1=2025-08入场笔中基准贡献最大者;剔top1=该笔不做、资金闲置不付成本、同槽后续笔序不变;非收益清零照付成本,也非重跑选股补位(补位效果未核实)")
print("NOTE 未平仓3笔均2026入场不扣退出成本(沿5090);只seed0一本台账,30种子逐笔/剔top1未实测,未核实")
print("formal_pass=0")
