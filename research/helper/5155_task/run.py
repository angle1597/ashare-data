import csv, math, statistics
from collections import defaultdict, Counter
# 5155 槽7其余15笔负漂移构成审计(续5150): 剔sz002835后15笔逐年/胜负构成与槽5其余14笔正漂移对照
# 只审计 formal_pass=0. 口径沿5150/5145逐字: 基线剔双top(sh605169 idx706, sz002871 idx712), 8槽链重建;
# net=gross-tc(基准0.5%); 因子=prod(1+net), log因子可加分解(顺序无关); contrib=cap_ent_excl2*net(路径相关,仅会计).
# 定义(与5150一致, 明说): 槽7其余15笔 = 槽7-2023年16笔剔最好笔sz002835(idx302)后余15笔;
#   槽5其余14笔 = 槽5-2024年18笔剔全部<=-10%四笔亏簇(sh603838/sz002963/sz002983/sh603151)后余14笔.
#   两余集各只含单一年份(2023/2024), 故"逐年"分两层: (a)余集本身即该年一行; (b)同槽此前各年同口径并置定位.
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
assert len(seg7)==16 and len(hero)==1 and hero[0]['idx']==302
assert len(seg5)==18 and len(cluster)==4
assert [p['code'] for p in cluster]==['sh603838','sz002963','sz002983','sh603151']
hero=hero[0]
rest7=[p for p in seg7 if p is not hero]
rest5=[p for p in seg5 if p not in cluster]
assert len(rest7)==15 and len(rest5)==14

# ---- 断言对账5150关键数字(以prev/5150/report.md与output.txt为准) ----
assert abs(lg(hero)-0.6061)<5e-5, lg(hero)
assert abs(abs(lg(hero))/sum(abs(lg(p)) for p in seg7)-0.5096)<5e-5
assert abs(F(seg7)-1.5186)<5e-5 and abs(F(rest7)-0.8283)<5e-5
assert abs(L(cluster)+0.6187)<5e-5
assert abs(sum(abs(lg(p)) for p in cluster)/sum(abs(lg(p)) for p in seg5)-0.4674)<5e-5
assert abs(F(seg5)-0.6945)<5e-5 and abs(F(rest5)-1.2892)<5e-5
assert abs(F([p for p in seg7 if net(p)>0])-2.2336)<5e-5 and abs(F([p for p in seg7 if net(p)<=0])-0.6799)<5e-5
assert abs(F([p for p in seg5 if net(p)>0])-1.6153)<5e-5 and abs(F([p for p in seg5 if net(p)<=0])-0.4299)<5e-5
assert sum(1 for p in rest7 if net(p)>0)==7 and sum(1 for p in rest5 if net(p)>0)==8
assert abs(statistics.mean([net(p) for p in rest7])+0.011429)<5e-6
assert abs(statistics.mean([net(p) for p in rest5])-0.020447)<5e-6
# 5150成本三档锚点
for tc,term_x,f7,ex7,sh7,f5,ex5,sh5 in [
    (0.0025,2.565465,1.5795,0.8604,0.5118,0.7272,1.3343,0.4615),
    (0.005, 1.937584,1.5186,0.8283,0.5096,0.6945,1.2892,0.4674),
    (0.01,  1.104247,1.4033,0.7675,0.5050,0.6331,1.2032,0.4758)]:
    t_,_,_,_=run_path(tc,skip_idx=skip2)
    assert abs(t_-term_x)<1e-6 and abs(F(seg7,tc)-f7)<5e-5 and abs(F(rest7,tc)-ex7)<5e-5
    assert abs(abs(lg(hero,tc))/sum(abs(lg(p,tc)) for p in seg7)-sh7)<5e-5
    assert abs(F(seg5,tc)-f5)<5e-5 and abs(F(rest5,tc)-ex5)<5e-5
    assert abs(sum(abs(lg(p,tc)) for p in cluster)/sum(abs(lg(p,tc)) for p in seg5)-sh5)<5e-5
print("ANCHOR5150 hero_log=+0.6061 share=50.96% slot7-2023 1.5186->ex_hero 0.8283 | cluster_log=-0.6187 share=46.74% slot5-2024 0.6945->ex_cluster 1.2892 | cost3 OK")

def summ(tag,seg):
    wins=[p for p in seg if net(p)>0]; losses=[p for p in seg if net(p)<=0]
    nets=[net(p) for p in seg]
    wm=statistics.mean([net(p) for p in wins]) if wins else float('nan')
    lm=statistics.mean([net(p) for p in losses]) if losses else float('nan')
    print(f"SUMM {tag} n={len(seg)} win={len(wins)}/{len(seg)} winrate={len(wins)/len(seg):.2%} factor={F(seg):.4f} log={L(seg):+.4f} "
          f"log_per_trade={L(seg)/len(seg):+.4f} geo_per_trade={F(seg)**(1/len(seg))-1:+.4%} mean_net={statistics.mean(nets):+.4%} median_net={statistics.median(nets):+.4%} "
          f"stdev_net={statistics.pstdev(nets):.4%} min_net={min(nets):+.4%} max_net={max(nets):+.4%} "
          f"winF={F(wins):.4f} win_log={L(wins):+.4f} win_mean={wm:+.4%} win_median={statistics.median([net(p) for p in wins]):+.4%} | "
          f"loss_n={len(losses)} lossF={F(losses):.4f} loss_log={L(losses):+.4f} loss_mean={lm:+.4%} loss_median={statistics.median([net(p) for p in losses]):+.4%} | "
          f"payoff_winmean_over_abs_lossmean={wm/abs(lm):.4f} breakeven_winrate_at_these_means={abs(lm)/(wm+abs(lm)):.2%} "
          f"contrib_at_actual_caps={sum(ci[p['idx']] for p in seg):+.6f} hold_set={sorted(set(p['hold_days'] for p in seg))} defer_set={sorted(set(p['defer_days'] for p in seg))} "
          f"dup_codes={ {c:n for c,n in Counter(p['code'] for p in seg).items() if n>1} } entry_span={seg[0]['entry_date']}..{seg[-1]['entry_date']}")
    return wins,losses

print("\n== 余集总览(0.5%) ==")
w7,l7=summ('REST7_slot7-2023_ex_sz002835',rest7)
w5,l5=summ('REST5_slot5-2024_ex_cluster4',rest5)
summ('SEG7_slot7-2023_all16',seg7); summ('SEG5_slot5-2024_all18',seg5)

# 漂移差分解: log差 = 胜部log差 + 亏部log差; 逐笔log差
print(f"DRIFTDIFF rest5_log_minus_rest7_log={L(rest5)-L(rest7):+.4f} = win_log_diff({L(w5)-L(w7):+.4f}) + loss_log_diff({L(l5)-L(l7):+.4f}); "
      f"log_per_trade rest7={L(rest7)/15:+.4f} rest5={L(rest5)/14:+.4f} diff={L(rest5)/14-L(rest7)/15:+.4f}; "
      f"winrate rest7={len(w7)/15:.2%} rest5={len(w5)/14:.2%} diff_pp={(len(w5)/14-len(w7)/15)*100:+.2f}; "
      f"win_mean rest7={statistics.mean([net(p) for p in w7]):+.4%} rest5={statistics.mean([net(p) for p in w5]):+.4%}; "
      f"loss_mean rest7={statistics.mean([net(p) for p in l7]):+.4%} rest5={statistics.mean([net(p) for p in l5]):+.4%}; "
      f"mean_net diff={statistics.mean([net(p) for p in rest5])-statistics.mean([net(p) for p in rest7]):+.4%} "
      f"win_diff_share_of_logdiff={(L(w5)-L(w7))/(L(rest5)-L(rest7)):.2%} loss_diff_share={(L(l5)-L(l7))/(L(rest5)-L(rest7)):.2%}")
dup7=[p for p in rest7 if p['code']=='sz001212']
print(f"DUP REST7 sz001212 n={len(dup7)} nets={[f'{net(p):+.4%}' for p in dup7]} combined_log={L(dup7):+.4f} abs_over_abs_rest_log={abs(L(dup7))/abs(L(rest7)):.2%} rest_ex_dup_factor={F([p for p in rest7 if p['code']!='sz001212']):.4f}")

# 净收益自然分桶(事后描述, 非扫参): >=+5 / 0~+5 / -2~0 / -5~-2 / -10~-5 / <-10
BUCKETS=[('ge+5pct',lambda x:x>=0.05),('0_to_+5pct',lambda x:0<x<0.05),('-2_to_0pct',lambda x:-0.02<x<=0),
         ('-5_to_-2pct',lambda x:-0.05<x<=-0.02),('-10_to_-5pct',lambda x:-0.10<x<=-0.05),('le-10pct',lambda x:x<=-0.10)]
for tag,seg in [('REST7',rest7),('REST5',rest5)]:
    tot_abs=sum(abs(lg(p)) for p in seg)
    for name,fn in BUCKETS:
        b=[p for p in seg if fn(net(p))]
        if b:
            print(f"BUCKET {tag} {name} n={len(b)}/{len(seg)} factor={F(b):.4f} log={L(b):+.4f} abslog_share_rest={sum(abs(lg(p)) for p in b)/tot_abs:.2%} "
                  f"mean_net={statistics.mean([net(p) for p in b]):+.4%} codes={[p['code'] for p in b]}")
        else:
            print(f"BUCKET {tag} {name} n=0/{len(seg)}")

# 时序构成: 入场半年(H1/H2)与序号前后半; 连胜连亏与符号切换(入场序)
for tag,seg in [('REST7',rest7),('REST5',rest5)]:
    for name,part in [('H1_entry', [p for p in seg if int(p['entry_date'][5:7])<=6]),
                      ('H2_entry', [p for p in seg if int(p['entry_date'][5:7])>6]),
                      ('seq_first_half', seg[:(len(seg)+1)//2]), ('seq_second_half', seg[(len(seg)+1)//2:])]:
        if part:
            print(f"TIME {tag} {name} n={len(part)} win={sum(1 for p in part if net(p)>0)}/{len(part)} factor={F(part):.4f} log={L(part):+.4f} "
                  f"mean_net={statistics.mean([net(p) for p in part]):+.4%} median_net={statistics.median([net(p) for p in part]):+.4%} span={part[0]['entry_date']}..{part[-1]['entry_date']}")
    signs=['W' if net(p)>0 else 'L' for p in seg]
    runs=[]; cur=signs[0]; cnt=1
    for s in signs[1:]:
        if s==cur: cnt+=1
        else: runs.append((cur,cnt)); cur=s; cnt=1
    runs.append((cur,cnt))
    print(f"STREAK {tag} seq={''.join(signs)} runs={runs} max_win_streak={max([c for s,c in runs if s=='W'],default=0)} "
          f"max_loss_streak={max([c for s,c in runs if s=='L'],default=0)} sign_switches={len(runs)-1}")

# 余集内部集中度与翻号所需剔除数(留一/顺序剔极端)
for tag,seg,flip in [('REST7',rest7,'ex_worst'),('REST5',rest5,'ex_best')]:
    abslogs=[abs(lg(p)) for p in seg]; shares=sorted((a/sum(abslogs) for a in abslogs),reverse=True)
    loo=[F(seg)/(1+net(p)) for p in seg]
    print(f"CONC {tag} sum_abslog={sum(abslogs):.4f} top1={shares[0]:.2%} top2={sum(shares[:2]):.2%} top3={sum(shares[:3]):.2%} "
          f"herfindahl={sum(s*s for s in shares):.4f} effective_n={1/sum(s*s for s in shares):.2f} (n={len(seg)}) "
          f"loo_factor_min={min(loo):.4f} max={max(loo):.4f} loo_cross1_n={sum(1 for x in loo if (x-1)*(F(seg)-1)<0)}/{len(seg)}")
    extreme=sorted(seg,key=lambda p:net(p),reverse=(flip=='ex_best'))
    for k in range(1,6):
        ex=extreme[:k]; restk=[p for p in seg if p not in ex]
        print(f" EXK {tag} {flip} k={k} ex_codes={[p['code'] for p in ex]} ex_log={L(ex):+.4f} rest_factor={F(restk):.4f} rest_log={L(restk):+.4f} rest_win={sum(1 for p in restk if net(p)>0)}/{len(restk)}")

# 逐笔明细(入场序)
for tag,seg in [('REST7',rest7),('REST5',rest5)]:
    tot_abs=sum(abs(lg(p)) for p in seg)
    for k,p in enumerate(seg,1):
        print(f" TRADE {tag} seq={k}/{len(seg)} idx={p['idx']} code={p['code']} entry={p['entry_date']} exit={p['exit_date']} hold={p['hold_days']} defer={p['defer_days']} "
              f"gross={p['gross']:+.4%} net={net(p):+.4%} log={lg(p):+.4f} abslog_share_rest={abs(lg(p))/tot_abs:.2%} cap_ent={capi[p['idx']]:.4f} contrib={ci[p['idx']]:+.6f}")

# 逐年定位: 同槽此前各年(入场年归集) raw / 剔最好1 / 剔最差1 对称口径 + 余集行
print("\n== 逐年定位(同槽此前, 0.5%) ==")
for slot,rest,rest_year in [(7,rest7,2023),(5,rest5,2024)]:
    for y in sorted(set(p['year'] for p in prior[slot])):
        seg=[p for p in prior[slot] if p['year']==y]
        best=max(seg,key=lambda p:net(p)); worst=min(seg,key=lambda p:net(p))
        exb=[p for p in seg if p is not best]; exw=[p for p in seg if p is not worst]
        print(f"YEAR slot={slot} year={y} n={len(seg)} win={sum(1 for p in seg if net(p)>0)}/{len(seg)} factor={F(seg):.4f} log={L(seg):+.4f} "
              f"mean_net={statistics.mean([net(p) for p in seg]):+.4%} median_net={statistics.median([net(p) for p in seg]):+.4%} "
              f"best={best['code']} net={net(best):+.4%} ex_best1_factor={F(exb):.4f} worst={worst['code']} net={net(worst):+.4%} ex_worst1_factor={F(exw):.4f} "
              f"le-10pct_n={sum(1 for p in seg if net(p)<=-0.10)} ge+10pct_n={sum(1 for p in seg if net(p)>=0.10)}")
    print(f"YEAR_REST slot={slot} year={rest_year} rest_n={len(rest)} win={sum(1 for p in rest if net(p)>0)}/{len(rest)} factor={F(rest):.4f} log={L(rest):+.4f} "
          f"mean_net={statistics.mean([net(p) for p in rest]):+.4%} median_net={statistics.median([net(p) for p in rest]):+.4%}")
    # 余集因子在同槽各年 raw 因子中的位置(描述性; 年笔数不同)
    year_factors={y:F([p for p in prior[slot] if p['year']==y]) for y in sorted(set(p['year'] for p in prior[slot]))}
    rank=1+sum(1 for f in year_factors.values() if f<F(rest))
    print(f"YEAR_RANK slot={slot} rest_factor={F(rest):.4f} rank_asc_among_slot_years={rank}/{len(year_factors)} year_factors={ {y:round(f,4) for y,f in sorted(year_factors.items())} }")
    # 两段(入场年): 2021-23 / 2024-26(槽此前口径, 2025为焦点前截断)
    for name,ys in [('2021-23',(2021,2022,2023)),('2024-26',(2024,2025,2026))]:
        seg=[p for p in prior[slot] if p['year'] in ys]
        if seg:
            print(f"SEG2 slot={slot} seg={name} n={len(seg)} win={sum(1 for p in seg if net(p)>0)}/{len(seg)} factor={F(seg):.4f} log={L(seg):+.4f} mean_net={statistics.mean([net(p) for p in seg]):+.4%}")

# 成本三档: 余集漂移方向是否保持
print("\n== 成本三档 ==")
for tc in (0.0025,0.005,0.01):
    t_,_,_,_=run_path(tc,skip_idx=skip2)
    print(f"COST tc={tc:.2%} terminal={t_:.6f} | rest7 n=15 win={sum(1 for p in rest7 if net(p,tc)>0)}/15 factor={F(rest7,tc):.4f} log={L(rest7,tc):+.4f} mean_net={statistics.mean([net(p,tc) for p in rest7]):+.4%} "
          f"| rest5 n=14 win={sum(1 for p in rest5 if net(p,tc)>0)}/14 factor={F(rest5,tc):.4f} log={L(rest5,tc):+.4f} mean_net={statistics.mean([net(p,tc) for p in rest5]):+.4%}")

print(f"\nYEARBOOK base_excl2 terminal={term:.6f} by_year_contrib={ {y:round(cy[y],4) for y in sorted(cy)} } seg2021-23={sum(cy[y] for y in (2021,2022,2023)):+.4f} seg2024-26={sum(cy[y] for y in (2024,2025,2026)):+.4f}")
print("NOTE 两余集各只含单一年份(槽7余15笔全2023入场, 槽5余14笔全2024入场), 逐年层为同槽此前各年并置定位; 子集事后定义含选择偏差")
print("NOTE log分解顺序无关; contrib为实际cap路径会计量(余集cap已被被剔笔抬高/压低), 剔子集因子为会计反事实非路径重算(其余笔gross不变假设)")
print("NOTE 只seed0两槽; 分桶/时序/集中度均为描述性构成, 不作显著性推断, 不立规则, 不扫阈值")
print("formal_pass=0")
