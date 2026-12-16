import csv
from collections import defaultdict
# 5100 滑点临界2025集中审计(续5095): 2025入场逐月贡献 + 剔2025临界s,只审计 formal_pass=0
# 沿5095/5090/5064口径: 基准0.5%每笔往返总成本; 单边滑点s额外,双边2s,total=0.005+2s
# 贡献分解(精确可加): cap_final-0.125=sum cap_ent_i(tc)*(factor_i-1)
#   closed factor-1=gross-tc; open factor-1=gross(不扣退出成本)
# 逐月: 2025入场笔按入场月归集,三档tc=基准/临界1.44/临界1.0(临界s沿全样本seed0)
# 剔2025: 2025入场笔不做,槽位资金闲置(factor=1,不付成本),同槽后续笔序/时点不变;
#   在该反事实路径上重解终值=1.44/1.0的s;s>=0无解则明说,负s仅作"需返佣"量级参考
LEDGER="/home/hatch/workspace/goals/goal-4/hidden_files/helper-1147/5017_62_ledger_export/ledger_62_seed0.csv"
rows=list(csv.DictReader(open(LEDGER)))
closed=[r for r in rows if r['status']=='closed']; openr=[r for r in rows if r['status']!='closed']
for r in rows:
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

def run_path(tc, skip_year=None):
    """返回 (terminal, contrib_by_year, contrib_by_month2025, capsum_by_month2025)"""
    term=0.0; cy=defaultdict(float); cm=defaultdict(float)
    for slot,idxs in chains.items():
        cap=0.125
        for idx in idxs:
            r=rows[idx]
            if skip_year is not None and r['year']==skip_year:
                continue  # 不做该笔:资金闲置,不付成本,后续笔序不变
            if r['status']=='closed':
                c=cap*(r['gross']-tc); cap*=(1+r['gross']-tc)
            else:
                c=cap*r['gross']; cap*=(1+r['gross'])
            cy[r['year']]+=c
            if r['year']==2025:
                cm[r['month']]+=c
        term+=cap
    return term,dict(cy),dict(cm)

def capsum_month(tc):
    capm=defaultdict(float)
    for slot,idxs in chains.items():
        cap=0.125
        for idx in idxs:
            r=rows[idx]
            if r['year']==2025 and r['status']=='closed': capm[r['month']]+=cap
            cap*=(1+r['gross']-tc) if r['status']=='closed' else (1+r['gross'])
    return dict(capm)

def terminal(tc,skip_year=None): return run_path(tc,skip_year)[0]
base=terminal(0.005)
print(f"RECONCILE seed0@0.5%={base:.6f} target5090=2.167650 diff={base-2.167650:+.6f}")
print(f"COSTCOLS full seed0 terminal@total0.25%/0.5%/1% = {terminal(0.0025):.4f}/{terminal(0.005):.4f}/{terminal(0.01):.4f}")

def solve_s(target,skip_year=None,lo=-0.02,hi=0.02):
    flo=terminal(0.005+2*lo,skip_year)-target; fhi=terminal(0.005+2*hi,skip_year)-target
    if flo<0 or fhi>0: return None
    for _ in range(80):
        mid=(lo+hi)/2
        if terminal(0.005+2*mid,skip_year)>target: lo=mid
        else: hi=mid
    return (lo+hi)/2

crit={}
for tgt in (1.44,1.0):
    s=solve_s(tgt); crit[tgt]=(s,0.005+2*s)
    print(f"CRIT full target={tgt} s_one_sided={s:.4%} total_cost={0.005+2*s:.4%} terminal={terminal(0.005+2*s):.6f}")

months=[f"2025-{m:02d}" for m in range(1,13)]
r25=[r for r in rows if r['year']==2025]
print(f"\n== 2025入场样本 closed={sum(1 for r in r25 if r['status']=='closed')} open={sum(1 for r in r25 if r['status']!='closed')} "
      f"entry_days={len(set(r['entry_date'] for r in r25))} codes={len(set(r['code'] for r in r25))} ==")
levels=[("base",0.005),("crit1.44",crit[1.44][1]),("crit1.0",crit[1.0][1])]
data={}
for name,tc in levels:
    term,cy,cm=run_path(tc); data[name]=(term,cy,cm,capsum_month(tc))
    print(f"CHECK {name} tc={tc:.4%} terminal={term:.6f} 1+sum_year_contrib={1+sum(cy.values()):.6f} "
          f"2025_contrib={cy[2025]:+.6f} sum_month2025={sum(cm.values()):+.6f} diff={sum(cm.values())-cy[2025]:+.2e}")
for m in months:
    mr=[r for r in r25 if r['month']==m]; mc=[r for r in mr if r['status']=='closed']
    mg=sum(r['gross'] for r in mc)/len(mc) if mc else 0.0
    line=f"MONTH {m} closed={len(mc)} entry_days={len(set(r['entry_date'] for r in mr))} mean_gross={mg:+.4%}"
    for name,tc in levels:
        term,cy,cm,capm=data[name]; c=cm.get(m,0.0)
        share_profit=f"{c/(term-1):+.2%}" if abs(term-1)>0.01 else "n/a(终值=1)"
        share_2025=f"{c/cy[2025]:+.2%}" if abs(cy[2025])>1e-9 else "n/a"
        line+=f" | {name} contrib={c:+.4f} share_profit={share_profit} share_2025={share_2025} cap_ent_sum={capm.get(m,0.0):.4f}"
    print(line)

# 逐月集中度(基准与临界1.44)
for name,tc in levels[:2]:
    term,cy,cm,capm=data[name]
    ranked=sorted(months,key=lambda m:-cm.get(m,0.0))
    pos=[m for m in months if cm.get(m,0.0)>0]; neg=[m for m in months if cm.get(m,0.0)<0]
    print(f"CONC {name} pos_months={len(pos)} neg_months={len(neg)} ranked_desc={[(m,round(cm.get(m,0.0),4)) for m in ranked]}")
    for k in (1,2,3,6):
        top=sum(cm.get(m,0.0) for m in ranked[:k])
        print(f"CONC {name} top{k}_contrib={top:+.4f} share_2025={top/cy[2025]:+.2%} share_profit={top/(term-1):+.2%}")

print("\n== 剔2025入场笔(资金闲置,后续笔序不变) ==")
for name,tc in [("total0%",0.0),("total0.25%",0.0025),("base_total0.5%(s=0)",0.005),
                ("crit1.44_tc",crit[1.44][1]),("crit1.0_tc",crit[1.0][1]),("total1%",0.01)]:
    term,cy,cm=run_path(tc,skip_year=2025)
    print(f"EXCL2025 {name} tc={tc:.4%} terminal={term:.6f} 1+sum_contrib={1+sum(cy.values()):.6f} "
          f"contrib_by_year={ {y:round(cy[y],4) for y in sorted(cy)} }")
# 对照: 算术扣贡献(非路径,仅示复利交互量级)
for name,tc in levels:
    term,cy,cm,capm=data[name]
    print(f"ARITH {name} 1+(total_contrib-2025_contrib)={1+(term-1-cy[2025]):.4f} vs skip_path_terminal={terminal(tc,skip_year=2025):.4f} (算术扣非可交易路径)")
for tgt in (1.44,1.0):
    t0=terminal(0.005,skip_year=2025)
    s=solve_s(tgt,skip_year=2025)
    exists = t0>=tgt  # s>=0时终值随s单调降(脚本下行验证单调样本点)
    print(f"EXCLCRIT target={tgt} terminal_at_s0={t0:.6f} exists_s_ge_0={exists} "
          f"s_solution_incl_negative={s:.4%} total_cost_at_solution={0.005+2*s:.4%} terminal_check={terminal(0.005+2*s,skip_year=2025):.6f} "
          f"s_vs_full_crit={s/crit[tgt][0]:+.2%} full_crit_s={crit[tgt][0]:.4%}")
mono=[terminal(0.005+2*s,skip_year=2025) for s in (-0.01,-0.005,0.0,0.001819,0.003439,0.01)]
print(f"EXCLMONO terminals@s=-1%,-0.5%,0,0.1819%,0.3439%,1% = {[round(x,4) for x in mono]} strictly_decreasing={all(mono[i]>mono[i+1] for i in range(len(mono)-1))}")

# 两段(沿5095,全样本入场年归集,基准)
term,cy,cm,capm=data["base"]
for label,ys in (("2021-23",[2021,2022,2023]),("2024-26",[2024,2025,2026])):
    nc=sum(1 for r in closed if r['year'] in ys)
    print(f"SEG base {label} closed={nc} contrib={sum(cy[y] for y in ys):+.4f}")

print("\nNOTE 逐月贡献为入场月归集的精确可加分解(cap_ent(tc)加权),含复利路径;非该月独立组合终值,不可连乘")
print("NOTE 剔2025=该年入场笔不做、资金闲置不付成本、同槽后续笔序不变;非把2025收益清零后照付成本,也非重跑选股补位(补位效果未核实)")
print("NOTE 未平仓3笔均2026入场不扣退出成本(沿5090);只seed0一本台账,30种子逐月/剔2025未实测,未核实")
print("formal_pass=0")
