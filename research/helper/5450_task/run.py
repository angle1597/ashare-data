#!/usr/bin/env python3
"""5450 548的2026-10-26全负批次构成审计(续5445): 该日批次笔数/净额-0.061381与入选构成.
只审计不立过滤, formal_pass=0.
口径完全复用5445/5440/5435: 548全部可买事件153, 目标3笔全剔=余篮子150笔
(置现金不补位,每种子26笔), top3余笔再剔=其余147笔, 其中入场年=2026的33笔,
本项聚焦入场日=2026-10-26的4笔: 逐笔代码/入选种子数/净收益/平均log贡献/换手,
同日候选, 与2026-11-02批次及2026其余对照, 占负和/毛额份额, 成本0.25/0.5/1%敏感.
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
      f"rest147_avg_log={rest_avg:+.6f} rest_share={rest_share:+.4f} exp_rest={math.exp(rest_avg):.4f} thr%={thr:.4f} skips={sk}")

# ===== 5445锚点: 2026子集 + 10-26批次 =====
y26 = [n for n in rest if ev[n]['yr'] == 2026]
pos26 = [n for n in y26 if logc_avg[n] > 0]; neg26 = [n for n in y26 if logc_avg[n] < 0]
ever26 = [n for n in y26 if incl[n] > 0]; never26 = [n for n in y26 if incl[n] == 0]
pos26_sum = float(logc_avg[pos26].sum()); neg26_sum = float(logc_avg[neg26].sum())
net26 = pos26_sum + neg26_sum; gross26 = pos26_sum + abs(neg26_sum)
assert (len(y26), len(ever26), len(never26), len(pos26), len(neg26)) == (33, 19, 14, 11, 8)
assert abs(pos26_sum - 0.076314) < 5e-6 and abs(neg26_sum - (-0.076062)) < 5e-6
assert abs(net26 - 0.000251) < 5e-6 and abs(gross26 - 0.152376) < 5e-6

batch = [n for n in rest if ev[n]['date'] == '2026-10-26']
batch_all153 = [n for n in range(len(ev)) if ev[n]['date'] == '2026-10-26']
d1102 = [n for n in rest if ev[n]['date'] == '2026-11-02']
batch_net = float(logc_avg[batch].sum()); batch_gross = float(np.abs(logc_avg[batch]).sum())
assert len(batch) == 4 and len(batch_all153) == 4
assert abs(batch_net - (-0.061381)) < 5e-6, batch_net
assert abs(batch_gross - 0.061381) < 5e-6
assert all(logc_avg[n] < 0 for n in batch) and all(net[n] < 0 for n in batch)
assert all(incl[n] > 0 for n in batch)
assert int(incl[batch].sum()) == 30  # 每种子恰入选该批1笔(单仓位+该日空仓抽选的机械结果, 下方逐种子核)
# 逐种子核: 30个种子在2026-10-26各恰成交1笔且均为该批成员; 11-02同理
for d, grp in (('2026-10-26', batch), ('2026-11-02', d1102)):
    per_seed = [len([t for t in run['trades'] if t['date'] == d]) for run in runs]
    assert per_seed == [1]*30, (d, per_seed)
    assert int(incl[grp].sum()) == 30
print(f"ANCHOR y26 events={len(y26)} ever={len(ever26)} never={len(never26)} pos_n={len(pos26)} pos={pos26_sum:+.6f} "
      f"neg_n={len(neg26)} neg={neg26_sum:+.6f} net={net26:+.6f} gross_abs={gross26:.6f} "
      f"batch1026_n={len(batch)} batch_net={batch_net:+.6f} batch_gross={batch_gross:.6f} incl_sum={int(incl[batch].sum())}")

def agg(tag, grp, lc=None):
    lc = logc_avg if lc is None else lc
    gp = [n for n in grp if lc[n] > 0]; gn = [n for n in grp if lc[n] < 0]
    ps = float(lc[gp].sum()) if gp else 0.0; ns = float(lc[gn].sum()) if gn else 0.0
    print(f"AGG {tag} events={len(grp)} ever={len([n for n in grp if incl[n]>0])} never={len([n for n in grp if incl[n]==0])} "
          f"pos_n={len(gp)} pos={ps:+.6f} neg_n={len(gn)} neg={ns:+.6f} net={ps+ns:+.6f} gross_abs={ps+abs(ns):.6f} "
          f"incl_sum={int(incl[grp].sum()) if grp else 0} incl_mean={incl[grp].mean() if grp else float('nan'):.4f} "
          f"incl_median={np.median(incl[grp]) if grp else float('nan'):.4f} "
          f"net_mean={net[grp].mean() if grp else float('nan'):+.6f} net_median={np.median(net[grp]) if grp else float('nan'):+.6f} "
          f"net_min={net[grp].min() if grp else float('nan'):+.6f} net_max={net[grp].max() if grp else float('nan'):+.6f} "
          f"gross_r_mean={r[grp].mean() if grp else float('nan'):+.6f} "
          f"turn_mean%={turn[grp].mean() if grp else float('nan'):.4f} turn_median%={np.median(turn[grp]) if grp else float('nan'):.4f} "
          f"turn_min%={turn[grp].min() if grp else float('nan'):.4f} turn_max%={turn[grp].max() if grp else float('nan'):.4f} "
          f"hi_n={int(hi[grp].sum()) if grp else 0} f_mean={np.mean([ev[n]['f'] for n in grp]) if grp else float('nan'):.6f}")
    return ps, ns

def show(tag, n):
    x = ev[n]
    print(f"{tag} {x['date']} {syms[x['i']]} exit_day={days[x['ex']]} hi={bool(hi[n])} "
          f"turn_en-1%={turn[n]:.4f} gross_r={x['r']:+.6f} net={net[n]:+.6f} f={x['f']:.6f} "
          f"per_seed_log={np.log(1+x['f']*net[n]):+.6f} incl={incl[n]}/30 incl_rate={incl[n]/30:.4f} "
          f"avg_log={logc_avg[n]:+.6f} share_of_batch_abs={abs(logc_avg[n])/batch_gross:.4f} "
          f"share_of_y26_absneg={abs(logc_avg[n])/abs(neg26_sum):.4f} share_of_y26_gross={abs(logc_avg[n])/gross26:.4f} "
          f"share_of_denominator={logc_avg[n]/mean_log_rem:+.4f} same_day_cands={len(by[x['en']])}")

# ===== 10-26批次逐笔(按平均log升序=负贡献从重到轻) =====
print("== BATCH 2026-10-26 per-trade ==")
batch_sorted = sorted(batch, key=lambda n: logc_avg[n])
for k, n in enumerate(batch_sorted, 1): show(f"BATCH-{k}", n)
# 同日候选全集(153口径)与147口径是否一致
print(f"SAMEDAY date=2026-10-26 cands_all153={len(by[ev[batch[0]]['en']])} rest147_same_day={len(batch)} "
      f"trio_or_top3_same_day={len([n for n in batch_all153 if n in trio or n in top3])} "
      f"codes={','.join(sorted(syms[ev[n]['i']] for n in batch_all153))} "
      f"entry_day={days[ev[batch[0]]['en']]} exit_days={','.join(sorted({days[ev[n]['ex']] for n in batch}))}")
agg('batch1026', batch)
# 批次内集中度与强度/入选率分解
for k in (1, 2, 3):
    print(f"BATCH-CONC worst{k}_sum={logc_avg[batch_sorted[:k]].sum():+.6f} "
          f"share_of_batch_abs={abs(logc_avg[batch_sorted[:k]].sum())/batch_gross:.4f} "
          f"share_of_y26_absneg={abs(logc_avg[batch_sorted[:k]].sum())/abs(neg26_sum):.4f}")
per_seed_log = {n: float(np.log(1 + ev[n]['f']*net[n])) for n in batch}
print(f"BATCH-DECOMP incl_sum={int(incl[batch].sum())} incl_mean={incl[batch].mean():.4f} incl_median={np.median(incl[batch]):.4f} "
      f"incl_min={int(incl[batch].min())} incl_max={int(incl[batch].max())} "
      f"equal_weight_per_seed_log_mean={np.mean(list(per_seed_log.values())):+.6f} "
      f"incl_weighted_per_seed_log={batch_net:+.6f} (incl_sum=30故平均log=入选加权单种子log) "
      f"net_equal_weight_mean={net[batch].mean():+.6f} net_incl_weighted_mean={float((incl[batch]*net[batch]).sum()/incl[batch].sum()):+.6f} "
      f"turn_equal_weight_mean%={turn[batch].mean():.4f} turn_incl_weighted_mean%={float((incl[batch]*turn[batch]).sum()/incl[batch].sum()):.4f} "
      f"all_turn_below_thr={bool((turn[batch] < thr).all())} thr%={thr:.4f}")
# 份额
rest_gross = float(np.abs(logc_avg[rest]).sum())
rest_pos = float(logc_avg[[n for n in rest if logc_avg[n] > 0]].sum())
rest_neg = float(logc_avg[[n for n in rest if logc_avg[n] < 0]].sum())
print(f"BATCH-SHARES share_of_y26_absneg={batch_gross/abs(neg26_sum):.4f} share_of_y26_gross={batch_gross/gross26:.4f} "
      f"share_of_y26_pos={batch_gross/pos26_sum:.4f} batch_abs_over_y26_net={batch_gross/net26:.4f} "
      f"share_of_rest147_gross={batch_gross/rest_gross:.4f} share_of_rest147_absneg={batch_gross/abs(rest_neg):.4f} "
      f"share_of_denominator={batch_net/mean_log_rem:+.4f} share_of_rest147_net={batch_net/rest_avg:+.4f} "
      f"rest147_gross={rest_gross:.6f} rest147_pos={rest_pos:+.6f} rest147_neg={rest_neg:+.6f} "
      f"events_share_y26={len(batch)/len(y26):.4f} events_share_rest147={len(batch)/len(rest):.4f} "
      f"neg_events_share_y26={len(batch)/len(neg26):.4f}")
# 剔除算术(描述性, 非过滤)
print(f"BATCH-EXCL y26_ex_batch_net={net26-batch_net:+.6f} y26_ex_batch_gross={gross26-batch_gross:.6f} "
      f"y26_ex_batch_pos={pos26_sum:+.6f} y26_ex_batch_neg={neg26_sum-batch_net:+.6f} "
      f"rest147_ex_batch_net={rest_avg-batch_net:+.6f} "
      f"batch_cancelled_share_of_ex_batch_net={batch_gross/(net26-batch_net):.4f} (arithmetic only)")

# ===== 对照: 11-02批次 / 2026其余 / 10-26前 / 2026全体 =====
print("== COMPARE ==")
y26_ex_batch = [n for n in y26 if n not in batch]
pre1026 = [n for n in y26 if ev[n]['date'] < '2026-10-26']
agg('batch1026', batch); agg('batch1102', d1102); agg('y26_ex_batch1026', y26_ex_batch)
agg('y26_pre1026', pre1026); agg('y26_all33', y26)
agg('y26_neg8', neg26); agg('y26_neg_ex_batch', [n for n in neg26 if n not in batch])
for k, n in enumerate(sorted(d1102, key=lambda n: -logc_avg[n]), 1): show(f"D1102-{k}", n)
print(f"COMPARE-RATIO batch_abs_over_1102_gross={batch_gross/float(np.abs(logc_avg[d1102]).sum()):.4f} "
      f"batch_net_plus_1102_net={batch_net+float(logc_avg[d1102].sum()):+.6f} "
      f"two_dates_gross_share_y26={(batch_gross+float(np.abs(logc_avg[d1102]).sum()))/gross26:.4f} "
      f"batch_incl_mean={incl[batch].mean():.4f} d1102_incl_mean={incl[d1102].mean():.4f} "
      f"batch_net_mean={net[batch].mean():+.6f} d1102_net_mean={net[d1102].mean():+.6f} "
      f"batch_turn_median%={np.median(turn[batch]):.4f} d1102_turn_median%={np.median(turn[d1102]):.4f} "
      f"y26_ex_batch_turn_median%={np.median(turn[y26_ex_batch]):.4f}")
# 持仓占用期候选(10-26入场、离场日前入场的2026事件, 机械未入选)
ex_day = max(ev[n]['ex'] for n in batch)
hold_window = [n for n in y26 if ev[batch[0]]['en'] < ev[n]['en'] <= ex_day]
print(f"HOLD-WINDOW entry=2026-10-26 exit={days[ex_day]} y26_events_during_hold={len(hold_window)} "
      f"dates={','.join(sorted({ev[n]['date'] for n in hold_window}))} "
      f"ever={len([n for n in hold_window if incl[n]>0])} net_mean={net[hold_window].mean() if hold_window else float('nan'):+.6f} "
      f"net_pos_n={len([n for n in hold_window if net[n]>0])} net_neg_n={len([n for n in hold_window if net[n]<0])}")
for n in sorted(hold_window, key=lambda n: (ev[n]['date'], syms[ev[n]['i']])): show("HOLD", n)

# ===== 成本敏感 0.25/0.5/1% =====
print("== COST sensitivity ==")
for c in (0.0025, 0.005, 0.01):
    v = basket_vals(set(trio), c)
    lc = np.zeros(len(ev))
    for run in runs:
        for t in run['trades']:
            lc[evkey[(int(t['en']), int(t['i']))]] += np.log(1 + t['f']*(t['r'] - c))
    lc /= 30.0
    denom = float(np.log(v).mean())
    def s(grp):
        gp = [n for n in grp if lc[n] > 0]; gn = [n for n in grp if lc[n] < 0]
        ps = float(lc[gp].sum()) if gp else 0.0; ns = float(lc[gn].sum()) if gn else 0.0
        return len(gp), ps, len(gn), ns, ps+ns, ps+abs(ns)
    bp, bps, bn, bns, bnet, bgross = s(batch)
    yp, yps, yn, yns, ynet, ygross = s(y26)
    dp, dps, dn, dns, dnet, dgross = s(d1102)
    ep, eps, en_, ens, enet, egross = s(y26_ex_batch)
    print(f"COST cost{c*100:.2f}% rem_med={np.median(v):.4f} rem_mean_log={denom:+.6f} "
          f"rest147_avg_log={lc[rest].sum():+.6f} rest_share={lc[rest].sum()/denom:+.4f} "
          f"batch_pos_n={bp} batch_neg_n={bn} batch_net={bnet:+.6f} batch_gross={bgross:.6f} "
          f"batch_share_y26_absneg={abs(bns)/abs(yns) if yns else float('nan'):.4f} batch_share_y26_gross={bgross/ygross:.4f} "
          f"batch_share_denominator={bnet/denom:+.4f} "
          f"d1102_pos_n={dp} d1102_neg_n={dn} d1102_net={dnet:+.6f} d1102_gross={dgross:.6f} "
          f"y26_pos_n={yp} y26_pos={yps:+.6f} y26_neg_n={yn} y26_neg={yns:+.6f} y26_net={ynet:+.6f} y26_gross={ygross:.6f} "
          f"y26_net_over_gross={ynet/ygross:+.4f} y26_ex_batch_net={enet:+.6f} y26_ex_batch_gross={egross:.6f}")
    for n in batch_sorted:
        print(f"COST-TRADE cost{c*100:.2f}% {syms[ev[n]['i']]} net_at_cost={r[n]-c:+.6f} incl={incl[n]}/30 avg_log={lc[n]:+.6f}")

# ===== P2辅助(沿5445) =====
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
yr_gross = {}
for y in sorted({ev[n]['yr'] for n in rest}):
    grp = [n for n in rest if ev[n]['yr'] == y]
    yr_gross[y] = float(np.abs(logc_avg[grp]).sum())
    gp = [n for n in grp if logc_avg[n] > 0]; gn = [n for n in grp if logc_avg[n] < 0]
    print(f"P2 year {y} rest_events={len(grp)} ever={len([n for n in grp if incl[n]>0])} pos_n={len(gp)} "
          f"pos={float(logc_avg[gp].sum()) if gp else 0.0:+.6f} neg_n={len(gn)} neg={float(logc_avg[gn].sum()) if gn else 0.0:+.6f} "
          f"net={float(logc_avg[grp].sum()):+.6f} gross_abs={yr_gross[y]:.6f}")
print(f"P2 rem_events={len(rem_events)} rest_events={len(rest)} entry_days={len(by)} entry_iso_weeks={len({iso_week(x['date']) for x in ev})} "
      f"rem_iso_weeks={len(wk)} entry_range={min(x['date'] for x in ev)}..{max(x['date'] for x in ev)} "
      f"rest_entry_range={min(ev[n]['date'] for n in rest)}..{max(ev[n]['date'] for n in rest)} trades_per_seed_rem=26 "
      f"batch_iso_week={iso_week('2026-10-26')} d1102_iso_week={iso_week('2026-11-02')}")
print("TRIALS: 0 new parameter sets (descriptive 2026-10-26 batch composition audit only, batch inherited from 5445 ex-post date split, no selection); cumulative historical trials unverified")
print("formal_pass=0 (548 2026-10-26 batch composition audit only, no filter, freeze unchanged, no pass report)")
