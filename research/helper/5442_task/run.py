#!/usr/bin/env python3
"""5442 632整删2024-02-06三笔后余篮子构成审计(续5437,只审计不改冻结,formal_pass=0):
中位1.2688的年份/种子构成。口径复用5437/5432/632冻结:中标后31-365日内增持计划x
低位冷票,信号日开盘买持5日(封跌停/停牌顺延),单仓位顺序篮子30种子,往返成本0.5%;
净收益@0.5%=毛r-0.005;avg_log=该事件在30种子篮子中log(1+f*(r-0.005))贡献的种子
平均(未入选=0)。余篮子=固定其余已选交易集、机械整删2024-02-06三笔因子(每种子恰删
1笔),不重跑占用/候选替补,非新策略、不立过滤。先断言复现5437锚点,再拆余篮子逐年
子乘积/贡献、种子分布、top笔集中度、余量来源年份。不改冻结、不扫阈值、不报过线。"""
import datetime as dt, math
from collections import Counter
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
assert abs(float(np.median(base)) - 1.5274) < 5e-4
assert abs(float(np.percentile(base, 10)) - 1.4683) < 5e-4
assert abs(float(np.percentile(base, 90)) - 1.5959) < 5e-4
print(f"REPRO632 buyable={len(ev)} entry_days={len(by)} skips={sk} trades_med={int(np.median(ntr))} "
      f"trades_min={ntr.min()} trades_max={ntr.max()} basket@0.5% med={np.median(base):.4f} "
      f"p10={np.percentile(base,10):.4f} p90={np.percentile(base,90):.4f}")
print(f"WINDOW frozen={days[s]}~{days[e]} events={ev[0]['date']}~{ev[-1]['date']} panel_shape={Cf.shape}")
r = np.array([x['r'] for x in ev]); net = r - COST
yr = np.array([x['yr'] for x in ev]); net_sum = float(net.sum()); pos = net > 0
print(f"NET win@0.5%={pos.mean():.4f} pos_n={int(pos.sum())} pos_sum={net[pos].sum():+.6f} "
      f"neg_n={int((~pos).sum())} neg_sum={net[~pos].sum():+.6f} net_sum={net_sum:+.6f}")
assert abs(net_sum - 1.428514) < 1e-6
evkey = {(int(x['en']), int(x['i'])): n for n, x in enumerate(ev)}
incl = np.zeros(len(ev), int); logc = np.zeros(len(ev))
seed_pick = {}
for sd, run in enumerate(runs):
    for t in run['trades']:
        n = evkey[(int(t['en']), int(t['i']))]
        incl[n] += 1; logc[n] += math.log(1 + t['f']*(t['r'] - COST))
        seed_pick[(sd, int(t['en']))] = n
logc_avg = logc / 30.0
print(f"AVGLOG total_per_seed={logc_avg.sum():+.6f} pos_sum={logc_avg[logc_avg>0].sum():+.6f} "
      f"neg_sum={logc_avg[logc_avg<0].sum():+.6f} zero_n={int((logc_avg==0).sum())}")
assert abs(logc_avg.sum() - 0.426296) < 1e-6
assert abs(logc_avg[logc_avg>0].sum() - 0.799139) < 1e-6
assert abs(logc_avg[logc_avg<0].sum() - (-0.372843)) < 1e-6

# ===== trio + delete anchors (5437/5432) =====
trio = [n for n, x in enumerate(ev) if x['date'] == '2024-02-06']
trio.sort(key=lambda n: -net[n]); trio_set = set(trio)
assert len(trio) == 3 and sorted(incl[trio].tolist()) == [9, 9, 12]
trio_avglog = float(logc_avg[trio].sum()); total_avglog = float(logc_avg.sum())
rest_avglog = total_avglog - trio_avglog
print(f"TRIO_SUM n=3 syms={[ev[n]['sym'] for n in trio]} net_sum={net[trio].sum():+.6f} "
      f"avg_log_sum={trio_avglog:+.6f} avg_log_share_total={trio_avglog/total_avglog:+.4f} "
      f"rest_avg_log={rest_avglog:+.6f} rest_share={rest_avglog/total_avglog:+.4f} "
      f"per_seed_exactly_one={all(sum(1 for t in run['trades'] if evkey[(int(t['en']),int(t['i']))] in trio_set)==1 for run in runs)}")
assert abs(trio_avglog - 0.199426) < 1e-6 and abs(trio_avglog/total_avglog - 0.4678) < 5e-5
assert abs(rest_avglog - 0.226871) < 1e-6

def terminal_excluding(excl_set):
    out = []
    for run in runs:
        cap = 1.0
        for t in run['trades']:
            if evkey[(int(t['en']), int(t['i']))] in excl_set: continue
            cap *= 1 + t['f']*(t['r'] - COST)
        out.append(cap)
    return np.array(out)

rest = terminal_excluding(trio_set)
rest_ntr = np.array([sum(1 for t in run['trades']
                         if evkey[(int(t['en']), int(t['i']))] not in trio_set) for run in runs])
print(f"DELETE_TRIO term_med={np.median(rest):.4f} p10={np.percentile(rest,10):.4f} "
      f"p90={np.percentile(rest,90):.4f} seeds_below1.44={int((rest<1.44).sum())}/30 (5437: 1.2688/1.2161/1.2688)")
assert abs(float(np.median(rest)) - 1.2688) < 5e-4
assert abs(float(np.percentile(rest, 10)) - 1.2161) < 5e-4
assert abs(float(np.percentile(rest, 90)) - 1.2688) < 5e-4
assert int((rest < 1.44).sum()) == 30
print("ASSERT anchors base=1.5274 delete_trio_med=1.2688 trio_share=0.4678 rest_avg_log=+0.226871 OK")

# ===== remaining basket: seed distribution =====
logrest = np.log(rest)
# identity: mean log rest terminal == rest avg_log (sum of per-event seed-mean logs)
assert abs(float(logrest.mean()) - rest_avglog) < 1e-12
print(f"REST_SEEDS trades_per_seed min={rest_ntr.min()} med={int(np.median(rest_ntr))} max={rest_ntr.max()} "
      f"term_min={rest.min():.4f} p10={np.percentile(rest,10):.4f} p25={np.percentile(rest,25):.4f} "
      f"med={np.median(rest):.4f} p75={np.percentile(rest,75):.4f} p90={np.percentile(rest,90):.4f} "
      f"max={rest.max():.4f} mean={rest.mean():.4f} log_mean={logrest.mean():+.6f} "
      f"log_med={np.median(logrest):+.6f} log_sd={logrest.std(ddof=1):.6f} "
      f"exp_log_mean={math.exp(logrest.mean()):.4f} "
      f"below1.44={int((rest<1.44).sum())}/30 below1.0={int((rest<1.0).sum())}/30 above1.0={int((rest>1.0).sum())}/30 "
      f"log_gap_to1.44_med={math.log(float(np.median(rest))/1.44):+.6f} "
      f"log_gap_to1.44_mean={logrest.mean()-math.log(1.44):+.6f} log_gap_to1.0_med={math.log(float(np.median(rest))):+.6f}")
print(f"REST_DISTINCT distinct_values={len(set(np.round(rest,10)))} "
      f"values={sorted(Counter(np.round(rest,4)).items())}")
# what still varies across seeds after deletion: only 2023-10-27 pick (5437 additive)
multi_days = {t: lst for t, lst in by.items() if len(lst) > 1}
oct_en = [t for t, lst in multi_days.items() if days[t] == '2023-10-27'][0]
oct_groups = {}
for sd in range(30):
    oct_groups.setdefault(ev[seed_pick[(sd, oct_en)]]['sym'], []).append(sd)
for sym, seeds in sorted(oct_groups.items(), key=lambda kv: -len(kv[1])):
    vals = rest[seeds]
    n_oct = evkey[(oct_en, [x['i'] for x in by[oct_en] if x['sym'] == sym][0])]
    print(f"REST_BY_OCT27 pick={sym} n={len(seeds)}/30 seeds={seeds} net={net[n_oct]:+.6f} "
          f"incl={incl[n_oct]}/30 avg_log={logc_avg[n_oct]:+.6f} rest_term_med={np.median(vals):.4f} "
          f"rest_term_min={vals.min():.4f} rest_term_max={vals.max():.4f} "
          f"rest_log_mean={np.log(vals).mean():+.6f}")
# exact additive: logrest = const_rest + oct27 cond log
oct_cond = np.array([math.log(1+ev[seed_pick[(sd,oct_en)]]['f']*net[seed_pick[(sd,oct_en)]])
                     for sd in range(30)])
const_rest = logrest - oct_cond
print(f"REST_ADDITIVE const={const_rest.mean():+.6f} const_sd={const_rest.std(ddof=1):.6f} "
      f"var_logrest={logrest.var(ddof=1):.6f} var_oct27={oct_cond.var(ddof=1):.6f} "
      f"(seed dispersion after deletion is solely 2023-10-27 three-way draw)")
assert const_rest.std(ddof=1) < 1e-12
# feb pick group should no longer separate rest except via oct27 correlation: report medians
en_feb = ev[trio[0]]['en']
for n in trio:
    seeds = [sd for sd in range(30) if seed_pick[(sd, en_feb)] == n]
    print(f"REST_BY_DELETED_FEBPICK deleted={ev[n]['sym']} n={len(seeds)}/30 "
          f"rest_term_med={np.median(rest[seeds]):.4f} rest_log_mean={logrest[seeds].mean():+.6f}")

# ===== remaining: yearly sub-products / contributions =====
rest_ev = [n for n in range(len(ev)) if n not in trio_set]
print(f"REST_EVENTS n={len(rest_ev)} incl_pos={int((incl[rest_ev]>0).sum())} incl_zero={int((incl[rest_ev]==0).sum())} "
      f"net_sum={net[rest_ev].sum():+.6f} pos_n={int((net[rest_ev]>0).sum())} "
      f"pos_sum={net[rest_ev][net[rest_ev]>0].sum():+.6f} neg_n={int((net[rest_ev]<=0).sum())} "
      f"neg_sum={net[rest_ev][net[rest_ev]<=0].sum():+.6f} win={float((net[rest_ev]>0).mean()):.4f} "
      f"avg_log_pos_sum={logc_avg[rest_ev][logc_avg[rest_ev]>0].sum():+.6f} "
      f"avg_log_neg_sum={logc_avg[rest_ev][logc_avg[rest_ev]<0].sum():+.6f}")
year_rows = {}
for y in sorted(set(yr.tolist())):
    ev_y = [n for n in rest_ev if yr[n] == y]
    # per-seed yearly sub-product (rest trades only); 1.0 if none that year
    vals = []
    for run in runs:
        cap = 1.0; cnt = 0
        for t in run['trades']:
            n = evkey[(int(t['en']), int(t['i']))]
            if n in trio_set or t['yr'] != y: continue
            cap *= 1 + t['f']*(t['r'] - COST); cnt += 1
        vals.append(cap if cnt else np.nan)
    vals = np.array(vals, float)
    avg_y = float(logc_avg[ev_y].sum()) if ev_y else 0.0
    year_rows[y] = (vals, avg_y, ev_y)
    print(f"REST_YEAR {y} rest_events={len(ev_y)} incl_pos={int((incl[ev_y]>0).sum()) if ev_y else 0} "
          f"trades_per_seed_med={float(np.median([sum(1 for t in run['trades'] if t['yr']==y and evkey[(int(t['en']),int(t['i']))] not in trio_set) for run in runs])):.0f} "
          f"seeds_with_trade={int(np.sum(~np.isnan(vals)))}/30 "
          f"subprod_med={np.nanmedian(vals):.4f} subprod_p10={np.nanpercentile(vals,10):.4f} "
          f"subprod_p90={np.nanpercentile(vals,90):.4f} log_mean={np.nanmean(np.log(vals)):+.6f} "
          f"avg_log={avg_y:+.6f} share_rest_avg_log={avg_y/rest_avglog:+.4f} "
          f"net_sum_events={net[ev_y].sum() if ev_y else 0.0:+.6f} "
          f"avg_log_pos={logc_avg[ev_y][logc_avg[ev_y]>0].sum() if ev_y else 0.0:+.6f} "
          f"avg_log_neg={logc_avg[ev_y][logc_avg[ev_y]<0].sum() if ev_y else 0.0:+.6f}")
# check: yearly avg_log sums to rest; per-seed product of yearly subprods = rest terminal
assert abs(sum(v[1] for v in year_rows.values()) - rest_avglog) < 1e-12
prod_check = np.ones(30)
for y, (vals, _, _) in year_rows.items():
    prod_check *= np.where(np.isnan(vals), 1.0, vals)
assert np.max(np.abs(prod_check - rest)) < 1e-12
med_prod = float(np.prod([np.nanmedian(v[0]) for v in year_rows.values()]))
print(f"REST_YEAR_CHECK sum_year_avg_log={sum(v[1] for v in year_rows.values()):+.6f} (=rest_avg_log) "
      f"prod_of_year_medians={med_prod:.4f} vs rest_med={np.median(rest):.4f} "
      f"(medians need not multiply; per-seed yearly product identity asserted)")
for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
    vals = []
    for run in runs:
        cap = 1.0; cnt = 0
        for t in run['trades']:
            n = evkey[(int(t['en']), int(t['i']))]
            if n in trio_set or not cond(t['yr']): continue
            cap *= 1 + t['f']*(t['r'] - COST); cnt += 1
        vals.append(cap if cnt else np.nan)
    vals = np.array(vals, float)
    ev_seg = [n for n in rest_ev if cond(int(yr[n]))]
    print(f"REST_SEG {nm} subprod_med={np.nanmedian(vals):.4f} p10={np.nanpercentile(vals,10):.4f} "
          f"p90={np.nanpercentile(vals,90):.4f} avg_log={logc_avg[ev_seg].sum():+.6f} "
          f"share_rest_avg_log={logc_avg[ev_seg].sum()/rest_avglog:+.4f} rest_events={len(ev_seg)}")
# cumulative avg_log by year (mean-log path, not median path)
cum = 0.0
for y in sorted(year_rows):
    cum += year_rows[y][1]
    print(f"REST_CUMLOG through_{y} cum_avg_log={cum:+.6f} exp={math.exp(cum):.4f}")

# ===== remaining: top-trade concentration =====
order_rest = sorted(rest_ev, key=lambda n: -logc_avg[n])
pos_rest = [n for n in rest_ev if logc_avg[n] > 0]
pos_sum_rest = float(logc_avg[pos_rest].sum())
for k in (1, 3, 5, 10):
    topk = order_rest[:k]
    print(f"REST_TOPK k={k} avg_log_sum={logc_avg[topk].sum():+.6f} "
          f"share_rest_avg_log={logc_avg[topk].sum()/rest_avglog:+.4f} "
          f"share_rest_pos_avg_log={logc_avg[topk].sum()/pos_sum_rest:+.4f} "
          f"syms={[ev[n]['date']+':'+ev[n]['sym'] for n in topk]}")
hhi = float(np.sum((logc_avg[pos_rest]/pos_sum_rest)**2))
print(f"REST_HHI pos_avg_log_hhi={hhi:.4f} eff_n={1/hhi:.4f} pos_n={len(pos_rest)} "
      f"neg_n={int((logc_avg[rest_ev]<0).sum())} zero_n={int((logc_avg[rest_ev]==0).sum())}")
for rank, n in enumerate(order_rest[:10], 1):
    loo = terminal_excluding(trio_set | {n})
    print(f"REST_TOP{rank} {ev[n]['date']} {ev[n]['sym']} yr={int(yr[n])} net={net[n]:+.6f} "
          f"incl={incl[n]}/30 avg_log={logc_avg[n]:+.6f} share_rest={logc_avg[n]/rest_avglog:+.4f} "
          f"cum_share_rest={logc_avg[order_rest[:rank]].sum()/rest_avglog:+.4f} "
          f"loo_rest_med={np.median(loo):.4f} loo_below1.0={int((loo<1.0).sum())}/30")
# worst remaining contributors
for rank, n in enumerate(sorted(rest_ev, key=lambda n: logc_avg[n])[:5], 1):
    loo = terminal_excluding(trio_set | {n})
    print(f"REST_BOTTOM{rank} {ev[n]['date']} {ev[n]['sym']} yr={int(yr[n])} net={net[n]:+.6f} "
          f"incl={incl[n]}/30 avg_log={logc_avg[n]:+.6f} share_rest={logc_avg[n]/rest_avglog:+.4f} "
          f"loo_rest_med={np.median(loo):.4f}")
# how many rest trades individually exceed rest log gap above 1.0 / margin to 1.44
print(f"REST_MARGIN log_med_above1.0={math.log(float(np.median(rest))):+.6f} "
      f"n_rest_avg_log_gt_that={int((logc_avg[rest_ev]>math.log(float(np.median(rest)))).sum())} "
      f"log_gap_below1.44_med={math.log(1.44/float(np.median(rest))):+.6f} "
      f"n_rest_avg_log_gt_gap={int((logc_avg[rest_ev]>math.log(1.44/float(np.median(rest)))).sum())}")
# delete each remaining year from rest basket (mechanical)
for y in sorted(set(yr.tolist())):
    excl = trio_set | {n for n in rest_ev if yr[n] == y}
    vals = terminal_excluding(excl)
    print(f"REST_DELETE_YEAR {y} term_med={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} "
          f"p90={np.percentile(vals,90):.4f} below1.0={int((vals<1.0).sum())}/30")

# ===== P2 ingredients (same as 5437, original basket) =====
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
    v = term_med2(sl); print(f"TIER632 slip={sl:.3%} med={v:.4f} vs5437={exp:.4f}")
    assert abs(v-exp) < 5e-4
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
for c in (0.0025, 0.005, 0.01):
    vals = [float(np.prod([1+t['f']*(t['r']-c) for t in run['trades']])) for run in runs]
    print(f"COST632 cost={c:.2%} med={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} p90={np.percentile(vals,90):.4f}")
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
print("TRIALS: 0 new parameter sets (descriptive rest-basket audit only, no selection/filter); cumulative historical trials 632 per topic record, not re-verified here")
print("formal_pass=0 (632 rest-basket composition audit only, freeze unchanged, no pass report)")
print("DONE 5442")
