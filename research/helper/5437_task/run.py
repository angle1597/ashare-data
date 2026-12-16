#!/usr/bin/env python3
"""5437 632的2024-02-06三选一构成审计(续5432,只审计不改冻结,formal_pass=0):
三笔逐笔/种子抽选与avg_log占0.4678构成。
口径复用5432/5427/632冻结:中标后31-365日内增持计划x低位冷票,信号日开盘买持5日
(封跌停/停牌顺延),单仓位顺序篮子30种子,往返成本0.5%;净收益@0.5%=毛r-0.005;
avg_log=该事件在30种子篮子中log(1+f*(r-0.005))贡献的种子平均(未入选=0)。
审计:三笔逐笔(入场/离场/路径/f/条件log)、avg_log=p_incl*cond_log恒等分解与
等概率10/10/10对照、种子抽选名单与计数、强制换票机械反事实(其余已选交易固定,
非新策略)、与另一多候选日2023-10-27抽选的交叉与终值方差分解、2024-02-08被占用
阻断核对、删三笔敏感性。断言复现5432关键数。不改冻结、不扫阈值、不选股、不报过线。"""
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
seed_pick = {}  # (seed, entry_en) -> event idx
for sd, run in enumerate(runs):
    for t in run['trades']:
        n = evkey[(int(t['en']), int(t['i']))]
        incl[n] += 1; logc[n] += math.log(1 + t['f']*(t['r'] - COST))
        seed_pick[(sd, int(t['en']))] = n
logc_avg = logc / 30.0
print(f"AVGLOG total_per_seed={logc_avg.sum():+.6f} pos_sum={logc_avg[logc_avg>0].sum():+.6f} "
      f"neg_sum={logc_avg[logc_avg<0].sum():+.6f} zero_n={int((logc_avg==0).sum())}")
assert abs(logc_avg.sum() - 0.426296) < 1e-6

# ===== trio identification + repro 5432 =====
trio = [n for n, x in enumerate(ev) if x['date'] == '2024-02-06']
trio.sort(key=lambda n: -net[n])
assert len(trio) == 3
order_net = np.argsort(-net); order_log = np.argsort(-logc_avg)
rank_net = {int(n): k+1 for k, n in enumerate(order_net)}
rank_log = {int(n): k+1 for k, n in enumerate(order_log)}
trio_avglog = float(logc_avg[trio].sum()); total_avglog = float(logc_avg.sum())
print(f"TRIO_SUM n=3 net_sum={net[trio].sum():+.6f} share_net_sum={net[trio].sum()/net_sum:+.4f} "
      f"avg_log_sum={trio_avglog:+.6f} avg_log_share_total={trio_avglog/total_avglog:+.4f} "
      f"avg_log_share_pos_sum={trio_avglog/logc_avg[logc_avg>0].sum():+.4f} "
      f"rest_avg_log={total_avglog-trio_avglog:+.6f} rest_share={(total_avglog-trio_avglog)/total_avglog:+.4f} "
      f"incl_total={int(incl[trio].sum())}/90 per_seed_exactly_one="
      f"{all(sum(1 for t in run['trades'] if evkey[(int(t['en']),int(t['i']))] in trio)==1 for run in runs)}")
assert abs(trio_avglog - 0.199426) < 1e-6 and abs(trio_avglog/total_avglog - 0.4678) < 5e-5
assert sorted(incl[trio].tolist()) == [9, 9, 12]
print("ASSERT trio avg_log_sum=+0.199426 share=0.4678 incl=9/12/9 (5432) OK")

# ===== per-trade audit =====
cond_log = {}
for n in trio:
    x = ev[n]; en, ex, i = x['en'], x['ex'], x['i']
    o = float(O[en, i]); prev = float(Cf[en-1, i]); exc = float(Cf[ex, i])
    shares = int(round(x['f']*CAP/o/100.0))*100
    fac = 1 + x['f']*net[n]; cl = math.log(fac); cond_log[n] = cl
    # identity: avg_log = (incl/30)*cond_log exactly (f,r fixed across seeds)
    assert abs(logc_avg[n] - incl[n]/30.0*cl) < 1e-12
    print(f"TRIO {x['sym']} rank_net={rank_net[n]}/35 rank_avg_log={rank_log[n]}/35 "
          f"entry={x['date']} open={o:.4f} prev_close={prev:.4f} open_gap={o/prev-1:+.4f} "
          f"exit={days[ex]} exit_close={exc:.4f} hold_span_days={ex-en} defer={ex-(en+4)} "
          f"shares={shares} f={x['f']:.4f} gross_r={r[n]:+.6f} net@0.5%={net[n]:+.6f} "
          f"share_net_sum={net[n]/net_sum:+.4f} factor={fac:.6f} cond_log={cl:+.6f} "
          f"incl={incl[n]}/30 p_incl={incl[n]/30:.4f} avg_log={logc_avg[n]:+.6f} "
          f"share_trio_avg_log={logc_avg[n]/trio_avglog:+.4f} share_total_avg_log={logc_avg[n]/total_avglog:+.4f} "
          f"equal_p_avg_log={cl/3:+.6f} draw_deviation={logc_avg[n]-cl/3:+.6f}")
    path = ",".join(f"{days[d]}:{float(Cf[d,i])/o-1:+.4f}" for d in range(en, ex+1))
    print(f"TRIO_PATH {x['sym']} close_vs_entry_open {path}")
eq_total = sum(cond_log[n]/3 for n in trio)
print(f"EQUAL_P if_incl_10_10_10 avg_log_sum={eq_total:+.6f} share_total={eq_total/total_avglog:+.4f} "
      f"actual_minus_equal={trio_avglog-eq_total:+.6f} "
      f"cond_log_mean={np.mean(list(cond_log.values())):+.6f} cond_log_min={min(cond_log.values()):+.6f} "
      f"cond_log_max={max(cond_log.values()):+.6f} cond_log_range={max(cond_log.values())-min(cond_log.values()):.6f} "
      f"net_max_min_ratio={net[trio].max()/net[trio].min():.4f}")
# realised per-seed trio log contribution distribution
realised = []
for sd in range(30):
    n = seed_pick[(sd, ev[trio[0]]['en'])]
    realised.append(cond_log[n])
realised = np.array(realised)
print(f"REALISED trio_log_per_seed mean={realised.mean():+.6f} (=trio avg_log_sum) "
      f"sd={realised.std(ddof=1):.6f} min={realised.min():+.6f} med={np.median(realised):+.6f} "
      f"max={realised.max():+.6f} vs_rest_avg_log={total_avglog-trio_avglog:+.6f} "
      f"vs_margin_log={math.log(float(np.median(base))/1.44):.6f} "
      f"trio_over_margin={trio_avglog/math.log(float(np.median(base))/1.44):.4f}")

# ===== seed selection =====
en_feb = ev[trio[0]]['en']
for n in trio:
    seeds = [sd for sd in range(30) if seed_pick[(sd, en_feb)] == n]
    vals = base[seeds]
    print(f"SEEDS pick={ev[n]['sym']} n={len(seeds)}/30 seeds={seeds} "
          f"term_med={np.median(vals):.4f} term_mean={vals.mean():.4f} "
          f"term_min={vals.min():.4f} term_max={vals.max():.4f} "
          f"log_term_mean={np.log(vals).mean():+.6f}")
chi2 = sum((incl[n]-10)**2/10 for n in trio)
print(f"SEEDCOUNT expected=10/10/10 actual={[int(incl[n]) for n in trio]} chi2_df2={chi2:.4f} "
      f"p_approx={math.exp(-chi2/2):.4f} (descriptive, rng=default_rng(seed) integers(3) at this day "
      f"after prior single/multi-candidate draws; not a fairness test of strategy)")

# ===== forced-swap mechanical counterfactual (other trades fixed) =====
def term_force(force_n):
    out = []
    for run in runs:
        cap = 1.0
        for t in run['trades']:
            n = evkey[(int(t['en']), int(t['i']))]
            if n in trio:
                x = ev[force_n]; cap *= 1 + x['f']*net[force_n]
            else:
                cap *= 1 + t['f']*(t['r'] - COST)
        out.append(cap)
    return np.array(out)
for n in trio:
    vals = term_force(n)
    print(f"FORCE_PICK {ev[n]['sym']} all30 term_med={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} "
          f"p90={np.percentile(vals,90):.4f} log_mean={np.log(vals).mean():+.6f} "
          f"seeds_below1.44={int((vals<1.44).sum())}/30")
# delete trio
vals_del = []
for run in runs:
    cap = 1.0
    for t in run['trades']:
        if evkey[(int(t['en']), int(t['i']))] in trio: continue
        cap *= 1 + t['f']*(t['r'] - COST)
    vals_del.append(cap)
vals_del = np.array(vals_del)
print(f"DELETE_TRIO term_med={np.median(vals_del):.4f} p10={np.percentile(vals_del,10):.4f} "
      f"p90={np.percentile(vals_del,90):.4f} seeds_below1.44={int((vals_del<1.44).sum())}/30 (5432: 1.2688)")
assert abs(float(np.median(vals_del)) - 1.2688) < 5e-4
for n in trio:  # leave-one-out of each trio member (only its seeds lose factor)
    vals = []
    for run in runs:
        cap = 1.0
        for t in run['trades']:
            if evkey[(int(t['en']), int(t['i']))] == n: continue
            cap *= 1 + t['f']*(t['r'] - COST)
        vals.append(cap)
    vals = np.array(vals)
    print(f"LOO_TRIO delete={ev[n]['sym']} term_med={np.median(vals):.4f} "
          f"seeds_below1.44={int((vals<1.44).sum())}/30")

# ===== other multi-candidate taken day + variance decomposition =====
multi_days = {t: lst for t, lst in by.items() if len(lst) > 1}
print(f"MULTI_DAYS n={len(multi_days)} " + ",".join(
    f"{days[t]}:cands{len(lst)}/incl{[int(incl[evkey[(t,x['i'])]]) for x in lst]}"
    for t, lst in sorted(multi_days.items())))
logterm = np.log(base)
print(f"TERMINAL distinct_values={len(set(np.round(base,10)))} med={np.median(base):.4f} "
      f"log_mean={logterm.mean():+.6f} log_sd={logterm.std(ddof=1):.6f} "
      f"values={sorted(Counter(np.round(base,4)).items())}")
def eta2(groups):
    grand = logterm.mean(); ss_tot = float(((logterm-grand)**2).sum())
    ss_b = sum(len(v)*(logterm[v].mean()-grand)**2 for v in groups.values())
    return ss_b/ss_tot if ss_tot > 0 else float('nan')
feb_groups = {ev[n]['sym']: [sd for sd in range(30) if seed_pick[(sd, en_feb)] == n] for n in trio}
print(f"VARDECOMP log_terminal eta2_feb06_pick={eta2(feb_groups):.4f}")
for t, lst in sorted(multi_days.items()):
    if t == en_feb: continue
    taken_seeds = [sd for sd in range(30) if (sd, t) in seed_pick]
    grp = {}
    for sd in taken_seeds:
        grp.setdefault(ev[seed_pick[(sd, t)]]['sym'], []).append(sd)
    print(f"VARDECOMP other_day={days[t]} taken_seeds={len(taken_seeds)}/30 "
          f"groups={ {k: len(v) for k, v in grp.items()} } eta2={eta2(grp):.4f} "
          f"crosstab_feb_x_this=" + ",".join(
              f"{ev[seed_pick[(sd,en_feb)]]['sym'][-6:]}x{ev[seed_pick[(sd,t)]]['sym'][-6:]}"
              for sd in range(30) if (sd, t) in seed_pick))

# exact additive log decomposition: logterm = const + feb_cond + oct27_cond
oct_en=[t for t,lst in multi_days.items() if days[t]=='2023-10-27'][0]
oct_cond=np.array([math.log(1+ev[seed_pick[(sd,oct_en)]]['f']*net[seed_pick[(sd,oct_en)]]) for sd in range(30)])
const=logterm-realised-oct_cond
print(f"ADDITIVE const_min={const.min():+.6f} const_max={const.max():+.6f} const_sd={const.std(ddof=1):.6f} "
      f"var_logterm={logterm.var(ddof=1):.6f} var_feb={realised.var(ddof=1):.6f} var_oct27={oct_cond.var(ddof=1):.6f} "
      f"cov_feb_oct={np.cov(realised,oct_cond,ddof=1)[0,1]:+.6f} "
      f"var_feb_share={realised.var(ddof=1)/logterm.var(ddof=1):.4f} var_oct_share={oct_cond.var(ddof=1)/logterm.var(ddof=1):.4f}")
assert const.std(ddof=1) < 1e-12

# ===== 2024-02-08 blocked by occupancy =====
feb8 = [n for n, x in enumerate(ev) if x['date'] == '2024-02-08']
for n in feb8:
    x = ev[n]
    print(f"FEB08_BLOCKED {x['sym']} net={net[n]:+.6f} incl={incl[n]}/30 en={x['date']} "
      f"trio_ex={days[ev[trio[0]]['ex']]} trio_ex_all_same={len(set(ev[m]['ex'] for m in trio))==1} "
      f"en_le_free_all_seeds={all(x['en'] <= ev[seed_pick[(sd,en_feb)]]['ex'] for sd in range(30))}")
assert all(incl[n] == 0 for n in feb8)

# ===== P2 ingredients (same as 5432) =====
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
    v = term_med2(sl); print(f"TIER632 slip={sl:.3%} med={v:.4f} vs5432={exp:.4f}")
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
print("TRIALS: 0 new parameter sets (descriptive trio/seed audit only, no selection); cumulative historical trials 632 per topic record, not re-verified here")
print("formal_pass=0 (632 trio composition audit only, freeze unchanged, no pass report)")
print("DONE 5437")
