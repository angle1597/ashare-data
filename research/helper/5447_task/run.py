#!/usr/bin/env python3
"""5447 632余篮子top2构成审计(续5442,只审计不改冻结,formal_pass=0):
余篮子(整删2024-02-06三笔后)top2累计占余avg_log 0.9595,审计两笔的种子入选
与年份构成。口径复用5442/5437/632冻结:中标后31-365日内增持计划x低位冷票,
信号日开盘买持5日(封跌停/停牌顺延),单仓位顺序篮子30种子,往返成本0.5%;
净收益@0.5%=毛r-0.005;avg_log=该事件在30种子篮子中log(1+f*(r-0.005))贡献的
种子平均(未入选=0)。余篮子=机械整删2024-02-06三笔因子、不重跑占用/替补;
删top1/top2同为机械删因子敏感性,非新策略、不立过滤、不扫阈值、不报过线。"""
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
yr = np.array([x['yr'] for x in ev])
print(f"NET win@0.5%={(net>0).mean():.4f} net_sum={net.sum():+.6f}")
assert abs(float(net.sum()) - 1.428514) < 1e-6
evkey = {(int(x['en']), int(x['i'])): n for n, x in enumerate(ev)}
incl = np.zeros(len(ev), int); logc = np.zeros(len(ev))
seed_log = np.zeros((30, len(ev)))  # per-seed log contribution, 0 if not picked
for sd, run in enumerate(runs):
    for t in run['trades']:
        n = evkey[(int(t['en']), int(t['i']))]
        v = math.log(1 + t['f']*(t['r'] - COST))
        incl[n] += 1; logc[n] += v; seed_log[sd, n] = v
logc_avg = logc / 30.0
total_avglog = float(logc_avg.sum())
print(f"AVGLOG total_per_seed={total_avglog:+.6f} pos_sum={logc_avg[logc_avg>0].sum():+.6f} "
      f"neg_sum={logc_avg[logc_avg<0].sum():+.6f} zero_n={int((logc_avg==0).sum())}")
assert abs(total_avglog - 0.426296) < 1e-6

trio = [n for n, x in enumerate(ev) if x['date'] == '2024-02-06']
trio_set = set(trio)
assert len(trio) == 3 and sorted(incl[trio].tolist()) == [9, 9, 12]
rest_avglog = total_avglog - float(logc_avg[trio].sum())
print(f"TRIO avg_log_sum={logc_avg[trio].sum():+.6f} share_total={logc_avg[trio].sum()/total_avglog:+.4f} "
      f"rest_avg_log={rest_avglog:+.6f}")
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
print(f"DELETE_TRIO term_med={np.median(rest):.4f} p10={np.percentile(rest,10):.4f} "
      f"p90={np.percentile(rest,90):.4f} mean={rest.mean():.4f} seeds_below1.44={int((rest<1.44).sum())}/30")
assert abs(float(np.median(rest)) - 1.2688) < 5e-4
rest_ev = [n for n in range(len(ev)) if n not in trio_set]
order_rest = sorted(rest_ev, key=lambda n: -logc_avg[n])
top2 = order_rest[:2]
top2_sum = float(logc_avg[top2].sum())
print(f"TOP2_SUM avg_log_sum={top2_sum:+.6f} share_rest_avg_log={top2_sum/rest_avglog:+.4f} "
      f"share_total_avg_log={top2_sum/total_avglog:+.4f} "
      f"syms={[ev[n]['date']+':'+ev[n]['sym'] for n in top2]}")
assert abs(top2_sum/rest_avglog - 0.9595) < 5e-5
print("ASSERT anchors base=1.5274 delete_trio_med=1.2688 rest_avg_log=+0.226871 top2_share_rest=0.9595 OK")

# ===== top2 each: seed inclusion / year composition =====
pos_rest_sum = float(logc_avg[[n for n in rest_ev if logc_avg[n] > 0]].sum())
neg_rest_sum = float(logc_avg[[n for n in rest_ev if logc_avg[n] < 0]].sum())
for rank, n in enumerate(top2, 1):
    x = ev[n]; y = int(yr[n])
    ev_y = [m for m in rest_ev if yr[m] == y]
    year_avg = float(logc_avg[ev_y].sum())
    year_pos = float(logc_avg[[m for m in ev_y if logc_avg[m] > 0]].sum())
    cond_log = math.log(1 + x['f']*net[n])
    loo = terminal_excluding(trio_set | {n})
    # same symbol elsewhere in rest events
    same = [m for m in rest_ev if ev[m]['sym'] == x['sym']]
    print(f"TOP{rank} {x['date']} {x['sym']} yr={y} exit={days[x['ex']]} gross_r={r[n]:+.6f} "
          f"net@0.5%={net[n]:+.6f} f={x['f']:.4f} factor={1+x['f']*net[n]:.4f} cond_log={cond_log:+.6f} "
          f"incl={incl[n]}/30 avg_log={logc_avg[n]:+.6f} share_rest={logc_avg[n]/rest_avglog:+.4f} "
          f"cum_share_rest={logc_avg[top2[:rank]].sum()/rest_avglog:+.4f} "
          f"share_rest_pos={logc_avg[n]/pos_rest_sum:+.4f}")
    print(f"TOP{rank}_SEED per_seed_log_min={seed_log[:,n].min():+.6f} max={seed_log[:,n].max():+.6f} "
          f"sd={seed_log[:,n].std(ddof=1):.6f} seeds_picked={int((seed_log[:,n]!=0).sum())}/30 "
          f"entry_day_candidates={len(by[x['en']])} "
          f"(seed draw contributes zero dispersion iff sd=0 and incl=30/30)")
    print(f"TOP{rank}_YEAR yr={y} rest_events={len(ev_y)} incl_pos={int((incl[ev_y]>0).sum())} "
          f"year_avg_log={year_avg:+.6f} share_year_avg_log={logc_avg[n]/year_avg:+.4f} "
          f"year_pos_avg_log={year_pos:+.6f} share_year_pos={logc_avg[n]/year_pos:+.4f} "
          f"year_ex_this_avg_log={year_avg-logc_avg[n]:+.6f} "
          f"year_net_sum_events={net[ev_y].sum():+.6f}")
    print(f"TOP{rank}_SYMBOL same_sym_rest_events={len(same)} "
          f"dates={[ev[m]['date'] for m in same]} incl={[int(incl[m]) for m in same]} "
          f"avg_log_sum={logc_avg[same].sum():+.6f} share_rest={logc_avg[same].sum()/rest_avglog:+.4f}")
    print(f"TOP{rank}_LOO delete_this_only_rest_med={np.median(loo):.4f} p10={np.percentile(loo,10):.4f} "
          f"p90={np.percentile(loo,90):.4f} mean={loo.mean():.4f} below1.0={int((loo<1.0).sum())}/30 "
          f"below1.44={int((loo<1.44).sum())}/30")

# joint seed contribution of top2
joint = seed_log[:, top2].sum(axis=1)
print(f"TOP2_SEED_JOINT per_seed_log_sum_min={joint.min():+.6f} max={joint.max():+.6f} "
      f"mean={joint.mean():+.6f} sd={joint.std(ddof=1):.6f} "
      f"seeds_with_both={int(((seed_log[:,top2]!=0).sum(axis=1)==2).sum())}/30")
# segment composition: both top2 in 2021-23
for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
    ev_seg = [n for n in rest_ev if cond(int(yr[n]))]
    seg_avg = float(logc_avg[ev_seg].sum())
    seg_top2 = float(logc_avg[[n for n in top2 if cond(int(yr[n]))]].sum())
    print(f"TOP2_SEG {nm} rest_events={len(ev_seg)} seg_avg_log={seg_avg:+.6f} "
          f"share_rest={seg_avg/rest_avglog:+.4f} top2_in_seg={sum(1 for n in top2 if cond(int(yr[n])))} "
          f"top2_avg_log={seg_top2:+.6f} share_seg={seg_top2/seg_avg if seg_avg else float('nan'):+.4f} "
          f"seg_ex_top2_avg_log={seg_avg-seg_top2:+.6f}")

# ===== rest ex top2 =====
ex2 = terminal_excluding(trio_set | set(top2))
ex2_avglog = rest_avglog - top2_sum
assert abs(float(np.log(ex2).mean()) - ex2_avglog) < 1e-12
print(f"REST_EX_TOP2 avg_log={ex2_avglog:+.6f} share_rest={ex2_avglog/rest_avglog:+.4f} "
      f"term_med={np.median(ex2):.4f} p10={np.percentile(ex2,10):.4f} p25={np.percentile(ex2,25):.4f} "
      f"p75={np.percentile(ex2,75):.4f} p90={np.percentile(ex2,90):.4f} min={ex2.min():.4f} max={ex2.max():.4f} "
      f"mean={ex2.mean():.4f} exp_log_mean={math.exp(np.log(ex2).mean()):.4f} "
      f"log_med={np.median(np.log(ex2)):+.6f} log_sd={np.log(ex2).std(ddof=1):.6f} "
      f"below1.0={int((ex2<1.0).sum())}/30 above1.0={int((ex2>1.0).sum())}/30 below1.44={int((ex2<1.44).sum())}/30 "
      f"distinct={sorted(Counter(np.round(ex2,4)).items())}")
rem = [n for n in rest_ev if n not in set(top2)]
rem_pos = [n for n in rem if logc_avg[n] > 0]; rem_neg = [n for n in rem if logc_avg[n] < 0]
print(f"REST_EX_TOP2_COMP events={len(rem)} incl_pos={int((incl[rem]>0).sum())} incl_zero={int((incl[rem]==0).sum())} "
      f"pos_avg_log_n={len(rem_pos)} pos_sum={logc_avg[rem_pos].sum():+.6f} "
      f"neg_avg_log_n={len(rem_neg)} neg_sum={logc_avg[rem_neg].sum():+.6f} "
      f"net_sum_events={net[rem].sum():+.6f} win={float((net[rem]>0).mean()):.4f}")
print(f"TOP2_VS_REST pos_rest_sum={pos_rest_sum:+.6f} top2_share_pos={top2_sum/pos_rest_sum:+.4f} "
      f"neg_rest_sum={neg_rest_sum:+.6f} top2_over_abs_neg={top2_sum/abs(neg_rest_sum):.4f} "
      f"rest_pos_n={int((logc_avg[rest_ev]>0).sum())} rest_neg_n={int((logc_avg[rest_ev]<0).sum())}")
hhi_ex2 = float(np.sum((logc_avg[rem_pos]/logc_avg[rem_pos].sum())**2))
print(f"REST_EX_TOP2_HHI pos_hhi={hhi_ex2:.4f} eff_n={1/hhi_ex2:.4f} (5442 rest incl top2: hhi=0.1216 eff_n=8.2255)")
for rank, n in enumerate(sorted(rem, key=lambda m: -logc_avg[m])[:5], 1):
    print(f"EX2_TOP{rank} {ev[n]['date']} {ev[n]['sym']} yr={int(yr[n])} net={net[n]:+.6f} "
          f"incl={incl[n]}/30 avg_log={logc_avg[n]:+.6f} share_ex2_avg_log="
          f"{logc_avg[n]/ex2_avglog if ex2_avglog else float('nan'):+.4f}")
for y in sorted(set(yr.tolist())):
    ev_y = [n for n in rest_ev if yr[n] == y]
    ev_y_ex2 = [n for n in rem if yr[n] == y]
    print(f"YEAR_EX_TOP2 {y} rest_events={len(ev_y)} top2_in_year={sum(1 for n in top2 if yr[n]==y)} "
          f"year_avg_log={logc_avg[ev_y].sum():+.6f} year_ex_top2_avg_log={logc_avg[ev_y_ex2].sum() if ev_y_ex2 else 0.0:+.6f} "
          f"share_rest_ex2={ (logc_avg[ev_y_ex2].sum() if ev_y_ex2 else 0.0)/ex2_avglog:+.4f}")
# cumulative rest avg_log path with/without top2 years noted
cum = 0.0; cum_ex2 = 0.0
for y in sorted(set(yr.tolist())):
    cum += float(logc_avg[[n for n in rest_ev if yr[n]==y]].sum())
    cum_ex2 += float(logc_avg[[n for n in rem if yr[n]==y]].sum())
    print(f"CUMLOG through_{y} rest={cum:+.6f} exp={math.exp(cum):.4f} ex_top2={cum_ex2:+.6f} exp_ex2={math.exp(cum_ex2):.4f}")

# ===== P2 ingredients (original basket, same as 5442) =====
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
    v = term_med2(sl); print(f"TIER632 slip={sl:.3%} med={v:.4f} vs5442={exp:.4f}")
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
print("TRIALS: 0 new parameter sets (descriptive top2 audit only, no selection/filter); cumulative historical trials 632 per topic record, not re-verified here")
print("formal_pass=0 (632 rest-basket top2 audit only, freeze unchanged, no pass report)")
print("DONE 5447")
