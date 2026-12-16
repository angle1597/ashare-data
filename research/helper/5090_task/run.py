import csv, statistics
from collections import defaultdict
# 沿5064引擎/台账口径: 基准0.5%为每笔往返总扣减; 单边滑点s为额外,双边2s叠加,total=0.005+2s
LEDGER="/home/hatch/workspace/goals/goal-4/hidden_files/helper-1147/5017_62_ledger_export/ledger_62_seed0.csv"
rows=list(csv.DictReader(open(LEDGER)))
closed=[r for r in rows if r['status']=='closed']; openr=[r for r in rows if r['status']!='closed']
for r in rows:
    r['gross']=float(r['gross_r']); r['cap']=float(r['cap_ent'])
    r['net05']=float(r['net_r_05']) if r['net_r_05'] else None
print(f"LEDGER rows={len(rows)} closed={len(closed)} open={len(openr)} max|gross-0.005-net05|={max(abs(r['gross']-0.005-r['net05']) for r in closed):.2e}")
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
    if r['status']=='closed': pending.append((r['exit_date'],r['cap']*(1+r['net05']),slot))
print(f"CHAINS lens={[len(chains[i]) for i in sorted(chains)]} max_match_err={maxerr:.2e} unmatched={unmatched}")
def terminal(tc):
    term=0.0
    for slot,idxs in chains.items():
        cap=0.125
        for idx in idxs:
            r=rows[idx]; cap*=(1+r['gross']-tc) if r['status']=='closed' else (1+r['gross'])
        term+=cap
    return term
def stepped_dd(tc):
    cap_ent={}
    for slot,idxs in chains.items():
        cap=0.125
        for idx in idxs:
            cap_ent[idx]=cap; r=rows[idx]; cap*=(1+r['gross']-tc) if r['status']=='closed' else (1+r['gross'])
    cur={i:0.125 for i in range(8)}; peak=1.0; mdd=0.0
    exits=sorted(closed,key=lambda r:(r['exit_date'],int(r['seq']))); i=0
    while i<len(exits):
        d=exits[i]['exit_date']
        while i<len(exits) and exits[i]['exit_date']==d:
            r=exits[i]; cur[r['slot']]=cap_ent[int(r['seq'])]*(1+r['gross']-tc); i+=1
        eq=sum(cur.values()); peak=max(peak,eq); mdd=min(mdd,eq/peak-1)
    return mdd
base=terminal(0.005)
print(f"RECONCILE seed0@0.5%={base:.6f} target=2.167650 diff={base-2.167650:+.6f}")
for s in (0.001,0.003,0.005):
    print(f"RECONCILE5064 s={s:.1%} terminal={terminal(0.005+2*s):.4f}")
def solve_s(target_term):
    lo,hi=-0.0025,0.02
    assert terminal(0.005+2*lo)>target_term>terminal(0.005+2*hi)
    for _ in range(80):
        mid=(lo+hi)/2
        if terminal(0.005+2*mid)>target_term: lo=mid
        else: hi=mid
    return (lo+hi)/2
print("\n== seed0临界(二分,主口径 total=0.5%+2s) ==")
for tgt in (1.44,1.0):
    s=solve_s(tgt); tc=0.005+2*s
    print(f"CRIT seed0_target={tgt} s_one_sided={s:.4%} (={s*100:.4f}%) total_cost={tc:.4%} check_terminal={terminal(tc):.6f} stepped_dd={stepped_dd(tc):.4f}")
    for ds in (-0.0001,0.0001):
        print(f"  GRID s={s+ds:.4%} terminal={terminal(0.005+2*(s+ds)):.4f}  (±0.01%精度带)")
print("\n== 扫描 s=0..0.50% 步长0.05% ==")
for k in range(11):
    s=k*0.0005; tc=0.005+2*s; t=terminal(tc)
    print(f"SCAN s={s:.2%} total={tc:.2%} seed0={t:.4f} ratio={t/base:.4f} scaled30med_est={2.7307*t/base:.4f}(未核实) stepped_dd={stepped_dd(tc):.4f}")
print("\n== 成本三档关系: 三档是每笔往返总成本; 滑点s为基准0.5%之外的额外单边,total=0.5%+2s ==")
med30={0.0025:3.5975,0.005:2.7307,0.01:1.5725}  # 5017原值
for tc,m in med30.items():
    s=(tc-0.005)/2; t=terminal(tc)
    print(f"TIER total_cost={tc:.2%} equiv_s_one_sided={s:+.3%} seed0={t:.4f} med30_5017={m} scaled_est={2.7307*t/base:.4f}(未核实) scaled_vs_med30={2.7307*t/base-m:+.4f}")
print("\n== 30种子缩放估算临界(未核实,非实测): scaled=2.7307*seed0(s)/seed0(0) ==")
for tgt in (1.44,1.0):
    need=base*tgt/2.7307; s=solve_s(need)
    print(f"CRIT_SCALED med30_target={tgt} need_seed0={need:.4f} s_one_sided={s:.4%} total_cost={0.005+2*s:.4%} check_scaled={2.7307*terminal(0.005+2*s)/base:.6f} (未核实估算)")
print("NOTE 缩放误差参照: s=0.25%(total=1%)缩放估算 vs 5017实测30种子中位1.5725,差见TIER行;缩放假设各种子相对衰减同seed0,未核实")
print(f"OPEN_POS n={len(openr)} cap_ent_sum={sum(r['cap'] for r in openr):.4f} 未扣退出滑点(引擎口径,终值略高估)")
print("formal_pass=0")
