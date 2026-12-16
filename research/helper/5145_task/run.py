import csv, math, statistics
from collections import defaultdict
# 5145 小槽两笔同槽历史因子逐年构成审计(续5140): 槽7(sh603232)/槽5(sh603949)
# 只审计 formal_pass=0. 口径沿5140逐字: 基线剔双top(sh605169 idx706, sz002871 idx712), 8槽链重建;
# net=gross-tc(基准tc=0.005); contrib=cap_ent_excl2*net; 同槽cap=0.125*prod(1+net) over此前非剔除已平仓笔.
# 逐年归集按入场年(entry year); 因子=factor_y=prod(1+net) over该槽该入场年此前笔; 入场cap构成=该年各笔cap_ent_excl2分布.
LEDGER="/home/hatch/workspace/goals/goal-4/hidden_files/helper-20261216-1317/5062_task/ledger_62_seed0.csv"
rows=list(csv.DictReader(open(LEDGER)))
closed=[r for r in rows if r['status']=='closed']; openr=[r for r in rows if r['status']!='closed']
for i,r in enumerate(rows):
    r['idx']=i; r['gross']=float(r['gross_r']); r['cap']=float(r['cap_ent'])
    r['year']=int(r['entry_date'][:4]); r['month']=r['entry_date'][:7]
print(f"LEDGER rows={len(rows)} closed={len(closed)} open={len(openr)} open_entry_years={[r['year'] for r in openr]} "
      f"entry_min={min(r['entry_date'] for r in rows)} exit_max={max(r['exit_date'] for r in rows if r['exit_date'])}")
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
assert unmatched==0 and [len(chains[i]) for i in sorted(chains)]==[128,125,121,117,112,109,103,101]

def run_path(tc, skip_idx=frozenset()):
    term=0.0; ci={}; capi={}; cy=defaultdict(float)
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
        term+=cap
    return term,ci,capi,dict(cy)

_,ci_b,_,_=run_path(0.005)
aug=[r for r in rows if r['month']=='2025-08']
top1=max(aug,key=lambda r:ci_b[r['idx']])
_,ci_1,_,_=run_path(0.005,skip_idx=frozenset({top1['idx']}))
top2=max([r for r in aug if r['idx']!=top1['idx']],key=lambda r:ci_1[r['idx']])
skip2=frozenset({top1['idx'],top2['idx']})
term,ci,capi,cy=run_path(0.005,skip_idx=skip2)
print(f"TOP1 idx={top1['idx']} code={top1['code']} TOP2 idx={top2['idx']} code={top2['code']} terminal={term:.6f} skip_slots={[rows[i]['slot'] for i in sorted(skip2)]}")
assert (top1['code'],top1['idx'],top2['code'],top2['idx'])==('sh605169',706,'sz002871',712)
assert abs(term-1.937584)<1e-6

FOCUS=[('2025-10','sh603232',7,743),('2025-02','sh603949',5,616)]
# 5140锚点: 逐年因子(入场年, 此前笔, tc=0.5%)
EXP_FACTOR={7:{2021:0.9525,2022:0.7758,2023:1.5186,2024:0.8735,2025:1.2886},
            5:{2021:1.1345,2022:0.9886,2023:0.9615,2024:0.6945,2025:1.0525}}
EXP_N={7:{2021:14,2022:20,2023:16,2024:16,2025:16},5:{2021:14,2022:20,2023:19,2024:18,2025:1}}

def factor(seg,tc=0.005):
    f=1.0
    for p in seg: f*=(1+p['gross']-tc)
    return f
def q(vals,p):
    # 线性插值分位, 与statistics.quantiles(n=4)一致口径的简单实现
    s=sorted(vals); 
    if len(s)==1: return s[0]
    k=(len(s)-1)*p; lo=int(math.floor(k)); hi=int(math.ceil(k))
    return s[lo] if lo==hi else s[lo]+(s[hi]-s[lo])*(k-lo)

for month,code,exp_slot,exp_idx in FOCUS:
    r=rows[exp_idx]
    assert r['code']==code and r['slot']==exp_slot and r['month']==month
    slot=r['slot']; chain=chains[slot]; pos=chain.index(r['idx'])
    prior=[rows[i] for i in chain[:pos] if i not in skip2]
    assert all(p['status']=='closed' for p in prior)
    prod=0.125*factor(prior)
    print(f"\n== FOCUS {month} {code} idx={r['idx']} entry={r['entry_date']} exit={r['exit_date']} slot={slot} "
          f"gross={r['gross']:+.4%} net={r['gross']-0.005:+.4%} cap_excl2={capi[r['idx']]:.4f} cap_ledger_orig={r['cap']:.4f} "
          f"cap_over_init={capi[r['idx']]/0.125:.4f} prior_n={len(prior)} chain_pos={pos+1}/{len(chain)} prod_check={prod:.6f} prod_err={abs(prod-capi[r['idx']]):.2e} ==")
    assert abs(prod-capi[r['idx']])<1e-9
    years=sorted(set(p['year'] for p in prior))
    tot_log=math.log(factor(prior)); sum_abs_yearlog=0.0; year_logs={}
    for y in years:
        seg=[p for p in prior if p['year']==y]; year_logs[y]=math.log(factor(seg)); sum_abs_yearlog+=abs(year_logs[y])
    print(f"TOTALLOG {code} slot={slot} factor_prior={factor(prior):.4f} log={tot_log:+.4f} sum_abs_yearlog={sum_abs_yearlog:.4f} "
          f"cross_year_exit_n={sum(1 for p in prior if p['exit_date'][:4]!=str(p['year']))} "
          f"prior_win={sum(1 for p in prior if p['gross']>0.005)}/{len(prior)}")
    cum_f=1.0
    for y in years:
        seg=[p for p in prior if p['year']==y]
        nets=[p['gross']-0.005 for p in seg]
        f=factor(seg); lg=math.log(f); cum_f*=f
        caps=[capi[p['idx']] for p in seg]
        cap_start=caps[0]; cap_end=cap_start*f
        wins=[p for p in seg if p['gross']-0.005>0]; losses=[p for p in seg if p['gross']-0.005<=0]
        f_win=factor(wins); f_loss=factor(losses)
        assert abs(f_win*f_loss-f)<1e-12
        logs=[math.log(1+n) for n in nets]; abslogs=sorted((abs(x) for x in logs),reverse=True)
        best=max(seg,key=lambda p:p['gross']); worst=min(seg,key=lambda p:p['gross'])
        buckets=[sum(1 for n in nets if n<=-0.10),sum(1 for n in nets if -0.10<n<=-0.05),
                  sum(1 for n in nets if -0.05<n<=0),sum(1 for n in nets if 0<n<=0.05),
                  sum(1 for n in nets if 0.05<n<=0.10),sum(1 for n in nets if n>0.10)]
        print(f"YEAR {code} slot={slot} year={y} n={len(seg)} win={len(wins)}/{len(seg)} entry_span={seg[0]['entry_date']}..{seg[-1]['entry_date']} "
              f"factor={f:.4f} log={lg:+.4f} abslog_share_of_years={abs(lg)/sum_abs_yearlog:.2%} cum_factor={cum_f:.4f} cum_cap={0.125*cum_f:.4f} "
              f"mean_net={statistics.mean(nets):+.4%} median_net={statistics.median(nets):+.4%} contrib_sum={sum(ci[p['idx']] for p in seg):+.6f}")
        print(f"YEARWL {code} slot={slot} year={y} win_n={len(wins)} factor_win={f_win:.4f} log_win={math.log(f_win):+.4f} "
              f"mean_win_net={(statistics.mean([p['gross']-0.005 for p in wins]) if wins else float('nan')):+.4%} | "
              f"loss_n={len(losses)} factor_loss={f_loss:.4f} log_loss={math.log(f_loss):+.4f} "
              f"mean_loss_net={(statistics.mean([p['gross']-0.005 for p in losses]) if losses else float('nan')):+.4%} | "
              f"best={best['code']}@{best['entry_date']} net={best['gross']-0.005:+.4%} factor_ex_best={f/(1+best['gross']-0.005):.4f} "
              f"worst={worst['code']}@{worst['entry_date']} net={worst['gross']-0.005:+.4%} factor_ex_worst={f/(1+worst['gross']-0.005):.4f} "
              f"top1_abslog_share={abslogs[0]/sum(abslogs):.2%} top3_abslog_share={sum(abslogs[:3])/sum(abslogs):.2%} "
              f"buckets_le-10/-10~-5/-5~0/0~5/5~10/gt10={buckets}")
        print(f"YEARCAP {code} slot={slot} year={y} cap_start={cap_start:.4f} cap_end_after_year={cap_end:.4f} "
              f"entry_cap_mean={statistics.mean(caps):.4f} median={statistics.median(caps):.4f} q25={q(caps,0.25):.4f} q75={q(caps,0.75):.4f} "
              f"min={min(caps):.4f} max={max(caps):.4f} first={caps[0]:.4f} last={caps[-1]:.4f} "
              f"mean_over_init={statistics.mean(caps)/0.125:.4f} cap_start_over_init={cap_start/0.125:.4f} cap_end_over_init={cap_end/0.125:.4f}")
        assert len(seg)==EXP_N[slot][y] and abs(f-EXP_FACTOR[slot][y])<5e-5,(code,y,f)
    assert abs(cum_f-factor(prior))<1e-12 and abs(0.125*cum_f-capi[r['idx']])<1e-9
    # 入场cap构成: 此前全部笔cap分布 + 焦点cap在其中的位置; 焦点当月构成(5140锚点复核)
    pcaps=[capi[p['idx']] for p in prior]
    print(f"PRIORCAP {code} slot={slot} n={len(pcaps)} mean={statistics.mean(pcaps):.4f} median={statistics.median(pcaps):.4f} "
          f"q25={q(pcaps,0.25):.4f} q75={q(pcaps,0.75):.4f} min={min(pcaps):.4f} max={max(pcaps):.4f} "
          f"focus_cap={capi[r['idx']]:.4f} focus_cap_pctile_in_prior={sum(1 for c in pcaps if c<capi[r['idx']])/len(pcaps):.2%} "
          f"prior_cap_ge_focus={sum(1 for c in pcaps if c>=capi[r['idx']])}/{len(pcaps)}")
    mtr=[x for x in rows if x['month']==month and x['idx'] not in skip2]
    mcaps=[capi[x['idx']] for x in mtr]; mean_cap=statistics.mean(mcaps)
    print(f"MONTHCAP {month} {code} n={len(mtr)} mean_cap={mean_cap:.4f} median_cap={statistics.median(mcaps):.4f} "
          f"focus_cap={capi[r['idx']]:.4f} w={capi[r['idx']]/mean_cap:.3f} cap_rank_asc={1+sum(1 for c in mcaps if c<capi[r['idx']]-1e-12)}/{len(mtr)} "
          f"w_gt1_n={sum(1 for c in mcaps if c>mean_cap)}/{len(mtr)} w_gt1_cap_share={sum(c for c in mcaps if c>mean_cap)/sum(mcaps):.2%}")
    # 跨槽同年对照(描述性): 焦点入场前, 各槽同入场年非剔除已平仓笔因子; 本槽排名/中位
    for y in years:
        slot_f={}
        for s in range(8):
            seg=[rows[i] for i in chains[s] if i not in skip2 and rows[i]['year']==y
                 and rows[i]['entry_date']<r['entry_date'] and rows[i]['status']=='closed']
            if seg: slot_f[s]=(len(seg),factor(seg))
        vals=sorted(v[1] for v in slot_f.values())
        rank_asc=1+sum(1 for v in vals if v<slot_f[slot][1]-1e-12)
        allseg=[rows[i] for i in range(len(rows)) if i not in skip2 and rows[i]['year']==y
                and rows[i]['entry_date']<r['entry_date'] and rows[i]['status']=='closed']
        allcaps=[capi[p['idx']] for p in allseg]
        print(f"XSLOT {code} slot={slot} year={y} own_n={slot_f[slot][0]} own_factor={slot_f[slot][1]:.4f} rank_asc={rank_asc}/{len(vals)} "
              f"slot_factors={ {s:(n,round(f,4)) for s,(n,f) in sorted(slot_f.items())} } median_slot_factor={statistics.median(vals):.4f} "
              f"min_slot_factor={vals[0]:.4f} max_slot_factor={vals[-1]:.4f} | all_entries_pre_focus n={len(allseg)} "
              f"entry_cap_mean={statistics.mean(allcaps):.4f} median={statistics.median(allcaps):.4f} own_year_entry_cap_mean={statistics.mean([capi[p['idx']] for p in prior if p['year']==y]):.4f}")
    # 焦点笔本身与此后同槽(附带, 不参与小槽形成): 焦点因子/此后已平仓逐年因子
    post=[rows[i] for i in chain[pos+1:] if i not in skip2]
    post_closed=[p for p in post if p['status']=='closed']
    print(f"POST {code} slot={slot} focus_factor={1+r['gross']-0.005:.4f} cap_after_focus={capi[r['idx']]*(1+r['gross']-0.005):.4f} "
          f"post_n={len(post)} post_closed={len(post_closed)} post_open={len(post)-len(post_closed)} "
          f"post_closed_factor={factor(post_closed):.4f} post_entry_span={(post[0]['entry_date']+'..'+post[-1]['entry_date']) if post else 'NA'}")
    for y in sorted(set(p['year'] for p in post_closed)):
        seg=[p for p in post_closed if p['year']==y]
        print(f"POSTYEAR {code} slot={slot} year={y} n={len(seg)} win={sum(1 for p in seg if p['gross']>0.005)}/{len(seg)} factor={factor(seg):.4f} "
              f"entry_cap_mean={statistics.mean([capi[p['idx']] for p in seg]):.4f} first_cap={capi[seg[0]['idx']]:.4f} last_cap={capi[seg[-1]['idx']]:.4f}")
    # 成本三档逐年因子
    for tc in (0.0025,0.005,0.01):
        t_,cix,capix,cyx=run_path(tc,skip_idx=skip2)
        yf={y:round(factor([p for p in prior if p['year']==y],tc),4) for y in years}
        print(f"COSTYEAR tc={tc:.2%} {code} slot={slot} terminal={t_:.6f} prior_factor={factor(prior,tc):.4f} focus_cap={capix[r['idx']]:.4f} year_factors={yf}")

print(f"\nYEAR base_excl2 terminal={term:.6f} by_year_contrib={ {y:round(cy[y],4) for y in sorted(cy)} } "
      f"seg2021-23={sum(cy[y] for y in (2021,2022,2023)):+.4f} seg2024-26={sum(cy[y] for y in (2024,2025,2026)):+.4f}")
print("NOTE 逐年按入场年归集(跨年退出笔计入入场年); 因子只乘同槽此前非剔除已平仓笔, 空槽期不计息/不计因子; 跨槽同年对照各槽笔数与入场时点不同, 只作描述")
print("NOTE 入场cap为cap_ent_excl2(剔双top路径), 两焦点槽均无剔除笔, 与台账cap_ent原值一致; 信号分槽规则台账未载(未核实)")
print("NOTE 只seed0两槽, 逐年14~20笔(槽5的2025仅1笔), 只作构成审计不作显著性推断,不立规则")
print("formal_pass=0")
