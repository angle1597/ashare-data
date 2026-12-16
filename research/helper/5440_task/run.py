#!/usr/bin/env python3
"""5440 548其余147笔抵消构成审计(续5435): 余量仅占6.32%的正负笔/年份构成.
只审计不立过滤, formal_pass=0.
口径完全复用5435/5430/5425: 548全部可买事件153, 目标3笔(2026-08-03 sh600641/
2025-04-28 sh600678/2024-04-26 sz002494)全剔=余篮子150笔(置现金不补位,每种子26笔),
top3余笔(2021-08-30 sh600604/2022-05-05 sh600732/2022-05-05 sz002933,5430事后排序)
再剔=其余147笔. 净收益@0.5%=毛收益-0.005, 每笔平均log=入选种子数/30*log(1+f*净收益),
份额分母=30种子平均log余篮子. 本项只拆147笔正/负笔数与平均log贡献、逐年构成、
入选率分布、最大正/负笔、抵消比; 不扫阈值/不立过滤/不报过线."""
import datetime as dt, math
from collections import Counter
import numpy as np

def iso_week(s):
    y, w, _ = dt.date.fromisoformat(s).isocalendar(); return (y, w)

src = open('/home/hatch/workspace/18w-work/548_qturn_lowcold.py').read()
g = {}; exec(src[:src.index('out=dict(funnel=funnel')], g)
days, syms = g['days'], g['syms']
by, sk = g['build'](5)
ev = [x for v in by.values() for x in v]
runs = [g['basket'](by, sd) for sd in range(30)]
base = np.array([r['terminal'] for r in runs])
assert len(ev) == 153
assert abs(float(np.median(base)) - 1.9259) < 5e-4, np.median(base)
evkey = {(int(x['en']), int(x['i'])): n for n, x in enumerate(ev)}

def basket_vals(drop_idx, cost=0.005):
    vals = []
    for run in runs:
        keep = [t for t in run['trades'] if evkey[(int(t['en']), int(t['i']))] not in drop_idx]
        vals.append(float(np.prod([1 + t['f']*(t['r']-cost) for t in keep])) if keep else 1.0)
    return np.array(vals)

tz = np.load('/home/hatch/workspace/18w-work/turn_aligned_v2.npz', allow_pickle=True)
TURN = tz['turn'].astype(float)
assert list(tz['days']) == days and list(tz['syms']) == syms
en = np.array([x['en'] for x in ev]); ii = np.array([x['i'] for x in ev])
r = np.array([x['r'] for x in ev]); net = r - 0.005
turn = TURN[en - 1, ii]; assert np.isfinite(turn).all()
thr = float(np.percentile(turn, 90)); hi = turn >= thr
assert int(hi.sum()) == 16 and abs(thr - 5.6304) < 5e-4

def find(date, sym):
    cand = [n for n, x in enumerate(ev) if x['date'] == date and syms[x['i']] == sym]
    assert len(cand) == 1, (date, sym, cand); return cand[0]

trio = [find('2026-08-03', 'sh600641'), find('2025-04-28', 'sh600678'), find('2024-04-26', 'sz002494')]
top3 = [find('2021-08-30', 'sh600604'), find('2022-05-05', 'sh600732'), find('2022-05-05', 'sz002933')]
assert not set(top3) & set(trio) and not any(hi[n] for n in top3)

rem = basket_vals(set(trio))
# ---- 5435锚点断言 ----
assert abs(float(np.median(rem)) - 1.3230) < 5e-4
assert abs(float(np.percentile(rem, 10)) - 1.2097) < 5e-4
assert abs(float(np.percentile(rem, 90)) - 1.6713) < 5e-4

incl = np.zeros(len(ev), int); logc = np.zeros(len(ev))
for s, run in enumerate(runs):
    for t in run['trades']:
        n = evkey[(int(t['en']), int(t['i']))]
        incl[n] += 1; logc[n] += np.log(1 + t['f']*(t['r'] - 0.005))
logc_avg = logc / 30.0
mean_log_rem = float(np.log(rem).mean()); mean_log_base = float(np.log(base).mean())
assert abs(sum(logc_avg[n] for n in range(len(ev)) if n not in trio) - mean_log_rem) < 1e-9
rem_events = [n for n in range(len(ev)) if n not in trio]
ranked = sorted([n for n in rem_events if incl[n] > 0], key=lambda n: -logc_avg[n])
assert ranked[:3] == top3, [(ev[n]['date'], syms[ev[n]['i']]) for n in ranked[:3]]
top3_avg = float(logc_avg[top3].sum()); share3 = top3_avg / mean_log_rem
rest = [n for n in rem_events if n not in top3]
rest_avg = float(logc_avg[rest].sum()); rest_share = rest_avg / mean_log_rem
assert len(rest) == 147 and abs(top3_avg + rest_avg - mean_log_rem) < 1e-9
assert abs(top3_avg - 0.297909) < 5e-6 and abs(share3 - 0.9368) < 5e-4, (top3_avg, share3)
assert abs(rest_avg - 0.020106) < 5e-6 and abs(rest_share - 0.0632) < 5e-4, (rest_avg, rest_share)
assert abs(mean_log_rem - 0.318015) < 5e-6
pos = [n for n in rest if logc_avg[n] > 0]; neg = [n for n in rest if logc_avg[n] < 0]
ever = [n for n in rest if incl[n] > 0]; never = [n for n in rest if incl[n] == 0]
assert (len(ever), len(never), len(pos), len(neg)) == (58, 89, 32, 26)
assert abs(float(logc_avg[pos].sum()) - 0.287681) < 5e-6
assert abs(float(logc_avg[neg].sum()) - (-0.267575)) < 5e-6
# 分解恒等式: 每笔平均log = 入选率 * 单入选种子log; 符号由净收益决定(f>0)
for n in rest:
    assert ev[n]['f'] > 0
    assert abs(logc_avg[n] - incl[n]/30.0*np.log(1 + ev[n]['f']*net[n])) < 1e-12
    if incl[n] > 0:
        assert (logc_avg[n] > 0) == (net[n] > 0) and net[n] != 0
print(f"REPRO base_med={np.median(base):.4f} rem_med={np.median(rem):.4f} rem_p10={np.percentile(rem,10):.4f} "
      f"rem_p90={np.percentile(rem,90):.4f} mean_log_base={mean_log_base:+.6f} mean_log_rem={mean_log_rem:+.6f} "
      f"exp_mean_log_rem={np.exp(mean_log_rem):.4f} top3_avg_log={top3_avg:+.6f} top3_share={share3:+.4f} "
      f"rest147_avg_log={rest_avg:+.6f} rest_share={rest_share:+.4f} exp_rest={math.exp(rest_avg):.4f} thr%={thr:.4f}")
for c in (0.0025, 0.005, 0.01):
    v = basket_vals(set(trio), c)
    lc = np.zeros(len(ev))
    for run in runs:
        for t in run['trades']:
            lc[evkey[(int(t['en']), int(t['i']))]] += np.log(1 + t['f']*(t['r'] - c))
    lc /= 30.0
    denom = float(np.log(v).mean())
    rp = [n for n in rest if lc[n] > 0]; rn = [n for n in rest if lc[n] < 0]
    print(f"REM-COST cost{c*100:.2f}% med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} "
          f"mean_log={denom:+.6f} top3_avg_log={lc[top3].sum():+.6f} top3_share={lc[top3].sum()/denom:+.4f} "
          f"rest147_avg_log={lc[rest].sum():+.6f} rest_share={lc[rest].sum()/denom:+.4f} "
          f"rest_pos_n={len(rp)} rest_pos={lc[rp].sum():+.6f} rest_neg_n={len(rn)} rest_neg={lc[rn].sum():+.6f}")

# ===== 其余147笔: 正/负构成与抵消比 =====
print("== REST147 pos/neg offset ==")
pos_sum = float(logc_avg[pos].sum()); neg_sum = float(logc_avg[neg].sum())
gross = pos_sum + abs(neg_sum)
print(f"REST events=147 ever={len(ever)} never={len(never)} pos_n={len(pos)} pos_avg_log={pos_sum:+.6f} "
      f"neg_n={len(neg)} neg_avg_log={neg_sum:+.6f} zero_n={len(never)} net_avg_log={rest_avg:+.6f}")
print(f"OFFSET pos_over_absneg={pos_sum/abs(neg_sum):.4f} net_over_gross_abs={rest_avg/gross:+.4f} "
      f"gross_abs={gross:.6f} gross_over_net={gross/rest_avg:.4f} pos_share_gross={pos_sum/gross:.4f} "
      f"neg_share_gross={abs(neg_sum)/gross:.4f} cancelled_share_of_pos={abs(neg_sum)/pos_sum:.4f} "
      f"pos_mean_per_event={pos_sum/len(pos):+.6f} neg_mean_per_event={neg_sum/len(neg):+.6f} "
      f"net_mean_per_ever={rest_avg/len(ever):+.6f} net_mean_per147={rest_avg/147:+.6f}")
print(f"SHARES pos_share_of_denominator={pos_sum/mean_log_rem:+.4f} neg_share_of_denominator={neg_sum/mean_log_rem:+.4f} "
      f"net_share={rest_share:+.4f} top3_share={share3:+.4f} "
      f"rest_pos_vs_top3={pos_sum/top3_avg:.4f} rest_gross_vs_top3={gross/top3_avg:.4f}")
# 集中度(描述性): 正贡献前k / 负贡献后k 占各自和
pos_sorted = sorted(pos, key=lambda n: -logc_avg[n])
neg_sorted = sorted(neg, key=lambda n: logc_avg[n])
for k in (1, 3, 5, 10):
    print(f"CONC top{k}_pos_sum={logc_avg[pos_sorted[:k]].sum():+.6f} share_of_pos={logc_avg[pos_sorted[:k]].sum()/pos_sum:.4f} "
          f"bottom{k}_neg_sum={logc_avg[neg_sorted[:k]].sum():+.6f} share_of_absneg={abs(logc_avg[neg_sorted[:k]].sum())/abs(neg_sum):.4f} "
          f"top{k}_pos_plus_bottom{k}_neg={logc_avg[pos_sorted[:k]].sum()+logc_avg[neg_sorted[:k]].sum():+.6f}")
# 净收益符号构成(147全体, 含未入选): 入选与否 x 净收益正负
for tag, grp in (('ever', ever), ('never', never), ('all147', rest)):
    gp = [n for n in grp if net[n] > 0]; gn = [n for n in grp if net[n] < 0]
    print(f"NETSIGN {tag} n={len(grp)} net_pos_n={len(gp)} net_neg_n={len(gn)} "
          f"net_mean={net[grp].mean():+.6f} net_median={np.median(net[grp]):+.6f} "
          f"net_pos_mean={net[gp].mean() if gp else float('nan'):+.6f} net_neg_mean={net[gn].mean() if gn else float('nan'):+.6f}")

# ===== 逐年构成 =====
print("== REST147 by year ==")
years = sorted({ev[n]['yr'] for n in rest})
yr_net_sum = 0.0
for y in years:
    grp = [n for n in rest if ev[n]['yr'] == y]
    gp = [n for n in grp if logc_avg[n] > 0]; gn = [n for n in grp if logc_avg[n] < 0]
    gv = [n for n in grp if incl[n] > 0]
    ps, ns = float(logc_avg[gp].sum()) if gp else 0.0, float(logc_avg[gn].sum()) if gn else 0.0
    net_y = ps + ns; yr_net_sum += net_y
    gr = ps + abs(ns)
    print(f"YEAR {y} events={len(grp)} ever={len(gv)} never={len(grp)-len(gv)} pos_n={len(gp)} pos={ps:+.6f} "
          f"neg_n={len(gn)} neg={ns:+.6f} net={net_y:+.6f} share_of_denominator={net_y/mean_log_rem:+.4f} "
          f"share_of_rest_net={net_y/rest_avg:+.4f} gross_abs={gr:.6f} "
          f"pos_over_absneg={ps/abs(ns) if ns else float('nan'):.4f} net_over_gross={net_y/gr if gr else float('nan'):+.4f} "
          f"incl_sum={int(incl[grp].sum())} incl_mean={incl[grp].mean():.4f}")
assert abs(yr_net_sum - rest_avg) < 1e-9
for name, m in (('2021-23', lambda y: y <= 2023), ('2024-26', lambda y: y >= 2024)):
    grp = [n for n in rest if m(ev[n]['yr'])]
    gp = [n for n in grp if logc_avg[n] > 0]; gn = [n for n in grp if logc_avg[n] < 0]
    ps, ns = float(logc_avg[gp].sum()), float(logc_avg[gn].sum())
    print(f"SEGMENT {name} events={len(grp)} ever={len([n for n in grp if incl[n]>0])} pos_n={len(gp)} pos={ps:+.6f} "
          f"neg_n={len(gn)} neg={ns:+.6f} net={ps+ns:+.6f} share_of_denominator={(ps+ns)/mean_log_rem:+.4f} "
          f"pos_over_absneg={ps/abs(ns):.4f} net_over_gross={(ps+ns)/(ps+abs(ns)):+.4f} share_of_rest_net={(ps+ns)/rest_avg:+.4f}")

# ===== 入选率分布 =====
print("== REST147 inclusion distribution ==")
cnt = Counter(int(incl[n]) for n in rest)
print("INCL_HIST " + " ".join(f"{k}:{cnt[k]}" for k in sorted(cnt)))
ever_incl = incl[ever]
print(f"INCL ever_n={len(ever)} incl_sum={int(incl[rest].sum())} mean_incl_all147={incl[rest].mean():.4f} "
      f"mean_incl_ever={ever_incl.mean():.4f} median_incl_ever={np.median(ever_incl):.4f} "
      f"min_ever={int(ever_incl.min())} max_ever={int(ever_incl.max())} "
      f"p25_ever={np.percentile(ever_incl,25):.4f} p75_ever={np.percentile(ever_incl,75):.4f} "
      f"full30_n={int((incl[rest]==30).sum())} incl_ge15_n={int((incl[rest]>=15).sum())} incl_1to4_n={int(((incl[rest]>=1)&(incl[rest]<=4)).sum())} "
      f"never_share147={len(never)/147:.4f} ever_share147={len(ever)/147:.4f} full30_share_ever={int((incl[rest]==30).sum())/len(ever):.4f} "
      f"incl1to4_share_ever={int(((incl[rest]>=1)&(incl[rest]<=4)).sum())/len(ever):.4f}")
for tag, grp in (('pos', pos), ('neg', neg)):
    print(f"INCL-{tag} n={len(grp)} incl_sum={int(incl[grp].sum())} incl_mean={incl[grp].mean():.4f} "
          f"incl_median={np.median(incl[grp]):.4f} incl_min={int(incl[grp].min())} incl_max={int(incl[grp].max())} "
          f"avg_log_sum={logc_avg[grp].sum():+.6f}")
# 入选次数分档(描述性分档, 非阈值扫描): 0 / 1-4 / 5-9 / 10-14 / 15-29 / 30
for lo, hi_ in ((0, 0), (1, 4), (5, 9), (10, 14), (15, 29), (30, 30)):
    grp = [n for n in rest if lo <= incl[n] <= hi_]
    gp = [n for n in grp if logc_avg[n] > 0]; gn = [n for n in grp if logc_avg[n] < 0]
    print(f"INCL-BAND {lo}-{hi_} events={len(grp)} pos_n={len(gp)} pos={float(logc_avg[gp].sum()) if gp else 0.0:+.6f} "
          f"neg_n={len(gn)} neg={float(logc_avg[gn].sum()) if gn else 0.0:+.6f} net={float(logc_avg[grp].sum()) if grp else 0.0:+.6f} "
          f"net_share_of_rest_net={(float(logc_avg[grp].sum())/rest_avg) if grp else 0.0:+.4f}")

# ===== 最大正/负笔 =====
print("== REST147 extremes ==")
def show(tag, n):
    x = ev[n]
    print(f"{tag} {x['date']} {syms[x['i']]} exit_day={days[x['ex']]} yr={x['yr']} hi={bool(hi[n])} "
          f"turn_en-1%={turn[n]:.4f} gross_r={x['r']:+.6f} net={net[n]:+.6f} f={x['f']:.6f} "
          f"per_seed_log={np.log(1+x['f']*net[n]):+.6f} incl={incl[n]}/30 avg_log={logc_avg[n]:+.6f} "
          f"share_of_denominator={logc_avg[n]/mean_log_rem:+.4f} same_day_cands={len(by[x['en']])}")
for k, n in enumerate(pos_sorted[:5], 1): show(f"MAXPOS-{k}", n)
for k, n in enumerate(neg_sorted[:5], 1): show(f"MAXNEG-{k}", n)
# 单入选种子log极值(不乘入选率)与未入选净收益极值(贡献恒0, 仅构成说明)
per_seed = {n: float(np.log(1 + ev[n]['f']*net[n])) for n in rest}
ever_by_ps = sorted(ever, key=lambda n: -per_seed[n])
show("MAXPOS-PERSEED", ever_by_ps[0]); show("MAXNEG-PERSEED", ever_by_ps[-1])
never_by_net = sorted(never, key=lambda n: -net[n])
show("NEVER-MAXNET", never_by_net[0]); show("NEVER-MINNET", never_by_net[-1])
print(f"EXTREME maxpos_avg_log={logc_avg[pos_sorted[0]]:+.6f} maxneg_avg_log={logc_avg[neg_sorted[0]]:+.6f} "
      f"abs_ratio_maxpos_over_maxneg={logc_avg[pos_sorted[0]]/abs(logc_avg[neg_sorted[0]]):.4f} "
      f"top5pos_plus_bottom5neg={logc_avg[pos_sorted[:5]].sum()+logc_avg[neg_sorted[:5]].sum():+.6f} "
      f"rest_ex_top5pos_net={rest_avg-float(logc_avg[pos_sorted[:5]].sum()):+.6f} "
      f"rest_ex_bottom5neg_net={rest_avg-float(logc_avg[neg_sorted[:5]].sum()):+.6f} (arithmetic only)")
# 余篮子再剔top3后种子层(与147笔净额一致性)
v_ex = basket_vals(set(trio) | set(top3))
print(f"DROP-TOP3 med={np.median(v_ex):.4f} p10={np.percentile(v_ex,10):.4f} p90={np.percentile(v_ex,90):.4f} "
      f"mean_log={np.log(v_ex).mean():+.6f} seeds_above1={int((v_ex>1).sum())}/30 seeds_below1={int((v_ex<1).sum())}/30")
assert abs(float(np.log(v_ex).mean()) - rest_avg) < 1e-9

# ===== P2辅助(沿5435) =====
dds = []
for run in runs:
    kt = [t for t in run['trades'] if evkey[(int(t['en']), int(t['i']))] not in trio]
    eq = np.concatenate([[1.0], np.cumprod([1 + t['f']*(t['r']-0.005) for t in kt])])
    dds.append(float(np.min(eq/np.maximum.accumulate(eq) - 1)))
print(f"P2 rem_maxdd_per_seed med={np.median(dds):.4f} min={min(dds):.4f} max={max(dds):.4f} (trade-point equity only)")
wk = {}
for n in rem_events: wk.setdefault(iso_week(ev[n]['date']), []).append(net[n])
wk_mean = np.array([np.mean(v) for v in wk.values()])
print(f"P2 rem_weekly_eq weeks={len(wk_mean)} week_mean_net={wk_mean.mean():+.6f} week_sd={wk_mean.std(ddof=1):.6f} "
      f"t={wk_mean.mean()/(wk_mean.std(ddof=1)/np.sqrt(len(wk_mean))):+.4f} (150 remaining events, descriptive)")
for name, m in (('2021-23', lambda y: y <= 2023), ('2024-26', lambda y: y >= 2024)):
    vals = []
    for run in runs:
        kt = [t for t in run['trades'] if evkey[(int(t['en']), int(t['i']))] not in trio and m(t['yr'])]
        vals.append(float(np.prod([1+t['f']*(t['r']-0.005) for t in kt])) if kt else np.nan)
    print(f"P2 segment {name} rem_subprod_med={np.nanmedian(vals):.4f} p10={np.nanpercentile(vals,10):.4f} p90={np.nanpercentile(vals,90):.4f}")
print(f"P2 rem_events={len(rem_events)} rest_events={len(rest)} entry_days={len(by)} entry_iso_weeks={len({iso_week(x['date']) for x in ev})} "
      f"rem_iso_weeks={len(wk)} entry_range={min(x['date'] for x in ev)}..{max(x['date'] for x in ev)} "
      f"rest_entry_range={min(ev[n]['date'] for n in rest)}..{max(ev[n]['date'] for n in rest)} trades_per_seed_rem=26")
print("TRIALS: 0 new parameter sets (descriptive rest147 offset-composition audit only, top3 inherited from 5430 ex-post ranking, no selection); cumulative historical trials unverified")
print("formal_pass=0 (548 rest147 offset composition audit only, no filter, freeze unchanged, no pass report)")
