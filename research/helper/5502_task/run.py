#!/usr/bin/env python3
"""5502 632余6笔临界成本构成审计(续5497,只审计不改冻结,formal_pass=0):
归零临界成本-0.037776%与三档拖累近线性的逐笔构成:临界值处逐笔净log/拖累/
斜率权重与隐函数敏感性(dc*/dr_i,dc*/df_i)、三档拖累二阶曲率的逐笔来源、
临界值对单笔剔除/成本档的敏感性。5497及以前锚点全量复跑断言。
临界成本为机械二分描述,非阈值扫描救活;不立过滤、不改冻结、不报过线。
[5497原文]5497 632余6笔成本拖累构成审计(续5492,只审计不改冻结,formal_pass=0):
余6笔净-0.030960中成本拖累-0.028791与毛log-0.002170的逐笔构成:
逐笔毛log/成本拖累分解、三档成本(0.25%/0.5%/1%)下拖累与净额、成本占净额比例。
5492及以前锚点全量复跑断言。
[5492原文]632谷后余6笔抵消构成审计(续5487,只审计不改冻结,formal_pass=0):
谷后除最大三正笔外余6笔中余正3笔合计+0.038355与余负3笔合计-0.069315的
逐笔构成(代码/日期/种子入选/log贡献/毛-成本-整手分解/抵消路径),核对题目数字。
5487及以前锚点全量复跑断言。
[5487原文]632谷后修复三正笔构成审计(续5482,只审计不改冻结,formal_pass=0):
谷后最大三正笔占净修复1.1872的逐笔构成与余笔抵消:复现谷值-0.152705
(第13笔2024-07-31)与谷后净修复+0.165417,逐笔列最大三正笔(代码/日期/
log贡献/占净修复份额,合计1.1872验证),余6笔正负抵消构成。5482及以前锚点全量复跑断言。
数据来源:同5482,exec ~/workspace/18w-work/632_bidincseq_lowcold.py 冻结口径
(SHA门/1500x3446面板/公告分类),不新增数据。
[5482原文]632共同22笔谷值路径构成审计(续5477,只审计不改冻结,formal_pass=0):
累计log谷值-0.152705前后逐笔路径构成:峰谷定位/谷前下跌与最大回撤段构成/
谷后修复构成与修复比例/峰谷终值关系。5477及以前锚点全量复跑断言。
[5477原文]632共同22笔构成审计(续5472,只审计不改冻结,formal_pass=0):
共同22笔(always30,删2024-02-06三笔+top2后)log+0.012712的年份/逐笔构成:
逐笔cond_log(=avg_log)/累计路径/正负与集中度/毛收益-成本-整手分解。
5472三点来源构成审计为锚点全量复跑断言;本项不立过滤、不扫阈值、不改冻结。
[5472原文]16/9/5种子三点与2023-10-27三选一逐笔构成:候选日结构/占用阻断/抽签序号/
逐笔价格与整手仓位/共同笔分解/16-9-5偏离均匀与等权10-10-10对照(描述性)。
5467删一分布为锚点全量复跑断言;本项不立过滤、不扫阈值、不改冻结。
5447口径:余篮子=整删2024-02-06三笔后的机械删因子篮子;top2为余事件中avg_log
最大两笔(2022-04-22 sh600039、2023-08-28 sz000534,合计占余avg_log 0.9595)。
本项聚焦再删top2后的余篮子(中位1.0206)删任一2026正笔(sh600487/
sz002377)后的30种子终值分布构成: distinct点数/每点种子组与2023-10-27
partial抽中笔对应、穿越vs原本水下分组、距1.0缺口分档、成本三档下构成。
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




# ===== 5467: 删一两正笔后30/30<1.0的种子分布构成(续5462) =====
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
print(f"ANCHOR5467 ex2_med={np.median(ex2):.4f} ex2_log_mean={ex2_avglog:+.6f} avg2026={year_avg[2026]:+.6f} "
      f"targets={[(ev[n]['date'],ev[n]['sym'],round(float(logc_avg[n]),6),int(incl[n])) for n in targets]} (5462 anchors)")

# 种子分组的唯一来源:余内partial笔(2023-10-27三选一);always笔对每种子恒定
assert len(partial)==3 and all(ev[n]['date']=='2023-10-27' for n in partial)
def partial_pick(sd):
    picked=[n for n in partial if n in seed_picked[sd]]
    assert len(picked)==1, (sd,picked)
    return picked[0]
seed_group={}   # partial sym -> seeds
for sd in range(30):
    seed_group.setdefault(ev[partial_pick(sd)]['sym'],[]).append(sd)
group_order=sorted(seed_group, key=lambda sym:-float(np.median(ex2[seed_group[sym]])))
print(f"SEED_GROUPS source=2023-10-27 partial pick only; groups="
      f"{[(sym,len(seed_group[sym]),seed_group[sym]) for sym in group_order]} "
      f"always_trades={len(always)} never_trades={len(never)}")
# 组内ex2恒定、组间差=partial cond_log差
for sym in group_order:
    sds=seed_group[sym]; n=[m for m in partial if ev[m]['sym']==sym][0]
    assert float(np.std(ex2[sds]))<1e-12
    print(f"GROUP_BASE partial={sym} n_seeds={len(sds)} share={len(sds)/30:.4f} seeds={sds} "
          f"partial_cond_log={math.log(1+ev[n]['f']*net[n]):+.6f} partial_net={net[n]:+.6f} incl={incl[n]}/30 "
          f"ex2_term={ex2[sds[0]]:.4f} ex2_log={math.log(ex2[sds[0]]):+.6f} below1={int(sum(ex2[sd]<1 for sd in sds))}/{len(sds)}")
common_log_val=float(seed_log[:,always].sum(axis=1).mean())
print(f"VAR_DECOMP common_always_log={common_log_val:+.6f} common_exp={math.exp(common_log_val):.4f} "
      f"ex2_log_sd={np.log(ex2).std(ddof=1):.6f} ex2_log_var={np.log(ex2).var(ddof=1):.8f} "
      f"(all seed dispersion from 2023-10-27 partial pick; always part identical across seeds)")

def dist_full(label,vals,exp_med=None,exp_below=None,exp_logmean=None):
    vals=np.array(vals,dtype=float); lv=np.log(vals)
    if exp_med is not None: assert abs(float(np.median(vals))-exp_med)<1e-4, (label,np.median(vals))
    if exp_below is not None: assert int((vals<1).sum())==exp_below, (label,int((vals<1).sum()))
    if exp_logmean is not None: assert abs(float(lv.mean())-exp_logmean)<1e-4, (label,lv.mean())
    distinct=sorted(Counter(np.round(vals,4)).items(),reverse=True)
    qs={q:float(np.percentile(vals,q)) for q in (0,10,25,50,75,90,100)}
    print(f"DIST {label} distinct_n={len(distinct)} distinct(term,n,share)="
          f"{[(t,c,round(c/30,4)) for t,c in distinct]} "
          f"p0={qs[0]:.4f} p10={qs[10]:.4f} p25={qs[25]:.4f} med={qs[50]:.4f} p75={qs[75]:.4f} p90={qs[90]:.4f} p100={qs[100]:.4f} "
          f"mean={vals.mean():.4f} sd={vals.std(ddof=1):.4f} iqr={qs[75]-qs[25]:.4f} range={qs[100]-qs[0]:.4f} "
          f"max_over_min={qs[100]/qs[0]:.4f} log_mean={lv.mean():+.6f} log_med={np.median(lv):+.6f} log_sd={lv.std(ddof=1):.6f} "
          f"exp_log_mean={math.exp(lv.mean()):.4f} below1={int((vals<1).sum())}/30 above1={int((vals>1).sum())}/30")
    # 距1.0缺口:最好/中位/最差种子还差多少(乘性uplift=1/term-1)
    for lab,v in [('best_max',qs[100]),('median',qs[50]),('worst_min',qs[0])]:
        print(f"DIST_GAP {label} {lab} term={v:.4f} gap_1minus={1-v:+.4f} log_gap={-math.log(v):+.6f} "
              f"uplift_needed_to_1={1/v-1:+.4f}")
    # 固定描述分档(非阈值扫描):终值与log缺口
    bands=[('term>=1.00',vals>=1.0),('0.95<=term<1.00',(vals>=0.95)&(vals<1.0)),
           ('0.90<=term<0.95',(vals>=0.90)&(vals<0.95)),('term<0.90',vals<0.90)]
    print(f"DIST_BANDS {label} "+" ".join(f"{nm}={int(m.sum())}/30({m.mean():.4f})" for nm,m in bands))
    lb=[('log_gap<=0',-lv<=0),('0<log_gap<=0.05',(-lv>0)&(-lv<=0.05)),
        ('0.05<log_gap<=0.10',(-lv>0.05)&(-lv<=0.10)),('log_gap>0.10',-lv>0.10)]
    print(f"DIST_LOGBANDS {label} "+" ".join(f"{nm}={int(m.sum())}/30({m.mean():.4f})" for nm,m in lb))
    # 分组构成:每组终值/穿越状态
    for sym in group_order:
        sds=seed_group[sym]
        assert float(np.std(vals[sds]))<1e-12
        cross=sum(1 for sd in sds if ex2[sd]>=1.0 and vals[sd]<1.0)
        stay_b=sum(1 for sd in sds if ex2[sd]<1.0 and vals[sd]<1.0)
        stay_a=sum(1 for sd in sds if vals[sd]>=1.0)
        print(f"DIST_GROUP {label} partial={sym} n={len(sds)} share={len(sds)/30:.4f} term={vals[sds[0]]:.4f} "
              f"log={math.log(vals[sds[0]]):+.6f} below1={int(sum(vals[sd]<1 for sd in sds))}/{len(sds)} "
              f"cross_ge1_to_lt1={cross} stay_below={stay_b} stay_above={stay_a} seeds={sds}")
    return vals

dist_full("EX2_BASE",ex2,exp_med=1.0206,exp_below=5,exp_logmean=0.009178)
del_vals={}
for n in targets:
    x=ev[n]; cond=math.log(1+x['f']*net[n])
    vals=terminal_excluding(trio_set|top2_set|{n})
    del_vals[n]=vals
    # 5462锚点:中位/30/30<1/log均值/穿越25
    exp_med=0.9561 if x['sym']=='sh600487' else 0.9664
    exp_lm=-0.056049 if x['sym']=='sh600487' else -0.045309
    assert np.max(np.abs(vals-ex2/(1+x['f']*net[n])))<1e-12
    assert int(sum(1 for sd in range(30) if ex2[sd]>=1.0 and vals[sd]<1.0))==25
    # 删恒定因子=>log sd/排序/组间log差不变
    assert abs(float(np.log(vals).std(ddof=1))-float(np.log(ex2).std(ddof=1)))<1e-12
    assert list(np.argsort(vals))==list(np.argsort(ex2))
    dist_full(f"DEL_ONE_{x['sym']}",vals,exp_med=exp_med,exp_below=30,exp_logmean=exp_lm)
    print(f"DEL_ONE_SHIFT {x['sym']} cond_log={cond:+.6f} factor={1+x['f']*net[n]:.4f} "
          f"log_shift_all_seeds={-cond:+.6f} log_sd_before={np.log(ex2).std(ddof=1):.6f} log_sd_after={np.log(vals).std(ddof=1):.6f} "
          f"rank_preserved=30/30 distinct_before={len(set(np.round(ex2,4)))} distinct_after={len(set(np.round(vals,4)))} "
          f"cross=25/30 stay_below=5/30 stay_above=0/30")
    for sd in range(30):
        print(f"DEL_ONE_SEED {x['sym']} seed={sd} partial={ev[partial_pick(sd)]['sym']} ex2={ex2[sd]:.4f} "
              f"without={vals[sd]:.4f} log_without={math.log(vals[sd]):+.6f} below1={int(vals[sd]<1)} "
              f"cross={int(ex2[sd]>=1.0 and vals[sd]<1.0)}")
    for c in (0.0025,0.005,0.01):
        v=terminal_excluding(trio_set|top2_set|{n},cost=c)
        dist_c=sorted(Counter(np.round(v,4)).items(),reverse=True)
        print(f"DEL_ONE_COSTDIST {x['sym']} cost={c:.2%} med={np.median(v):.4f} p10={np.percentile(v,10):.4f} "
              f"p90={np.percentile(v,90):.4f} mean={v.mean():.4f} min={v.min():.4f} max={v.max():.4f} "
              f"below1={int((v<1).sum())}/30 distinct={[(t,cnt) for t,cnt in dist_c]} log_mean={np.log(v).mean():+.6f}")

vals2=terminal_excluding(trio_set|top2_set|set(targets))
two_sum=float(logc_avg[targets].sum()); rest_wo=float(ex2_avglog-two_sum)
assert abs(two_sum-0.119715)<1e-4 and abs(rest_wo-(-0.110537))<1e-4
dist_full("DEL_BOTH",vals2,exp_med=0.9054,exp_below=30,exp_logmean=-0.110537)
print(f"DECOMP ex2_log_mean={ex2_avglog:+.6f} two_pos_sum={two_sum:+.6f} rest_without_two={rest_wo:+.6f} "
      f"exp_rest={math.exp(rest_wo):.4f} two_over_abs_rest={two_sum/abs(rest_wo):.4f}")
for c in (0.0025,0.005,0.01):
    v=terminal_excluding(trio_set|top2_set|set(targets),cost=c)
    print(f"DEL_BOTH_COST cost={c:.2%} med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} "
          f"below1={int((v<1).sum())}/30 distinct={sorted(Counter(np.round(v,4)).items(),reverse=True)} log_mean={np.log(v).mean():+.6f}")

# 两删一场景互比:逐种子log差恒定=cond差,排序/分组完全相同
a,b=targets
diff_log=np.log(del_vals[a])-np.log(del_vals[b])
print(f"DEL_ONE_COMPARE del_{ev[a]['sym']}_minus_del_{ev[b]['sym']} log_diff_mean={diff_log.mean():+.6f} "
      f"log_diff_sd={diff_log.std(ddof=1):.6f} min={diff_log.min():+.6f} max={diff_log.max():+.6f} "
      f"cond_diff={math.log(1+ev[a]['f']*net[a])-math.log(1+ev[b]['f']*net[b]):+.6f} "
      f"med_diff={np.median(del_vals[a])-np.median(del_vals[b]):+.4f} "
      f"both_below1={int(sum(1 for sd in range(30) if del_vals[a][sd]<1 and del_vals[b][sd]<1))}/30 "
      f"either_above1={int(sum(1 for sd in range(30) if del_vals[a][sd]>=1 or del_vals[b][sd]>=1))}/30")
# 组间log间距(删一前后不变)与种子计数集中度
gterms=[float(ex2[seed_group[sym][0]]) for sym in group_order]
print(f"GROUP_SPACING order={group_order} ex2_terms={[round(t,4) for t in gterms]} "
      f"log_gaps_top_mid={math.log(gterms[0]/gterms[1]):+.6f} mid_bottom={math.log(gterms[1]/gterms[2]):+.6f} "
      f"top_bottom={math.log(gterms[0]/gterms[2]):+.6f} seed_share_hhi={sum((len(seed_group[s])/30)**2 for s in group_order):.4f} "
      f"eff_groups={1/sum((len(seed_group[s])/30)**2 for s in group_order):.4f}")
print("ASSERT5467 anchors ex2_med=1.0206 del_sh600487_med=0.9561 del_sz002377_med=0.9664 del_both_med=0.9054 "
      "below1=30/30,30/30 cross=25/30,25/30 two_sum=+0.119715 OK (tol 1e-4)")


# ===== 5472: 三点分布来源构成(16/9/5 与 2023-10-27 三选一逐笔) =====
from math import factorial as _fact
cand_hist = Counter(len(v) for v in by.values())
multi_days = [(days[en], len(by[en]), [c['sym'] for c in by[en]]) for en in sorted(by) if len(by[en]) > 1]
# 每种子实际到达(未被占用阻断)的入场日与抽签序号:复刻 basket 的 rng 调用顺序
draw_info = []
for sd in range(30):
    rng = np.random.default_rng(sd); free = -1; seq = []
    for en in sorted(by):
        if en <= free: continue
        lst = by[en]; idx = int(rng.integers(len(lst))); tr = lst[idx]
        seq.append((days[en], len(lst), idx, tr['sym'])); free = tr['ex']
    assert [x[3] for x in seq] == [t['sym'] for t in runs[sd]['trades']]
    draw_info.append(seq)
ndraws = [len(x) for x in draw_info]
assert ndraws == [26]*30
d1027_no = [i+1 for seq in draw_info for i, x in enumerate(seq) if x[0] == '2023-10-27']
assert d1027_no == [12]*30
blocked_days = []
for en in sorted(by):
    reached = sum(1 for seq in draw_info if any(x[0] == days[en] for x in seq))
    if reached == 0: blocked_days.append((days[en], len(by[en]), [c['sym'] for c in by[en]]))
print(f"SRC_DAYS entry_days={len(by)} cand_hist={dict(sorted(cand_hist.items()))} multi_days={multi_days} "
      f"draws_per_seed_min={min(ndraws)} max={max(ndraws)} blocked_days={blocked_days} "
      f"draw_no_2023-10-27=all12/26 (11 prior reached days all single-candidate, rng still called)")
# 来源递减:原35 -> 删2024-02-06三笔 -> 再删top2(均always单候选) 只剩一个三选一日
for lab, subset in (('ORIG35', list(range(len(ev)))), ('REST32_del20240206trio', rest_ev), ('EX2_30_del_top2', rem)):
    sub = list(subset)
    print(f"SRC_REDUCTION {lab} events={len(sub)} always30={sum(incl[n]==30 for n in sub)} "
          f"partial={[(ev[n]['date'], ev[n]['sym'], int(incl[n])) for n in sub if 0<incl[n]<30]} "
          f"never={[(ev[n]['date'], ev[n]['sym']) for n in sub if incl[n]==0]}")
assert [len(by[ev[n]['en']]) for n in top2] == [1, 1] and [int(incl[n]) for n in top2] == [30, 30]
print(f"SRC_TOP2 top2={[(ev[n]['date'], ev[n]['sym']) for n in top2]} both single-candidate always30 "
      f"(deleting them shifts all seeds equally, cannot change point count)")
# 原篮子 3x3 组合矩阵:两个三选一日的交叉,1格为空 => 8个不同终值
orig_terms = np.round(base, 4)
print(f"SRC_ORIG_DISTINCT distinct_terms={len(set(orig_terms.tolist()))} "
      f"counts={sorted(Counter(orig_terms.tolist()).items(), reverse=True)}")
part_by = {ev[n]['sym']: n for n in partial}; trio_by = {ev[n]['sym']: n for n in trio}
empty_cells = 0
for ps in group_order:
    cells = []
    for ts in ['sh603033', 'sz000035', 'sz002168']:
        sds = [sd for sd in range(30) if part_by[ps] in seed_picked[sd] and trio_by[ts] in seed_picked[sd]]
        if not sds: empty_cells += 1
        cells.append(f"{ts}:n={len(sds)},seeds={sds},term={float(base[sds[0]]):.4f}" if sds else f"{ts}:n=0,EMPTY")
    print(f"SRC_MATRIX 2023-10-27={ps} x 2024-02-06 | " + " | ".join(cells))
assert empty_cells == 1 and len(set(orig_terms.tolist())) == 8
# never 5笔的阻断者(占用):入场时仍在持仓的前笔
for n in sorted(never, key=lambda m: (ev[m]['date'], ev[m]['sym'])):
    x = ev[n]
    blockers = [(ev[m]['date'], ev[m]['sym'], days[ev[m]['ex']], int(incl[m]))
                for m in range(len(ev)) if ev[m]['en'] < x['en'] and ev[m]['ex'] >= x['en']]
    print(f"SRC_NEVER_BLOCK {x['date']} {x['sym']} net@0.5%={net[n]:+.6f} blockers(date,sym,exit,incl)={blockers}")
# 2023-10-27 逐笔构成:候选序/抽中种子/价格/整手仓位/路径/整手拖累
en1027 = [en for en in by if days[en] == '2023-10-27'][0]
cand1027 = by[en1027]
assert [c['sym'] for c in cand1027] == ['sh603081', 'sz000685', 'sz002973']
prev_tr = [x for x in ev if x['date'] == '2023-10-20'][0]
next_day = min(days[en] for en in by if en > en1027)
print(f"SRC_OCCUPANCY prev={prev_tr['date']}:{prev_tr['sym']} exit={days[prev_tr['ex']]} incl={int(incl[evkey[(prev_tr['en'],prev_tr['i'])]] )}/30 "
      f"entry=2023-10-27 all_cand_exit={[days[c['ex']] for c in cand1027]} next_entry_day={next_day} "
      f"(choice cannot affect occupancy: same exit, next entry after exit)")
Cclose = g['C']
counts1027 = {}
for idx, c in enumerate(cand1027):
    n = evkey[(c['en'], c['i'])]; o = float(O[c['en'], c['i']]); sh = int(CAP//(o*100))*100
    cond = math.log(1 + c['f']*net[n]); counts1027[c['sym']] = int(incl[n])
    path = [(days[k], round(float(Cclose[k, c['i']])/o - 1, 6)) for k in range(c['en'], c['ex']+1)]
    print(f"SRC_CAND idx={idx} sym={c['sym']} seeds={seed_group[c['sym']]} n_seeds={int(incl[n])} share={incl[n]/30:.4f} "
          f"expected_uniform=10.0 z_vs_uniform={(incl[n]-10)/math.sqrt(30/3*2/3):+.4f} "
          f"entry_open={o:.2f} prev_close={float(Cf[c['en']-1, c['i']]):.2f} open_gap={o/float(Cf[c['en']-1, c['i']])-1:+.6f} "
          f"exit={days[c['ex']]} exit_close={float(Cclose[c['ex'], c['i']]):.2f} hold_td_incl={c['ex']-c['en']+1} "
          f"shares={sh} f={c['f']:.4f} cash_frac={1-c['f']:.4f} gross_r={c['r']:+.6f} net@0.5%={net[n]:+.6f} "
          f"factor={1+c['f']*net[n]:.4f} cond_log={cond:+.6f} avg_log={logc_avg[n]:+.6f} "
          f"f_times_net={c['f']*net[n]:+.6f} log_corr={cond-c['f']*net[n]:+.6f} "
          f"full_f_log={math.log(1+net[n]):+.6f} lot_effect_log={cond-math.log(1+net[n]):+.6f} path_close_ret_vs_open={path}")
assert counts1027 == {'sh603081': 5, 'sz000685': 9, 'sz002973': 16}
# 共同笔分解与三点恒等式:point_log = common22 + cond_log,组内方差0
al = np.array([seed_log[0, n] for n in always])
print(f"SRC_COMMON always_n={len(always)} pos_n={int((al>0).sum())} pos_log_sum={al[al>0].sum():+.6f} "
      f"neg_n={int((al<0).sum())} neg_log_sum={al[al<0].sum():+.6f} common_log={al.sum():+.6f} common_exp={math.exp(al.sum()):.4f} "
      f"within_group_log_sd=0.000000 (asserted) between_share_of_seed_log_var=1.0000")
cum_share = 0.0
for sym in sorted(group_order, key=lambda s_: float(ex2[seed_group[s_][0]])):
    sds = seed_group[sym]; n = part_by[sym]; cond = math.log(1 + ev[n]['f']*net[n])
    assert abs(math.log(float(ex2[sds[0]])) - (common_log_val + cond)) < 1e-12
    cum_share += len(sds)/30
    print(f"SRC_POINT sym={sym} n_seeds={len(sds)} share={len(sds)/30:.4f} cum_share_asc={cum_share:.4f} "
          f"common_log={common_log_val:+.6f} cond_log={cond:+.6f} point_log={math.log(float(ex2[sds[0]])):+.6f} "
          f"term={float(ex2[sds[0]]):.4f} below1={int(sum(ex2[sd]<1 for sd in sds))}/{len(sds)}")
print("SRC_MEDIAN cum_share bottom+mid=14/30=0.4667<0.5, top group crosses median => median=max=1.0206 (not a central seed)")
# 16/9/5 偏离均匀:描述性(种子0-29为冻结确定性抽签,非策略推断)
obs = np.array([counts1027[s_] for s_ in group_order], dtype=float)
chi2 = float(((obs-10)**2/10).sum()); sd_count = math.sqrt(30/3*2/3)
p_chi = p_max = 0.0
for a in range(31):
    for b in range(31-a):
        cc = 30-a-b
        prob = _fact(30)/(_fact(a)*_fact(b)*_fact(cc))*(1/3)**30
        if float(((np.array([a,b,cc])-10)**2/10).sum()) >= chi2-1e-12: p_chi += prob
        if max(a, b, cc) >= 16: p_max += prob
print(f"SRC_UNIFORM counts_top_mid_bottom={[int(x) for x in obs]} expected_each=10.0 sd_count={sd_count:.4f} "
      f"z={[round(float((x-10)/sd_count),4) for x in obs]} chi2={chi2:.4f} df=2 exact_multinomial_p_chi2_ge={p_chi:.4f} "
      f"exact_p_max_ge16={p_max:.4f} (descriptive only; seeds 0-29 frozen deterministic draws)")
assert abs(chi2-6.2) < 1e-9 and abs(p_chi-0.0478) < 1e-3
# 等权 10/10/10 对照(机械重加权同一三点,非新种子/非新策略)
conds = {sym: math.log(1 + ev[part_by[sym]]['f']*net[part_by[sym]]) for sym in group_order}
eq_logmean = common_log_val + float(np.mean(list(conds.values())))
eq_terms = sorted(math.exp(common_log_val + c) for c in conds.values())
print(f"SRC_EQUAL10 log_mean={eq_logmean:+.6f} exp_log_mean={math.exp(eq_logmean):.4f} terms_asc={[round(x,4) for x in eq_terms]} "
      f"median={eq_terms[1]:.4f} below1=10/30 actual_log_mean={ex2_avglog:+.6f} actual_minus_equal_log={ex2_avglog-eq_logmean:+.6f} "
      f"actual_median={float(np.median(ex2)):.4f} actual_below1=5/30 (16-overweight on top point lifts median to max and halves below count vs equal weights)")
assert abs(eq_logmean-0.001655) < 1e-4 and abs((ex2_avglog-eq_logmean)-0.007523) < 1e-4
wts = np.array([len(seed_group[s_])/30 for s_ in group_order])
pt_logs = np.array([common_log_val + conds[s_] for s_ in group_order])
print(f"SRC_VAR weighted_pop_log_var={float(wts@((pt_logs-(wts@pt_logs))**2)):.8f} seed_sample_log_var={float(np.log(ex2).var(ddof=1)):.8f} "
      f"seed_log_sd={float(np.log(ex2).std(ddof=1)):.6f} equal10_pop_log_var={float(np.var(pt_logs)):.8f} equal10_pop_log_sd={float(np.std(pt_logs)):.6f}")
print("ASSERT5472 anchors counts=16/9/5 terms=1.0206/1.0067/0.9782 common_log=+0.012712 chi2=6.2000 "
      "equal10_log_mean=+0.001655 actual_minus_equal=+0.007523 orig_distinct=8 empty_cell=1 OK (tol 1e-4)")

# ===== 5477: 共同22笔(always30)log+0.012712 年份/逐笔构成 =====
# 5472锚点:共同log/正负笔数与合计/三点/等权对照已在上方断言;此处再锁共同log数值
assert len(always) == 22 and abs(common_log_val - 0.012712) < 1e-4
assert all(int(incl[n]) == 30 for n in always)
com = sorted(always, key=lambda n: (ev[n]['date'], ev[n]['sym']))
clog = {n: math.log(1 + ev[n]['f']*net[n]) for n in com}
assert all(abs(clog[n] - float(logc_avg[n])) < 1e-12 for n in com)  # incl=30 => cond=avg
assert abs(sum(clog.values()) - common_log_val) < 1e-12
pos22 = [n for n in com if clog[n] > 0]; neg22 = [n for n in com if clog[n] < 0]
pos22_sum = sum(clog[n] for n in pos22); neg22_sum = sum(clog[n] for n in neg22)
assert len(pos22) == 12 and len(neg22) == 10
assert abs(pos22_sum - 0.377942) < 1e-4 and abs(neg22_sum - (-0.365230)) < 1e-4
print(f"COM22_HEAD n=22 pos_n={len(pos22)} pos_log_sum={pos22_sum:+.6f} neg_n={len(neg22)} "
      f"neg_log_sum={neg22_sum:+.6f} net_common_log={common_log_val:+.6f} common_exp={math.exp(common_log_val):.4f} "
      f"net_over_pos_sum={common_log_val/pos22_sum:+.4f} net_over_abs_neg_sum={common_log_val/abs(neg22_sum):+.4f} "
      f"gross_abs_log_sum={pos22_sum+abs(neg22_sum):.6f} net_over_gross_abs={common_log_val/(pos22_sum+abs(neg22_sum)):+.4f} "
      f"mean_log_per_trade={common_log_val/22:+.6f} median_log_per_trade={float(np.median([clog[n] for n in com])):+.6f} "
      f"win_rate={len(pos22)/22:.4f} avg_pos_log={pos22_sum/len(pos22):+.6f} avg_neg_log={neg22_sum/len(neg22):+.6f}")
# 逐笔(时间序)+累计路径
cum22 = 0.0; cum_path = []
for k, n in enumerate(com, 1):
    x = ev[n]; cum22 += clog[n]; cum_path.append((x['date'], cum22))
    print(f"COM22_TRADE {k:02d} {x['date']} {x['sym']} yr={int(yr[n])} exit={days[x['ex']]} "
          f"gross_r={r[n]:+.6f} net@0.5%={net[n]:+.6f} f={x['f']:.4f} factor={1+x['f']*net[n]:.4f} "
          f"cond_log={clog[n]:+.6f} cum_log={cum22:+.6f} cum_exp={math.exp(cum22):.4f} "
          f"share_of_pos_sum={clog[n]/pos22_sum:+.4f}" if clog[n] > 0 else
          f"COM22_TRADE {k:02d} {x['date']} {x['sym']} yr={int(yr[n])} exit={days[x['ex']]} "
          f"gross_r={r[n]:+.6f} net@0.5%={net[n]:+.6f} f={x['f']:.4f} factor={1+x['f']*net[n]:.4f} "
          f"cond_log={clog[n]:+.6f} cum_log={cum22:+.6f} cum_exp={math.exp(cum22):.4f} "
          f"share_of_abs_neg_sum={clog[n]/abs(neg22_sum):+.4f}")
assert abs(cum22 - common_log_val) < 1e-12
cvals = [v for _, v in cum_path]
imax = int(np.argmax(cvals)); imin = int(np.argmin(cvals))
sign_flips = sum(1 for a, b in zip(cvals, cvals[1:]) if (a > 0) != (b > 0))
print(f"COM22_PATH cum_max={cvals[imax]:+.6f} at={cum_path[imax][0]}(#{imax+1}) cum_min={cvals[imin]:+.6f} "
      f"at={cum_path[imin][0]}(#{imin+1}) final={cvals[-1]:+.6f} cum_positive_steps={sum(v>0 for v in cvals)}/22 "
      f"cum_sign_flips={sign_flips} max_drawdown_from_cum_peak_log="
      f"{max(cvals[i]-min(cvals[i:]) for i in range(22)):.6f}")
# 年份构成(共同22笔口径;与EX2_YEAR差=2023 partial三笔avg_log合计-0.003534,never恒0)
cum_y = 0.0
for y in sorted(set(int(yr[n]) for n in com)):
    ys = [n for n in com if int(yr[n]) == y]
    ylog = sum(clog[n] for n in ys); cum_y += ylog
    ypos = sum(clog[n] for n in ys if clog[n] > 0); yneg = sum(clog[n] for n in ys if clog[n] < 0)
    print(f"COM22_YEAR {y} n={len(ys)} pos_n={sum(clog[n]>0 for n in ys)} neg_n={sum(clog[n]<0 for n in ys)} "
          f"log={ylog:+.6f} exp={math.exp(ylog):.4f} pos_sum={ypos:+.6f} neg_sum={yneg:+.6f} "
          f"share_of_pos_total={ypos/pos22_sum:+.4f} share_of_abs_neg_total={abs(yneg)/abs(neg22_sum):.4f} "
          f"cum_log={cum_y:+.6f} cum_exp={math.exp(cum_y):.4f} trades={[ev[n]['date']+':'+ev[n]['sym'] for n in ys]}")
assert abs(cum_y - common_log_val) < 1e-12
for nm, cond_ in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
    ss = [n for n in com if cond_(int(yr[n]))]
    slog = sum(clog[n] for n in ss)
    print(f"COM22_SEG {nm} n={len(ss)} pos_n={sum(clog[n]>0 for n in ss)} log={slog:+.6f} exp={math.exp(slog):.4f} "
          f"pos_sum={sum(clog[n] for n in ss if clog[n]>0):+.6f} neg_sum={sum(clog[n] for n in ss if clog[n]<0):+.6f}")
# 集中度:正笔top-k/负笔bottom-k(机械描述,非删笔规则)
ranked = sorted(com, key=lambda n: -clog[n])
for k in (1, 2, 3, 5):
    topk = ranked[:k]; botk = ranked[-k:]
    print(f"COM22_CONC k={k} top{k}_log_sum={sum(clog[n] for n in topk):+.6f} "
          f"share_of_pos_sum={sum(clog[n] for n in topk)/pos22_sum:.4f} "
          f"common_minus_top{k}={common_log_val-sum(clog[n] for n in topk):+.6f} "
          f"bottom{k}_log_sum={sum(clog[n] for n in botk):+.6f} "
          f"share_of_abs_neg_sum={abs(sum(clog[n] for n in botk))/abs(neg22_sum):.4f} "
          f"common_minus_bottom{k}={common_log_val-sum(clog[n] for n in botk):+.6f}")
print(f"COM22_RANK_TOP5 {[(ev[n]['date'], ev[n]['sym'], round(clog[n],6)) for n in ranked[:5]]}")
print(f"COM22_RANK_BOTTOM5 {[(ev[n]['date'], ev[n]['sym'], round(clog[n],6)) for n in ranked[-5:]][::-1]}")
hhi_pos22 = sum((clog[n]/pos22_sum)**2 for n in pos22)
hhi_neg22 = sum((clog[n]/abs(neg22_sum))**2 for n in neg22)
print(f"COM22_HHI pos_hhi={hhi_pos22:.4f} pos_eff_n={1/hhi_pos22:.4f} neg_hhi={hhi_neg22:.4f} neg_eff_n={1/hhi_neg22:.4f}")
# 毛/成本/整手分解:cond=log(1+f*(r-0.005));毛log=log(1+f*r);成本拖累=cond-毛;整手效应=cond-log(1+net)
gross_log22 = sum(math.log(1 + ev[n]['f']*r[n]) for n in com)
full_log22 = sum(math.log(1 + net[n]) for n in com)
lin22 = sum(ev[n]['f']*net[n] for n in com)
print(f"COM22_DECOMP gross_log_f={gross_log22:+.6f} cost_drag_log={common_log_val-gross_log22:+.6f} "
      f"(22笔x0.5%往返,经f与log折算) full_f1_log={full_log22:+.6f} lot_effect_log={common_log_val-full_log22:+.6f} "
      f"linear_f_net_sum={lin22:+.6f} log_correction={common_log_val-lin22:+.6f} "
      f"mean_f={float(np.mean([ev[n]['f'] for n in com])):.4f} min_f={min(ev[n]['f'] for n in com):.4f} "
      f"max_f={max(ev[n]['f'] for n in com):.4f} net_sum={float(net[com].sum()):+.6f} gross_r_sum={float(r[com].sum()):+.6f}")
# 与余篮子log均值的桥:共同22 + partial avg = ex2 log均值;共同占三点位置
print(f"COM22_BRIDGE common22={common_log_val:+.6f} partial_avg_log_sum={float(logc_avg[partial].sum()):+.6f} "
      f"ex2_log_mean={ex2_avglog:+.6f} common_minus_ex2_mean={common_log_val-ex2_avglog:+.6f} "
      f"point_logs={[round(common_log_val+math.log(1+ev[n]['f']*net[n]),6) for n in sorted(partial, key=lambda m:-clog.get(m, math.log(1+ev[m]['f']*net[m])))]} "
      f"(共同笔为三点共同平移项,种子间差异与共同构成无关)")
print("ASSERT5477 anchors common22_log=+0.012712 pos12=+0.377942 neg10=-0.365230 "
      "cond_eq_avg_log(incl30) year_sum_eq_common cum_final_eq_common OK (tol 1e-4)")


# ===== 5482: 共同22笔累计log谷值-0.152705前后路径构成(续5477) =====
# 口径:com为5477共同22笔时间序,clog=cond_log=avg_log,cum_path为逐笔累计log。
# 本项只分解既有路径,不删笔、不立过滤、不扫阈值、不改冻结。
logs22=[clog[n] for n in com]
cum22v=[v for _,v in cum_path]
dates22=[ev[n]['date'] for n in com]
syms22=[ev[n]['sym'] for n in com]
exits22=[days[ev[n]['ex']] for n in com]
assert len(com)==22 and abs(sum(logs22)-common_log_val)<1e-12
ipeak=int(np.argmax(cum22v)); itrough=int(np.argmin(cum22v))
peak=cum22v[ipeak]; trough=cum22v[itrough]; final=cum22v[-1]
assert (ipeak,itrough)==(1,12)
assert abs(peak-0.100344)<1e-4 and abs(trough-(-0.152705))<1e-4 and abs(final-0.012712)<1e-4
assert dates22[ipeak]=='2022-05-06' and dates22[itrough]=='2024-07-31'
dd_peak_trough=peak-trough
repair=trough and (final-trough)
print(f"VALLEY_HEAD peak_step={ipeak+1} peak_date={dates22[ipeak]} peak_sym={syms22[ipeak]} peak_exit={exits22[ipeak]} peak_log={peak:+.6f} peak_exp={math.exp(peak):.4f} "
      f"trough_step={itrough+1} trough_date={dates22[itrough]} trough_sym={syms22[itrough]} trough_exit={exits22[itrough]} trough_log={trough:+.6f} trough_exp={math.exp(trough):.4f} "
      f"final_step=22 final_date={dates22[-1]} final_sym={syms22[-1]} final_log={final:+.6f} final_exp={math.exp(final):.4f} "
      f"peak_to_trough_log_drop={dd_peak_trough:.6f} trough_over_peak={math.exp(trough-peak):.4f} trough_vs_peak_pct={math.exp(trough-peak)-1:+.4f} "
      f"repair_log_trough_to_final={repair:+.6f} final_over_trough={math.exp(final-trough):.4f} final_vs_trough_pct={math.exp(final-trough)-1:+.4f} "
      f"final_minus_peak_log={final-peak:+.6f} final_over_peak={math.exp(final-peak):.4f} final_vs_peak_pct={math.exp(final-peak)-1:+.4f} "
      f"repair_over_peak_trough_drop={repair/dd_peak_trough:.4f} repair_over_trough_deficit_to_zero={repair/abs(trough):.4f} "
      f"shortfall_to_peak_log={peak-final:.6f} shortfall_over_drop={(peak-final)/dd_peak_trough:.4f}")

def seg_stats(label, idxs, base_log):
    """idxs为0-based笔序;base_log为段前累计log。打印逐笔与段汇总。"""
    seg=[logs22[i] for i in idxs]
    pos=sum(x for x in seg if x>0); neg=sum(x for x in seg if x<0); tot=sum(seg)
    print(f"SEG5482 {label} steps={idxs[0]+1}-{idxs[-1]+1} n={len(idxs)} dates={dates22[idxs[0]]}~{dates22[idxs[-1]]} "
          f"pos_n={sum(x>0 for x in seg)} neg_n={sum(x<0 for x in seg)} pos_sum={pos:+.6f} neg_sum={neg:+.6f} "
          f"net_log={tot:+.6f} exp_net={math.exp(tot):.4f} base_log={base_log:+.6f} end_log={base_log+tot:+.6f} "
          f"end_exp={math.exp(base_log+tot):.4f} gross_abs={pos+abs(neg):.6f} "
          f"net_over_gross_abs={tot/(pos+abs(neg)):+.4f}" if pos+abs(neg)>0 else f"SEG5482 {label} empty")
    run=base_log
    for i in idxs:
        run+=logs22[i]
        share_net = logs22[i]/tot if tot!=0 else float('nan')
        print(f"SEG5482_TRADE {label} step={i+1:02d} {dates22[i]} {syms22[i]} exit={exits22[i]} "
              f"cond_log={logs22[i]:+.6f} cum_log={run:+.6f} cum_exp={math.exp(run):.4f} "
              f"share_of_seg_net={share_net:+.4f} share_of_seg_pos={logs22[i]/pos:+.4f}" if logs22[i]>0 and pos>0 else
              f"SEG5482_TRADE {label} step={i+1:02d} {dates22[i]} {syms22[i]} exit={exits22[i]} "
              f"cond_log={logs22[i]:+.6f} cum_log={run:+.6f} cum_exp={math.exp(run):.4f} "
              f"share_of_seg_net={share_net:+.4f} share_of_seg_abs_neg={logs22[i]/abs(neg):+.4f}" if logs22[i]<0 and neg<0 else
              f"SEG5482_TRADE {label} step={i+1:02d} {dates22[i]} {syms22[i]} cond_log={logs22[i]:+.6f} cum_log={run:+.6f}")
    return dict(pos=pos,neg=neg,tot=tot,n=len(idxs))

# 三大段:起点->峰 / 峰->谷(最大回撤段) / 谷->终点
s_rise=seg_stats("START_TO_PEAK", list(range(0,ipeak+1)), 0.0)
s_dd=seg_stats("PEAK_TO_TROUGH", list(range(ipeak+1,itrough+1)), peak)
s_rep=seg_stats("TROUGH_TO_FINAL", list(range(itrough+1,22)), trough)
assert abs(s_rise['tot']-peak)<1e-12 and abs(s_dd['tot']+(peak-trough))<1e-12 and abs(s_rep['tot']-repair)<1e-12
# 谷前全程(起点->谷)与谷后
s_pre=seg_stats("START_TO_TROUGH", list(range(0,itrough+1)), 0.0)
print(f"VALLEY_PREPOST pre_trough_steps=1-{itrough+1} pre_net={s_pre['tot']:+.6f} pre_pos={s_pre['pos']:+.6f} pre_neg={s_pre['neg']:+.6f} "
      f"post_trough_steps={itrough+2}-22 post_net={s_rep['tot']:+.6f} post_pos={s_rep['pos']:+.6f} post_neg={s_rep['neg']:+.6f} "
      f"pre_plus_post={s_pre['tot']+s_rep['tot']:+.6f} final={final:+.6f}")

# 最大回撤段内部:负笔贡献排名/正笔抵销/分年/末端两笔
dd_idxs=list(range(ipeak+1,itrough+1))
dd_ranked=sorted(dd_idxs, key=lambda i: logs22[i])
for k in (1,2,3,5):
    bot=dd_ranked[:k]
    print(f"DD_CONC bottom{k} log_sum={sum(logs22[i] for i in bot):+.6f} share_of_abs_dd_neg={abs(sum(logs22[i] for i in bot))/abs(s_dd['neg']):.4f} "
          f"share_of_net_drop={abs(sum(logs22[i] for i in bot))/dd_peak_trough:.4f} "
          f"trades={[(i+1,dates22[i],syms22[i],round(logs22[i],6)) for i in bot]}")
dd_pos=[i for i in dd_idxs if logs22[i]>0]
print(f"DD_OFFSET pos_n={len(dd_pos)} pos_sum={s_dd['pos']:+.6f} offset_over_abs_neg={s_dd['pos']/abs(s_dd['neg']):.4f} "
      f"pos_trades={[(i+1,dates22[i],syms22[i],round(logs22[i],6)) for i in dd_pos]} "
      f"neg_n={sum(logs22[i]<0 for i in dd_idxs)} neg_sum={s_dd['neg']:+.6f} net_drop={dd_peak_trough:.6f}")
for y in sorted(set(int(dates22[i][:4]) for i in dd_idxs)):
    ys=[i for i in dd_idxs if int(dates22[i][:4])==y]
    print(f"DD_YEAR {y} steps={[i+1 for i in ys]} n={len(ys)} log={sum(logs22[i] for i in ys):+.6f} "
          f"share_of_net_drop={-sum(logs22[i] for i in ys)/dd_peak_trough:+.4f} "
          f"pos_sum={sum(logs22[i] for i in ys if logs22[i]>0):+.6f} neg_sum={sum(logs22[i] for i in ys if logs22[i]<0):+.6f}")
# 谷前最后两笔与谷值笔本身
for lab,idxs in [('LAST2_BEFORE_TROUGH_INCL_TROUGH',[itrough-1,itrough]),('TROUGH_TRADE_ONLY',[itrough]),
                 ('PEAK_TO_STEP11',list(range(ipeak+1,11))),('STEP12_TO_TROUGH',[11,12])]:
    tot=sum(logs22[i] for i in idxs)
    print(f"DD_TAIL {lab} steps={[i+1 for i in idxs]} log={tot:+.6f} share_of_net_drop={-tot/dd_peak_trough:+.4f} "
          f"cum_before={cum22v[idxs[0]-1] if idxs[0]>0 else 0.0:+.6f} cum_after={cum22v[idxs[-1]]:+.6f} "
          f"trades={[(i+1,dates22[i],syms22[i],round(logs22[i],6)) for i in idxs]}")

# 谷后修复内部:正笔排名/负笔回吐/分阶段/分年
rep_idxs=list(range(itrough+1,22))
rep_ranked=sorted(rep_idxs, key=lambda i: -logs22[i])
for k in (1,2,3,5):
    top=rep_ranked[:k]
    print(f"REPAIR_CONC top{k} log_sum={sum(logs22[i] for i in top):+.6f} share_of_repair_pos={sum(logs22[i] for i in top)/s_rep['pos']:.4f} "
          f"share_of_net_repair={sum(logs22[i] for i in top)/repair:.4f} "
          f"trades={[(i+1,dates22[i],syms22[i],round(logs22[i],6)) for i in top]}")
rep_neg=[i for i in rep_idxs if logs22[i]<0]
print(f"REPAIR_OFFSET neg_n={len(rep_neg)} neg_sum={s_rep['neg']:+.6f} giveback_over_pos={abs(s_rep['neg'])/s_rep['pos']:.4f} "
      f"neg_trades={[(i+1,dates22[i],syms22[i],round(logs22[i],6)) for i in rep_neg]} "
      f"pos_n={sum(logs22[i]>0 for i in rep_idxs)} pos_sum={s_rep['pos']:+.6f} net_repair={repair:+.6f}")
for y in sorted(set(int(dates22[i][:4]) for i in rep_idxs)):
    ys=[i for i in rep_idxs if int(dates22[i][:4])==y]
    print(f"REPAIR_YEAR {y} steps={[i+1 for i in ys]} n={len(ys)} log={sum(logs22[i] for i in ys):+.6f} "
          f"share_of_net_repair={sum(logs22[i] for i in ys)/repair:+.4f} "
          f"pos_sum={sum(logs22[i] for i in ys if logs22[i]>0):+.6f} neg_sum={sum(logs22[i] for i in ys if logs22[i]<0):+.6f} "
          f"cum_after_year={cum22v[ys[-1]]:+.6f}")
# 谷后阶段:即时反弹+回吐 / 2025三笔 / 2026四笔;谷后局部峰与末笔回吐
for lab,idxs in [('IMMEDIATE_STEP14',[13]),('STEP14_15',[13,14]),('STEP16_18_2025',[15,16,17]),
                 ('STEP19_22_2026',[18,19,20,21]),('STEP16_19_POS_STREAK',[15,16,17,18]),
                 ('STEP20_22',[19,20,21]),('FINAL_TRADE_ONLY',[21])]:
    tot=sum(logs22[i] for i in idxs); phase_base=cum22v[idxs[0]-1]
    print(f"REPAIR_PHASE {lab} steps={[i+1 for i in idxs]} log={tot:+.6f} share_of_net_repair={tot/repair:+.4f} "
          f"cum_before={phase_base:+.6f} cum_after={cum22v[idxs[-1]]:+.6f} "
          f"repair_ratio_at_end={(cum22v[idxs[-1]]-trough)/dd_peak_trough:.4f} "
          f"trades={[(i+1,dates22[i],syms22[i],round(logs22[i],6)) for i in idxs]}")
ipostmax=itrough+1+int(np.argmax(cum22v[itrough+1:]))
print(f"REPAIR_LOCAL_PEAK step={ipostmax+1} date={dates22[ipostmax]} sym={syms22[ipostmax]} cum_log={cum22v[ipostmax]:+.6f} "
      f"cum_exp={math.exp(cum22v[ipostmax]):.4f} repair_at_local_peak={cum22v[ipostmax]-trough:+.6f} "
      f"repair_ratio_at_local_peak={(cum22v[ipostmax]-trough)/dd_peak_trough:.4f} "
      f"final_giveback_from_local_peak={final-cum22v[ipostmax]:+.6f} "
      f"local_peak_minus_peak={cum22v[ipostmax]-peak:+.6f} recovers_prior_peak={int(cum22v[ipostmax]>=peak)}")
# 修复里程碑:首次回到0/回到峰值(步序口径);水下步数与日历跨度(入场日口径,描述性)
first_pos_after_trough=next((i for i in rep_idxs if cum22v[i]>0), None)
first_peak_after_trough=next((i for i in rep_idxs if cum22v[i]>=peak), None)
under=[i for i,v in enumerate(cum22v) if v<0]
d=lambda i: dt.date.fromisoformat(dates22[i])
print(f"VALLEY_MILESTONE first_positive_after_trough_step={first_pos_after_trough+1 if first_pos_after_trough is not None else None} "
      f"date={dates22[first_pos_after_trough] if first_pos_after_trough is not None else None} "
      f"sym={syms22[first_pos_after_trough] if first_pos_after_trough is not None else None} "
      f"cum_log={cum22v[first_pos_after_trough]:+.6f} steps_from_trough={first_pos_after_trough-itrough} "
      f"calendar_days_trough_entry_to_recovery_entry={(d(first_pos_after_trough)-d(itrough)).days} "
      f"recovers_peak_by_final={int(first_peak_after_trough is not None)} "
      f"underwater_steps={len(under)}/22 underwater_step_range={under[0]+1}-{under[-1]+1} "
      f"underwater_entry_dates={dates22[under[0]]}~{dates22[under[-1]]} "
      f"positive_steps={sum(v>0 for v in cum22v)}/22 "
      f"calendar_days_peak_to_trough_entry={(d(itrough)-d(ipeak)).days} "
      f"calendar_days_trough_to_final_entry={(d(21)-d(itrough)).days} "
      f"calendar_days_peak_to_final_entry={(d(21)-d(ipeak)).days} "
      f"trades_peak_to_trough={itrough-ipeak} trades_trough_to_final={21-itrough} "
      f"avg_log_per_trade_dd={s_dd['tot']/s_dd['n']:+.6f} avg_log_per_trade_repair={s_rep['tot']/s_rep['n']:+.6f}")
# 连续同号段(全路径,机械描述)
runs22=[]; st=0
for i in range(1,23):
    if i==22 or (logs22[i]>0)!=(logs22[st]>0):
        runs22.append((st,i-1)); st=i
for a,b in runs22:
    print(f"STREAK steps={a+1}-{b+1} sign={'pos' if logs22[a]>0 else 'neg'} n={b-a+1} log={sum(logs22[a:b+1]):+.6f} "
          f"dates={dates22[a]}~{dates22[b]} cum_after={cum22v[b]:+.6f}")
# 各步距峰值回撤(log)与修复进度,供逐笔核对
for i in range(22):
    print(f"PATH5482 step={i+1:02d} {dates22[i]} {syms22[i]} cond_log={logs22[i]:+.6f} cum_log={cum22v[i]:+.6f} "
          f"cum_exp={math.exp(cum22v[i]):.4f} drawdown_from_running_peak_log={cum22v[i]-max(cum22v[:i+1]):+.6f} "
          f"phase={'rise_to_peak' if i<=ipeak else 'peak_to_trough' if i<=itrough else 'trough_to_final'}")
print("ASSERT5482 anchors peak=+0.100344@step2/2022-05-06 trough=-0.152705@step13/2024-07-31 "
      "final=+0.012712 peak_trough_drop=0.253049 repair=+0.165417 segment_sums_close OK (tol 1e-4)")


# ===== 5487: 谷后修复最大三正笔构成与余笔抵消(续5482) =====
# 口径:谷后=第14-22笔(rep_idxs);最大三正笔=谷后cond_log降序前三(rep_ranked[:3]);
# 余笔=谷后其余6笔。只做机械分解/算术对照,不删笔重跑占用、不立过滤、不改冻结。
assert abs(trough-(-0.152705))<1e-4 and itrough==12 and dates22[itrough]=='2024-07-31'
assert abs(repair-0.165417)<1e-4 and abs(s_rep['tot']-repair)<1e-12
top3=rep_ranked[:3]; rest=[i for i in rep_idxs if i not in set(top3)]
top3_sum=sum(logs22[i] for i in top3); rest_sum=sum(logs22[i] for i in rest)
rest_pos=[i for i in rest if logs22[i]>0]; rest_neg=[i for i in rest if logs22[i]<0]
rest_pos_sum=sum(logs22[i] for i in rest_pos); rest_neg_sum=sum(logs22[i] for i in rest_neg)
assert [(i+1,dates22[i],syms22[i]) for i in top3]==[(14,'2024-08-16','sh603398'),(21,'2026-11-05','sh600487'),(19,'2026-04-24','sz002377')]
assert abs(top3_sum-0.196377)<1e-4 and abs(top3_sum/repair-1.1872)<1e-4
assert abs(top3_sum+rest_sum-repair)<1e-12 and abs(rest_pos_sum+rest_neg_sum-rest_sum)<1e-12
print(f"TOP3_HEAD trough_step={itrough+1} trough_date={dates22[itrough]} trough_sym={syms22[itrough]} trough_log={trough:+.6f} "
      f"post_steps=14-22 post_n={len(rep_idxs)} post_pos_n={sum(logs22[i]>0 for i in rep_idxs)} post_neg_n={sum(logs22[i]<0 for i in rep_idxs)} "
      f"net_repair={repair:+.6f} post_pos_sum={s_rep['pos']:+.6f} post_neg_sum={s_rep['neg']:+.6f} "
      f"top3_sum={top3_sum:+.6f} top3_share_net_repair={top3_sum/repair:.4f} top3_share_post_pos={top3_sum/s_rep['pos']:.4f} "
      f"rest_n={len(rest)} rest_sum={rest_sum:+.6f} rest_share_net_repair={rest_sum/repair:+.4f} "
      f"top3_plus_rest={top3_sum+rest_sum:+.6f} excess_over_net_repair={top3_sum-repair:+.6f} "
      f"excess_share_net={(top3_sum-repair)/repair:.4f}")
cum_top3=0.0
for rank,i in enumerate(top3,1):
    cum_top3+=logs22[i]; n=com[i]; x=ev[n]
    print(f"TOP3_TRADE rank={rank} step={i+1} {dates22[i]} {syms22[i]} exit={exits22[i]} yr={int(yr[n])} "
          f"gross_r={r[n]:+.6f} net@0.5%={net[n]:+.6f} f={x['f']:.4f} factor={1+x['f']*net[n]:.4f} "
          f"cond_log={logs22[i]:+.6f} share_net_repair={logs22[i]/repair:+.4f} share_post_pos={logs22[i]/s_rep['pos']:+.4f} "
          f"share_top3_sum={logs22[i]/top3_sum:+.4f} cum_top{rank}_sum={cum_top3:+.6f} cum_share_net_repair={cum_top3/repair:.4f} "
          f"cum_log_at_step={cum22v[i]:+.6f} repair_ratio_at_step={(cum22v[i]-trough)/dd_peak_trough:.4f}")
# 时间序版三正笔(14/19/21)与间隔
top3_chrono=sorted(top3)
print(f"TOP3_CHRONO steps={[i+1 for i in top3_chrono]} trades={[(i+1,dates22[i],syms22[i],round(logs22[i],6)) for i in top3_chrono]} "
      f"sum={top3_sum:+.6f} share_net_repair={top3_sum/repair:.4f} "
      f"calendar_days_first_to_last={(d(top3_chrono[-1])-d(top3_chrono[0])).days} "
      f"gaps_steps={[top3_chrono[k+1]-top3_chrono[k] for k in range(2)]} "
      f"mean_log={top3_sum/3:+.6f} median_log={float(np.median([logs22[i] for i in top3])):+.6f} "
      f"min_log={min(logs22[i] for i in top3):+.6f} max_log={max(logs22[i] for i in top3):+.6f} "
      f"max_over_min={max(logs22[i] for i in top3)/min(logs22[i] for i in top3):.4f}")
# 余6笔逐笔(时间序)+正负抵消
for i in sorted(rest):
    n=com[i]; x=ev[n]
    grp='rest_pos' if logs22[i]>0 else 'rest_neg'
    denom=rest_pos_sum if logs22[i]>0 else abs(rest_neg_sum)
    print(f"REST_TRADE {grp} step={i+1} {dates22[i]} {syms22[i]} exit={exits22[i]} yr={int(yr[n])} "
          f"gross_r={r[n]:+.6f} net@0.5%={net[n]:+.6f} f={x['f']:.4f} factor={1+x['f']*net[n]:.4f} "
          f"cond_log={logs22[i]:+.6f} share_net_repair={logs22[i]/repair:+.4f} "
          f"share_rest_group={logs22[i]/denom:+.4f} cum_log_at_step={cum22v[i]:+.6f}")
print(f"REST_HEAD rest_steps={[i+1 for i in sorted(rest)]} rest_n={len(rest)} "
      f"rest_pos_n={len(rest_pos)} rest_pos_steps={[i+1 for i in sorted(rest_pos)]} rest_pos_sum={rest_pos_sum:+.6f} "
      f"rest_pos_share_net_repair={rest_pos_sum/repair:+.4f} rest_pos_share_post_pos={rest_pos_sum/s_rep['pos']:.4f} "
      f"rest_neg_n={len(rest_neg)} rest_neg_steps={[i+1 for i in sorted(rest_neg)]} rest_neg_sum={rest_neg_sum:+.6f} "
      f"rest_neg_share_net_repair={rest_neg_sum/repair:+.4f} rest_neg_share_post_neg_abs={abs(rest_neg_sum)/abs(s_rep['neg']):.4f} "
      f"rest_net={rest_sum:+.6f} rest_share_net_repair={rest_sum/repair:+.4f} "
      f"rest_gross_abs={rest_pos_sum+abs(rest_neg_sum):.6f} rest_net_over_gross_abs={rest_sum/(rest_pos_sum+abs(rest_neg_sum)):+.4f} "
      f"rest_pos_offset_over_abs_neg={rest_pos_sum/abs(rest_neg_sum):.4f} "
      f"rest_neg_over_pos={abs(rest_neg_sum)/rest_pos_sum:.4f} "
      f"rest_mean_log={rest_sum/len(rest):+.6f} rest_median_log={float(np.median([logs22[i] for i in rest])):+.6f} "
      f"rest_pos_mean={rest_pos_sum/len(rest_pos):+.6f} rest_neg_mean={rest_neg_sum/len(rest_neg):+.6f}")
# 抵消桥:净修复 = 三正笔 + 余正笔 + 余负笔(=谷后全部负笔,因三正笔全为正)
print(f"OFFSET_BRIDGE net_repair={repair:+.6f} = top3 {top3_sum:+.6f} ({top3_sum/repair:+.4f}) "
      f"+ rest_pos {rest_pos_sum:+.6f} ({rest_pos_sum/repair:+.4f}) "
      f"+ rest_neg {rest_neg_sum:+.6f} ({rest_neg_sum/repair:+.4f}); "
      f"all_post_pos={s_rep['pos']:+.6f} ({s_rep['pos']/repair:+.4f}) all_post_neg={s_rep['neg']:+.6f} ({s_rep['neg']/repair:+.4f}) "
      f"neg_giveback_over_post_pos={abs(s_rep['neg'])/s_rep['pos']:.4f} "
      f"rest_net_abs_over_top3={abs(rest_sum)/top3_sum:.4f} rest_neg_abs_over_top3={abs(rest_neg_sum)/top3_sum:.4f} "
      f"rest_pos_over_top3={rest_pos_sum/top3_sum:.4f} "
      f"top3_minus_abs_rest_net={top3_sum-abs(rest_sum):+.6f}")
# 算术对照(机械加减,非删笔重跑/非新策略):只留三正笔 / 只留余笔 / 逐一去掉一支三正笔后的谷后净与终点
print(f"ARITH_ONLY_TOP3 repair_if_only_top3={top3_sum:+.6f} end_log_from_trough={trough+top3_sum:+.6f} "
      f"end_exp={math.exp(trough+top3_sum):.4f} vs_final_log={final:+.6f} diff={trough+top3_sum-final:+.6f}")
print(f"ARITH_ONLY_REST repair_if_only_rest={rest_sum:+.6f} end_log_from_trough={trough+rest_sum:+.6f} "
      f"end_exp={math.exp(trough+rest_sum):.4f} vs_trough_log={trough:+.6f} diff={rest_sum:+.6f}")
for i in top3:
    rem=repair-logs22[i]
    print(f"ARITH_DROP_ONE_TOP3 drop_step={i+1} {dates22[i]} {syms22[i]} dropped_log={logs22[i]:+.6f} "
          f"repair_without={rem:+.6f} share_of_net_repair_without={rem/repair:.4f} "
          f"end_log_without={trough+rem:+.6f} end_exp_without={math.exp(trough+rem):.4f}")
# 分年:三正笔 vs 余笔
for y in sorted(set(int(dates22[i][:4]) for i in rep_idxs)):
    yt=[i for i in top3 if int(dates22[i][:4])==y]; yr_=[i for i in rest if int(dates22[i][:4])==y]
    print(f"TOP3_YEAR {y} top3_n={len(yt)} top3_steps={[i+1 for i in yt]} top3_log={sum(logs22[i] for i in yt):+.6f} "
          f"top3_share_net_repair={sum(logs22[i] for i in yt)/repair:+.4f} "
          f"rest_n={len(yr_)} rest_steps={[i+1 for i in yr_]} rest_log={sum(logs22[i] for i in yr_):+.6f} "
          f"rest_pos={sum(logs22[i] for i in yr_ if logs22[i]>0):+.6f} rest_neg={sum(logs22[i] for i in yr_ if logs22[i]<0):+.6f} "
          f"year_net={sum(logs22[i] for i in yt+yr_):+.6f} year_share_net_repair={sum(logs22[i] for i in yt+yr_)/repair:+.4f}")
# 谷后9笔时间序标注归属,看三正笔与余笔交错
for i in rep_idxs:
    tag='TOP3' if i in set(top3) else ('REST_POS' if logs22[i]>0 else 'REST_NEG')
    print(f"POST9 {tag} step={i+1} {dates22[i]} {syms22[i]} cond_log={logs22[i]:+.6f} "
          f"share_net_repair={logs22[i]/repair:+.4f} cum_log={cum22v[i]:+.6f} "
          f"repair_from_trough={cum22v[i]-trough:+.6f} repair_ratio={(cum22v[i]-trough)/dd_peak_trough:.4f}")
# 集中度补充:谷后正笔HHI/三正笔内部HHI(描述性)
hhi_post_pos=sum((logs22[i]/s_rep['pos'])**2 for i in rep_idxs if logs22[i]>0)
hhi_top3=sum((logs22[i]/top3_sum)**2 for i in top3)
print(f"TOP3_HHI post_pos_hhi={hhi_post_pos:.4f} post_pos_eff_n={1/hhi_post_pos:.4f} "
      f"top3_internal_hhi={hhi_top3:.4f} top3_internal_eff_n={1/hhi_top3:.4f}")
assert abs(rest_sum-(-0.030960))<1e-4 and abs(rest_pos_sum-0.038355)<1e-4 and abs(rest_neg_sum-(-0.069315))<1e-4
print("ASSERT5487 anchors trough=-0.152705@step13/2024-07-31 repair=+0.165417 "
      "top3=+0.196377 share_net=1.1872 rest=-0.030960 rest_pos=+0.038355 rest_neg=-0.069315 "
      "bridge_close OK (tol 1e-4)")


# ===== 5492: 谷后余6笔抵消构成(续5487) =====
# 口径:rest=谷后9笔除最大三正笔外余6笔(5487定义);余正/余负按cond_log符号分。
# 逐笔核:代码/入离场日/种子入选(incl与seed_log逐种子)/log贡献(cond=avg,因incl=30)/
# 毛-成本-整手分解/入场日候选数/价格整手。只机械分解与算术对照,不改冻结不立过滤。
assert len(rest)==6 and len(rest_pos)==3 and len(rest_neg)==3
assert abs(rest_pos_sum-0.038355)<1e-4 and abs(rest_neg_sum-(-0.069315))<1e-4
assert [(i+1,dates22[i],syms22[i]) for i in sorted(rest_pos)]==[(16,'2025-03-13','sh603619'),(17,'2025-04-09','sz002061'),(18,'2025-04-22','sh600720')]
assert [(i+1,dates22[i],syms22[i]) for i in sorted(rest_neg)]==[(15,'2024-08-27','sz000035'),(20,'2026-06-16','sz002096'),(22,'2026-11-20','sz002367')]
print(f"REST6_HEAD post_steps=14-22 top3_steps={[i+1 for i in sorted(top3)]} rest_steps={[i+1 for i in sorted(rest)]} "
      f"rest_pos_steps={[i+1 for i in sorted(rest_pos)]} rest_pos_sum={rest_pos_sum:+.6f} "
      f"rest_neg_steps={[i+1 for i in sorted(rest_neg)]} rest_neg_sum={rest_neg_sum:+.6f} "
      f"rest_net={rest_sum:+.6f} net_repair={repair:+.6f} top3_sum={top3_sum:+.6f} "
      f"title_check_pos_+0.038355={'OK' if abs(rest_pos_sum-0.038355)<1e-4 else 'MISMATCH'} "
      f"title_check_neg_-0.069315={'OK' if abs(rest_neg_sum-(-0.069315))<1e-4 else 'MISMATCH'} (tol 1e-4)")
Cclose5492=g['C']
for i in sorted(rest):
    n=com[i]; x=ev[n]; grp='REST_POS' if logs22[i]>0 else 'REST_NEG'
    seeds_in=[sd for sd in range(30) if n in seed_picked[sd]]
    seed_vals=seed_log[:,n]
    assert int(incl[n])==30 and seeds_in==list(range(30))
    assert float(seed_vals.std(ddof=1))<1e-12 and abs(float(seed_vals.mean())-logs22[i])<1e-12
    assert abs(float(logc_avg[n])-logs22[i])<1e-12
    o=float(O[x['en'],x['i']]); sh=int(CAP//(o*100))*100
    gross_log_f=math.log(1+x['f']*r[n]); full_log=math.log(1+net[n])
    denom=rest_pos_sum if logs22[i]>0 else abs(rest_neg_sum)
    print(f"REST6_TRADE {grp} step={i+1} {dates22[i]} {syms22[i]} exit={exits22[i]} yr={int(yr[n])} "
          f"hold_td_incl={x['ex']-x['en']+1} entry_day_candidates={len(by[x['en']])} "
          f"incl={int(incl[n])}/30 seeds_in=0-29_all seed_log_sd={float(seed_vals.std(ddof=1)):.6f} "
          f"entry_open={o:.2f} exit_close={float(Cclose5492[x['ex'],x['i']]):.2f} shares={sh} "
          f"f={x['f']:.4f} cash_frac={1-x['f']:.4f} gross_r={r[n]:+.6f} net@0.5%={net[n]:+.6f} "
          f"factor={1+x['f']*net[n]:.4f} cond_log={logs22[i]:+.6f} avg_log={float(logc_avg[n]):+.6f} "
          f"share_own_group={logs22[i]/denom:+.4f} share_net_repair={logs22[i]/repair:+.4f} "
          f"share_rest_gross_abs={abs(logs22[i])/(rest_pos_sum+abs(rest_neg_sum)):.4f} "
          f"gross_log_f={gross_log_f:+.6f} cost_drag_log={logs22[i]-gross_log_f:+.6f} "
          f"full_f1_log={full_log:+.6f} lot_effect_log={logs22[i]-full_log:+.6f} "
          f"cum_log_at_step={cum22v[i]:+.6f}")
# 组汇总:均值/中位/极值/HHI/毛成本整手合计
for lab,idxs,tot in [('REST_POS3',sorted(rest_pos),rest_pos_sum),('REST_NEG3',sorted(rest_neg),rest_neg_sum),('REST6_ALL',sorted(rest),rest_sum)]:
    vals=[logs22[i] for i in idxs]
    gl=sum(math.log(1+ev[com[i]]['f']*r[com[i]]) for i in idxs)
    fl=sum(math.log(1+net[com[i]]) for i in idxs)
    hhi=sum((abs(v)/sum(abs(x) for x in vals))**2 for v in vals) if lab!='REST6_ALL' else float('nan')
    print(f"REST6_GROUP {lab} steps={[i+1 for i in idxs]} n={len(idxs)} sum={tot:+.6f} "
          f"mean={tot/len(idxs):+.6f} median={float(np.median(vals)):+.6f} min={min(vals):+.6f} max={max(vals):+.6f} "
          f"gross_r_sum={float(r[[com[i] for i in idxs]].sum()):+.6f} net_sum={float(net[[com[i] for i in idxs]].sum()):+.6f} "
          f"gross_log_f_sum={gl:+.6f} cost_drag_log_sum={tot-gl:+.6f} full_f1_log_sum={fl:+.6f} lot_effect_log_sum={tot-fl:+.6f} "
          f"mean_f={float(np.mean([ev[com[i]]['f'] for i in idxs])):.4f} "
          + (f"abs_hhi={hhi:.4f} eff_n={1/hhi:.4f}" if lab!='REST6_ALL' else
             f"gross_abs={rest_pos_sum+abs(rest_neg_sum):.6f} net_over_gross_abs={rest_sum/(rest_pos_sum+abs(rest_neg_sum)):+.4f}"))
# 抵消量级:抵销率/倍数/缺口/与三正笔及净修复的相对量级
print(f"REST6_OFFSET rest_pos={rest_pos_sum:+.6f} rest_neg={rest_neg_sum:+.6f} rest_net={rest_sum:+.6f} "
      f"pos_offset_over_abs_neg={rest_pos_sum/abs(rest_neg_sum):.4f} abs_neg_over_pos={abs(rest_neg_sum)/rest_pos_sum:.4f} "
      f"shortfall_abs={abs(rest_sum):.6f} shortfall_over_pos={abs(rest_sum)/rest_pos_sum:.4f} "
      f"shortfall_over_abs_neg={abs(rest_sum)/abs(rest_neg_sum):.4f} "
      f"pos_share_net_repair={rest_pos_sum/repair:+.4f} neg_share_net_repair={rest_neg_sum/repair:+.4f} "
      f"net_share_net_repair={rest_sum/repair:+.4f} pos_over_top3={rest_pos_sum/top3_sum:.4f} "
      f"abs_neg_over_top3={abs(rest_neg_sum)/top3_sum:.4f} abs_net_over_top3={abs(rest_sum)/top3_sum:.4f} "
      f"pos_mean_over_top3_mean={(rest_pos_sum/3)/(top3_sum/3):.4f} abs_neg_mean_over_top3_mean={abs(rest_neg_sum/3)/(top3_sum/3):.4f} "
      f"extra_pos_needed_to_offset_abs_neg={abs(rest_neg_sum)-rest_pos_sum:+.6f} "
      f"extra_over_pos_mean={(abs(rest_neg_sum)-rest_pos_sum)/(rest_pos_sum/3):.4f}_pos_mean_units")
# 时间序抵消路径:只累计余6笔(与谷后实际累计并列,看余笔自身何时转正/转负)
cum_rest=0.0; rest_cums=[]
for i in sorted(rest):
    cum_rest+=logs22[i]; rest_cums.append(cum_rest)
    print(f"REST6_PATH step={i+1} {dates22[i]} {syms22[i]} cond_log={logs22[i]:+.6f} "
          f"cum_rest_only={cum_rest:+.6f} cum_rest_exp={math.exp(cum_rest):.4f} "
          f"actual_cum_log={cum22v[i]:+.6f} repair_from_trough_actual={cum22v[i]-trough:+.6f}")
print(f"REST6_PATH_SUM rest_cum_max={max(rest_cums):+.6f} at_step={sorted(rest)[int(np.argmax(rest_cums))]+1} "
      f"rest_cum_min={min(rest_cums):+.6f} at_step={sorted(rest)[int(np.argmin(rest_cums))]+1} "
      f"rest_cum_final={rest_cums[-1]:+.6f} rest_cum_positive_steps={sum(v>0 for v in rest_cums)}/6 "
      f"first_to_last_calendar_days={(d(sorted(rest)[-1])-d(sorted(rest)[0])).days} "
      f"pos_span_days={(d(sorted(rest_pos)[-1])-d(sorted(rest_pos)[0])).days} "
      f"neg_span_days={(d(sorted(rest_neg)[-1])-d(sorted(rest_neg)[0])).days}")
# 排序配对(机械描述):余正降序 vs 余负绝对值降序逐对净额
pos_ranked=sorted(rest_pos,key=lambda i:-logs22[i]); neg_ranked=sorted(rest_neg,key=lambda i:logs22[i])
for k,(pi,ni) in enumerate(zip(pos_ranked,neg_ranked),1):
    print(f"REST6_PAIR rank={k} pos_step={pi+1} {dates22[pi]} {syms22[pi]} pos_log={logs22[pi]:+.6f} "
          f"neg_step={ni+1} {dates22[ni]} {syms22[ni]} neg_log={logs22[ni]:+.6f} "
          f"pair_net={logs22[pi]+logs22[ni]:+.6f} pos_over_abs_neg={logs22[pi]/abs(logs22[ni]):.4f}")
# 分年构成(余正全在2025;余负分2024/2026)
for y in sorted(set(int(dates22[i][:4]) for i in rest)):
    ys=[i for i in rest if int(dates22[i][:4])==y]
    print(f"REST6_YEAR {y} steps={[i+1 for i in ys]} n={len(ys)} "
          f"pos_n={sum(logs22[i]>0 for i in ys)} pos_sum={sum(logs22[i] for i in ys if logs22[i]>0):+.6f} "
          f"neg_n={sum(logs22[i]<0 for i in ys)} neg_sum={sum(logs22[i] for i in ys if logs22[i]<0):+.6f} "
          f"net={sum(logs22[i] for i in ys):+.6f} share_net_repair={sum(logs22[i] for i in ys)/repair:+.4f}")
# 算术对照(机械加减,非删笔重跑):逐一去掉一支余笔后的净修复与终点
for i in sorted(rest):
    rem=repair-logs22[i]
    print(f"REST6_DROP_ONE_ARITH drop_step={i+1} {dates22[i]} {syms22[i]} dropped_log={logs22[i]:+.6f} "
          f"repair_without={rem:+.6f} end_log_without={trough+rem:+.6f} end_exp_without={math.exp(trough+rem):.4f} "
          f"rest_net_without={rest_sum-logs22[i]:+.6f}")
print(f"REST6_BRIDGE net_repair={repair:+.6f} = top3 {top3_sum:+.6f} + rest_pos {rest_pos_sum:+.6f} + rest_neg {rest_neg_sum:+.6f} "
      f"close_diff={top3_sum+rest_pos_sum+rest_neg_sum-repair:+.12f}")
assert abs(top3_sum+rest_pos_sum+rest_neg_sum-repair)<1e-12
print("ASSERT5492 anchors rest_pos3=+0.038355 rest_neg3=-0.069315 rest_net=-0.030960 "
      "all_incl30/30 cond_eq_avg_log bridge_close OK (tol 1e-4)")



# ===== 5497: 余6笔成本拖累构成(续5492) =====
# 口径:rest=谷后余6笔(5492定义,步序15/16/17/18/20/22,均incl=30/30);
# 毛log_i=log(1+f_i*r_i);净log_i(c)=log(1+f_i*(r_i-c));成本拖累_i(c)=净log_i(c)-毛log_i。
# 三档c=0.25%/0.5%/1%(0.5%为冻结档);只机械分解,不改冻结不立过滤不扫阈值。
def gross_log_i(i):
    n=com[i]; return math.log(1+ev[n]['f']*r[n])
def net_log_i(i,c):
    n=com[i]; return math.log(1+ev[n]['f']*(r[n]-c))
def drag_i(i,c):
    return net_log_i(i,c)-gross_log_i(i)
rest_sorted=sorted(rest)
gross6=sum(gross_log_i(i) for i in rest_sorted)
drag6_05=sum(drag_i(i,COST) for i in rest_sorted)
assert abs(gross6-(-0.002170))<1e-4 and abs(drag6_05-(-0.028791))<1e-4
assert abs(gross6+drag6_05-rest_sum)<1e-12 and abs(rest_sum-(-0.030960))<1e-4
print(f"COST6_HEAD rest_steps={[i+1 for i in rest_sorted]} rest_net@0.5%={rest_sum:+.6f} "
      f"gross_log={gross6:+.6f} cost_drag@0.5%={drag6_05:+.6f} "
      f"title_check_net_-0.030960={'OK' if abs(rest_sum-(-0.030960))<1e-4 else 'MISMATCH'} "
      f"title_check_drag_-0.028791={'OK' if abs(drag6_05-(-0.028791))<1e-4 else 'MISMATCH'} "
      f"title_check_gross_-0.002170={'OK' if abs(gross6-(-0.002170))<1e-4 else 'MISMATCH'} (tol 1e-4) "
      f"drag_share_of_net_abs={abs(drag6_05)/abs(rest_sum):.4f} gross_share_of_net_abs={abs(gross6)/abs(rest_sum):.4f} "
      f"drag_over_gross_abs={abs(drag6_05)/abs(gross6):.4f}")
# 逐笔分解(@0.5%):毛log/拖累/净/拖累占总拖累/拖累占本笔净绝对值/线性近似f*c与log修正
for i in rest_sorted:
    n=com[i]; x=ev[n]; grp='REST_POS' if logs22[i]>0 else 'REST_NEG'
    gl=gross_log_i(i); dg=drag_i(i,COST); nl=net_log_i(i,COST)
    assert abs(nl-logs22[i])<1e-12 and abs(gl+dg-nl)<1e-12
    lin=-x['f']*COST
    print(f"COST6_TRADE {grp} step={i+1} {dates22[i]} {syms22[i]} exit={exits22[i]} "
          f"f={x['f']:.4f} gross_r={r[n]:+.6f} gross_log_f={gl:+.6f} cost_drag@0.5%={dg:+.6f} "
          f"net_log@0.5%={nl:+.6f} drag_share_total_drag={abs(dg)/abs(drag6_05):.4f} "
          f"drag_over_abs_net={abs(dg)/abs(nl):.4f} gross_over_abs_net={gl/abs(nl):+.4f} "
          f"linear_approx_neg_f_cost={lin:+.6f} drag_minus_linear={dg-lin:+.6f} "
          f"net_at_zero_cost={gl:+.6f} sign_flip_vs_zero_cost={int((gl>0)!=(nl>0))}")
# 组分解:余正3/余负3/余6,毛/拖累/净与占比
for lab,idxs in [('REST_POS3',sorted(rest_pos)),('REST_NEG3',sorted(rest_neg)),('REST6_ALL',rest_sorted)]:
    gl=sum(gross_log_i(i) for i in idxs); dg=sum(drag_i(i,COST) for i in idxs); nl=gl+dg
    print(f"COST6_GROUP {lab} steps={[i+1 for i in idxs]} n={len(idxs)} gross_log={gl:+.6f} "
          f"cost_drag@0.5%={dg:+.6f} net_log@0.5%={nl:+.6f} mean_drag={dg/len(idxs):+.6f} "
          f"drag_share_total_drag={abs(dg)/abs(drag6_05):.4f} drag_over_abs_net={abs(dg)/abs(nl):.4f} "
          f"gross_over_abs_net={gl/abs(nl):+.4f} mean_f={float(np.mean([ev[com[i]]['f'] for i in idxs])):.4f} "
          f"drag_per_unit_cost={dg/0.005:+.6f}")
# 三档成本:逐笔净log与拖累
for c in (0.0025,0.005,0.01):
    for i in rest_sorted:
        n=com[i]
        print(f"COST6_TIER_TRADE cost={c:.2%} step={i+1} {dates22[i]} {syms22[i]} "
              f"gross_log={gross_log_i(i):+.6f} drag={drag_i(i,c):+.6f} net_log={net_log_i(i,c):+.6f} "
              f"drag_share_tier_total={abs(drag_i(i,c))/abs(sum(drag_i(j,c) for j in rest_sorted)):.4f}")
# 三档成本:组与总汇总(拖累/净额/成本占净额/正负笔数翻转)
for c in (0.0,0.0025,0.005,0.01):
    for lab,idxs in [('REST_POS3',sorted(rest_pos)),('REST_NEG3',sorted(rest_neg)),('REST6_ALL',rest_sorted)]:
        gl=sum(gross_log_i(i) for i in idxs); dg=sum(drag_i(i,c) for i in idxs); nl=gl+dg
        pos_n=sum(net_log_i(i,c)>0 for i in idxs)
        print(f"COST6_TIER cost={c:.2%} {lab} n={len(idxs)} gross_log={gl:+.6f} drag={dg:+.6f} "
              f"net_log={nl:+.6f} net_exp={math.exp(nl):.4f} "
              f"drag_over_abs_net={(abs(dg)/abs(nl) if nl!=0 else float('nan')):.4f} "
              f"pos_net_n={pos_n}/{len(idxs)} mean_net={nl/len(idxs):+.6f}")
# 成本敏感度:拖累对成本的边际(相邻档差/成本差)与净额归零临界成本(机械二分,描述性)
for c1,c2 in [(0.0,0.0025),(0.0025,0.005),(0.005,0.01)]:
    d1=sum(drag_i(i,c1) for i in rest_sorted); d2=sum(drag_i(i,c2) for i in rest_sorted)
    print(f"COST6_MARGINAL cost {c1:.2%}->{c2:.2%} drag {d1:+.6f}->{d2:+.6f} "
          f"delta_drag={d2-d1:+.6f} delta_per_0.25pct={(d2-d1)/((c2-c1)/0.0025):+.6f}")
def rest_net_at(c):
    return sum(net_log_i(i,c) for i in rest_sorted)
# 毛log已为负 => 零成本净额仍负,归零临界成本为负(需负成本/补贴),二分求解
assert rest_net_at(0.0)<0
lo,hi=-0.01,0.0
assert rest_net_at(lo)>0 and rest_net_at(hi)<0
for _ in range(80):
    mid=0.5*(lo+hi)
    if rest_net_at(mid)>0: lo=mid
    else: hi=mid
    if hi-lo<1e-12: break
crit_rest=0.5*(lo+hi)
print(f"COST6_CRIT rest_net_at_0cost={rest_net_at(0.0):+.6f} crit_cost_net_eq_0={crit_rest:.6%} "
      f"(negative: gross already negative, no non-negative cost makes rest6 net>=0; mechanical descriptive)")
# 逐笔归零临界成本=毛r本身(净log=0 <=> r=c);与冻结0.5%的距离
for i in rest_sorted:
    n=com[i]
    print(f"COST6_CRIT_TRADE step={i+1} {dates22[i]} {syms22[i]} gross_r={r[n]:+.6f} "
          f"crit_cost_eq_gross_r={r[n]:+.6%} margin_vs_0.5pct={r[n]-COST:+.6%} "
          f"net@0.5%={net_log_i(i,COST):+.6f}")
# 拖累构成集中度:逐笔拖累HHI/极值比(拖累近似等分?由f与r决定)
drags=[abs(drag_i(i,COST)) for i in rest_sorted]
hhi_drag=sum((d/sum(drags))**2 for d in drags)
print(f"COST6_CONC drag_abs_min={min(drags):.6f} drag_abs_max={max(drags):.6f} "
      f"max_over_min={max(drags)/min(drags):.4f} drag_hhi={hhi_drag:.4f} eff_n={1/hhi_drag:.4f} "
      f"equal_share_benchmark_hhi={1/6:.4f} mean_drag_abs={float(np.mean(drags)):.6f} "
      f"drag_abs_sd={float(np.std(drags,ddof=1)):.6f} "
      f"largest_drag_step={rest_sorted[int(np.argmax(drags))]+1} smallest_drag_step={rest_sorted[int(np.argmin(drags))]+1}")
# 桥:净修复中的余6成本拖累量级(与三正笔/净修复对照,机械)
print(f"COST6_BRIDGE net_repair={repair:+.6f} top3={top3_sum:+.6f} rest_gross={gross6:+.6f} "
      f"rest_drag@0.5%={drag6_05:+.6f} rest_net={rest_sum:+.6f} "
      f"drag_abs_over_net_repair={abs(drag6_05)/repair:.4f} drag_abs_over_top3={abs(drag6_05)/top3_sum:.4f} "
      f"repair_if_rest_zero_cost={repair-drag6_05:+.6f} close_diff={top3_sum+gross6+drag6_05-repair:+.12f}")
assert abs(top3_sum+gross6+drag6_05-repair)<1e-12
print("ASSERT5497 anchors rest_net=-0.030960 gross_log=-0.002170 cost_drag@0.5%=-0.028791 "
      "gross_plus_drag_eq_net bridge_close OK (tol 1e-4)")


# ===== 5502: 余6笔临界成本构成(续5497) =====
# F(c)=sum_i log(1+f_i*(r_i-c));F'(c)=-sum_i f_i/(1+f_i*(r_i-c))=-S(c);
# F''(c)=-sum_i f_i^2/(1+f_i*(r_i-c))^2<0(凹)。临界c*:F(c*)=0,5497已二分得-0.037776%。
# 本项新算:(1)c*处逐笔净log/拖累(=净-毛,合计须=-F(0)补贴)/斜率权重w_i=a_i/S(c*),
#   a_i=f_i/(1+f_i*(r_i-c*));隐函数 dc*/dr_i=w_i,dc*/df_i=[(r_i-c*)/(1+f_i*(r_i-c*))]/S(c*)。
# (2)三档拖累近线性的二阶曲率逐笔来源:drag_i(c)对c=0处切线的残差、相邻档增量
#   二阶差分、F''(c)逐笔份额。(3)c*对单笔剔除(删一笔后5笔重解临界)与成本档
#   (各档F值/斜率/割线斜率)的敏感性。只机械分解,不改冻结不立过滤不扫阈值。
def F6(c, idxs=rest_sorted):
    return sum(net_log_i(i, c) for i in idxs)
def a_i(i, c):
    n = com[i]; return ev[n]['f']/(1+ev[n]['f']*(r[n]-c))
def S6(c, idxs=rest_sorted):
    return sum(a_i(i, c) for i in idxs)
def Fpp6(c, idxs=rest_sorted):
    return -sum(a_i(i, c)**2 for i in idxs)  # f^2/(1+f(r-c))^2 = a_i^2
def solve_crit(idxs, lo=-0.05, hi=0.05):
    assert F6(lo, idxs) > 0 and F6(hi, idxs) < 0, (idxs, F6(lo, idxs), F6(hi, idxs))
    for _ in range(100):
        mid = 0.5*(lo+hi)
        if F6(mid, idxs) > 0: lo = mid
        else: hi = mid
        if hi-lo < 1e-13: break
    return 0.5*(lo+hi)
c_star = solve_crit(rest_sorted)
# 题目数字独立复算核对:-0.037776%(5497 COST6_CRIT)
assert abs(c_star - (-0.00037776)) < 1e-7, c_star
assert abs(c_star - crit_rest) < 1e-12 and abs(F6(c_star)) < 1e-12
assert abs(F6(0.0) - (-0.002170)) < 1e-4
# 三档拖累锚点(5497 COST6_TIER/MARGINAL)
tier_drag = {c: F6(c)-F6(0.0) for c in (0.0025, 0.005, 0.01)}
assert abs(tier_drag[0.0025]-(-0.014378)) < 1e-4
assert abs(tier_drag[0.005]-(-0.028791)) < 1e-4
assert abs(tier_drag[0.01]-(-0.057720)) < 1e-4
S_star = S6(c_star); Fpp_star = Fpp6(c_star)
# 线性近似临界(0点切线):c_lin=F(0)/S(0);曲率修正=c*-c_lin
c_lin = F6(0.0)/S6(0.0)
# 均值定理割线斜率:F(c*)-F(0) over c*-0 = S(xi)取负
secant_star = (F6(c_star)-F6(0.0))/c_star
print(f"CRIT6_HEAD crit_cost={c_star:.6%} title_check_-0.037776%="
      f"{'OK' if abs(c_star-(-0.00037776))<1e-7 else 'MISMATCH'} (tol 1e-7=0.00001pct) "
      f"F_at_crit={F6(c_star):+.12f} F_at_0={F6(0.0):+.6f} gross_log={gross6:+.6f} "
      f"S_at_crit={S_star:.6f} Fprime_at_crit={-S_star:+.6f} Fpp_at_crit={Fpp_star:+.6f} "
      f"S_at_0={S6(0.0):.6f} crit_linear_tangent_at_0={c_lin:.6%} "
      f"curvature_correction={c_star-c_lin:+.6%} secant_slope_0_to_crit={secant_star:+.6f} "
      f"subsidy_drag_at_crit={F6(c_star)-F6(0.0):+.6f} "
      f"dist_crit_to_0.25pct={0.0025-c_star:+.6%} dist_crit_to_0.5pct={0.005-c_star:+.6%} "
      f"dist_crit_to_1pct={0.01-c_star:+.6%}")
# (1) c*处逐笔构成:净log(正负抵消至0)/拖累(补贴,合计=-F(0))/斜率权重/隐函数敏感性
pos_crit = sum(net_log_i(i, c_star) for i in rest_sorted if net_log_i(i, c_star) > 0)
neg_crit = sum(net_log_i(i, c_star) for i in rest_sorted if net_log_i(i, c_star) < 0)
assert abs(pos_crit+neg_crit) < 1e-12
assert abs(sum(drag_i(i, c_star) for i in rest_sorted) - (-F6(0.0))) < 1e-12
for i in rest_sorted:
    n = com[i]; x = ev[n]; grp = 'REST_POS' if logs22[i] > 0 else 'REST_NEG'
    nl = net_log_i(i, c_star); gl = gross_log_i(i); dg = drag_i(i, c_star)
    ai = a_i(i, c_star); w = ai/S_star
    dcdr = w
    dcdf = ((r[n]-c_star)/(1+x['f']*(r[n]-c_star)))/S_star
    print(f"CRIT6_TRADE {grp} step={i+1} {dates22[i]} {syms22[i]} f={x['f']:.4f} "
          f"gross_r={r[n]:+.6f} gross_log={gl:+.6f} net_log_at_crit={nl:+.6f} "
          f"drag_at_crit_subsidy={dg:+.6f} drag_share_of_subsidy={dg/(-F6(0.0)):.4f} "
          f"a_i={ai:.6f} slope_weight_w={w:.4f} dcstar_dr={dcdr:+.4f} dcstar_df={dcdf:+.6f} "
          f"Fpp_share={ai**2/abs(Fpp_star):.4f} crit_cost_own_eq_gross_r={r[n]:+.6%} "
          f"margin_own_crit_minus_cstar={r[n]-c_star:+.6%}")
print(f"CRIT6_OFFSET pos_net_at_crit={pos_crit:+.6f} neg_net_at_crit={neg_crit:+.6f} "
      f"sum={pos_crit+neg_crit:+.12f} pos_n={sum(net_log_i(i,c_star)>0 for i in rest_sorted)}/6 "
      f"slope_weight_hhi={sum((a_i(i,c_star)/S_star)**2 for i in rest_sorted):.4f} "
      f"equal_benchmark_hhi={1/6:.4f} "
      f"w_range={min(a_i(i,c_star)/S_star for i in rest_sorted):.4f}~{max(a_i(i,c_star)/S_star for i in rest_sorted):.4f} "
      f"sum_w={sum(a_i(i,c_star)/S_star for i in rest_sorted):.6f}")
# 组构成@c*:余正/余负净log与补贴份额、斜率权重
for lab, idxs in [('REST_POS3', sorted(rest_pos)), ('REST_NEG3', sorted(rest_neg))]:
    print(f"CRIT6_GROUP {lab} steps={[i+1 for i in idxs]} gross_log={sum(gross_log_i(i) for i in idxs):+.6f} "
          f"net_at_crit={sum(net_log_i(i,c_star) for i in idxs):+.6f} "
          f"subsidy_drag_at_crit={sum(drag_i(i,c_star) for i in idxs):+.6f} "
          f"subsidy_share={sum(drag_i(i,c_star) for i in idxs)/(-F6(0.0)):.4f} "
          f"slope_weight_sum={sum(a_i(i,c_star) for i in idxs)/S_star:.4f} "
          f"Fpp_share={sum(a_i(i,c_star)**2 for i in idxs)/abs(Fpp_star):.4f}")
# (2) 三档近线性:各档F/拖累/斜率S/曲率F''/切线残差(拖累-线性项)/割线斜率
for c in (0.0, 0.0025, 0.005, 0.01):
    drag = F6(c)-F6(0.0); lin = -S6(0.0)*c; resid = drag-lin
    sec = drag/c if c != 0 else float('nan')
    print(f"CRIT6_TIER cost={c:.2%} F_net_log={F6(c):+.6f} drag={drag:+.6f} "
          f"S_slope_abs={S6(c):.6f} Fpp={Fpp6(c):+.6f} tangent_linear_drag={lin:+.6f} "
          f"curvature_residual={resid:+.6f} residual_over_abs_drag={(abs(resid)/abs(drag) if drag!=0 else 0.0):.4f} "
          f"secant_slope={sec:+.6f} drag_per_unit_cost={(drag/c if c!=0 else float('nan')):+.6f} "
          f"implied_crit_from_tier_tangent={c+F6(c)/S6(c):.6%} "
          f"implied_minus_cstar={c+F6(c)/S6(c)-c_star:+.6%}")
# 逐笔曲率残差@c档:drag_i(c)-(-a_i(0)*c);负r笔残差更负、正r笔更轻(符号由a_i随c递增决定)
for c in (0.0025, 0.005, 0.01):
    resids = {i: drag_i(i, c) + a_i(i, 0.0)*c for i in rest_sorted}
    tot_res = sum(resids.values())
    assert abs(tot_res - ((F6(c)-F6(0.0)) + S6(0.0)*c)) < 1e-12
    for i in rest_sorted:
        n = com[i]
        print(f"CRIT6_CURV_TRADE cost={c:.2%} step={i+1} {dates22[i]} {syms22[i]} "
              f"gross_r={r[n]:+.6f} f={ev[n]['f']:.4f} drag_i={drag_i(i,c):+.6f} "
              f"tangent_i={-a_i(i,0.0)*c:+.6f} curvature_residual_i={resids[i]:+.6f} "
              f"residual_share_signed={resids[i]/tot_res:+.4f} "
              f"a_i_at_0={a_i(i,0.0):.6f} a_i_at_cost={a_i(i,c):.6f} "
              f"Fpp_share_at_cost={a_i(i,c)**2/abs(Fpp6(c)):.4f}")
    print(f"CRIT6_CURV_TOTAL cost={c:.2%} total_residual={tot_res:+.6f} "
          f"neg_r_trades_residual={sum(resids[i] for i in rest_sorted if r[com[i]]<0):+.6f} "
          f"zero_r_trade_residual={sum(resids[i] for i in rest_sorted if r[com[i]]==0):+.6f} "
          f"pos_r_trades_residual={sum(resids[i] for i in rest_sorted if r[com[i]]>0):+.6f} "
          f"half_Fpp0_c2_approx={0.5*Fpp6(0.0)*c*c:+.6f}")
# 相邻档增量与二阶差分(每0.25%折算):增量变负的幅度=曲率,逐笔来源
bounds = [0.0, 0.0025, 0.005, 0.01]
incs = []
for c1, c2 in zip(bounds, bounds[1:]):
    per = {i: (drag_i(i, c2)-drag_i(i, c1))/((c2-c1)/0.0025) for i in rest_sorted}
    incs.append(per)
    print(f"CRIT6_INCREMENT cost {c1:.2%}->{c2:.2%} delta_drag_per_0.25pct={sum(per.values()):+.6f} "
          f"per_trade={[(i+1, round(per[i],6)) for i in rest_sorted]}")
for k in (1, 2):
    d2 = {i: incs[k][i]-incs[k-1][i] for i in rest_sorted}
    print(f"CRIT6_SECOND_DIFF interval{k}_minus_interval{k-1} total={sum(d2.values()):+.6f} "
          f"per_trade={[(i+1, round(d2[i],6)) for i in rest_sorted]} "
          f"share_signed={[(i+1, round(d2[i]/sum(d2.values()),4)) for i in rest_sorted]}")
# (3) 单笔剔除敏感性:删一笔后5笔临界成本(机械重解,非删笔规则/非过滤)
for i in rest_sorted:
    sub = [j for j in rest_sorted if j != i]
    c_wo = solve_crit(sub)
    n = com[i]
    print(f"CRIT6_DROP_ONE drop_step={i+1} {dates22[i]} {syms22[i]} gross_r={r[n]:+.6f} "
          f"gross_log_dropped={gross_log_i(i):+.6f} F5_at_0={F6(0.0,sub):+.6f} "
          f"crit_cost_5trades={c_wo:.6%} crit_shift_vs_cstar={c_wo-c_star:+.6%} "
          f"S5_at_crit5={S6(c_wo,sub):.6f} sign_of_crit5={'pos' if c_wo>0 else 'neg'}")
# 删组对照:只留余正3/只留余负3的临界(量级对照)
for lab, idxs in [('REST_POS3_ONLY', sorted(rest_pos)), ('REST_NEG3_ONLY', sorted(rest_neg))]:
    c_g = solve_crit(idxs)
    print(f"CRIT6_GROUP_CRIT {lab} steps={[i+1 for i in idxs]} F_at_0={F6(0.0,idxs):+.6f} "
          f"crit_cost={c_g:.6%} shift_vs_cstar={c_g-c_star:+.6%}")
print("ASSERT5502 anchors crit_cost=-0.037776% F_at_crit=0 subsidy=-F(0) "
      "tier_drag=-0.014378/-0.028791/-0.057720 curvature_residual_bridge OK (tol 1e-4/1e-7)")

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
print("TRIALS: 0 new parameter sets (descriptive rest6 critical-cost audit only, no selection/filter/threshold scan); cumulative historical trials 632 per topic record, not re-verified here")
print("formal_pass=0 (632 rest6 critical-cost audit only, freeze unchanged, no pass report)")
print("DONE 5502")
