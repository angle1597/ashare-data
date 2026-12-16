import csv, math, statistics
from collections import defaultdict

LEDGER="/home/hatch/workspace/goals/goal-4/hidden_files/helper-1147/5017_62_ledger_export/ledger_62_seed0.csv"
rows=list(csv.DictReader(open(LEDGER)))
closed=[r for r in rows if r['status']=='closed']
openr=[r for r in rows if r['status']!='closed']
for r in rows:
    r['gross']=float(r['gross_r']); r['cap']=float(r['cap_ent'])
    r['net05']=float(r['net_r_05']) if r['net_r_05'] else None
print(f"LEDGER rows={len(rows)} closed={len(closed)} open={len(openr)}")
print(f"CHECK max|gross-0.005-net05|={max(abs(r['gross']-0.005-r['net05']) for r in closed):.2e}  (基准成本0.5%为每笔往返总扣减,引擎cap*=(1+r-cost))")
print(f"ENTRY entry_days={len(set(r['entry_date'] for r in rows))} unique_codes={len(set(r['code'] for r in rows))} range={min(r['entry_date'] for r in rows)}..{max(r['exit_date'] for r in rows)}")

# --- reconstruct 8 slot chains: cap_ent == freed slot cap after prior exit (cap_ent_prev*(1+net_prev)) ---
# process in seq order; maintain pool of free slot caps (value, slot_id); match nearest within tol
def build_chains():
    free=[(0.125,i) for i in range(8)]  # (cap, slot)
    chains=defaultdict(list)  # slot -> list of row idx in order
    # exits free slots over time; but seq order is exit order for closed? check: seq sorted by exit then entry? verify matching ignoring time first
    maxerr=0.0; unmatched=0
    pending=[]  # (exit_date, cap_after, slot)
    # rows seq: closed in exit order, open at end. Entry of a trade must match a slot freed on/before entry_date (same-day refill allowed per engine loop order? engine exits then entries same day)
    for idx,r in enumerate(rows):
        # release pending exits with exit_date <= entry_date
        still=[]
        for ed,cap_after,slot in pending:
            if ed<=r['entry_date']: free.append((cap_after,slot))
            else: still.append((ed,cap_after,slot))
        pending=still
        if not free:
            unmatched+=1; print("NO_FREE",idx,r); continue
        j=min(range(len(free)),key=lambda k:abs(free[k][0]-r['cap']))
        err=abs(free[j][0]-r['cap']); maxerr=max(maxerr,err)
        if err>1e-5: unmatched+=1; print(f"MATCH_ERR idx={idx} cap={r['cap']} best={free[j]} err={err:.2e}")
        slot=free.pop(j)[1]; r['slot']=slot; chains[slot].append(idx)
        if r['status']=='closed':
            pending.append((r['exit_date'], r['cap']*(1+r['net05']), slot))
    return chains,maxerr,unmatched,free,pending

chains,maxerr,unmatched,free,pending=build_chains()
print(f"CHAINS slots={len(chains)} lens={[len(chains[i]) for i in sorted(chains)]} max_match_err={maxerr:.2e} unmatched={unmatched} free_at_end={len(free)} pending={len(pending)}")

def terminal(total_cost):
    """slot-compound terminal: each slot cap starts 1/8, closed trade cap*=(1+gross-total_cost); open marked cap*(1+gross) no exit cost (engine口径)"""
    term=0.0; slot_final={}
    for slot,idxs in chains.items():
        cap=0.125
        for idx in idxs:
            r=rows[idx]
            if r['status']=='closed': cap*= (1+r['gross']-total_cost)
            else: cap*= (1+r['gross'])  # open marked, no cost deducted
        slot_final[slot]=cap; term+=cap
    return term,slot_final

def stepped_dd(total_cost):
    """exit-date stepped equity: in-position slots at entry cap (cost basis), free slots at cap; NOT daily MTM"""
    # events: at each exit date, slot cap updates; equity = sum slot caps (open slots at cap_ent_newcost)
    slot_cap={i:0.125 for i in range(8)}
    # need cap_ent under new cost per trade: recompute chain caps
    cap_ent_new={}
    for slot,idxs in chains.items():
        cap=0.125
        for idx in idxs:
            cap_ent_new[idx]=cap; r=rows[idx]
            cap*= (1+r['gross']-total_cost) if r['status']=='closed' else (1+r['gross'])
    # timeline by exit_date of closed trades: equity after exits that day = sum over slots of (cap after last exit <=date, but if slot re-entered, at its new cap_ent which equals post-exit cap) => simply slot_cap updated at exits; open slots contribute cap_ent_new
    eq=1.0; peak=1.0; mdd=0.0; curve=[]
    exits=sorted([r for r in rows if r['status']=='closed'],key=lambda r:(r['exit_date'],int(r['seq'])))
    # slot current value starts 0.125; on exit update to cap_ent_new*(1+gross-cost)
    cur={i:0.125 for i in range(8)}
    i=0
    while i<len(exits):
        d=exits[i]['exit_date']
        while i<len(exits) and exits[i]['exit_date']==d:
            r=exits[i]; idx=int(r['seq']); cur[r['slot']]=cap_ent_new[idx]*(1+r['gross']-total_cost); i+=1
        eq=sum(cur.values()); curve.append((d,eq)); peak=max(peak,eq); mdd=min(mdd,eq/peak-1)
    return mdd,curve

base,_=terminal(0.005)
print(f"RECONCILE seed0_terminal@cost0.5%={base:.6f} target=2.167650 diff={base-2.167650:+.6f}")
mdd0,_=stepped_dd(0.005)
print(f"STEPPED_DD@0.5%={mdd0:.4f} (exit-date stepped,非日频MTM;引擎日频seed0 MDD=-0.3266,口径不同未核实)")

print("\n== 主口径: 单边滑点s,买卖双边额外2s,叠加基准0.5%总成本 => total=0.005+2s ==")
for s in (0.0,0.001,0.003,0.005):
    tc=0.005+2*s; term,sf=terminal(tc); mdd,_=stepped_dd(tc)
    nets=[r['gross']-tc for r in closed]
    print(f"SLIP_ONE_SIDED s={s:.3%} extra_roundtrip={2*s:.3%} total_cost={tc:.3%} seed0_terminal={term:.4f} ratio_vs_base={term/base:.4f} stepped_dd={mdd:.4f} trade_net_mean={statistics.mean(nets):.6f} trade_net_med={statistics.median(nets):.6f} win={sum(1 for x in nets if x>0)/len(nets):.4f} scaled30med_est={2.7307*term/base:.4f}(未核实估算)")

print("\n== 备口径A: 滑点档=双边合计额外s => total=0.005+s ==")
for s in (0.001,0.003,0.005):
    tc=0.005+s; term,_=terminal(tc); mdd,_=stepped_dd(tc)
    print(f"SLIP_ROUNDTRIP_EXTRA s={s:.3%} total_cost={tc:.3%} seed0_terminal={term:.4f} ratio_vs_base={term/base:.4f} stepped_dd={mdd:.4f} scaled30med_est={2.7307*term/base:.4f}(未核实估算)")

print("\n== 备口径B: 滑点档=总成本本身(替代0.5%) total=s ==")
for s in (0.001,0.003,0.005):
    term,_=terminal(s); mdd,_=stepped_dd(s)
    print(f"TOTAL_COST s={s:.3%} seed0_terminal={term:.4f} ratio_vs_base={term/base:.4f} stepped_dd={mdd:.4f}")

# basket (equal-weight per trade, not slot compound) for reference
print("\n== 篮子等权(每笔等权几何,非8槽复利,仅参照) ==")
for s in (0.0,0.001,0.003,0.005):
    tc=0.005+2*s
    g=math.exp(sum(math.log(1+r['gross']-tc) for r in closed)/len(closed))-1
    print(f"BASKET s_one_sided={s:.3%} total_cost={tc:.3%} per_trade_geo_mean={g:.6f} arith_mean={statistics.mean([r['gross']-tc for r in closed]):.6f}")

# breakeven extra one-sided slippage for seed0 terminal=1
lo,hi=0.0,0.02
for _ in range(60):
    mid=(lo+hi)/2
    if terminal(0.005+2*mid)[0]>1: lo=mid
    else: hi=mid
print(f"\nBREAKEVEN seed0 terminal=1 at one-sided extra s={(lo+hi)/2:.4%} (total_cost={0.005+2*(lo+hi)/2:.4%})")
# open positions sensitivity note
print(f"OPEN_POS n={len(openr)} gross={[r['gross'] for r in openr]} cap_ent={[r['cap'] for r in openr]} (未扣退出成本/滑点,引擎口径;若扣单边退出滑点终值再降约 sum(cap_ent*s) 量级)")
print("formal_pass=0")
