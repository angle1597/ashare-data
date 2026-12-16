import csv, statistics
from collections import defaultdict, Counter
# 5120 剔双top后2025 top3月集中审计(续5115): 只审计 formal_pass=0
# 沿5115的8槽链/贡献分解口径: cap_final-0.125=sum cap_ent_i(tc)*(factor_i-1)
# 基线=excl2(剔sh605169 idx706 + sz002871 idx712); top3月=2025-10/02/07(占85.98%)
# 逐月逐笔构成按入场月归集; 剔top月=该月入场笔全部不做,槽闲置不付成本,
# 同槽后续笔序/时点不变,cap按剔除后路径滚动(同5110/5115剔除口径,非重跑选股补位)
# 情景: base / -Oct / -Feb / -Jul(单剔) / -Oct-Feb / -Oct-Feb-Jul(累剔)
# 基准0.5%为主, 成本三档0.25%/0.5%/1%(每笔往返总成本)
LEDGER="/home/hatch/workspace/goals/goal-4/hidden_files/helper-1147/5017_62_ledger_export/ledger_62_seed0.csv"
rows=list(csv.DictReader(open(LEDGER)))
closed=[r for r in rows if r['status']=='closed']; openr=[r for r in rows if r['status']!='closed']
for i,r in enumerate(rows):
    r['idx']=i; r['gross']=float(r['gross_r']); r['cap']=float(r['cap_ent'])
    r['year']=int(r['entry_date'][:4]); r['month']=r['entry_date'][:7]
print(f"LEDGER rows={len(rows)} closed={len(closed)} open={len(openr)} open_entry_years={[r['year'] for r in openr]}")
print(f"ENTRY days={len(set(r['entry_date'] for r in rows))} codes={len(set(r['code'] for r in rows))} range={min(r['entry_date'] for r in rows)}..{max(r['exit_date'] for r in rows)}")
# 8槽链重建(同5110/5115)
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
print(f"2025 entry trades by month={ {m:cnt.get(m,0) for m in MONTHS} } total={sum(cnt.values())}")

# 双top定位与断言对账5115
term_b,ci_b,_,cy_b,cm_b=run_path(0.005)
aug=[r for r in rows if r['month']=='2025-08']
top1=max(aug,key=lambda r:ci_b[r['idx']])
term_1,ci_1,_,cy_1,cm_1=run_path(0.005,skip_idx=frozenset({top1['idx']}))
top2=max([r for r in aug if r['idx']!=top1['idx']],key=lambda r:ci_1[r['idx']])
skip2=frozenset({top1['idx'],top2['idx']})
term,ci,capi,cy,cm=run_path(0.005,skip_idx=skip2)
print(f"TOP1 idx={top1['idx']} code={top1['code']} entry={top1['entry_date']} slot={top1['slot']} gross={top1['gross']:+.4%}")
print(f"TOP2 idx={top2['idx']} code={top2['code']} entry={top2['entry_date']} slot={top2['slot']} gross={top2['gross']:+.4%}")
order=sorted(MONTHS,key=lambda m:-cm.get(m,0.0))
top3=order[:3]; top3_sum=sum(cm[m] for m in top3)
print(f"RECONCILE excl2_2025={cy[2025]:+.6f} target5115=+0.7385 diff={cy[2025]-0.7385:+.6f}")
print(f"RECONCILE excl2_terminal={term:.6f} target5115=1.9376 diff={term-1.9376:+.6f}")
print(f"RECONCILE excl2_aug={cm['2025-08']:+.6f} target5115=-0.0186 diff={cm['2025-08']-(-0.0186):+.6f}")
print(f"TOP3 months={top3} contribs={[round(cm[m],4) for m in top3]} sum={top3_sum:+.6f} share2025={top3_sum/cy[2025]:+.2%} target5115=85.98%")
print(f"REST9 months={order[3:]} sum={cy[2025]-top3_sum:+.6f} share2025={(cy[2025]-top3_sum)/cy[2025]:+.2%}")
assert top1['code']=='sh605169' and top2['code']=='sz002871'
assert top3==['2025-10','2025-02','2025-07'], top3
assert abs(cy[2025]-0.7385)<5e-5 and abs(term-1.9376)<5e-5 and abs(cm['2025-08']-(-0.0186))<5e-5
assert abs(top3_sum/cy[2025]-0.8598)<5e-5, top3_sum/cy[2025]
print("ASSERT top3=10/2/7月, excl2_2025~+0.7385, terminal~1.9376, top3_share~85.98% OK")

# 2025逐月基线(剔双top后)
print("\n== 基准0.5% excl2 2025逐月 ==")
for i,m in enumerate(order,1):
    print(f"MONTH rank={i} {m} n={cnt.get(m,0)} contrib={cm.get(m,0.0):+.4f} share2025={cm.get(m,0.0)/cy[2025]:+.2%}")

# top3月逐笔构成(按贡献降序)
for m in top3:
    tr=sorted([r for r in rows if r['month']==m],key=lambda r:-ci[r['idx']])
    pos=[r for r in tr if ci[r['idx']]>0]; neg=[r for r in tr if ci[r['idx']]<0]
    print(f"\n== TOPMONTH {m} n={len(tr)} contrib={cm[m]:+.6f} share2025={cm[m]/cy[2025]:+.2%} "
          f"pos_n={len(pos)} pos_sum={sum(ci[r['idx']] for r in pos):+.4f} neg_n={len(neg)} neg_sum={sum(ci[r['idx']] for r in neg):+.4f} "
          f"median_contrib={statistics.median(ci[r['idx']] for r in tr):+.4f} median_gross={statistics.median(r['gross'] for r in tr):+.2%} "
          f"slots={sorted(Counter(r['slot'] for r in tr).items())} ==")
    cum=0.0
    for k,r in enumerate(tr,1):
        cum+=ci[r['idx']]
        print(f"TRADE {m} rank={k} idx={r['idx']} code={r['code']} entry={r['entry_date']} exit={r['exit_date']} slot={r['slot']} "
              f"gross={r['gross']:+.4%} cap_ent_excl2={capi[r['idx']]:.4f} contrib={ci[r['idx']]:+.4f} "
              f"share_month={ci[r['idx']]/cm[m]:+.2%} share2025={ci[r['idx']]/cy[2025]:+.2%} cum_contrib={cum:+.4f} cum_share_month={cum/cm[m]:+.2%}")
    for k in (1,2,3,5):
        if k<=len(tr):
            s=sum(ci[r['idx']] for r in tr[:k])
            print(f"MONTHCONC {m} top{k}_trades={[r['code'] for r in tr[:k]]} contrib={s:+.4f} share_month={s/cm[m]:+.2%} share2025={s/cy[2025]:+.2%} residual_after_top{k}={cm[m]-s:+.4f}")
    # 剔月内top1笔后该月残余(纯会计相减; 路径效应另见下方剔月情景的同槽缩放说明)
    print(f"MONTHRESID {m} excl_top1_trade_accounting={cm[m]-ci[tr[0]['idx']]:+.4f} excl_top3_trades_accounting={cm[m]-sum(ci[r['idx']] for r in tr[:3]):+.4f}")

# top3月合计逐笔集中: 42笔合池
pool=sorted([r for r in rows if r['month'] in top3],key=lambda r:-ci[r['idx']])
pos=[r for r in pool if ci[r['idx']]>0]; neg=[r for r in pool if ci[r['idx']]<0]
print(f"\nPOOL top3months n={len(pool)} contrib={top3_sum:+.6f} pos_n={len(pos)} pos_sum={sum(ci[r['idx']] for r in pos):+.4f} "
      f"neg_n={len(neg)} neg_sum={sum(ci[r['idx']] for r in neg):+.4f} median_contrib={statistics.median(ci[r['idx']] for r in pool):+.4f}")
for k in (1,2,3,5,10):
    s=sum(ci[r['idx']] for r in pool[:k])
    print(f"POOLCONC top{k} codes={[(r['month'],r['code']) for r in pool[:k]]} contrib={s:+.4f} share_top3pool={s/top3_sum:+.2%} share2025={s/cy[2025]:+.2%}")
print(f"POOL bottom5={[(r['month'],r['code'],round(ci[r['idx']],4)) for r in pool[-5:]]}")

# 剔top月情景(闲置口径): 单剔与累剔
idx_by_month={m:frozenset(r['idx'] for r in rows if r['month']==m) for m in MONTHS}
SCEN=[("base_excl2",frozenset()),
      ("excl_Oct",idx_by_month['2025-10']),
      ("excl_Feb",idx_by_month['2025-02']),
      ("excl_Jul",idx_by_month['2025-07']),
      ("excl_OctFeb",idx_by_month['2025-10']|idx_by_month['2025-02']),
      ("excl_OctFebJul",idx_by_month['2025-10']|idx_by_month['2025-02']|idx_by_month['2025-07'])]
print("\n== 剔top月情景 基准0.5% ==")
base2025,base_term=cy[2025],term
for name,extra in SCEN:
    t,_,_,cyx,cmx=run_path(0.005,skip_idx=skip2|extra)
    remain=[m for m in MONTHS if not (idx_by_month[m] & extra)]
    o=sorted(remain,key=lambda m:-cmx.get(m,0.0))
    # 会计相减对照: 基线2025 - 被剔月基线贡献和(无路径缩放)
    acct=base2025-sum(cm[m] for m in MONTHS if idx_by_month[m] & extra)
    print(f"SCEN {name} skipped_trades={len(extra)} terminal={t:.6f} d_terminal_vs_base={t-base_term:+.6f} "
          f"y2025={cyx[2025]:+.6f} d2025_vs_base={cyx[2025]-base2025:+.6f} y2025_ratio_vs_base={cyx[2025]/base2025:.2%} "
          f"accounting_subtract_2025={acct:+.6f} path_effect={cyx[2025]-acct:+.6f} "
          f"share_profit2025={cyx[2025]/(t-1):+.2%} by_year={ {y:round(cyx[y],4) for y in sorted(cyx)} } "
          f"seg2021-23={sum(cyx[y] for y in (2021,2022,2023)):+.4f} seg2024-26={sum(cyx[y] for y in (2024,2025,2026)):+.4f}")
    print(f"SCENMONTH {name} remaining_order={[(m,round(cmx.get(m,0.0),4)) for m in o]} "
          f"pos_months={sum(1 for m in remain if cmx.get(m,0)>0)} neg_months={sum(1 for m in remain if cmx.get(m,0)<0)} "
          f"check_month_sum={sum(cmx.get(m,0.0) for m in MONTHS):+.6f} 1+sum_year={1+sum(cyx.values()):.6f}")

# 成本三档: 各情景终值+2025
print("\n== 成本三档 ==")
for tc in (0.0025,0.005,0.01):
    for name,extra in SCEN:
        t,_,_,cyx,cmx=run_path(tc,skip_idx=skip2|extra)
        print(f"COST tc={tc:.2%} scen={name} terminal={t:.6f} y2025={cyx[2025]:+.6f} "
              f"top3month_contrib={[round(cmx.get(m,0.0),4) for m in top3]} top3_sum={sum(cmx.get(m,0.0) for m in top3):+.4f} "
              f"check_month_sum={sum(cmx.get(m,0.0) for m in MONTHS):+.6f} 1+sum_year={1+sum(cyx.values()):.6f}")

# 两段/逐年基线
print(f"\nYEAR base_excl2 terminal={term:.6f} by_year={ {y:round(cy[y],4) for y in sorted(cy)} } "
      f"seg2021-23={sum(cy[y] for y in (2021,2022,2023)):+.4f} seg2024-26={sum(cy[y] for y in (2024,2025,2026)):+.4f} "
      f"y2025_share_profit={cy[2025]/(term-1):+.2%} top3_share_profit={top3_sum/(term-1):+.2%}")
for label,ys in (("2021-23",[2021,2022,2023]),("2024-26",[2024,2025,2026])):
    print(f"SEG closed {label}={sum(1 for r in closed if r['year'] in ys)}")

print("\nNOTE 逐月/逐笔贡献为入场月归集的精确可加分解(cap_ent(tc)加权),含复利路径;非该月独立组合终值,月间不可连乘")
print("NOTE 剔top月=该月入场笔全部不做、资金闲置不付成本、同槽后续笔序不变;非重跑选股补位(补位效果未核实);被剔月之后月份贡献随同槽资本缩放而变,故剔后2025不等于会计相减(path_effect行)")
print("NOTE 未平仓3笔均2026入场不扣退出成本(沿5115);只seed0一本台账,30种子逐月重排未实测,未核实")
print("formal_pass=0")
