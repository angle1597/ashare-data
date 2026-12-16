import csv
from collections import defaultdict, Counter
# 5110 剔sh605169后2025逐月贡献重排审计(续5105): 只审计 formal_pass=0
# 沿5105的8槽链/贡献分解口径: cap_final-0.125=sum cap_ent_i(tc)*(factor_i-1)
# 剔top1 idx706 sh605169(2025-08-01入场): 该笔不做,槽闲置不付成本,同槽后续笔序/时点不变
# 2025逐月贡献按入场月归集; 基准0.5%为主, 成本三档0.25%/0.5%/1%给逐月与2025合计
LEDGER="/home/hatch/workspace/goals/goal-4/hidden_files/helper-1147/5017_62_ledger_export/ledger_62_seed0.csv"
rows=list(csv.DictReader(open(LEDGER)))
closed=[r for r in rows if r['status']=='closed']; openr=[r for r in rows if r['status']!='closed']
for i,r in enumerate(rows):
    r['idx']=i; r['gross']=float(r['gross_r']); r['cap']=float(r['cap_ent'])
    r['year']=int(r['entry_date'][:4]); r['month']=r['entry_date'][:7]
print(f"LEDGER rows={len(rows)} closed={len(closed)} open={len(openr)} open_entry_years={[r['year'] for r in openr]}")
print(f"ENTRY days={len(set(r['entry_date'] for r in rows))} codes={len(set(r['code'] for r in rows))} range={min(r['entry_date'] for r in rows)}..{max(r['exit_date'] for r in rows)}")
# 8槽链重建(同5105)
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
    term=0.0; ci={}; capi={}; cy=defaultdict(float); cm25=defaultdict(float)
    for slot,idxs in chains.items():
        cap=0.125
        for idx in idxs:
            r=rows[idx]
            if idx in skip_idx: continue
            capi[idx]=cap
            if r['status']=='closed':
                c=cap*(r['gross']-tc); cap*=(1+r['gross']-tc)
            else:
                c=cap*r['gross']; cap*=(1+r['gross'])
            ci[idx]=c; cy[r['year']]+=c
            if r['year']==2025: cm25[r['month']]+=c
        term+=cap
    return term,ci,capi,dict(cy),dict(cm25)

MONTHS=[f"2025-{m:02d}" for m in range(1,13)]
cnt=Counter(r['month'] for r in rows if r['year']==2025)
cnt_closed=Counter(r['month'] for r in closed if r['year']==2025)
print(f"2025 entry trades by month={ {m:cnt.get(m,0) for m in MONTHS} } total={sum(cnt.values())}")
print(f"2025 closed by month={ {m:cnt_closed.get(m,0) for m in MONTHS} } total={sum(cnt_closed.values())} open2025={sum(cnt.values())-sum(cnt_closed.values())}")

# top1定位与断言对账5105
term_b,ci_b,_,cy_b,cm_b=run_path(0.005)
aug=[r for r in rows if r['month']=='2025-08']
top1=max(aug,key=lambda r:ci_b[r['idx']])
print(f"TOP1 idx={top1['idx']} code={top1['code']} entry={top1['entry_date']} exit={top1['exit_date']} slot={top1['slot']} gross={top1['gross']:+.4%} contrib_base={ci_b[top1['idx']]:+.6f}")
skip=frozenset({top1['idx']})
term_x,ci_x,_,cy_x,cm_x=run_path(0.005,skip_idx=skip)
print(f"RECONCILE full_terminal_base={term_b:.6f} target5105=2.1677 diff={term_b-2.1677:+.6f}")
print(f"RECONCILE excl_terminal_base={term_x:.6f} target5105=2.0203 diff={term_x-2.0203:+.6f}")
print(f"RECONCILE aug_contrib_before={cm_b['2025-08']:+.6f} target5105=+0.4834 diff={cm_b['2025-08']-0.4834:+.6f}")
print(f"RECONCILE aug_contrib_excl={cm_x['2025-08']:+.6f} target5105_report=+0.0687 diff={cm_x['2025-08']-0.0687:+.6f}")
print(f"RECONCILE top1_share_aug={ci_b[top1['idx']]/cm_b['2025-08']:+.2%} target5105=90.11%")
assert top1['code']=='sh605169' and top1['entry_date']=='2025-08-01'
assert abs(term_x-2.0203)<5e-5, term_x
assert abs(cm_b['2025-08']-0.4834)<5e-5, cm_b['2025-08']
assert abs(term_b-2.1677)<5e-5, term_b
print("ASSERT top1=sh605169, excl_terminal~2.0203, aug_before~+0.4834, full_terminal~2.1677 OK")

# 成本三档: 终值 + 2025合计 + 逐月(剔前/剔后)
for tc in (0.0025,0.005,0.01):
    t0,_,_,cy0,cm0=run_path(tc); t1,_,_,cy1,cm1=run_path(tc,skip_idx=skip)
    print(f"\nCOST tc={tc:.2%} full_terminal={t0:.6f} excl_terminal={t1:.6f} delta={t1-t0:+.6f} "
          f"2025_before={cy0[2025]:+.6f} 2025_excl={cy1[2025]:+.6f} delta2025={cy1[2025]-cy0[2025]:+.6f} "
          f"check_month_sum_before={sum(cm0.get(m,0) for m in MONTHS):+.6f} check_month_sum_excl={sum(cm1.get(m,0) for m in MONTHS):+.6f} "
          f"1+sum_year_before={1+sum(cy0.values()):.6f} 1+sum_year_excl={1+sum(cy1.values()):.6f}")
    for m in MONTHS:
        print(f"COSTMONTH tc={tc:.2%} month={m} n={cnt.get(m,0)} before={cm0.get(m,0.0):+.4f} excl={cm1.get(m,0.0):+.4f} delta={cm1.get(m,0.0)-cm0.get(m,0.0):+.4f}")

# 基准逐月排序并列(剔前 vs 剔后)
rank_b={m:i+1 for i,m in enumerate(sorted(MONTHS,key=lambda m:-cm_b.get(m,0.0)))}
rank_x={m:i+1 for i,m in enumerate(sorted(MONTHS,key=lambda m:-cm_x.get(m,0.0)))}
print("\n== 基准0.5% 2025逐月(按月份) ==")
for m in MONTHS:
    b,x=cm_b.get(m,0.0),cm_x.get(m,0.0)
    print(f"MONTH {m} n={cnt.get(m,0)} before={b:+.4f} share2025_before={b/cy_b[2025]:+.2%} rank_before={rank_b[m]} "
          f"excl={x:+.4f} share2025_excl={x/cy_x[2025]:+.2%} rank_excl={rank_x[m]} delta={x-b:+.4f} rank_change={rank_b[m]-rank_x[m]:+d}")
print("\n== 基准0.5% 排序并列 ==")
order_b=sorted(MONTHS,key=lambda m:-cm_b.get(m,0.0)); order_x=sorted(MONTHS,key=lambda m:-cm_x.get(m,0.0))
for i in range(12):
    mb,mx=order_b[i],order_x[i]
    print(f"RANK {i+1} before_month={mb} contrib={cm_b.get(mb,0.0):+.4f} | excl_month={mx} contrib={cm_x.get(mx,0.0):+.4f}")
print(f"ORDER before={order_b}")
print(f"ORDER excl={order_x}")

# 8月残余与2025总贡献
b_aug,x_aug=cm_b['2025-08'],cm_x['2025-08']
print(f"\nAUG before={b_aug:+.6f} rank={rank_b['2025-08']} share2025={b_aug/cy_b[2025]:+.2%} share_profit={b_aug/(term_b-1):+.2%}")
print(f"AUG excl_residual={x_aug:+.6f} rank={rank_x['2025-08']} share2025_excl={x_aug/cy_x[2025]:+.2%} share_profit_excl={x_aug/(term_x-1):+.2%} "
      f"delta={x_aug-b_aug:+.6f} residual_ratio={x_aug/b_aug:.2%}")
aug_rest=[r for r in aug if r['idx']!=top1['idx']]
print(f"AUG excl n_trades={len(aug_rest)} pos={sum(1 for r in aug_rest if ci_x[r['idx']]>0)} neg={sum(1 for r in aug_rest if ci_x[r['idx']]<0)} "
      f"pos_sum={sum(ci_x[r['idx']] for r in aug_rest if ci_x[r['idx']]>0):+.4f} neg_sum={sum(ci_x[r['idx']] for r in aug_rest if ci_x[r['idx']]<0):+.4f}")
top_aug_x=max(aug_rest,key=lambda r:ci_x[r['idx']]); bot_aug_x=min(aug_rest,key=lambda r:ci_x[r['idx']])
print(f"AUG excl top_trade idx={top_aug_x['idx']} code={top_aug_x['code']} entry={top_aug_x['entry_date']} gross={top_aug_x['gross']:+.4%} contrib_excl={ci_x[top_aug_x['idx']]:+.4f}")
print(f"AUG excl bottom_trade idx={bot_aug_x['idx']} code={bot_aug_x['code']} entry={bot_aug_x['entry_date']} gross={bot_aug_x['gross']:+.4%} contrib_excl={ci_x[bot_aug_x['idx']]:+.4f} contrib_before={ci_b[bot_aug_x['idx']]:+.4f}")
print(f"Y2025 before={cy_b[2025]:+.6f} excl={cy_x[2025]:+.6f} delta={cy_x[2025]-cy_b[2025]:+.6f} delta_ratio={(cy_x[2025]-cy_b[2025])/cy_b[2025]:+.2%} "
      f"share_profit_before={cy_b[2025]/(term_b-1):+.2%} share_profit_excl={cy_x[2025]/(term_x-1):+.2%}")
# 非8月变化来源: 同槽6后续2025笔
slot6_2025_after=[r for r in rows if r['slot']==top1['slot'] and r['year']==2025 and r['idx']>top1['idx']]
print(f"SLOT6 2025_after_top1 n={len(slot6_2025_after)} months={Counter(r['month'] for r in slot6_2025_after)}")
for r in slot6_2025_after:
    print(f"SLOT6TRADE idx={r['idx']} code={r['code']} entry={r['entry_date']} month={r['month']} gross={r['gross']:+.4%} contrib_before={ci_b[r['idx']]:+.4f} contrib_excl={ci_x[r['idx']]:+.4f} delta={ci_x[r['idx']]-ci_b[r['idx']]:+.4f}")
non_aug_delta=sum(cm_x.get(m,0)-cm_b.get(m,0) for m in MONTHS if m!='2025-08')
print(f"NONAUG2025 delta_sum={non_aug_delta:+.6f} (同槽后续资本缩放; 8月前月份delta应为0: "
      f"{ {m:round(cm_x.get(m,0)-cm_b.get(m,0),6) for m in MONTHS if m<'2025-08'} })")
# 集中度: top1/2/3月
for label,cm,cy in (("before",cm_b,cy_b),("excl",cm_x,cy_x)):
    o=sorted(MONTHS,key=lambda m:-cm.get(m,0.0))
    for k in (1,2,3):
        s=sum(cm.get(m,0.0) for m in o[:k])
        print(f"CONC {label} top{k}_months={o[:k]} contrib={s:+.4f} share2025={s/cy[2025]:+.2%}")
    pos=[m for m in MONTHS if cm.get(m,0)>0]; neg=[m for m in MONTHS if cm.get(m,0)<0]
    print(f"CONC {label} pos_months={len(pos)} neg_months={len(neg)} pos_sum={sum(cm[m] for m in pos):+.4f} neg_sum={sum(cm[m] for m in neg):+.4f}")

# 两段与逐年(基准,剔前/剔后)
for label,cy,t in (("before",cy_b,term_b),("excl",cy_x,term_x)):
    print(f"YEAR {label} terminal={t:.6f} by_year={ {y:round(cy[y],4) for y in sorted(cy)} } "
          f"seg2021-23={sum(cy[y] for y in (2021,2022,2023)):+.4f} seg2024-26={sum(cy[y] for y in (2024,2025,2026)):+.4f}")
for label,ys in (("2021-23",[2021,2022,2023]),("2024-26",[2024,2025,2026])):
    print(f"SEG closed {label}={sum(1 for r in closed if r['year'] in ys)}")

print("\nNOTE 逐月贡献为入场月归集的精确可加分解(cap_ent(tc)加权),含复利路径;非该月独立组合终值,月间不可连乘")
print("NOTE 剔top1=该笔不做、资金闲置不付成本、同槽后续笔序不变;非重跑选股补位(补位效果未核实);8月后同槽笔贡献随资本缩放而变,故9-12月亦有delta")
print("NOTE 未平仓3笔均2026入场不扣退出成本(沿5105);只seed0一本台账,30种子逐月重排未实测,未核实")
print("formal_pass=0")
