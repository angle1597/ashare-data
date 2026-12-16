import csv, math, statistics
from collections import defaultdict
from datetime import date
# 5140 10/2月被压等权top1构成审计(续5135): sh603232/sh603949小槽成因与份额差分解, 只审计 formal_pass=0
# 口径沿5135逐字: 基线剔双top(sh605169 idx706, sz002871 idx712), 8槽链重建;
# contrib=cap_ent_excl2*(gross-tc), 等权eq=gross-tc(会计反事实,非路径重算);
# 份额带符号, w=cap/当月mean(cap). 小槽溯源: cap=0.125*prod(1+net) over同槽此前非剔除已平仓笔.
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

def pearson(a,b):
    ma,mb=statistics.mean(a),statistics.mean(b)
    num=sum((x-ma)*(y-mb) for x,y in zip(a,b))
    den=math.sqrt(sum((x-ma)**2 for x in a)*sum((y-mb)**2 for y in b))
    return num/den if den else float('nan')

_,ci_b,_,_,_=run_path(0.005)
aug=[r for r in rows if r['month']=='2025-08']
top1=max(aug,key=lambda r:ci_b[r['idx']])
_,ci_1,_,_,_=run_path(0.005,skip_idx=frozenset({top1['idx']}))
top2=max([r for r in aug if r['idx']!=top1['idx']],key=lambda r:ci_1[r['idx']])
skip2=frozenset({top1['idx'],top2['idx']})
term,ci,capi,cy,cm=run_path(0.005,skip_idx=skip2)
print(f"TOP1 idx={top1['idx']} code={top1['code']} TOP2 idx={top2['idx']} code={top2['code']} terminal={term:.6f} skip_slots={[rows[i]['slot'] for i in sorted(skip2)]}")
assert top1['code']=='sh605169' and top1['idx']==706 and top2['code']=='sz002871' and top2['idx']==712
assert abs(term-1.937584)<1e-6

def layers(month,tc=0.005,ci_=None,capi_=None):
    ci_=ci if ci_ is None else ci_; capi_=capi if capi_ is None else capi_
    tr=[dict(r) for r in rows if r['month']==month]
    for r in tr:
        r['_net']=r['gross']-tc; r['_c']=ci_[r['idx']]; r['_cap']=capi_[r['idx']]
    tot_c=sum(r['_c'] for r in tr); tot_e=sum(r['_net'] for r in tr)
    mean_cap=statistics.mean(r['_cap'] for r in tr)
    for r in tr:
        r['_sc']=r['_c']/tot_c; r['_se']=r['_net']/tot_e; r['_w']=r['_cap']/mean_cap
    by_c=sorted(tr,key=lambda r:-r['_c']); by_e=sorted(tr,key=lambda r:-r['_net'])
    for k,r in enumerate(by_c,1): r['_rkc']=k
    for k,r in enumerate(by_e,1): r['_rke']=k
    def conc(order,key,tot):
        vals=[r[key] for r in order]; shares=[v/tot for v in vals]
        hhi=sum(s*s for s in shares)
        return dict(top={k:sum(shares[:k]) for k in (1,3,5) if k<=len(vals)},
                    hhi=hhi,eff=1/hhi,need90=next((i+1 for i in range(len(shares)) if sum(shares[:i+1])>=0.9),None))
    return tr,by_c,by_e,tot_c,tot_e,mean_cap,conc(by_c,'_c',tot_c),conc(by_e,'_net',tot_e)

# --- 断言对账5135锚点: 两月top1身份/份额差 ---
# month: (n, contrib, eq_top1_code, eq_top1_share, its contrib_share, delta_pp, contrib_top1_code, contrib_top1_share, top1_diff_pp, corr_cap_net)
EXP={
 '2025-10':(11,0.277482,'sh603232',0.4471,0.2763,-0.1708,'sh603192',0.5598,0.1127,-0.0231),
 '2025-02':(13,0.179261,'sh603949',0.4457,0.2289,-0.2168,'sz000590',0.5762,0.1305,-0.0167),
}
FOCUS={'2025-10':'sh603232','2025-02':'sh603949'}
for m,exp in EXP.items():
    t,bc,be,tc_,te_,mc,cc,ce=layers(m)
    eq1,ct1=be[0],bc[0]
    print(f"REPRO {m} n={len(t)} contrib={tc_:+.6f} win={sum(1 for r in t if r['_c']>0)}/{len(t)} "
          f"equal_top1={eq1['code']} idx={eq1['idx']} share_eq={eq1['_se']:+.2%} share_contrib={eq1['_sc']:+.2%} delta={eq1['_sc']-eq1['_se']:+.2%}pp rank_c={eq1['_rkc']} | "
          f"contrib_top1={ct1['code']} share={ct1['_sc']:+.2%} top1_diff={cc['top'][1]-ce['top'][1]:+.2%}pp "
          f"corr_cap_net={pearson([r['_cap'] for r in t],[r['_net'] for r in t]):.4f}")
    assert len(t)==exp[0] and abs(tc_-exp[1])<1e-6
    assert eq1['code']==exp[2]==FOCUS[m] and ct1['code']==exp[6]
    for got,want in [(eq1['_se'],exp[3]),(eq1['_sc'],exp[4]),(eq1['_sc']-eq1['_se'],exp[5]),
                     (ct1['_sc'],exp[7]),(cc['top'][1]-ce['top'][1],exp[8])]:
        assert abs(got-want)<5e-5,(m,got,want)
print("ASSERT 对账5135: 10月等权top1=sh603232 44.71%->27.63%(-17.08pp) 贡献top1=sh603192 55.98% top1差+11.27pp; "
      "2月等权top1=sh603949 44.57%->22.89%(-21.68pp) 贡献top1=sz000590 57.62% top1差+13.05pp OK")

def d(s): return date.fromisoformat(s)

for m,code in FOCUS.items():
    t,bc,be,tc_,te_,mc,cc,ce=layers(m)
    r=next(x for x in t if x['code']==code); ct1=bc[0]
    slot=r['slot']; chain=chains[slot]; pos=chain.index(r['idx'])
    prior=[rows[i] for i in chain[:pos] if i not in skip2]
    prior_skip=[rows[i] for i in chain[:pos] if i in skip2]
    # 槽资本恒等式: cap=0.125*prod(1+gross-0.005) over prior closed
    prod=0.125
    for p in prior: prod*= (1+p['gross']-0.005)
    caps_sorted=sorted(x['_cap'] for x in t)
    cap_rank_asc=1+sum(1 for x in t if x['_cap']<r['_cap']-1e-12)
    print(f"\n== FOCUS {m} {code} idx={r['idx']} entry={r['entry_date']} exit={r['exit_date']} hold_days={r['hold_days']} defer={r['defer_days']} slot={slot} "
          f"gross={r['gross']:+.4%} net={r['_net']:+.4%} cap_excl2={r['_cap']:.4f} cap_ledger_orig={r['cap']:.4f} mean_cap={mc:.4f} median_cap={statistics.median(caps_sorted):.4f} "
          f"w={r['_w']:.3f} cap_rank_asc={cap_rank_asc}/{len(t)} cap_min={caps_sorted[0]:.4f} cap_max={caps_sorted[-1]:.4f} "
          f"contrib={r['_c']:+.6f} share_eq={r['_se']:+.2%} share_contrib={r['_sc']:+.2%} delta={r['_sc']-r['_se']:+.2%}pp rank_eq={r['_rke']} rank_c={r['_rkc']} ==")
    print(f"SLOTNAV {m} {code} slot={slot} chain_pos={pos+1}/{len(chain)} prior_nonskip={len(prior)} prior_skipped_in_slot={[p['code'] for p in prior_skip]} "
          f"cap_over_init={r['_cap']/0.125:.4f} mean_cap_over_init={mc/0.125:.4f} w_check={(r['_cap']/0.125)/(mc/0.125):.3f} "
          f"prod_check={prod:.6f} prod_err={abs(prod-r['_cap']):.2e} prior_win={sum(1 for p in prior if p['gross']>0.005)}/{len(prior)} "
          f"prior_mean_net={statistics.mean(p['gross']-0.005 for p in prior):+.4%} prior_median_net={statistics.median(p['gross']-0.005 for p in prior):+.4%}")
    assert abs(prod-r['_cap'])<1e-9
    # 同槽此前分段: 按年 / 近12笔 / 最大拖累与贡献(log口径)
    for y in sorted(set(p['year'] for p in prior)):
        seg=[p for p in prior if p['year']==y]
        f=1.0
        for p in seg: f*=(1+p['gross']-0.005)
        print(f"SLOTSEG {m} {code} year={y} n={len(seg)} win={sum(1 for p in seg if p['gross']>0.005)}/{len(seg)} factor={f:.4f} log={math.log(f):+.4f}")
    for label,seg in (('prior_2025YTD',[p for p in prior if p['year']==2025]),
                      ('prior_last12',prior[-12:]),('prior_last6',prior[-6:])):
        f=1.0
        for p in seg: f*=(1+p['gross']-0.005)
        print(f"SLOTSEG {m} {code} {label} n={len(seg)} win={sum(1 for p in seg if p['gross']>0.005)}/{len(seg)} factor={f:.4f} "
              f"entry_span={seg[0]['entry_date']}..{seg[-1]['entry_date']}" if seg else f"SLOTSEG {m} {code} {label} n=0")
    logs=sorted(prior,key=lambda p:math.log(1+p['gross']-0.005))
    worst5=[(p['code'],p['entry_date'],round(p['gross']-0.005,4)) for p in logs[:5]]
    best5=[(p['code'],p['entry_date'],round(p['gross']-0.005,4)) for p in logs[-5:]][::-1]
    print(f"SLOTDRAG {m} {code} worst5={worst5} best5={best5}")
    for p in prior[-6:]:
        print(f"SLOTPRIOR {m} {code} prior idx={p['idx']} code={p['code']} entry={p['entry_date']} exit={p['exit_date']} "
              f"net={p['gross']-0.005:+.4%} cap_ent_excl2={capi[p['idx']]:.4f} contrib={ci[p['idx']]:+.6f}")
    last=prior[-1]
    print(f"SLOTGAP {m} {code} last_prior={last['code']} exit={last['exit_date']} net={last['gross']-0.005:+.4%} "
          f"gap_days={(d(r['entry_date'])-d(last['exit_date'])).days} cap_before_last={capi[last['idx']]:.4f} cap_at_entry={r['_cap']:.4f}")
    # 入场日8槽构成: 在仓(entry<=D<exit, 含本笔, 按入场资本计, 未盯市) + 空槽(最近已退出资本或0.125)
    D=r['entry_date']; slot_state=[]
    for s in range(8):
        open_tr=[rows[i] for i in chains[s] if i not in skip2 and rows[i]['entry_date']<=D and rows[i]['exit_date'] and rows[i]['exit_date']>D]
        if open_tr:
            o=open_tr[-1]; slot_state.append((s,'open',o['code'],o['entry_date'],o['exit_date'],capi[o['idx']]))
        else:
            past=[rows[i] for i in chains[s] if i not in skip2 and rows[i]['exit_date'] and rows[i]['exit_date']<=D]
            nav=capi[past[-1]['idx']]*(1+past[-1]['gross']-0.005) if past else 0.125
            slot_state.append((s,'idle',past[-1]['code'] if past else '-',past[-1]['exit_date'] if past else '-',None,nav))
    tot_book=sum(x[5] for x in slot_state); n_open=sum(1 for x in slot_state if x[1]=='open')
    rank_desc=1+sum(1 for x in slot_state if x[5]>r['_cap']+1e-12)
    for s,st,cd,ed,xd,nav in slot_state:
        print(f"BOOK {m} at_entry={D} slot={s} state={st} code={cd} entry_or_lastexit={ed} exit={xd} cap_basis={nav:.4f} share_of_book={nav/tot_book:.2%}")
    print(f"BOOKSUM {m} {code} n_open_incl_self={n_open}/8 n_idle={8-n_open} book_cap_basis={tot_book:.4f} "
          f"open_cap={sum(x[5] for x in slot_state if x[1]=='open'):.4f} idle_cap={sum(x[5] for x in slot_state if x[1]=='idle'):.4f} "
          f"self_cap={r['_cap']:.4f} self_share_book={r['_cap']/tot_book:.2%} self_rank_desc={rank_desc}/8 "
          f"other_open={[(x[0],x[2],round(x[5],4)) for x in slot_state if x[1]=='open' and x[0]!=slot]}")
    # 当月入场资本分布: 为何mean高
    print(f"MONTHCAP {m} caps_desc={[(x['code'],x['entry_date'],round(x['_cap'],4),round(x['_w'],3)) for x in sorted(t,key=lambda x:-x['_cap'])]}")
    big=[x for x in t if x['_w']>1]
    print(f"MONTHCAP {m} w>1 n={len(big)}/{len(t)} their_cap_share={sum(x['_cap'] for x in big)/sum(x['_cap'] for x in t):.2%} "
          f"focus_cap_share_month_entries={r['_cap']/sum(x['_cap'] for x in t):.2%} eq_cap_share={1/len(t):.2%}")
    # 份额差分解: share_c = share_e * w / R, R=sum(w*net)/sum(net)
    R=sum(x['_w']*x['_net'] for x in t)/te_
    own=r['_se']*(r['_w']-1); denom=r['_se']*r['_w']*(1/R-1)
    print(f"DECOMP {m} {code} share_eq={r['_se']:+.2%} share_contrib={r['_sc']:+.2%} delta={r['_sc']-r['_se']:+.2%}pp | "
          f"R={R:.4f} own_weight_effect={own:+.2%}pp denom_rescale_effect={denom:+.2%}pp sum={own+denom:+.2%}pp err={abs(own+denom-(r['_sc']-r['_se'])):.2e} | "
          f"log_ratio={math.log(r['_sc']/r['_se']):+.4f} log_w={math.log(r['_w']):+.4f} minus_log_R={-math.log(R):+.4f}")
    assert abs(own+denom-(r['_sc']-r['_se']))<1e-12
    # 收益效应: 等权份额本身 vs 1/n; net vs 当月均值/次名
    mean_net=statistics.mean(x['_net'] for x in t); second=be[1]
    print(f"RETURNEFF {m} {code} net={r['_net']:+.4%} month_mean_net={mean_net:+.4%} month_median_net={statistics.median(x['_net'] for x in t):+.4%} "
          f"net_over_mean={r['_net']/mean_net:.3f} eq_share_minus_1overn={r['_se']-1/len(t):+.2%}pp 1overn={1/len(t):.2%} "
          f"second_eq={second['code']} net={second['_net']:+.4%} share_eq={second['_se']:+.2%} net_gap_pp={r['_net']-second['_net']:+.2%}")
    # 反事实: 本笔w=1 / cap=mean / cap=贡献top1的cap / 保top1所需cap
    s_others=sum(x['_w']*x['_net'] for x in t if x['idx']!=r['idx'])
    for label,w_cf in (('w=1',1.0),('w=contrib_top1_w',ct1['_w']),('w=month_max',max(x['_w'] for x in t))):
        sh=w_cf*r['_net']/(s_others+w_cf*r['_net'])
        print(f"COUNTER {m} {code} {label} w_cf={w_cf:.3f} share_cf={sh:+.2%} contrib_cf_at_mean_cap_scale={sh:+.2%} vs_contrib_top1_share={ct1['_sc']:+.2%}")
    need_cap=ct1['_c']/r['_net']
    print(f"COUNTER {m} {code} cap_to_tie_contrib_top1({ct1['code']})={need_cap:.4f} w_needed={need_cap/mc:.3f} "
          f"actual_cap={r['_cap']:.4f} shortfall_x={need_cap/r['_cap']:.3f} contrib_at_mean_cap={mc*r['_net']:+.6f} vs_top1_contrib={ct1['_c']:+.6f} "
          f"contrib_at_top1_cap={ct1['_cap']*r['_net']:+.6f}")
    # 与贡献top1对冲: top1差 = 两笔份额差之差的一半? 直接列两笔
    print(f"PAIR {m} focus {code} delta={r['_sc']-r['_se']:+.2%}pp vs contrib_top1 {ct1['code']} entry={ct1['entry_date']} slot={ct1['slot']} "
          f"net={ct1['_net']:+.4%} cap={ct1['_cap']:.4f} w={ct1['_w']:.3f} share_eq={ct1['_se']:+.2%} share_contrib={ct1['_sc']:+.2%} delta={ct1['_sc']-ct1['_se']:+.2%}pp "
          f"cap_ratio_top1_over_focus={ct1['_cap']/r['_cap']:.3f} net_ratio_focus_over_top1={r['_net']/ct1['_net']:.3f}")

# --- 成本三档: 两笔份额差 ---
print("\n== COST tiers focus trades ==")
for tc in (0.0025,0.005,0.01):
    t_,cix,capix,cyx,cmx=run_path(tc,skip_idx=skip2)
    for m,code in FOCUS.items():
        t,bc,be,tc2,te2,mc2,cc,ce=layers(m,tc=tc,ci_=cix,capi_=capix)
        r=next(x for x in t if x['code']==code)
        R=sum(x['_w']*x['_net'] for x in t)/te2
        print(f"COST tc={tc:.2%} {m} {code} terminal={t_:.6f} month_contrib={tc2:+.6f} net={r['_net']:+.4%} cap={r['_cap']:.4f} w={r['_w']:.3f} "
              f"share_eq={r['_se']:+.2%} share_contrib={r['_sc']:+.2%} delta={r['_sc']-r['_se']:+.2%}pp own_w_eff={r['_se']*(r['_w']-1):+.2%}pp "
              f"denom_eff={r['_se']*r['_w']*(1/R-1):+.2%}pp eq_top1={be[0]['code']} contrib_top1={bc[0]['code']} top1_diff={cc['top'][1]-ce['top'][1]:+.2%}pp")

print(f"\nYEAR base_excl2 terminal={term:.6f} by_year={ {y:round(cy[y],4) for y in sorted(cy)} } "
      f"seg2021-23={sum(cy[y] for y in (2021,2022,2023)):+.4f} seg2024-26={sum(cy[y] for y in (2024,2025,2026)):+.4f}")
print("NOTE 入场日8槽构成按入场资本计(在仓未盯市, 日内市值未核实); 空槽=最近退出后资本; 当月mean(cap)是当月入场笔均值, 非入场日全书均值")
print("NOTE 等权层为会计反事实(每笔等资本),非路径重算; 小槽成因=同槽此前复利路径+当月入场笔资本分布, 非信号层筛选(未核实信号层)")
print("NOTE 只seed0;11/13笔小样本, 只作构成审计不作显著性推断,不立规则")
print("formal_pass=0")
