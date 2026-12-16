#!/usr/bin/env python3
"""5462 632的2026两正笔构成审计(续5457,只审计不改冻结,formal_pass=0):
sh600487+0.065228/sz002377+0.054487种子入选确定性与删一跌破1的逐种子构成。
5447口径:余篮子=整删2024-02-06三笔后的机械删因子篮子;top2为余事件中avg_log
最大两笔(2022-04-22 sh600039、2023-08-28 sz000534,合计占余avg_log 0.9595)。
本项聚焦再删top2后的余篮子(中位1.0206)中2026两正笔:入场日候选数/空仓
确定性/低位冷票特征、逐种子删一穿越1.0、删双笔、保本发夹与成本敏感。
口径复用5447/5442/632冻结:中标后31-365日内增持计划x低位冷票,信号日开盘买
持5日(封跌停/停牌顺延),单仓位顺序篮子30种子,往返成本0.5%(敏感性另计);
净收益@0.5%=毛r-0.005;avg_log=该事件在30种子篮子中log(1+f*(r-0.005))贡献的
种子平均(未入选=0)。删三笔/删top2均为机械删因子、不重跑占用/候选替补,
非新策略、不立过滤、不扫阈值、不报过线。"""
import datetime as dt, math
from collections import Counter, defaultdict
import numpy as np

CAP = 10000.0; COST = 0.005
src = open('/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py').read()
g = {}; exec(src[:src.index('out=dict(funnel=funnel')], g)
days, syms, Cf, s, e = g['days'], g['syms'], g['Cf'], g['s'], g['e']
O = g['O']
by, sk = g['build'](5)
ev = [x for v in by.values() for x in v]
ev.sort(key=lambda x: (x['en'], x['i']))
runs = [g['basket'](by, sd) for sd in range(30)]
base = np.array([r['terminal'] for r in runs])
ntr = np.array([len(r['trades']) for r in runs])
assert len(ev) == 35 and len(by) == 30
assert abs(float(np.median(base)) - 1.5274) < 1e-4
print(f"REPRO632 buyable={len(ev)} entry_days={len(by)} skips={sk} trades_med={int(np.median(ntr))} "
      f"trades_min={ntr.min()} trades_max={ntr.max()} basket@0.5% med={np.median(base):.4f} "
      f"p10={np.percentile(base,10):.4f} p90={np.percentile(base,90):.4f}")
print(f"WINDOW frozen={days[s]}~{days[e]} events={ev[0]['date']}~{ev[-1]['date']} panel_shape={Cf.shape}")
r = np.array([x['r'] for x in ev]); net = r - COST
yr = np.array([x['yr'] for x in ev])
print(f"NET win@0.5%={(net>0).mean():.4f} net_sum={net.sum():+.6f}")
assert abs(float(net.sum()) - 1.428514) < 1e-4
evkey = {(int(x['en']), int(x['i'])): n for n, x in enumerate(ev)}
incl = np.zeros(len(ev), int); logc = np.zeros(len(ev))
seed_log = np.zeros((30, len(ev)))
seed_picked = [set() for _ in range(30)]
for sd, run in enumerate(runs):
    for t in run['trades']:
        n = evkey[(int(t['en']), int(t['i']))]
        v = math.log(1 + t['f']*(t['r'] - COST))
        incl[n] += 1; logc[n] += v; seed_log[sd, n] = v; seed_picked[sd].add(n)
logc_avg = logc / 30.0
total_avglog = float(logc_avg.sum())
print(f"AVGLOG total_per_seed={total_avglog:+.6f} pos_sum={logc_avg[logc_avg>0].sum():+.6f} "
      f"neg_sum={logc_avg[logc_avg<0].sum():+.6f} zero_n={int((logc_avg==0).sum())}")
assert abs(total_avglog - 0.426296) < 1e-4

trio = [n for n, x in enumerate(ev) if x['date'] == '2024-02-06']
trio_set = set(trio)
assert len(trio) == 3 and sorted(incl[trio].tolist()) == [9, 9, 12]
rest_avglog = total_avglog - float(logc_avg[trio].sum())
print(f"TRIO avg_log_sum={logc_avg[trio].sum():+.6f} share_total={logc_avg[trio].sum()/total_avglog:+.4f} "
      f"rest_avg_log={rest_avglog:+.6f}")
assert abs(rest_avglog - 0.226871) < 1e-4

def terminal_excluding(excl_set, cost=COST):
    out = []
    for run in runs:
        cap = 1.0
        for t in run['trades']:
            if evkey[(int(t['en']), int(t['i']))] in excl_set: continue
            cap *= 1 + t['f']*(t['r'] - cost)
        out.append(cap)
    return np.array(out)

rest = terminal_excluding(trio_set)
print(f"DELETE_TRIO term_med={np.median(rest):.4f} p10={np.percentile(rest,10):.4f} "
      f"p90={np.percentile(rest,90):.4f} mean={rest.mean():.4f} seeds_below1.44={int((rest<1.44).sum())}/30")
assert abs(float(np.median(rest)) - 1.2688) < 1e-4
assert abs(float(rest.mean()) - 1.2548) < 1e-4
rest_ev = [n for n in range(len(ev)) if n not in trio_set]
order_rest = sorted(rest_ev, key=lambda n: -logc_avg[n])
top2 = order_rest[:2]
top2_set = set(top2)
top2_sum = float(logc_avg[top2].sum())
print(f"TOP2_SUM avg_log_sum={top2_sum:+.6f} share_rest_avg_log={top2_sum/rest_avglog:+.4f} "
      f"share_total_avg_log={top2_sum/total_avglog:+.4f} "
      f"syms={[ev[n]['date']+':'+ev[n]['sym'] for n in top2]} incl={[int(incl[n]) for n in top2]}")
assert abs(top2_sum - 0.217692) < 1e-4
assert abs(top2_sum/rest_avglog - 0.9595) < 1e-4
assert [ev[n]['date']+':'+ev[n]['sym'] for n in top2] == ['2022-04-22:sh600039', '2023-08-28:sz000534']
assert [int(incl[n]) for n in top2] == [30, 30]

# ===== 删top2余篮子:中位复现+逐种子分布 =====
ex2 = terminal_excluding(trio_set | top2_set)
ex2_avglog = rest_avglog - top2_sum
assert abs(float(np.log(ex2).mean()) - ex2_avglog) < 1e-12
assert abs(ex2_avglog - 0.009178) < 1e-4
assert abs(float(np.median(ex2)) - 1.0206) < 1e-4
assert abs(float(ex2.mean()) - 1.0093) < 1e-4
assert abs(float(np.percentile(ex2, 10)) - 0.9782) < 1e-4
assert abs(float(np.percentile(ex2, 90)) - 1.0206) < 1e-4
assert int((ex2 < 1.0).sum()) == 5
ex2_ntr = np.array([len(seed_picked[sd] - trio_set - top2_set) for sd in range(30)])
print(f"EX2 term_med={np.median(ex2):.4f} p10={np.percentile(ex2,10):.4f} p25={np.percentile(ex2,25):.4f} "
      f"p75={np.percentile(ex2,75):.4f} p90={np.percentile(ex2,90):.4f} min={ex2.min():.4f} max={ex2.max():.4f} "
      f"mean={ex2.mean():.4f} sd={ex2.std(ddof=1):.4f} exp_log_mean={math.exp(np.log(ex2).mean()):.4f} "
      f"log_mean={np.log(ex2).mean():+.6f} log_med={np.median(np.log(ex2)):+.6f} log_sd={np.log(ex2).std(ddof=1):.6f} "
      f"below1.0={int((ex2<1.0).sum())}/30 above1.0={int((ex2>1.0).sum())}/30 below1.44={int((ex2<1.44).sum())}/30 "
      f"trades_per_seed_min={ex2_ntr.min()} max={ex2_ntr.max()} distinct={sorted(Counter(np.round(ex2,4)).items())}")
print("ASSERT anchors base=1.5274 delete_trio_med=1.2688 rest_avg_log=+0.226871 top2_share_rest=0.9595 "
      "ex2_med=1.0206 ex2_mean=1.0093 ex2_below1=5/30 OK (tol 1e-4)")
for sd in range(30):
    print(f"EX2_SEED seed={sd} term={ex2[sd]:.4f} log={math.log(ex2[sd]):+.6f} "
          f"below1={int(ex2[sd]<1.0)} n_trades_ex2={int(ex2_ntr[sd])}")

# 种子间差异来源:余事件中部分入选(0<incl<30)笔
rem = [n for n in rest_ev if n not in top2_set]
partial = [n for n in rem if 0 < incl[n] < 30]
never = [n for n in rem if incl[n] == 0]
always = [n for n in rem if incl[n] == 30]
print(f"EX2_COMP events={len(rem)} always30={len(always)} partial={len(partial)} never={len(never)} "
      f"pos_avg_log_n={int((logc_avg[rem]>0).sum())} pos_sum={logc_avg[[n for n in rem if logc_avg[n]>0]].sum():+.6f} "
      f"neg_avg_log_n={int((logc_avg[rem]<0).sum())} neg_sum={logc_avg[[n for n in rem if logc_avg[n]<0]].sum():+.6f} "
      f"net_sum_events={net[rem].sum():+.6f} win={float((net[rem]>0).mean()):.4f}")
for n in sorted(partial, key=lambda m: (ev[m]['date'], ev[m]['sym'])):
    seeds_in = [sd for sd in range(30) if n in seed_picked[sd]]
    print(f"EX2_PARTIAL {ev[n]['date']} {ev[n]['sym']} yr={int(yr[n])} exit={days[ev[n]['ex']]} "
          f"gross_r={r[n]:+.6f} net@0.5%={net[n]:+.6f} f={ev[n]['f']:.4f} factor={1+ev[n]['f']*net[n]:.4f} "
          f"cond_log={math.log(1+ev[n]['f']*net[n]):+.6f} incl={incl[n]}/30 avg_log={logc_avg[n]:+.6f} "
          f"entry_day_candidates={len(by[ev[n]['en']])} seeds_in={seeds_in}")
for n in sorted(never, key=lambda m: (ev[m]['date'], ev[m]['sym'])):
    print(f"EX2_NEVER {ev[n]['date']} {ev[n]['sym']} yr={int(yr[n])} net@0.5%={net[n]:+.6f} "
          f"entry_day_candidates={len(by[ev[n]['en']])} (avg_log=0,未入选)")

# 按终值分档:每档种子及其在partial笔上的入选组合
groups = defaultdict(list)
for sd in range(30):
    groups[round(float(ex2[sd]), 4)].append(sd)
for term in sorted(groups, reverse=True):
    sds = groups[term]
    combos = Counter(tuple(sorted(n for n in partial if n in seed_picked[sd])) for sd in sds)
    combo_str = []
    for combo, cnt in combos.items():
        combo_str.append(f"{cnt}seed x partial_picked={[ev[n]['date']+':'+ev[n]['sym'] for n in combo]}")
    print(f"EX2_GROUP term={term:.4f} n_seeds={len(sds)} seeds={sds} below1={int(term<1.0)} "
          f"combos={combo_str}")

common_log = float(seed_log[:, always].sum(axis=1).mean())
assert float(seed_log[:, always].sum(axis=1).std(ddof=1)) < 1e-12
print(f"EX2_COMMON always_trades={len(always)} common_log_per_seed={common_log:+.6f} "
      f"common_exp={math.exp(common_log):.4f} partial_avg_log_sum={logc_avg[partial].sum():+.6f} "
      f"(common+partial_avg={common_log+logc_avg[partial].sum():+.6f} vs ex2_avg_log={ex2_avglog:+.6f})")
below = [sd for sd in range(30) if ex2[sd] < 1.0]
above = [sd for sd in range(30) if ex2[sd] >= 1.0]
print(f"EX2_BELOW1 seeds={below} terms={[round(float(ex2[sd]),4) for sd in below]} "
      f"log_mean_below={np.log(ex2[below]).mean():+.6f} log_mean_above={np.log(ex2[above]).mean():+.6f} "
      f"log_gap_below_minus_above={np.log(ex2[below]).mean()-np.log(ex2[above]).mean():+.6f}")
# <1种子 vs >=1种子:partial笔入选率差(定位缺哪笔/多哪笔)
for n in sorted(partial, key=lambda m: (ev[m]['date'], ev[m]['sym'])):
    in_below = sum(1 for sd in below if n in seed_picked[sd])
    in_above = sum(1 for sd in above if n in seed_picked[sd])
    print(f"EX2_BELOW_VS_ABOVE {ev[n]['date']} {ev[n]['sym']} net@0.5%={net[n]:+.6f} "
          f"cond_log={math.log(1+ev[n]['f']*net[n]):+.6f} incl_below={in_below}/{len(below)} "
          f"incl_above={in_above}/{len(above)} avg_log={logc_avg[n]:+.6f}")
# 同入场日候选全貌(partial所在日):<1种子当日实际抽中哪笔
partial_days = sorted(set(ev[n]['en'] for n in partial))
for en in partial_days:
    cands = by[en]
    print(f"EX2_DAY {ev[[n for n in rem if ev[n]['en']==en][0]]['date'] if any(ev[n]['en']==en for n in rem) else days[en]} "
          f"candidates={len(cands)} cand_syms={[c['sym'] for c in cands]}")
    for c in cands:
        n = evkey.get((int(c['en']), int(c['i'])))
        tag = 'trio_deleted' if n in trio_set else ('top2_deleted' if n in top2_set else 'in_ex2')
        print(f"EX2_DAY_CAND date={c['date']} sym={c['sym']} net@0.5%={c['r']-COST:+.6f} "
              f"incl={int(incl[n]) if n is not None else 'NA'}/30 tag={tag} "
              f"seeds_picked={[sd for sd in range(30) if n in seed_picked[sd]] if n is not None else []}")
# 反事实量级(机械):<1种子若当日换抽同日另一候选的log差(仅描述,不立规则)
# 通用:对每个partial日,列各候选cond_log与<1种子实际cond_log之差
for en in partial_days:
    cand_logs = {}
    for c in by[en]:
        n = evkey[(int(c['en']), int(c['i']))]
        cand_logs[n] = math.log(1 + c['f']*(c['r'] - COST)) if n not in trio_set and n not in top2_set else 0.0
    for sd in below:
        picked = [n for n in cand_logs if n in seed_picked[sd]]
        actual = sum(cand_logs[n] for n in picked)
        alts = {ev[n]['sym']: round(cand_logs[n]-actual, 6) for n in cand_logs if n not in picked}
        print(f"EX2_BELOW_COUNTERFACT seed={sd} date={days[en]} picked={[ev[n]['sym'] for n in picked]} "
              f"actual_cond_log={actual:+.6f} alt_log_diff_vs_actual={alts} "
              f"log_term={math.log(ex2[sd]):+.6f} shortfall_to_1.0={-math.log(ex2[sd]):+.6f}")

# ===== 年份avg_log构成(删top2后) =====
pos_ex2_sum = float(logc_avg[[n for n in rem if logc_avg[n] > 0]].sum())
neg_ex2_sum = float(logc_avg[[n for n in rem if logc_avg[n] < 0]].sum())
cum = 0.0
for y in sorted(set(yr.tolist())):
    ev_y = [n for n in rem if yr[n] == y]
    y_avg = float(logc_avg[ev_y].sum()) if ev_y else 0.0
    y_pos = float(logc_avg[[n for n in ev_y if logc_avg[n] > 0]].sum()) if ev_y else 0.0
    y_neg = float(logc_avg[[n for n in ev_y if logc_avg[n] < 0]].sum()) if ev_y else 0.0
    cum += y_avg
    # 逐种子该年因子(删后口径)
    yfac = []
    for run in runs:
        cap = 1.0; has = False
        for t in run['trades']:
            n = evkey[(int(t['en']), int(t['i']))]
            if n in trio_set or n in top2_set or t['yr'] != y: continue
            cap *= 1 + t['f']*(t['r'] - COST); has = True
        yfac.append(cap if has else np.nan)
    yfac = np.array(yfac, dtype=float)
    print(f"EX2_YEAR {y} events={len(ev_y)} incl_pos={int((incl[ev_y]>0).sum()) if ev_y else 0} "
          f"top2_deleted_in_year={sum(1 for n in top2 if yr[n]==y)} trio_deleted_in_year={sum(1 for n in trio if yr[n]==y)} "
          f"avg_log={y_avg:+.6f} pos_sum={y_pos:+.6f} neg_sum={y_neg:+.6f} "
          f"share_pos_total={y_pos/pos_ex2_sum:+.4f} share_abs_neg_total={abs(y_neg)/abs(neg_ex2_sum):.4f} "
          f"cum_avg_log={cum:+.6f} cum_exp={math.exp(cum):.4f} "
          f"year_factor_med={np.nanmedian(yfac):.4f} p10={np.nanpercentile(yfac,10):.4f} p90={np.nanpercentile(yfac,90):.4f} "
          f"seeds_with_trade={int(np.sum(~np.isnan(yfac)))}/30 net_sum_events={net[ev_y].sum() if ev_y else 0.0:+.6f}")
for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
    ev_seg = [n for n in rem if cond(int(yr[n]))]
    seg_avg = float(logc_avg[ev_seg].sum())
    print(f"EX2_SEG {nm} events={len(ev_seg)} avg_log={seg_avg:+.6f} exp={math.exp(seg_avg):.4f} "
          f"pos_sum={logc_avg[[n for n in ev_seg if logc_avg[n]>0]].sum():+.6f} "
          f"neg_sum={logc_avg[[n for n in ev_seg if logc_avg[n]<0]].sum():+.6f}")
# 删后下一层top笔量级(分母近零,仅示量级)
for rank, n in enumerate(sorted(rem, key=lambda m: -logc_avg[m])[:5], 1):
    print(f"EX2_TOP{rank} {ev[n]['date']} {ev[n]['sym']} yr={int(yr[n])} net={net[n]:+.6f} "
          f"incl={incl[n]}/30 avg_log={logc_avg[n]:+.6f}")
hhi_ex2 = float(np.sum((logc_avg[[n for n in rem if logc_avg[n]>0]]/pos_ex2_sum)**2))
print(f"EX2_HHI pos_hhi={hhi_ex2:.4f} eff_n={1/hhi_ex2:.4f} pos_sum={pos_ex2_sum:+.6f} neg_sum={neg_ex2_sum:+.6f}")

# ===== 成本敏感:原篮子/余篮子/删top2余篮子 =====
for label, excl in (('ORIG', set()), ('REST', trio_set), ('EX2', trio_set | top2_set)):
    for c in (0.0025, 0.005, 0.01):
        vals = terminal_excluding(excl, cost=c)
        print(f"COST_{label} cost={c:.2%} med={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} "
              f"p90={np.percentile(vals,90):.4f} mean={vals.mean():.4f} min={vals.min():.4f} max={vals.max():.4f} "
              f"below1.0={int((vals<1.0).sum())}/30 below1.44={int((vals<1.44).sum())}/30 "
              f"log_mean={np.log(vals).mean():+.6f}")
# 成本临界(描述性二分):删top2中位=1.0的往返成本
def ex2_med_cost(c):
    return float(np.median(terminal_excluding(trio_set | top2_set, cost=c)))
lo, hi = 0.0, 0.02
assert ex2_med_cost(lo) > 1.0 and ex2_med_cost(hi) < 1.0
for _ in range(80):
    mid = 0.5*(lo+hi)
    if ex2_med_cost(mid) > 1.0: lo = mid
    else: hi = mid
    if hi-lo < 1e-10: break
print(f"EX2_CRIT_COST med_eq_1.0_cost={0.5*(lo+hi):.6%} med_at_0cost={ex2_med_cost(0.0):.4f} "
      f"(mechanical, descriptive only)")



# ===== 5462: 2026两正笔种子入选与删一跌破1构成(删top2余篮子rem口径) =====
year_avg={}
for y in sorted(set(yr.tolist())):
    ev_y=[n for n in rem if yr[n]==y]
    year_avg[y]=float(logc_avg[ev_y].sum()) if ev_y else 0.0
assert abs(year_avg[2026]-0.083439)<1e-4 and abs(float(np.median(ex2))-1.0206)<1e-4
targets=[]
for date,sym,exp_avg in [('2026-11-05','sh600487',0.065228),('2026-04-24','sz002377',0.054487)]:
    hits=[n for n in rem if ev[n]['date']==date and ev[n]['sym']==sym]
    assert len(hits)==1, (date,sym,hits)
    n=hits[0]; targets.append(n)
    assert abs(float(logc_avg[n])-exp_avg)<1e-4 and int(incl[n])==30
print(f"ANCHOR5462 ex2_med={np.median(ex2):.4f} ex2_log_mean={ex2_avglog:+.6f} avg2026={year_avg[2026]:+.6f} "
      f"targets={[(ev[n]['date'],ev[n]['sym'],round(float(logc_avg[n]),6),int(incl[n])) for n in targets]}")
pos_rem_sum=float(logc_avg[[n for n in rem if logc_avg[n]>0]].sum())
neg_rem_sum=float(logc_avg[[n for n in rem if logc_avg[n]<0]].sum())
rank_rem={n:i+1 for i,n in enumerate(sorted(rem,key=lambda m:-logc_avg[m]))}
for n in targets:
    x=ev[n]; cond=math.log(1+x['f']*net[n]); o=float(O[x['en'],x['i']]); xc=float(Cf[x['ex'],x['i']])
    sh=int(round(x['f']*CAP/o/100.0))*100
    # 低位冷票入场前特征(冻结定义复算,仅描述):pos60与前20日收益,均用t-1
    w=Cf[x['en']-60:x['en'],x['i']]; pos60=float((Cf[x['en']-1,x['i']]-np.nanmin(w))/(np.nanmax(w)-np.nanmin(w)))
    ret20=float(Cf[x['en']-1,x['i']]/Cf[x['en']-21,x['i']]-1)
    cands=by[x['en']]
    print(f"TARGET {x['date']} {x['sym']} exit={days[x['ex']]} hold_td={x['ex']-x['en']+1} entry_open={o:.4f} exit_close={xc:.4f} "
          f"shares_implied={sh} f={x['f']:.4f} f_check={sh*o/CAP:.4f} gross_r={r[n]:+.6f} net@0.5%={net[n]:+.6f} "
          f"factor={1+x['f']*net[n]:.4f} cond_log={cond:+.6f} incl={incl[n]}/30 avg_log={logc_avg[n]:+.6f} "
          f"rank_rem={rank_rem[n]}/{len(rem)} share_pos_rem={logc_avg[n]/pos_rem_sum:.4f} share_pos2026={logc_avg[n]/float(logc_avg[[m for m in rem if yr[m]==2026 and logc_avg[m]>0]].sum()):.4f} "
          f"share_net2026={logc_avg[n]/year_avg[2026]:.4f} pos60_t-1={pos60:.4f} ret20_t-1={ret20:+.4f} prev_close={float(Cf[x['en']-1,x['i']]):.4f}")
    print(f"TARGET_DAY {x['date']} {x['sym']} entry_day_candidates={len(cands)} cand_syms={[c['sym'] for c in cands]} "
          f"cand_net={[round(float(c['r']-COST),6) for c in cands]}")
    # 逐种子:该笔在原篮子交易序中的位置、前一笔离场与空仓间隔、后一笔
    priors=[]; nexts=[]; gaps=[]; positions=[]
    for sd,run in enumerate(runs):
        trs=run['trades']; pos=[j for j,t in enumerate(trs) if evkey[(int(t['en']),int(t['i']))]==n]
        assert len(pos)==1; j=pos[0]; positions.append(j+1)
        if j>0:
            p=trs[j-1]; priors.append(f"{p['date']}:{p['sym']}:exit{days[p['ex']]}"); gaps.append(int(x['en']-p['ex']))
        else:
            priors.append('NONE'); gaps.append(9999)
        nexts.append(f"{trs[j+1]['date']}:{trs[j+1]['sym']}" if j+1<len(trs) else 'NONE')
    print(f"TARGET_SEEDPATH {x['sym']} positions={sorted(Counter(positions).items())} prior_distinct={sorted(Counter(priors).items())} "
          f"gap_td_en_minus_prior_exit min={min(gaps)} med={float(np.median(gaps)):.1f} max={max(gaps)} all_free_before={sum(1 for g in gaps if g>0)}/30 "
          f"next_distinct={sorted(Counter(nexts).items())}")
    # 种子log贡献是否恒定
    vals=seed_log[:,n]
    print(f"TARGET_SEEDLOG {x['sym']} mean={vals.mean():+.6f} sd={vals.std(ddof=1):.6f} min={vals.min():+.6f} max={vals.max():+.6f} "
          f"nonzero={int((vals!=0).sum())}/30")

def dist_line(label,vals):
    vals=np.array(vals,dtype=float)
    print(f"{label} med={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} p90={np.percentile(vals,90):.4f} "
          f"mean={vals.mean():.4f} min={vals.min():.4f} max={vals.max():.4f} sd={vals.std(ddof=1):.4f} "
          f"log_mean={np.log(vals).mean():+.6f} exp_log_mean={math.exp(np.log(vals).mean()):.4f} below1={int((vals<1).sum())}/30 above1={int((vals>1).sum())}/30")
    return vals
dist_line("EX2_BASE",ex2)
for n in targets:
    x=ev[n]; cond=math.log(1+x['f']*net[n])
    vals=terminal_excluding(trio_set|top2_set|{n})
    # 恒等式:删一=ex2/该笔因子(30/30入选)
    assert np.max(np.abs(vals-ex2/(1+x['f']*net[n])))<1e-12
    dist_line(f"DEL_ONE {x['date']} {x['sym']} avg_log={logc_avg[n]:+.6f}",vals)
    cross=[sd for sd in range(30) if ex2[sd]>=1.0 and vals[sd]<1.0]
    stay_below=[sd for sd in range(30) if ex2[sd]<1.0 and vals[sd]<1.0]
    stay_above=[sd for sd in range(30) if ex2[sd]>=1.0 and vals[sd]>=1.0]
    short=-np.log(vals)  # 跌破后距1.0的log缺口(正=缺口)
    print(f"DEL_ONE_CROSS {x['sym']} cross_ge1_to_lt1={len(cross)}/30 seeds={cross} stay_below={len(stay_below)} stay_above={len(stay_above)} "
          f"log_shortfall_med={np.median(short):+.6f} min={short.min():+.6f} max={short.max():+.6f} "
          f"term_shortfall_1minus_med={np.median(1-vals):+.4f} max={np.max(1-vals):.4f} "
          f"ex2_log_margin_med={np.median(np.log(ex2)):+.6f} cond_log={cond:+.6f} cond_over_med_margin={(cond/np.median(np.log(ex2)) if np.median(np.log(ex2))!=0 else float('nan')):.4f}")
    for sd in range(30):
        print(f"DEL_ONE_SEED {x['sym']} seed={sd} ex2={ex2[sd]:.4f} without={vals[sd]:.4f} log_without={math.log(vals[sd]):+.6f} below1={int(vals[sd]<1)}")
    # 保本发夹:该笔cond_log缩到多少,log_mean=0 / 中位log=0;隐含net
    for lab,need_cond in [('log_mean0',cond-ex2_avglog),('med_log0',cond-float(np.median(np.log(ex2))))]:
        implied_net=(math.exp(need_cond)-1)/x['f']
        print(f"HAIRCUT {x['sym']} {lab} cond_needed={need_cond:+.6f} keep_frac_of_cond={need_cond/cond:.4f} "
              f"net_needed={implied_net:+.6f} net_actual={net[n]:+.6f} net_haircut_pp={net[n]-implied_net:+.6f} "
              f"gross_needed={implied_net+COST:+.6f} gross_actual={r[n]:+.6f}")
    for c in (0.0025,0.005,0.01):
        v=terminal_excluding(trio_set|top2_set|{n},cost=c)
        print(f"DEL_ONE_COST {x['sym']} cost={c:.2%} med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} below1={int((v<1).sum())}/30 log_mean={np.log(v).mean():+.6f}")
vals2=terminal_excluding(trio_set|top2_set|set(targets))
two_sum=float(logc_avg[targets].sum()); rest_wo=float(ex2_avglog-two_sum)
dist_line(f"DEL_BOTH two_sum={two_sum:+.6f}",vals2)
print(f"DECOMP ex2_log_mean={ex2_avglog:+.6f} two_pos_sum={two_sum:+.6f} rest_without_two={rest_wo:+.6f} exp_rest={math.exp(rest_wo):.4f} "
      f"two_over_abs_rest={two_sum/abs(rest_wo):.4f} pos_rem_sum={pos_rem_sum:+.6f} neg_rem_sum={neg_rem_sum:+.6f} "
      f"two_share_pos_rem={two_sum/pos_rem_sum:.4f} two_share_net2026={two_sum/year_avg[2026]:.4f} "
      f"rest2026_without_two={year_avg[2026]-two_sum:+.6f} cross_both={int(sum(1 for sd in range(30) if ex2[sd]>=1 and vals2[sd]<1))}/30")
for c in (0.0025,0.005,0.01):
    v=terminal_excluding(trio_set|top2_set|set(targets),cost=c)
    print(f"DEL_BOTH_COST cost={c:.2%} med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} below1={int((v<1).sum())}/30 log_mean={np.log(v).mean():+.6f}")
# 两笔相对余篮子其余正笔量级
others=sorted([m for m in rem if m not in targets],key=lambda m:-logc_avg[m])
print(f"REM_TOP others_top5={[(ev[m]['date'],ev[m]['sym'],round(float(logc_avg[m]),6),int(incl[m])) for m in others[:5]]} "
      f"pos_n_rem={int((logc_avg[rem]>0).sum())} neg_n_rem={int((logc_avg[rem]<0).sum())} zero_n_rem={int((logc_avg[rem]==0).sum())}")
print("ASSERT5462 anchors sh600487=+0.065228 sz002377=+0.054487 incl=30/30,30/30 ex2_med=1.0206 OK (tol 1e-4)")


# ===== P2 ingredients (original basket, same as 5447) =====
def r_slip(rr, sl): return (1.0+rr)*(1.0-sl)/(1.0+sl)-1.0
def term_med2(sl):
    out = []
    for run in runs:
        cap = 1.0
        for t in run['trades']:
            p = float(O[t['en'], t['i']]); p_s = p*(1+sl)
            sh = int(CAP//(p_s*100))*100
            fr = sh*p_s/CAP if sh > 0 else 0.0
            cap *= 1 + fr*(r_slip(t['r'], sl) - COST)
        out.append(cap)
    return float(np.median(out))
for sl, exp in ((0.0, 1.5274), (0.003, 1.3133), (0.005, 1.1861), (0.01, 0.9250)):
    v = term_med2(sl); print(f"TIER632 slip={sl:.3%} med={v:.4f} vs5447={exp:.4f}")
    assert abs(v-exp) < 1e-4
def critical(thr):
    lo, hi = 0.0, 0.01
    while term_med2(hi) >= thr: hi *= 2
    for _ in range(80):
        mid = 0.5*(lo+hi)
        if term_med2(mid) > thr: lo = mid
        else: hi = mid
        if hi-lo < 1e-9: break
    return 0.5*(lo+hi)
crit144, crit100 = critical(1.44), critical(1.0)
print(f"CRIT632 thr=1.44 critical_slip={crit144:.6%} thr=1.00 critical_slip={crit100:.6%}")
assert abs(crit144-0.00118776) < 1e-6 and abs(crit100-0.00845110) < 1e-6
dds = []
for run in runs:
    eq = np.ones(e-s+1); cap = 1.0
    for t in run['trades']:
        en_, ex_, i_ = t['en'], t['ex'], t['i']
        p = float(O[en_, i_])
        if ex_ > en_: eq[en_-s:ex_-s] = cap*(1+t['f']*(Cf[en_:ex_, i_]/p-1))
        cap *= 1+t['f']*(t['r']-COST); eq[ex_-s:] = cap
    dds.append(float(np.min(eq/np.maximum.accumulate(eq)-1)))
print(f"DD632 dd_med={np.median(dds):.4f} dd_p10={np.percentile(dds,10):.4f} dd_p90={np.percentile(dds,90):.4f}")
for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
    vals = [float(np.prod([1+t['f']*(t['r']-COST) for t in run['trades'] if cond(t['yr'])]))
            if any(cond(t['yr']) for t in run['trades']) else np.nan for run in runs]
    print(f"SEG632 {nm} med={np.nanmedian(vals):.4f}")
for y in sorted(set(yr.tolist())):
    vals = [float(np.prod([1+t['f']*(t['r']-COST) for t in run['trades'] if t['yr']==y]))
            if any(t['yr']==y for t in run['trades']) else np.nan for run in runs]
    print(f"YEAR632 {y} events={int((yr==y).sum())} basket_factor_med={np.nanmedian(vals):.4f} "
          f"seeds_with_trade={int(sum(any(t['yr']==y for t in run['trades']) for run in runs))}/30")
wk = [dt.date.fromisoformat(x['date']).isocalendar()[:2] for x in ev]
weeks = sorted(set(wk))
wk_mean = np.array([net[[n for n in range(35) if wk[n]==w]].mean() for w in weeks])
t_wk = float(wk_mean.mean()/(wk_mean.std(ddof=1)/math.sqrt(len(wk_mean))))
print(f"WEEK632 indep_weeks_events={len(weeks)} weekly_eqwt_net_mean={wk_mean.mean():+.6f} "
      f"weekly_sd={wk_mean.std(ddof=1):.6f} t={t_wk:+.4f} (descriptive, overlap ignored)")
print(f"WEEK632 basket indep_weeks_med="
      f"{float(np.median([len(set(dt.date.fromisoformat(t['date']).isocalendar()[:2] for t in run['trades'])) for run in runs])):.0f}")
ctrl_by = g['control'](5)
cruns = [g['basket'](ctrl_by, 1000+sd) for sd in range(30)]
cbase = np.array([x['terminal'] for x in cruns]); diff = base - cbase
print(f"CTRL632 med={np.median(cbase):.4f} p10={np.percentile(cbase,10):.4f} p90={np.percentile(cbase,90):.4f} "
      f"increment_med={np.median(base)-np.median(cbase):+.4f} paired_diff_mean={diff.mean():+.4f} "
      f"paired_diff_t={diff.mean()/(diff.std(ddof=1)/math.sqrt(30)):+.4f} (descriptive)")
print("TRIALS: 0 new parameter sets (descriptive 2026 two-positive audit only, no selection/filter); cumulative historical trials 632 per topic record, not re-verified here")
print("formal_pass=0 (632 2026 two-positive audit only, freeze unchanged, no pass report)")
print("DONE 5462")
