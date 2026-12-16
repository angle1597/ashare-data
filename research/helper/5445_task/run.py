#!/usr/bin/env python3
"""5445 548其余147笔2026年毛额抵消构成审计(续5440): 2026毛额0.152376净额仅+0.000251
的正负笔/入选构成. 只审计不立过滤, formal_pass=0.
口径完全复用5440/5435/5430/5425: 548全部可买事件153, 目标3笔全剔=余篮子150笔
(置现金不补位,每种子26笔), top3余笔再剔=其余147笔, 本项只取其中入场年=2026的33笔
拆正/负笔数与平均log贡献、入选率、同日候选、入场日聚集、极值、成本敏感性.
净收益@0.5%=毛收益-0.005, 每笔平均log=入选种子数/30*log(1+f*净收益),
份额分母=30种子平均log余篮子+0.318015. 不扫阈值/不立过滤/不报过线."""
import datetime as dt, math
from collections import Counter, defaultdict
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
rem = basket_vals(set(trio))
assert abs(float(np.median(rem)) - 1.3230) < 5e-4
assert abs(float(np.percentile(rem, 10)) - 1.2097) < 5e-4
assert abs(float(np.percentile(rem, 90)) - 1.6713) < 5e-4

incl = np.zeros(len(ev), int); logc = np.zeros(len(ev))
for run in runs:
    for t in run['trades']:
        n = evkey[(int(t['en']), int(t['i']))]
        incl[n] += 1; logc[n] += np.log(1 + t['f']*(t['r'] - 0.005))
logc_avg = logc / 30.0
mean_log_rem = float(np.log(rem).mean()); mean_log_base = float(np.log(base).mean())
rem_events = [n for n in range(len(ev)) if n not in trio]
ranked = sorted([n for n in rem_events if incl[n] > 0], key=lambda n: -logc_avg[n])
assert ranked[:3] == top3
top3_avg = float(logc_avg[top3].sum()); share3 = top3_avg / mean_log_rem
rest = [n for n in rem_events if n not in top3]
rest_avg = float(logc_avg[rest].sum()); rest_share = rest_avg / mean_log_rem
assert len(rest) == 147
assert abs(top3_avg - 0.297909) < 5e-6 and abs(rest_avg - 0.020106) < 5e-6
assert abs(mean_log_rem - 0.318015) < 5e-6
for n in rest:
    assert abs(logc_avg[n] - incl[n]/30.0*np.log(1 + ev[n]['f']*net[n])) < 1e-12
print(f"REPRO base_med={np.median(base):.4f} rem_med={np.median(rem):.4f} rem_p10={np.percentile(rem,10):.4f} "
      f"rem_p90={np.percentile(rem,90):.4f} mean_log_base={mean_log_base:+.6f} mean_log_rem={mean_log_rem:+.6f} "
      f"exp_mean_log_rem={np.exp(mean_log_rem):.4f} top3_avg_log={top3_avg:+.6f} top3_share={share3:+.4f} "
      f"rest147_avg_log={rest_avg:+.6f} rest_share={rest_share:+.4f} exp_rest={math.exp(rest_avg):.4f} thr%={thr:.4f}")

# ===== 2026子集锚点(5440逐年行) =====
y26 = [n for n in rest if ev[n]['yr'] == 2026]
pos = [n for n in y26 if logc_avg[n] > 0]; neg = [n for n in y26 if logc_avg[n] < 0]
ever = [n for n in y26 if incl[n] > 0]; never = [n for n in y26 if incl[n] == 0]
pos_sum = float(logc_avg[pos].sum()); neg_sum = float(logc_avg[neg].sum())
net26 = pos_sum + neg_sum; gross26 = pos_sum + abs(neg_sum)
assert (len(y26), len(ever), len(never), len(pos), len(neg)) == (33, 19, 14, 11, 8)
assert abs(pos_sum - 0.076314) < 5e-6 and abs(neg_sum - (-0.076062)) < 5e-6
assert abs(net26 - 0.000251) < 5e-6 and abs(gross26 - 0.152376) < 5e-6
# 逐年毛额排名: 2026为最大(5440断言的复核)
yr_gross = {}
for y in sorted({ev[n]['yr'] for n in rest}):
    grp = [n for n in rest if ev[n]['yr'] == y]
    yr_gross[y] = float(np.abs(logc_avg[grp]).sum())
assert max(yr_gross, key=yr_gross.get) == 2026
rest_gross = float(np.abs(logc_avg[rest]).sum())
print("== Y2026 offset core ==")
print(f"Y2026 events={len(y26)} ever={len(ever)} never={len(never)} pos_n={len(pos)} pos={pos_sum:+.6f} "
      f"neg_n={len(neg)} neg={neg_sum:+.6f} net={net26:+.6f} gross_abs={gross26:.6f} "
      f"entry_range={min(ev[n]['date'] for n in y26)}..{max(ev[n]['date'] for n in y26)} "
      f"entry_days={len({ev[n]['date'] for n in y26})} iso_weeks={len({iso_week(ev[n]['date']) for n in y26})}")
print(f"OFFSET pos_over_absneg={pos_sum/abs(neg_sum):.4f} net_over_gross={net26/gross26:+.4f} "
      f"gross_over_net={gross26/net26:.4f} cancelled_share_of_pos={abs(neg_sum)/pos_sum:.4f} "
      f"pos_share_gross={pos_sum/gross26:.4f} neg_share_gross={abs(neg_sum)/gross26:.4f} "
      f"pos_mean_per_event={pos_sum/len(pos):+.6f} neg_mean_per_event={neg_sum/len(neg):+.6f} "
      f"net_mean_per_ever={net26/len(ever):+.6f} net_mean_per33={net26/33:+.6f}")
print(f"SHARES pos_share_of_denominator={pos_sum/mean_log_rem:+.4f} neg_share_of_denominator={neg_sum/mean_log_rem:+.4f} "
      f"net_share_of_denominator={net26/mean_log_rem:+.4f} net_share_of_rest_net={net26/rest_avg:+.4f} "
      f"gross_share_of_rest_gross={gross26/rest_gross:.4f} rest_gross_abs={rest_gross:.6f} "
      f"ever_share33={len(ever)/33:.4f} never_share33={len(never)/33:.4f}")
print("YEAR-GROSS " + " ".join(f"{y}:{yr_gross[y]:.6f}" for y in sorted(yr_gross)))
# 成本三列: 余篮子 + 2026子集
for c in (0.0025, 0.005, 0.01):
    v = basket_vals(set(trio), c)
    lc = np.zeros(len(ev))
    for run in runs:
        for t in run['trades']:
            lc[evkey[(int(t['en']), int(t['i']))]] += np.log(1 + t['f']*(t['r'] - c))
    lc /= 30.0
    denom = float(np.log(v).mean())
    rp = [n for n in y26 if lc[n] > 0]; rn = [n for n in y26 if lc[n] < 0]
    ps, ns = float(lc[rp].sum()), float(lc[rn].sum())
    print(f"COST cost{c*100:.2f}% rem_med={np.median(v):.4f} rem_p10={np.percentile(v,10):.4f} rem_p90={np.percentile(v,90):.4f} "
          f"rem_mean_log={denom:+.6f} rest147_avg_log={lc[rest].sum():+.6f} rest_share={lc[rest].sum()/denom:+.4f} "
          f"y26_pos_n={len(rp)} y26_pos={ps:+.6f} y26_neg_n={len(rn)} y26_neg={ns:+.6f} y26_net={ps+ns:+.6f} "
          f"y26_gross_abs={ps+abs(ns):.6f} y26_net_over_gross={(ps+ns)/(ps+abs(ns)):+.4f} y26_share_of_denominator={(ps+ns)/denom:+.4f}")

# ===== 入选构成 =====
print("== Y2026 inclusion ==")
cnt = Counter(int(incl[n]) for n in y26)
print("INCL_HIST " + " ".join(f"{k}:{cnt[k]}" for k in sorted(cnt)))
print(f"INCL ever_n={len(ever)} incl_sum={int(incl[y26].sum())} mean_incl_all33={incl[y26].mean():.4f} "
      f"mean_incl_ever={incl[ever].mean():.4f} median_incl_ever={np.median(incl[ever]):.4f} "
      f"min_ever={int(incl[ever].min())} max_ever={int(incl[ever].max())} "
      f"p25_ever={np.percentile(incl[ever],25):.4f} p75_ever={np.percentile(incl[ever],75):.4f} "
      f"full30_n={int((incl[y26]==30).sum())} incl_1to4_n={int(((incl[y26]>=1)&(incl[y26]<=4)).sum())} "
      f"incl_ge10_n={int((incl[y26]>=10).sum())}")
for tag, grp in (('pos', pos), ('neg', neg)):
    print(f"INCL-{tag} n={len(grp)} incl_sum={int(incl[grp].sum())} incl_mean={incl[grp].mean():.4f} "
          f"incl_median={np.median(incl[grp]):.4f} incl_min={int(incl[grp].min())} incl_max={int(incl[grp].max())} "
          f"avg_log_sum={logc_avg[grp].sum():+.6f} avg_log_mean={logc_avg[grp].mean():+.6f}")
for lo, hi_ in ((0, 0), (1, 4), (5, 9), (10, 14), (15, 29), (30, 30)):
    grp = [n for n in y26 if lo <= incl[n] <= hi_]
    gp = [n for n in grp if logc_avg[n] > 0]; gn = [n for n in grp if logc_avg[n] < 0]
    print(f"INCL-BAND {lo}-{hi_} events={len(grp)} pos_n={len(gp)} pos={float(logc_avg[gp].sum()) if gp else 0.0:+.6f} "
          f"neg_n={len(gn)} neg={float(logc_avg[gn].sum()) if gn else 0.0:+.6f} net={float(logc_avg[grp].sum()) if grp else 0.0:+.6f}")
# 同日候选数构成(入选率的机械来源, 描述性)
sd = Counter(len(by[ev[n]['en']]) for n in y26)
print("SAMEDAY_HIST " + " ".join(f"cands{k}:{sd[k]}" for k in sorted(sd)))
for tag, grp in (('ever', ever), ('never', never), ('pos', pos), ('neg', neg)):
    print(f"SAMEDAY-{tag} n={len(grp)} same_day_cands_mean={np.mean([len(by[ev[n]['en']]) for n in grp]):.4f} "
          f"median={np.median([len(by[ev[n]['en']]) for n in grp]):.4f} min={min(len(by[ev[n]['en']]) for n in grp)} "
          f"max={max(len(by[ev[n]['en']]) for n in grp)}")
# 净收益符号构成(含未入选)
for tag, grp in (('ever', ever), ('never', never), ('all33', y26)):
    gp = [n for n in grp if net[n] > 0]; gn = [n for n in grp if net[n] < 0]
    print(f"NETSIGN {tag} n={len(grp)} net_pos_n={len(gp)} net_neg_n={len(gn)} "
          f"net_mean={net[grp].mean():+.6f} net_median={np.median(net[grp]):+.6f} "
          f"net_pos_mean={net[gp].mean() if gp else float('nan'):+.6f} net_neg_mean={net[gn].mean() if gn else float('nan'):+.6f} "
          f"gross_r_mean={r[grp].mean():+.6f}")
# en-1换手极端组构成(沿5435 p90门槛, 仅构成描述不立过滤)
for tag, grp in (('hi', [n for n in y26 if hi[n]]), ('nonhi', [n for n in y26 if not hi[n]])):
    gp = [n for n in grp if logc_avg[n] > 0]; gn = [n for n in grp if logc_avg[n] < 0]
    print(f"TURN-{tag} thr%={thr:.4f} events={len(grp)} ever={len([n for n in grp if incl[n]>0])} "
          f"pos_n={len(gp)} pos={float(logc_avg[gp].sum()) if gp else 0.0:+.6f} "
          f"neg_n={len(gn)} neg={float(logc_avg[gn].sum()) if gn else 0.0:+.6f} "
          f"net={float(logc_avg[grp].sum()) if grp else 0.0:+.6f} turn_median%={np.median(turn[grp]):.4f}")

# ===== 入场日聚集 =====
print("== Y2026 by entry date ==")
bydate = defaultdict(list)
for n in y26: bydate[ev[n]['date']].append(n)
for d in sorted(bydate):
    grp = bydate[d]
    gp = [n for n in grp if logc_avg[n] > 0]; gn = [n for n in grp if logc_avg[n] < 0]
    print(f"DATE {d} events={len(grp)} ever={len([n for n in grp if incl[n]>0])} never={len([n for n in grp if incl[n]==0])} "
          f"pos_n={len(gp)} pos={float(logc_avg[gp].sum()) if gp else 0.0:+.6f} "
          f"neg_n={len(gn)} neg={float(logc_avg[gn].sum()) if gn else 0.0:+.6f} "
          f"net={float(logc_avg[grp].sum()):+.6f} gross_abs={float(np.abs(logc_avg[grp]).sum()):.6f} "
          f"same_day_cands_all153={len(by[ev[grp[0]]['en']])} incl_sum={int(incl[grp].sum())}")

d1026 = bydate['2026-10-26']; d1102 = bydate['2026-11-02']
pre_oct = [n for n in y26 if ev[n]['date'] < '2026-10-26']
print(f"DATE-CONC oct26_gross={float(np.abs(logc_avg[d1026]).sum()):.6f} oct26_net={float(logc_avg[d1026].sum()):+.6f} "
      f"oct26_share_of_absneg={abs(float(logc_avg[d1026].sum()))/abs(neg_sum):.4f} "
      f"nov02_gross={float(np.abs(logc_avg[d1102]).sum()):.6f} nov02_net={float(logc_avg[d1102].sum()):+.6f} "
      f"nov02_pos_share_of_pos={float(logc_avg[[n for n in d1102 if logc_avg[n]>0]].sum())/pos_sum:.4f} "
      f"two_dates_gross_share={(float(np.abs(logc_avg[d1026]).sum())+float(np.abs(logc_avg[d1102]).sum()))/gross26:.4f} "
      f"two_dates_net={float(logc_avg[d1026].sum()+logc_avg[d1102].sum()):+.6f} "
      f"pre_oct26_events={len(pre_oct)} pre_oct26_net={float(logc_avg[pre_oct].sum()):+.6f} "
      f"pre_oct26_gross={float(np.abs(logc_avg[pre_oct]).sum()):.6f} "
      f"pos_on_nov02={len([n for n in pos if ev[n]['date']=='2026-11-02'])}/{len(pos)} "
      f"neg_on_oct26={len([n for n in neg if ev[n]['date']=='2026-10-26'])}/{len(neg)} "
      f"neg_on_nov02={len([n for n in neg if ev[n]['date']=='2026-11-02'])}/{len(neg)}")

# ===== 极值与集中度 =====
print("== Y2026 extremes ==")
def show(tag, n):
    x = ev[n]
    print(f"{tag} {x['date']} {syms[x['i']]} exit_day={days[x['ex']]} hi={bool(hi[n])} "
          f"turn_en-1%={turn[n]:.4f} gross_r={x['r']:+.6f} net={net[n]:+.6f} f={x['f']:.6f} "
          f"per_seed_log={np.log(1+x['f']*net[n]):+.6f} incl={incl[n]}/30 avg_log={logc_avg[n]:+.6f} "
          f"share_of_denominator={logc_avg[n]/mean_log_rem:+.4f} same_day_cands={len(by[x['en']])}")
pos_sorted = sorted(pos, key=lambda n: -logc_avg[n])
neg_sorted = sorted(neg, key=lambda n: logc_avg[n])
for k, n in enumerate(pos_sorted, 1): show(f"POS-{k}", n)
for k, n in enumerate(neg_sorted, 1): show(f"NEG-{k}", n)
for k in (1, 3, 5):
    print(f"CONC top{k}_pos_sum={logc_avg[pos_sorted[:k]].sum():+.6f} share_of_pos={logc_avg[pos_sorted[:k]].sum()/pos_sum:.4f} "
          f"bottom{k}_neg_sum={logc_avg[neg_sorted[:k]].sum():+.6f} share_of_absneg={abs(logc_avg[neg_sorted[:k]].sum())/abs(neg_sum):.4f} "
          f"top{k}_pos_plus_bottom{k}_neg={logc_avg[pos_sorted[:k]].sum()+logc_avg[neg_sorted[:k]].sum():+.6f}")
per_seed = {n: float(np.log(1 + ev[n]['f']*net[n])) for n in y26}
ever_by_ps = sorted(ever, key=lambda n: -per_seed[n])
show("MAXPOS-PERSEED", ever_by_ps[0]); show("MAXNEG-PERSEED", ever_by_ps[-1])
never_by_net = sorted(never, key=lambda n: -net[n])
show("NEVER-MAXNET", never_by_net[0]); show("NEVER-MINNET", never_by_net[-1])
print(f"EXTREME maxpos_avg_log={logc_avg[pos_sorted[0]]:+.6f} maxneg_avg_log={logc_avg[neg_sorted[0]]:+.6f} "
      f"abs_ratio_maxpos_over_maxneg={logc_avg[pos_sorted[0]]/abs(logc_avg[neg_sorted[0]]):.4f} "
      f"y26_ex_top1pos_net={net26-float(logc_avg[pos_sorted[0]]):+.6f} "
      f"y26_ex_bottom1neg_net={net26-float(logc_avg[neg_sorted[0]]):+.6f} "
      f"y26_ex_top3pos_net={net26-float(logc_avg[pos_sorted[:3]].sum()):+.6f} "
      f"y26_ex_bottom3neg_net={net26-float(logc_avg[neg_sorted[:3]].sum()):+.6f} (arithmetic only)")

# ===== P2辅助(沿5440/5435) =====
v_ex = basket_vals(set(trio) | set(top3))
print(f"DROP-TOP3 med={np.median(v_ex):.4f} p10={np.percentile(v_ex,10):.4f} p90={np.percentile(v_ex,90):.4f} "
      f"mean_log={np.log(v_ex).mean():+.6f} seeds_above1={int((v_ex>1).sum())}/30 seeds_below1={int((v_ex<1).sum())}/30")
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
wk26 = {}
for n in y26: wk26.setdefault(iso_week(ev[n]['date']), []).append(net[n])
wk26_mean = np.array([np.mean(v) for v in wk26.values()])
print(f"P2 y26_weekly_eq weeks={len(wk26_mean)} week_mean_net={wk26_mean.mean():+.6f} week_sd={wk26_mean.std(ddof=1):.6f} "
      f"t={wk26_mean.mean()/(wk26_mean.std(ddof=1)/np.sqrt(len(wk26_mean))):+.4f} (33 events, descriptive)")
for name, m in (('2021-23', lambda y: y <= 2023), ('2024-26', lambda y: y >= 2024)):
    vals = []
    for run in runs:
        kt = [t for t in run['trades'] if evkey[(int(t['en']), int(t['i']))] not in trio and m(t['yr'])]
        vals.append(float(np.prod([1+t['f']*(t['r']-0.005) for t in kt])) if kt else np.nan)
    grp = [n for n in rest if m(ev[n]['yr'])]
    gp = [n for n in grp if logc_avg[n] > 0]; gn = [n for n in grp if logc_avg[n] < 0]
    print(f"P2 segment {name} rem_subprod_med={np.nanmedian(vals):.4f} p10={np.nanpercentile(vals,10):.4f} p90={np.nanpercentile(vals,90):.4f} "
          f"rest_events={len(grp)} rest_pos_n={len(gp)} rest_pos={logc_avg[gp].sum():+.6f} rest_neg_n={len(gn)} "
          f"rest_neg={logc_avg[gn].sum():+.6f} rest_net={logc_avg[grp].sum():+.6f}")
for y in sorted(yr_gross):
    grp = [n for n in rest if ev[n]['yr'] == y]
    gp = [n for n in grp if logc_avg[n] > 0]; gn = [n for n in grp if logc_avg[n] < 0]
    print(f"P2 year {y} rest_events={len(grp)} ever={len([n for n in grp if incl[n]>0])} pos_n={len(gp)} "
          f"pos={float(logc_avg[gp].sum()) if gp else 0.0:+.6f} neg_n={len(gn)} neg={float(logc_avg[gn].sum()) if gn else 0.0:+.6f} "
          f"net={float(logc_avg[grp].sum()):+.6f} gross_abs={yr_gross[y]:.6f}")
print(f"P2 rem_events={len(rem_events)} rest_events={len(rest)} entry_days={len(by)} entry_iso_weeks={len({iso_week(x['date']) for x in ev})} "
      f"rem_iso_weeks={len(wk)} entry_range={min(x['date'] for x in ev)}..{max(x['date'] for x in ev)} "
      f"rest_entry_range={min(ev[n]['date'] for n in rest)}..{max(ev[n]['date'] for n in rest)} trades_per_seed_rem=26")
print("TRIALS: 0 new parameter sets (descriptive 2026 subset offset-composition audit only, top3 inherited from 5430 ex-post ranking, no selection); cumulative historical trials unverified")
print("formal_pass=0 (548 rest147 year-2026 offset composition audit only, no filter, freeze unchanged, no pass report)")
