import csv
from collections import defaultdict, Counter
# 5115 剔双top后2025逐月贡献审计(续5110): 只审计 formal_pass=0
# 沿5110的8槽链/贡献分解口径: cap_final-0.125=sum cap_ent_i(tc)*(factor_i-1)
# 三情景: before(全做) / excl1(剔sh605169 idx706) / excl2(再剔sz002871 idx712)
# 剔除=该笔不做,槽闲置不付成本,同槽后续笔序/时点不变,cap按剔除后路径滚动
# 2025逐月贡献按入场月归集; 基准0.5%为主, 成本三档0.25%/0.5%/1%
LEDGER="/home/hatch/workspace/goals/goal-4/hidden_files/helper-1147/5017_62_ledger_export/ledger_62_seed0.csv"
rows=list(csv.DictReader(open(LEDGER)))
closed=[r for r in rows if r['status']=='closed']; openr=[r for r in rows if r['status']!='closed']
for i,r in enumerate(rows):
    r['idx']=i; r['gross']=float(r['gross_r']); r['cap']=float(r['cap_ent'])
    r['year']=int(r['entry_date'][:4]); r['month']=r['entry_date'][:7]
print(f"LEDGER rows={len(rows)} closed={len(closed)} open={len(openr)} open_entry_years={[r['year'] for r in openr]}")
print(f"ENTRY days={len(set(r['entry_date'] for r in rows))} codes={len(set(r['code'] for r in rows))} range={min(r['entry_date'] for r in rows)}..{max(r['exit_date'] for r in rows)}")
# 8槽链重建(同5110)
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
    term=0.0; ci={}; cy=defaultdict(float); cm25=defaultdict(float)
    for slot,idxs in chains.items():
        cap=0.125
        for idx in idxs:
            r=rows[idx]
            if idx in skip_idx: continue
            if r['status']=='closed':
                c=cap*(r['gross']-tc); cap*=(1+r['gross']-tc)
            else:
                c=cap*r['gross']; cap*=(1+r['gross'])
            ci[idx]=c; cy[r['year']]+=c
            if r['year']==2025: cm25[r['month']]+=c
        term+=cap
    return term,ci,dict(cy),dict(cm25)

MONTHS=[f"2025-{m:02d}" for m in range(1,13)]
cnt=Counter(r['month'] for r in rows if r['year']==2025)
print(f"2025 entry trades by month={ {m:cnt.get(m,0) for m in MONTHS} } total={sum(cnt.values())}")

# top1/top2定位与断言对账5110
term_b,ci_b,cy_b,cm_b=run_path(0.005)
aug=[r for r in rows if r['month']=='2025-08']
top1=max(aug,key=lambda r:ci_b[r['idx']])
skip1=frozenset({top1['idx']})
term_1,ci_1,cy_1,cm_1=run_path(0.005,skip_idx=skip1)
aug_rest=[r for r in aug if r['idx']!=top1['idx']]
top2=max(aug_rest,key=lambda r:ci_1[r['idx']])
skip2=frozenset({top1['idx'],top2['idx']})
term_2,ci_2,cy_2,cm_2=run_path(0.005,skip_idx=skip2)
for label,t in (("TOP1",top1),("TOP2",top2)):
    print(f"{label} idx={t['idx']} code={t['code']} entry={t['entry_date']} exit={t['exit_date']} slot={t['slot']} gross={t['gross']:+.4%} "
          f"contrib_before={ci_b[t['idx']]:+.6f} contrib_excl1={ci_1.get(t['idx'],float('nan')):+.6f}")
print(f"RECONCILE excl1_2025_total={cy_1[2025]:+.6f} target5110=+0.8368 diff={cy_1[2025]-0.8368:+.6f}")
print(f"RECONCILE excl1_aug={cm_1['2025-08']:+.6f} target5110=+0.0687 diff={cm_1['2025-08']-0.0687:+.6f}")
print(f"RECONCILE full_terminal={term_b:.6f} target5110=2.1677 diff={term_b-2.1677:+.6f}")
print(f"RECONCILE excl1_terminal={term_1:.6f} target5110=2.0203 diff={term_1-2.0203:+.6f}")
print(f"RECONCILE before_2025_total={cy_b[2025]:+.6f} before_aug={cm_b['2025-08']:+.6f}")
assert top1['code']=='sh605169' and top1['entry_date']=='2025-08-01'
assert top2['code']=='sz002871' and top2['entry_date']=='2025-08-13'
assert abs(cy_1[2025]-0.8368)<5e-5, cy_1[2025]
assert abs(cm_1['2025-08']-0.0687)<5e-5, cm_1['2025-08']
assert abs(term_1-2.0203)<5e-5 and abs(term_b-2.1677)<5e-5
print("ASSERT top1=sh605169, top2=sz002871, excl1_2025~+0.8368, excl1_aug~+0.0687 OK")

# 成本三档: 终值 + 2025合计 + 逐月(三情景)
for tc in (0.0025,0.005,0.01):
    t0,_,cy0,cm0=run_path(tc); t1,_,cy1,cm1=run_path(tc,skip_idx=skip1); t2,_,cy2,cm2=run_path(tc,skip_idx=skip2)
    print(f"\nCOST tc={tc:.2%} terminal before={t0:.6f} excl1={t1:.6f} excl2={t2:.6f} d_excl2_vs_before={t2-t0:+.6f} d_excl2_vs_excl1={t2-t1:+.6f} "
          f"2025 before={cy0[2025]:+.6f} excl1={cy1[2025]:+.6f} excl2={cy2[2025]:+.6f} d2025_excl2_vs_excl1={cy2[2025]-cy1[2025]:+.6f} "
          f"aug before={cm0['2025-08']:+.6f} excl1={cm1['2025-08']:+.6f} excl2={cm2['2025-08']:+.6f} "
          f"check_month_sum_excl2={sum(cm2.get(m,0) for m in MONTHS):+.6f} 1+sum_year_excl2={1+sum(cy2.values()):.6f}")
    for m in MONTHS:
        print(f"COSTMONTH tc={tc:.2%} month={m} n={cnt.get(m,0)} before={cm0.get(m,0.0):+.4f} excl1={cm1.get(m,0.0):+.4f} excl2={cm2.get(m,0.0):+.4f} "
              f"d_excl2_vs_excl1={cm2.get(m,0.0)-cm1.get(m,0.0):+.4f}")

# 基准逐月排序(三情景)
def ranks(cm): return {m:i+1 for i,m in enumerate(sorted(MONTHS,key=lambda m:-cm.get(m,0.0)))}
rank_b,rank_1,rank_2=ranks(cm_b),ranks(cm_1),ranks(cm_2)
print("\n== 基准0.5% 2025逐月(按月份) ==")
for m in MONTHS:
    b,x1,x2=cm_b.get(m,0.0),cm_1.get(m,0.0),cm_2.get(m,0.0)
    print(f"MONTH {m} n={cnt.get(m,0)} before={b:+.4f} rank_before={rank_b[m]} excl1={x1:+.4f} rank_excl1={rank_1[m]} "
          f"excl2={x2:+.4f} share2025_excl2={x2/cy_2[2025]:+.2%} rank_excl2={rank_2[m]} "
          f"d_excl2_vs_excl1={x2-x1:+.4f} d_excl2_vs_before={x2-b:+.4f} rank_change_excl2_vs_excl1={rank_1[m]-rank_2[m]:+d}")
print("\n== 基准0.5% 排序并列 ==")
order_b=sorted(MONTHS,key=lambda m:-cm_b.get(m,0.0))
order_1=sorted(MONTHS,key=lambda m:-cm_1.get(m,0.0))
order_2=sorted(MONTHS,key=lambda m:-cm_2.get(m,0.0))
for i in range(12):
    print(f"RANK {i+1} before={order_b[i]} {cm_b.get(order_b[i],0.0):+.4f} | excl1={order_1[i]} {cm_1.get(order_1[i],0.0):+.4f} | excl2={order_2[i]} {cm_2.get(order_2[i],0.0):+.4f}")
print(f"ORDER before={order_b}")
print(f"ORDER excl1={order_1}")
print(f"ORDER excl2={order_2}")

# 8月残余与2025总贡献
for label,cm,cy,term,rank in (("before",cm_b,cy_b,term_b,rank_b),("excl1",cm_1,cy_1,term_1,rank_1),("excl2",cm_2,cy_2,term_2,rank_2)):
    a=cm['2025-08']
    print(f"\nAUG {label}={a:+.6f} rank={rank['2025-08']} share2025={a/cy[2025]:+.2%} share_profit={a/(term-1):+.2%}")
    print(f"Y2025 {label}={cy[2025]:+.6f} share_profit={cy[2025]/(term-1):+.2%} terminal={term:.6f}")
print(f"\nDELTA excl2_vs_excl1 aug={cm_2['2025-08']-cm_1['2025-08']:+.6f} y2025={cy_2[2025]-cy_1[2025]:+.6f} terminal={term_2-term_1:+.6f}")
print(f"DELTA excl2_vs_before aug={cm_2['2025-08']-cm_b['2025-08']:+.6f} y2025={cy_2[2025]-cy_b[2025]:+.6f} terminal={term_2-term_b:+.6f} "
      f"aug_residual_ratio_vs_before={cm_2['2025-08']/cm_b['2025-08']:.2%} y2025_ratio_vs_before={cy_2[2025]/cy_b[2025]:.2%}")
aug_rest2=[r for r in aug if r['idx'] not in skip2]
print(f"AUG excl2 n_trades={len(aug_rest2)} pos={sum(1 for r in aug_rest2 if ci_2[r['idx']]>0)} neg={sum(1 for r in aug_rest2 if ci_2[r['idx']]<0)} "
      f"pos_sum={sum(ci_2[r['idx']] for r in aug_rest2 if ci_2[r['idx']]>0):+.4f} neg_sum={sum(ci_2[r['idx']] for r in aug_rest2 if ci_2[r['idx']]<0):+.4f}")
top_aug2=max(aug_rest2,key=lambda r:ci_2[r['idx']]); bot_aug2=min(aug_rest2,key=lambda r:ci_2[r['idx']])
print(f"AUG excl2 top_trade idx={top_aug2['idx']} code={top_aug2['code']} entry={top_aug2['entry_date']} slot={top_aug2['slot']} gross={top_aug2['gross']:+.4%} contrib_excl2={ci_2[top_aug2['idx']]:+.4f}")
print(f"AUG excl2 bottom_trade idx={bot_aug2['idx']} code={bot_aug2['code']} entry={bot_aug2['entry_date']} slot={bot_aug2['slot']} gross={bot_aug2['gross']:+.4%} contrib_excl2={ci_2[bot_aug2['idx']]:+.4f} contrib_excl1={ci_1[bot_aug2['idx']]:+.4f}")
# top2同槽后续2025笔(资本缩放来源)
slot2_after=[r for r in rows if r['slot']==top2['slot'] and r['year']==2025 and r['idx']>top2['idx']]
print(f"TOP2SLOT slot={top2['slot']} 2025_after_top2 n={len(slot2_after)} months={Counter(r['month'] for r in slot2_after)}")
for r in slot2_after:
    print(f"TOP2SLOTRADE idx={r['idx']} code={r['code']} entry={r['entry_date']} month={r['month']} gross={r['gross']:+.4%} "
          f"contrib_excl1={ci_1[r['idx']]:+.4f} contrib_excl2={ci_2[r['idx']]:+.4f} delta={ci_2[r['idx']]-ci_1[r['idx']]:+.4f}")
non_aug_delta=sum(cm_2.get(m,0)-cm_1.get(m,0) for m in MONTHS if m!='2025-08')
print(f"NONAUG2025 excl2_vs_excl1 delta_sum={non_aug_delta:+.6f} pre_aug_deltas={ {m:round(cm_2.get(m,0)-cm_1.get(m,0),6) for m in MONTHS if m<'2025-08'} }")
# 集中度
for label,cm,cy in (("before",cm_b,cy_b),("excl1",cm_1,cy_1),("excl2",cm_2,cy_2)):
    o=sorted(MONTHS,key=lambda m:-cm.get(m,0.0))
    for k in (1,2,3):
        s=sum(cm.get(m,0.0) for m in o[:k])
        print(f"CONC {label} top{k}_months={o[:k]} contrib={s:+.4f} share2025={s/cy[2025]:+.2%}")
    pos=[m for m in MONTHS if cm.get(m,0)>0]; neg=[m for m in MONTHS if cm.get(m,0)<0]
    print(f"CONC {label} pos_months={len(pos)} neg_months={len(neg)} pos_sum={sum(cm[m] for m in pos):+.4f} neg_sum={sum(cm[m] for m in neg):+.4f}")
# 两段与逐年
for label,cy,t in (("before",cy_b,term_b),("excl1",cy_1,term_1),("excl2",cy_2,term_2)):
    print(f"YEAR {label} terminal={t:.6f} by_year={ {y:round(cy[y],4) for y in sorted(cy)} } "
          f"seg2021-23={sum(cy[y] for y in (2021,2022,2023)):+.4f} seg2024-26={sum(cy[y] for y in (2024,2025,2026)):+.4f}")
for label,ys in (("2021-23",[2021,2022,2023]),("2024-26",[2024,2025,2026])):
    print(f"SEG closed {label}={sum(1 for r in closed if r['year'] in ys)}")

print("\nNOTE 逐月贡献为入场月归集的精确可加分解(cap_ent(tc)加权),含复利路径;非该月独立组合终值,月间不可连乘")
print("NOTE 剔双top=两笔不做、资金闲置不付成本、同槽后续笔序不变;非重跑选股补位(补位效果未核实);8月后两槽后续笔贡献随资本缩放而变")
print("NOTE 未平仓3笔均2026入场不扣退出成本(沿5110);只seed0一本台账,30种子逐月重排未实测,未核实")
print("formal_pass=0")
