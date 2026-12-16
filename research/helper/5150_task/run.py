import csv, math, statistics
from collections import defaultdict
# 5150 槽7单笔独撑与槽5亏簇对照审计(续5145): sz002835一笔对槽7-2023 与 槽5-2024四笔<= -10%亏簇的因子贡献对照
# 只审计 formal_pass=0. 口径沿5145逐字: 基线剔双top(sh605169 idx706, sz002871 idx712), 8槽链重建;
# net=gross-tc(基准0.5%); 因子=prod(1+net), log因子可加分解(顺序无关); contrib=cap_ent_excl2*net(路径相关,仅会计).
# 焦点此前: 槽7=sh603232 idx743入场2025-10-14此前82笔; 槽5=sh603949 idx616入场2025-02-13此前72笔.
LEDGER="/home/hatch/workspace/goals/goal-4/hidden_files/helper-20261216-1317/5062_task/ledger_62_seed0.csv"
rows=list(csv.DictReader(open(LEDGER)))
for i,r in enumerate(rows):
    r['idx']=i; r['gross']=float(r['gross_r']); r['cap']=float(r['cap_ent'])
    r['year']=int(r['entry_date'][:4]); r['month']=r['entry_date'][:7]
closed=[r for r in rows if r['status']=='closed']
print(f"LEDGER rows={len(rows)} closed={len(closed)} open={len(rows)-len(closed)} entry_min={min(r['entry_date'] for r in rows)} exit_max={max(r['exit_date'] for r in rows if r['exit_date'])}")
free=[(0.125,i) for i in range(8)]; chains=defaultdict(list); pending=[]; maxerr=0; unmatched=0
for r in rows:
    still=[]
    for ed,ca,slot in pending:
        (free.append((ca,slot)) if ed<=r['entry_date'] else still.append((ed,ca,slot)))
    pending=still
    j=min(range(len(free)),key=lambda k:abs(free[k][0]-r['cap'])); err=abs(free[j][0]-r['cap']); maxerr=max(maxerr,err)
    if err>1e-5: unmatched+=1
    slot=free.pop(j)[1]; r['slot']=slot; chains[slot].append(r['idx'])
    if r['status']=='closed': pending.append((r['exit_date'],r['cap']*(1+r['gross']-0.005),slot))
print(f"CHAINS lens={[len(chains[i]) for i in sorted(chains)]} max_match_err={maxerr:.2e} unmatched={unmatched}")
assert unmatched==0 and [len(chains[i]) for i in sorted(chains)]==[128,125,121,117,112,109,103,101]

def run_path(tc,skip_idx=frozenset()):
    term=0.0; ci={}; capi={}; cy=defaultdict(float)
    for slot,idxs in chains.items():
        cap=0.125
        for idx in idxs:
            r=rows[idx]
            if idx in skip_idx: continue
            capi[idx]=cap
            if r['status']=='closed': c=cap*(r['gross']-tc); cap*=(1+r['gross']-tc)
            else: c=cap*r['gross']; cap*=(1+r['gross'])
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
assert (top1['code'],top1['idx'],top2['code'],top2['idx'])==('sh605169',706,'sz002871',712) and abs(term-1.937584)<1e-6

def F(seg,tc=0.005):
    f=1.0
    for p in seg: f*=(1+p['gross']-tc)
    return f
def L(seg,tc=0.005): return math.log(F(seg,tc))
def net(p,tc=0.005): return p['gross']-tc
def lg(p,tc=0.005): return math.log(1+net(p,tc))

# 焦点此前段
prior={}
for code,idx,slot in [('sh603232',743,7),('sh603949',616,5)]:
    r=rows[idx]; assert r['code']==code and r['slot']==slot
    chain=chains[slot]; pos=chain.index(idx)
    prior[slot]=[rows[i] for i in chain[:pos] if i not in skip2]
    assert all(p['status']=='closed' for p in prior[slot])
    print(f"PRIOR focus={code} slot={slot} entry={r['entry_date']} prior_n={len(prior[slot])} prior_factor={F(prior[slot]):.4f} prior_log={L(prior[slot]):+.4f} focus_cap={capi[idx]:.4f} prod_err={abs(0.125*F(prior[slot])-capi[idx]):.2e}")

seg7=[p for p in prior[7] if p['year']==2023]
seg5=[p for p in prior[5] if p['year']==2024]
hero=[p for p in seg7 if p['code']=='sz002835']
cluster=[p for p in seg5 if net(p)<=-0.10]
assert len(seg7)==16 and abs(F(seg7)-1.5186)<5e-5 and len(hero)==1
assert len(seg5)==18 and abs(F(seg5)-0.6945)<5e-5 and len(cluster)==4
hero=hero[0]
# 5145锚点: 两年胜亏因子/最好最差
assert abs(F([p for p in seg7 if net(p)>0])-2.2336)<5e-5 and abs(F([p for p in seg7 if net(p)<=0])-0.6799)<5e-5
assert abs(F([p for p in seg5 if net(p)>0])-1.6153)<5e-5 and abs(F([p for p in seg5 if net(p)<=0])-0.4299)<5e-5
print("ANCHOR5145 slot7-2023 factor=1.5186 winF=2.2336 lossF=0.6799 | slot5-2024 factor=0.6945 winF=1.6153 lossF=0.4299 OK")

def describe(tag,seg,sub,slot,focus_idx):
    rest=[p for p in seg if p not in sub]
    abslogs=[abs(lg(p)) for p in seg]; sub_abs=sum(abs(lg(p)) for p in sub)
    shares=sorted((a/sum(abslogs) for a in abslogs),reverse=True)
    eff_n=1.0/sum(s*s for s in shares)
    print(f"\n== {tag} slot={slot} year={seg[0]['year']} n={len(seg)} win={sum(1 for p in seg if net(p)>0)}/{len(seg)} "
          f"factor={F(seg):.4f} log={L(seg):+.4f} sum_abslog={sum(abslogs):.4f} mean_net={statistics.mean([net(p) for p in seg]):+.4%} median_net={statistics.median([net(p) for p in seg]):+.4%} "
          f"contrib_sum={sum(ci[p['idx']] for p in seg):+.6f} cap_start={capi[seg[0]['idx']]:.4f} cap_end={capi[seg[0]['idx']]*F(seg):.4f} ==")
    print(f"SUB {tag} sub_n={len(sub)} sub_factor={F(sub):.4f} sub_log={L(sub):+.4f} sub_abslog={sub_abs:.4f} "
          f"sub_abslog_share_year={sub_abs/sum(abslogs):.2%} sub_log_over_year_log={L(sub)/L(seg):.2%} "
          f"sub_log_over_slot_prior_log={L(sub)/L(prior[slot]):.2%} sub_abslog_over_slot_sum_abs_yearlog="
          f"{sub_abs/sum(abs(L([p for p in prior[slot] if p['year']==y])) for y in sorted(set(p['year'] for p in prior[slot]))):.2%} "
          f"sub_contrib={sum(ci[p['idx']] for p in sub):+.6f} sub_contrib_over_year_contrib={sum(ci[p['idx']] for p in sub)/sum(ci[p['idx']] for p in seg):.2%}")
    print(f"REST {tag} rest_n={len(rest)} rest_win={sum(1 for p in rest if net(p)>0)}/{len(rest)} rest_factor={F(rest):.4f} rest_log={L(rest):+.4f} "
          f"rest_mean_net={statistics.mean([net(p) for p in rest]):+.4%} rest_median_net={statistics.median([net(p) for p in rest]):+.4%} "
          f"rest_contrib_at_actual_caps={sum(ci[p['idx']] for p in rest):+.6f} "
          f"slot_prior_factor_ex_sub={F(prior[slot])/F(sub):.4f} focus_cap_ex_sub={capi[focus_idx]/F(sub):.4f} focus_cap_actual={capi[focus_idx]:.4f}")
    print(f"CONC {tag} top1_abslog_share={shares[0]:.2%} top2={sum(shares[:2]):.2%} top3={sum(shares[:3]):.2%} top4={sum(shares[:4]):.2%} "
          f"herfindahl_abslog={sum(s*s for s in shares):.4f} effective_n={eff_n:.2f} (n={len(seg)})")
    # 逐笔明细(按入场序, 标子集)
    for k,p in enumerate(seg,1):
        mark='*' if p in sub else ' '
        print(f" TRADE{mark} {tag} seq_in_year={k}/{len(seg)} idx={p['idx']} code={p['code']} entry={p['entry_date']} exit={p['exit_date']} hold={p['hold_days']} defer={p['defer_days']} "
              f"gross={p['gross']:+.4%} net={net(p):+.4%} log={lg(p):+.4f} abslog_share={abs(lg(p))/sum(abslogs):.2%} cap_ent={capi[p['idx']]:.4f} cap_after={capi[p['idx']]*(1+net(p)):.4f} contrib={ci[p['idx']]:+.6f}")
    # 留一法范围 + 顺序剔除最极端k笔(槽7剔最好, 槽5剔最差)
    loo=[F(seg)/(1+net(p)) for p in seg]
    print(f"LOO {tag} ex_one_factor_min={min(loo):.4f} max={max(loo):.4f} ex_one_below1_n={sum(1 for x in loo if x<1)}/{len(seg)} ex_one_above1_n={sum(1 for x in loo if x>1)}/{len(seg)}")
    extreme=sorted(seg,key=lambda p:net(p),reverse=(slot==7))
    for k in range(1,6):
        ex=extreme[:k]; restk=[p for p in seg if p not in ex]
        print(f" EXK {tag} k={k} ex_codes={[p['code'] for p in ex]} ex_factor={F(ex):.4f} ex_log={L(ex):+.4f} rest_factor={F(restk):.4f} rest_log={L(restk):+.4f}")
    # 胜/亏/子集三分解
    wins=[p for p in seg if net(p)>0]; losses=[p for p in seg if net(p)<=0]
    print(f"WL {tag} win_n={len(wins)} win_factor={F(wins):.4f} win_log={L(wins):+.4f} win_mean_net={statistics.mean([net(p) for p in wins]):+.4%} | "
          f"loss_n={len(losses)} loss_factor={F(losses):.4f} loss_log={L(losses):+.4f} loss_mean_net={statistics.mean([net(p) for p in losses]):+.4%}")
    return rest

rest7=describe('SLOT7-2023_HERO',seg7,[hero],7,743)
rest5=describe('SLOT5-2024_CLUSTER4',seg5,cluster,5,616)

# 子集内部构成
print(f"\nHERO sz002835 idx={hero['idx']} entry={hero['entry_date']} exit={hero['exit_date']} hold={hero['hold_days']} defer={hero['defer_days']} gross={hero['gross']:+.4%} net={net(hero):+.4%} "
      f"factor={1+net(hero):.4f} log={lg(hero):+.4f} cap_ent={capi[hero['idx']]:.4f} cap_after={capi[hero['idx']]*(1+net(hero)):.4f} contrib={ci[hero['idx']]:+.6f} seq_in_year=1/16 seq_in_prior={prior[7].index(hero)+1}/82")
# hero在各参照集的排名(净收益降序)
for name,pool in [('slot7_prior82',prior[7]),('slot7_2023',seg7),
                  ('all_closed_excl2',[r for r in closed if r['idx'] not in skip2]),
                  ('all_2023_entry_closed_excl2',[r for r in closed if r['year']==2023 and r['idx'] not in skip2])]:
    rank=1+sum(1 for p in pool if net(p)>net(hero))
    print(f"HERORANK pool={name} n={len(pool)} net_rank_desc={rank}/{len(pool)} pool_max_net={max(net(p) for p in pool):+.4%} pool_median_net={statistics.median([net(p) for p in pool]):+.4%} ge50pct_n={sum(1 for p in pool if net(p)>=0.50)}")
# hero vs 槽7其余年份最好笔 / 槽7-2023次好笔
for y in sorted(set(p['year'] for p in prior[7])):
    seg=[p for p in prior[7] if p['year']==y]; b=max(seg,key=lambda p:net(p))
    print(f"SLOT7YEARBEST year={y} n={len(seg)} factor={F(seg):.4f} best={b['code']}@{b['entry_date']} net={net(b):+.4%} le-10pct_n={sum(1 for p in seg if net(p)<=-0.10)}")
srt7=sorted(seg7,key=lambda p:net(p),reverse=True)
print(f"SLOT7-2023 top3={[(p['code'],f'{net(p):+.4%}') for p in srt7[:3]]} hero_over_2nd_net_ratio={net(srt7[0])/net(srt7[1]):.2f} hero_log_over_rest_win_log={lg(hero)/L([p for p in rest7 if net(p)>0]):.2%}")

print(f"\nCLUSTER4 n=4 codes={[p['code'] for p in cluster]} factor={F(cluster):.4f} log={L(cluster):+.4f} mean_net={statistics.mean([net(p) for p in cluster]):+.4%} "
      f"median_net={statistics.median([net(p) for p in cluster]):+.4%} contrib={sum(ci[p['idx']] for p in cluster):+.6f} "
      f"entry_span={cluster[0]['entry_date']}..{cluster[-1]['entry_date']} months={[p['month'] for p in cluster]} seq_in_year={[seg5.index(p)+1 for p in cluster]} seq_in_prior={[prior[5].index(p)+1 for p in cluster]}")
for p in sorted(cluster,key=lambda p:net(p)):
    print(f" CLUSTER_TRADE code={p['code']} idx={p['idx']} entry={p['entry_date']} exit={p['exit_date']} hold={p['hold_days']} defer={p['defer_days']} gross={p['gross']:+.4%} net={net(p):+.4%} log={lg(p):+.4f} "
          f"log_share_cluster={lg(p)/L(cluster):.2%} cap_ent={capi[p['idx']]:.4f} cap_after={capi[p['idx']]*(1+net(p)):.4f} contrib={ci[p['idx']]:+.6f} year_factor_ex_this={F(seg5)/(1+net(p)):.4f}")
loss5=[p for p in seg5 if net(p)<=0]; other_loss=[p for p in loss5 if p not in cluster]
print(f"CLUSTER_DECOMP loss10_factor={F(loss5):.4f} log={L(loss5):+.4f} | cluster4_factor={F(cluster):.4f} log={L(cluster):+.4f} log_share_of_loss_log={L(cluster)/L(loss5):.2%} | "
      f"other_loss6_factor={F(other_loss):.4f} log={L(other_loss):+.4f} mean_net={statistics.mean([net(p) for p in other_loss]):+.4%} | win8_factor={F([p for p in seg5 if net(p)>0]):.4f}")
for y in sorted(set(p['year'] for p in prior[5])):
    seg=[p for p in prior[5] if p['year']==y]; w=min(seg,key=lambda p:net(p))
    print(f"SLOT5YEARWORST year={y} n={len(seg)} factor={F(seg):.4f} worst={w['code']}@{w['entry_date']} net={net(w):+.4%} le-10pct_n={sum(1 for p in seg if net(p)<=-0.10)} loss_n={sum(1 for p in seg if net(p)<=0)}")
# 亏簇在参照集: <=-10%笔占比
for name,pool in [('slot5_prior72',prior[5]),('slot5_2024',seg5),
                  ('all_closed_excl2',[r for r in closed if r['idx'] not in skip2]),
                  ('all_2024_entry_closed_excl2',[r for r in closed if r['year']==2024 and r['idx'] not in skip2])]:
    print(f"DEEPLOSS pool={name} n={len(pool)} le-10pct_n={sum(1 for p in pool if net(p)<=-0.10)} share={sum(1 for p in pool if net(p)<=-0.10)/len(pool):.2%} min_net={min(net(p) for p in pool):+.4%}")

# 跨槽同年排名: 实际 vs 剔子集(其余槽不变, 焦点入场前口径, 描述性)
for tag,slot,year,focus_idx,sub in [('SLOT7-2023',7,2023,743,[hero]),('SLOT5-2024',5,2024,616,cluster)]:
    focus=rows[focus_idx]; slot_f={}
    for s in range(8):
        seg=[rows[i] for i in chains[s] if i not in skip2 and rows[i]['year']==year and rows[i]['entry_date']<focus['entry_date'] and rows[i]['status']=='closed']
        if seg: slot_f[s]=(len(seg),F(seg))
    own=slot_f[slot][1]; own_ex=own/F(sub)
    rank=lambda v:1+sum(1 for s,(n,f) in slot_f.items() if s!=slot and f<v-1e-12)
    print(f"XSLOT {tag} own_factor={own:.4f} rank_asc={rank(own)}/8 own_ex_sub_factor={own_ex:.4f} rank_asc_ex_sub={rank(own_ex)}/8 "
          f"slot_factors={ {s:(n,round(f,4)) for s,(n,f) in sorted(slot_f.items())} } median={statistics.median([f for n,f in slot_f.values()]):.4f}")

# 成本三档: 对照是否保持
for tc in (0.0025,0.005,0.01):
    t_,_,capix,_=run_path(tc,skip_idx=skip2)
    c_tc=[p for p in seg5 if net(p,tc)<=-0.10]
    print(f"COST tc={tc:.2%} terminal={t_:.6f} | slot7-2023 factor={F(seg7,tc):.4f} hero_net={net(hero,tc):+.4%} hero_log={lg(hero,tc):+.4f} ex_hero={F(seg7,tc)/(1+net(hero,tc)):.4f} "
          f"hero_abslog_share={abs(lg(hero,tc))/sum(abs(lg(p,tc)) for p in seg7):.2%} | slot5-2024 factor={F(seg5,tc):.4f} cluster_le-10_n={len(c_tc)} cluster4_fixed_factor={F(cluster,tc):.4f} "
          f"cluster4_log={L(cluster,tc):+.4f} ex_cluster4={F(seg5,tc)/F(cluster,tc):.4f} cluster_abslog_share={sum(abs(lg(p,tc)) for p in cluster)/sum(abs(lg(p,tc)) for p in seg5):.2%}")

print(f"\nYEAR base_excl2 terminal={term:.6f} by_year_contrib={ {y:round(cy[y],4) for y in sorted(cy)} } seg2021-23={sum(cy[y] for y in (2021,2022,2023)):+.4f} seg2024-26={sum(cy[y] for y in (2024,2025,2026)):+.4f}")
print("NOTE log分解顺序无关; contrib与cap_after为实际路径会计量(hero为年内首笔抬高其后cap, 亏簇各笔cap已被此前笔压低), 剔子集因子为会计反事实非路径重算(其余笔gross不变假设)")
print("NOTE 子集定义事后: hero=槽7-2023最好笔, 亏簇=槽5-2024全部<=-10%笔(5145分桶); 只seed0两槽两年, 描述性对照不作显著性推断, 不立规则")
print("formal_pass=0")
