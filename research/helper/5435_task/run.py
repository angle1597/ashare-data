#!/usr/bin/env python3
"""5435 548余篮子top3余笔构成审计(续5430): sh600604/sh600732/sz002933
三笔种子入选与余量93.68%构成. 只审计不立过滤, formal_pass=0.
口径完全复用5430/5425: 548全部可买事件153, 目标3笔(2026-08-03 sh600641/
2025-04-28 sh600678/2024-04-26 sz002494)全剔=余篮子(置现金不补位,每种子26笔),
净收益@0.5%=毛收益-0.005, 每种子log余篮子=sum log(1+f*(r-0.005)),
份额分母=30种子平均log余篮子. top3余笔=5430按平均log贡献排序前3
(2021-08-30 sh600604/2022-05-05 sh600732/2022-05-05 sz002933, 事后识别).
种子入选机制沿冻结basket(): 空仓日候选均匀随机抽1只, 持5日(ex前不接新单).
剔除/互换均为描述性算术, 不扫阈值/不立过滤/不报过线."""
import datetime as dt, math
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
yr = np.array([x['yr'] for x in ev])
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
assert abs(float(np.median(rem)) - 1.3230) < 5e-4
assert abs(float(np.percentile(rem, 10)) - 1.2097) < 5e-4
assert abs(float(np.percentile(rem, 90)) - 1.6713) < 5e-4

incl = np.zeros(len(ev), int); logc = np.zeros(len(ev))
seed_has = {n: [] for n in top3}
for s, run in enumerate(runs):
    for t in run['trades']:
        n = evkey[(int(t['en']), int(t['i']))]
        incl[n] += 1; logc[n] += np.log(1 + t['f']*(t['r'] - 0.005))
        if n in seed_has: seed_has[n].append(s)
logc_avg = logc / 30.0
mean_log_rem = float(np.log(rem).mean()); mean_log_base = float(np.log(base).mean())
assert abs(sum(logc_avg[n] for n in range(len(ev)) if n not in trio) - mean_log_rem) < 1e-9
# top3确为余笔平均log贡献前3 (复核5430排序)
rem_events = [n for n in range(len(ev)) if n not in trio]
ranked = sorted([n for n in rem_events if incl[n] > 0], key=lambda n: -logc_avg[n])
assert ranked[:3] == top3, [(ev[n]['date'], syms[ev[n]['i']]) for n in ranked[:3]]
top3_avg = float(logc_avg[top3].sum()); share3 = top3_avg / mean_log_rem
assert abs(top3_avg - 0.297909) < 5e-6 and abs(share3 - 0.9368) < 5e-4, (top3_avg, share3)
print(f"REPRO base_med={np.median(base):.4f} rem_med={np.median(rem):.4f} rem_p10={np.percentile(rem,10):.4f} "
      f"rem_p90={np.percentile(rem,90):.4f} mean_log_base={mean_log_base:+.6f} mean_log_rem={mean_log_rem:+.6f} "
      f"exp_mean_log_rem={np.exp(mean_log_rem):.4f} top3_avg_log={top3_avg:+.6f} top3_share={share3:+.4f} thr%={thr:.4f}")
for c in (0.0025, 0.005, 0.01):
    v = basket_vals(set(trio), c)
    # 该成本下top3平均log份额(描述性)
    lc = np.zeros(len(ev))
    for run in runs:
        for t in run['trades']:
            lc[evkey[(int(t['en']), int(t['i']))]] += np.log(1 + t['f']*(t['r'] - c))
    lc /= 30.0
    denom = float(np.log(v).mean())
    print(f"REM-COST cost{c*100:.2f}% med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} "
          f"mean_log={denom:+.6f} top3_avg_log={lc[top3].sum():+.6f} top3_share={lc[top3].sum()/denom:+.4f}")

# ===== 三笔逐笔: 入选机制/单种子log/平均log分解 =====
print("== TOP3 per-event ==")
net_rank = {n: 1 + int((net[rem_events] > net[n]).sum()) for n in top3}
for k, n in enumerate(top3, 1):
    x = ev[n]; per_seed_log = float(np.log(1 + x['f']*net[n]))
    assert abs(logc_avg[n] - incl[n]/30.0*per_seed_log) < 1e-12
    cands = by[x['en']]
    cand_str = ";".join(f"{syms[y['i']]}:net={y['r']-0.005:+.6f},f={y['f']:.4f},incl={incl[find(y['date'],syms[y['i']])]}/30"
                         for y in cands)
    turn_pct = float((turn < turn[n]).mean())
    print(f"TOP3-{k} {x['date']} {syms[x['i']]} exit_day={days[x['ex']]} yr={x['yr']} hi={bool(hi[n])} "
          f"turn_en-1%={turn[n]:.4f} turn_pctile_of153={turn_pct:.4f} gross_r={x['r']:+.6f} net={net[n]:+.6f} "
          f"net_rank_of150rem={net_rank[n]} f={x['f']:.6f} factor={1+x['f']*net[n]:.6f} per_seed_log={per_seed_log:+.6f} "
          f"incl={incl[n]}/30 avg_log={logc_avg[n]:+.6f} share={logc_avg[n]/mean_log_rem:+.4f} "
          f"same_day_cands={len(cands)} [{cand_str}] seeds={seed_has[n]}")
# 入选结构: 共现
a, b, c_ = (set(seed_has[n]) for n in top3)
print(f"COOC 604only={len(a-b-c_)} 604+732={len(a&b-c_)} 604+2933={len(a&c_-b)} all3={len(a&b&c_)} "
      f"732only={len(b-a-c_)} 2933only={len(c_-a-b)} neither_732_nor_2933={30-len(b|c_)} both_732_2933={len(b&c_)}")
# 2022-05-05同日二选一: 均匀随机期望与二项描述
p_le9 = sum(math.comb(30, i) for i in range(0, 10)) / 2**30
print(f"DRAW 2022-05-05 cands=2 uniform_expected_each=15.0 sd={math.sqrt(30*0.25):.4f} "
      f"observed_732={len(b)} observed_2933={len(c_)} binom_two_sided_p_le9_or_ge21={2*p_le9:.4f} (descriptive)")
# 两组种子余篮子对比 + 剔该槽位后对比(隔离其余成交差异)
rem_ex_slot = basket_vals(set(trio) | {top3[1], top3[2]})
for tag, seeds in (('SEEDS-732', sorted(b)), ('SEEDS-2933', sorted(c_))):
    v, w = rem[seeds], rem_ex_slot[seeds]
    print(f"{tag} n={len(seeds)} seeds={seeds} rem_med={np.median(v):.4f} p10={np.percentile(v,10):.4f} "
          f"p90={np.percentile(v,90):.4f} min={v.min():.4f} max={v.max():.4f} mean={v.mean():.4f} "
          f"mean_log={np.log(v).mean():+.6f} rem_ex_20220505slot_med={np.median(w):.4f} mean_log_ex_slot={np.log(w).mean():+.6f}")
slot_log_732 = float(np.log(1 + ev[top3[1]]['f']*net[top3[1]]))
slot_log_2933 = float(np.log(1 + ev[top3[2]]['f']*net[top3[2]]))
print(f"SLOT per_seed_log_732={slot_log_732:+.6f} per_seed_log_2933={slot_log_2933:+.6f} "
      f"diff={slot_log_732-slot_log_2933:+.6f} factor_ratio={math.exp(slot_log_732-slot_log_2933):.4f} "
      f"group_mean_log_diff={np.log(rem[sorted(b)]).mean()-np.log(rem[sorted(c_)]).mean():+.6f} "
      f"group_mean_log_ex_slot_diff={np.log(rem_ex_slot[sorted(b)]).mean()-np.log(rem_ex_slot[sorted(c_)]).mean():+.6f}")

# ===== 93.68%构成: 分子/分母/其余147笔 =====
print("== 93.68% composition ==")
rest = [n for n in rem_events if n not in top3]
rest_avg = float(logc_avg[rest].sum())
assert abs(top3_avg + rest_avg - mean_log_rem) < 1e-9
pos_rest = [n for n in rest if logc_avg[n] > 0]; neg_rest = [n for n in rest if logc_avg[n] < 0]
ever_rest = [n for n in rest if incl[n] > 0]
print(f"COMP numerator_top3={top3_avg:+.6f} denominator_mean_log_rem={mean_log_rem:+.6f} share={share3:+.4f} "
      f"rest147_avg_log={rest_avg:+.6f} rest_share={rest_avg/mean_log_rem:+.4f} exp_rest={math.exp(rest_avg):.4f}")
for k, n in enumerate(top3, 1):
    print(f"COMP-PART {k} {syms[ev[n]['i']]} avg_log={logc_avg[n]:+.6f} share_of_denominator={logc_avg[n]/mean_log_rem:+.4f} "
          f"share_of_top3_numerator={logc_avg[n]/top3_avg:.4f} incl={incl[n]}/30 per_seed_log={np.log(1+ev[n]['f']*net[n]):+.6f}")
print(f"COMP-REST events={len(rest)} ever_included={len(ever_rest)} never={len(rest)-len(ever_rest)} "
      f"pos_contrib_events={len(pos_rest)} pos_avg_log={logc_avg[pos_rest].sum():+.6f} "
      f"neg_contrib_events={len(neg_rest)} neg_avg_log={logc_avg[neg_rest].sum():+.6f} "
      f"zero_contrib_events={len(rest)-len(pos_rest)-len(neg_rest)}")
all_pos = float(logc_avg[[n for n in rem_events if logc_avg[n] > 0]].sum())
print(f"COMP top3_share_of_all_positive_avg_log={top3_avg/all_pos:.4f} all_positive_avg_log={all_pos:+.6f} "
      f"cum_share_top1={logc_avg[top3[0]]/mean_log_rem:+.4f} cum_top2={logc_avg[top3[:2]].sum()/mean_log_rem:+.4f} cum_top3={share3:+.4f}")
# 15/15等分算术(若同日抽选恰半): 分子/分母同步变化
avg_1515 = 0.5*slot_log_732 + 0.5*slot_log_2933
top3_1515 = float(logc_avg[top3[0]]) + avg_1515
denom_1515 = mean_log_rem - float(logc_avg[top3[1]] + logc_avg[top3[2]]) + avg_1515
print(f"ARITH-1515 slot_avg_log_if_15_15={avg_1515:+.6f} observed_slot_avg_log={logc_avg[top3[1]]+logc_avg[top3[2]]:+.6f} "
      f"top3_avg_log_1515={top3_1515:+.6f} denominator_1515={denom_1515:+.6f} share_1515={top3_1515/denom_1515:+.4f} (arithmetic only)")

# ===== 描述性剔除/互换(事后, 非过滤) =====
print("== DROP/SWAP descriptive ==")
for tag, drop in (('drop_604', [top3[0]]), ('drop_732', [top3[1]]), ('drop_2933', [top3[2]]),
                  ('drop_604_732', top3[:2]), ('drop_604_2933', [top3[0], top3[2]]),
                  ('drop_732_2933', top3[1:]), ('drop_top3_all', top3)):
    v = basket_vals(set(trio) | set(drop))
    print(f"DROP {tag} med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} "
          f"mean_log={np.log(v).mean():+.6f} per_seed_diff_med={np.median(v-rem):+.4f} seeds_lower={int((v<rem).sum())}/30 "
          f"seeds_unchanged={int((np.abs(v-rem)<1e-12).sum())}/30")
# 同日互换算术: 全30种子该槽位都取732 / 都取2933
for tag, slot_n in (('all732', top3[1]), ('all2933', top3[2])):
    fac = 1 + ev[slot_n]['f']*net[slot_n]
    v = rem_ex_slot * fac
    print(f"SWAP {tag} med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} "
          f"mean_log={np.log(v).mean():+.6f} (same-day slot arithmetic only)")

# ===== P2辅助(沿5430) =====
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
print(f"P2 rem_events={len(rem_events)} entry_days={len(by)} entry_iso_weeks={len({iso_week(x['date']) for x in ev})} "
      f"rem_iso_weeks={len(wk)} entry_range={min(x['date'] for x in ev)}..{max(x['date'] for x in ev)} trades_per_seed_rem=26")
print("TRIALS: 0 new parameter sets (descriptive top3 remaining-trade composition audit only, top3 inherited from 5430 ex-post ranking, no selection); cumulative historical trials unverified")
print("formal_pass=0 (548 remaining-basket top3 composition audit only, no filter, freeze unchanged, no pass report)")
