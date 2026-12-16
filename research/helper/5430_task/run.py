#!/usr/bin/env python3
"""5430 548三笔全剔余篮子构成审计(续5425): 全剔中位1.3230的年份/种子构成与余量来源.
只审计不立过滤, formal_pass=0. 口径完全复用5425/5420/5412: 548全部可买事件153
(季报epsTTM负转正披露x低位冷票, 公告后首日开盘买持5日), en-1真换手
(turn_aligned_v2.npz, %), 极端组=en-1换手>=样本p90(5.6304%, 16事件),
目标3笔=5425 trio(2026-08-03 sh600641/2025-04-28 sh600678/2024-04-26 sz002494,
入场日/代码), 余篮子=同一种子原篮子去掉3笔成交(置现金不补位不重选, 每种子26笔),
净收益@0.5%=毛收益-0.005(事件级加性). 余量来源用精确log分解:
每种子 log(余篮子终值)=sum_余笔 log(1+f*(r-0.005)), 按年份/极端余部/事件归因,
份额分母=30种子平均 log(余篮子终值). top-k/留一年剔除仅为描述性脆弱度,
不扫阈值/不立过滤/不报过线."""
import datetime as dt
import numpy as np

def iso_week(datestr):
    y, w, _ = dt.date.fromisoformat(datestr).isocalendar()
    return (y, w)

# ===== 548 frozen events + basket (reuse 18w-work script, as 5425) =====
src = open('/home/hatch/workspace/18w-work/548_qturn_lowcold.py').read()
g = {}; exec(src[:src.index('out=dict(funnel=funnel')], g)
days, syms = g['days'], g['syms']
by, sk = g['build'](5)
ev = [x for v in by.values() for x in v]
runs = [g['basket'](by, sd) for sd in range(30)]
base = np.array([r['terminal'] for r in runs])
assert len(ev) == 153, len(ev)
assert abs(float(np.median(base)) - 1.9259) < 5e-4, np.median(base)
evkey = {(int(x['en']), int(x['i'])): n for n, x in enumerate(ev)}

def basket_vals(drop_idx, cost=0.005):
    vals = []
    for run in runs:
        keep = [t for t in run['trades']
                if evkey[(int(t['en']), int(t['i']))] not in drop_idx]
        vals.append(float(np.prod([1 + t['f']*(t['r']-cost) for t in keep])) if keep else 1.0)
    return np.array(vals)

def keep_trades(run, drop_idx):
    return [t for t in run['trades'] if evkey[(int(t['en']), int(t['i']))] not in drop_idx]

# ===== turnover / extreme group / trio (5420/5425 definitions) =====
tz = np.load('/home/hatch/workspace/18w-work/turn_aligned_v2.npz', allow_pickle=True)
TURN = tz['turn'].astype(float)
assert list(tz['days']) == days and list(tz['syms']) == syms, "turn grid mismatch"
en = np.array([x['en'] for x in ev]); ii = np.array([x['i'] for x in ev])
r = np.array([x['r'] for x in ev]); net = r - 0.005
yr = np.array([x['yr'] for x in ev]); f_ev = np.array([x['f'] for x in ev])
turn = TURN[en - 1, ii]
assert np.isfinite(turn).all(), "turn missing"
thr = float(np.percentile(turn, 90)); hi = turn >= thr
assert int(hi.sum()) == 16 and abs(thr - 5.6304) < 5e-4, (int(hi.sum()), thr)

targets = [('2026-08-03', 'sh600641'), ('2025-04-28', 'sh600678'), ('2024-04-26', 'sz002494')]
trio = []
for entry_date, sym in targets:
    cand = [n for n, x in enumerate(ev) if x['date'] == entry_date and syms[x['i']] == sym]
    assert len(cand) == 1, (entry_date, sym, cand)
    trio.append(cand[0])
assert all(hi[n] for n in trio)

rem = basket_vals(set(trio))            # 余篮子终值(30种子)
drop16 = basket_vals(set(np.where(hi)[0].tolist()))
assert abs(float(np.median(rem)) - 1.3230) < 5e-4, np.median(rem)
assert abs(float(np.percentile(rem, 10)) - 1.2097) < 5e-4
assert abs(float(np.percentile(rem, 90)) - 1.6713) < 5e-4
assert abs(float(np.median(drop16)) - 1.2777) < 5e-4, np.median(drop16)
for c, exp in ((0.0025, 1.4050), (0.005, 1.3230), (0.01, 1.1725)):
    v = basket_vals(set(trio), c)
    assert abs(float(np.median(v)) - exp) < 5e-4, (c, np.median(v))
    print(f"REM-COST cost{c*100:.2f}% med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}")
print(f"REPRO base_med={np.median(base):.4f} p10={np.percentile(base,10):.4f} p90={np.percentile(base,90):.4f} "
      f"rem_med={np.median(rem):.4f} rem_p10={np.percentile(rem,10):.4f} rem_p90={np.percentile(rem,90):.4f} "
      f"drop16_med={np.median(drop16):.4f} thr%={thr:.4f} hi_n=16/153")
n_rem_trades = [len(keep_trades(run, set(trio))) for run in runs]
assert min(n_rem_trades) == max(n_rem_trades) == 26, n_rem_trades
print(f"REM trades_per_seed min={min(n_rem_trades)} med={np.median(n_rem_trades):.0f} max={max(n_rem_trades)} "
      f"(base 29 - trio 3) events_remaining={153-3} entry_days={len(by)} "
      f"entry_iso_weeks={len({iso_week(x['date']) for x in ev})} "
      f"entry_range={min(x['date'] for x in ev)}..{max(x['date'] for x in ev)}")

# per-event inclusion + avg log contribution (exact decomposition, as 5425)
incl = np.zeros(len(ev), int); logc = np.zeros(len(ev))
for run in runs:
    for t in run['trades']:
        n = evkey[(int(t['en']), int(t['i']))]
        incl[n] += 1
        logc[n] += np.log(1 + t['f']*(t['r'] - 0.005))
logc_avg = logc / 30.0
assert all(incl[n] == 30 for n in trio)
mean_log_base = float(np.log(base).mean())
mean_log_rem = float(np.log(rem).mean())
mean_log_drop16 = float(np.log(drop16).mean())
assert abs(logc_avg.sum() - mean_log_base) < 1e-9
assert abs(sum(logc_avg[n] for n in range(len(ev)) if n not in trio) - mean_log_rem) < 1e-9
assert abs(logc_avg[trio].sum() - (mean_log_base - mean_log_rem)) < 1e-9
print(f"LOG mean_log_base={mean_log_base:+.6f} trio_avg_log={logc_avg[trio].sum():+.6f} "
      f"mean_log_rem={mean_log_rem:+.6f} exp(mean_log_rem)={np.exp(mean_log_rem):.4f} "
      f"mean_log_drop16={mean_log_drop16:+.6f} rem_minus_drop16_mean_log={mean_log_rem-mean_log_drop16:+.6f}")

# ===== 年份构成: 余篮子逐年子乘积 + 平均log归因 =====
print("== YEAR composition of remaining basket ==")
for y in sorted({x['yr'] for x in ev}):
    vals_rem, vals_base, ntr_rem = [], [], []
    for run in runs:
        kt = [t for t in keep_trades(run, set(trio)) if t['yr'] == y]
        bt = [t for t in run['trades'] if t['yr'] == y]
        vals_rem.append(float(np.prod([1+t['f']*(t['r']-0.005) for t in kt])) if kt else np.nan)
        vals_base.append(float(np.prod([1+t['f']*(t['r']-0.005) for t in bt])) if bt else np.nan)
        ntr_rem.append(len(kt))
    ev_y = [n for n in range(len(ev)) if yr[n] == y and n not in trio]
    avg_log_y = float(logc_avg[ev_y].sum())
    ever_y = sum(1 for n in ev_y if incl[n] > 0)
    print(f"YEAR {y} events_rem={len(ev_y)} ever_included={ever_y} trades_per_seed_rem med={np.median(ntr_rem):.0f} "
          f"min={min(ntr_rem)} max={max(ntr_rem)} subprod_rem_med={np.nanmedian(vals_rem):.4f} "
          f"p10={np.nanpercentile(vals_rem,10):.4f} p90={np.nanpercentile(vals_rem,90):.4f} "
          f"subprod_base_med={np.nanmedian(vals_base):.4f} avg_log={avg_log_y:+.6f} "
          f"share_of_mean_log_rem={avg_log_y/mean_log_rem:+.4f} "
          f"event_net_sum_rem={net[ev_y].sum():+.6f}")
for name, m in (('2021-23', lambda y: y <= 2023), ('2024-26', lambda y: y >= 2024)):
    vals = []
    for run in runs:
        kt = [t for t in keep_trades(run, set(trio)) if m(t['yr'])]
        vals.append(float(np.prod([1+t['f']*(t['r']-0.005) for t in kt])) if kt else np.nan)
    ev_s = [n for n in range(len(ev)) if m(yr[n]) and n not in trio]
    print(f"SEGMENT {name} subprod_rem_med={np.nanmedian(vals):.4f} p10={np.nanpercentile(vals,10):.4f} "
          f"p90={np.nanpercentile(vals,90):.4f} avg_log={logc_avg[ev_s].sum():+.6f} "
          f"share_of_mean_log_rem={logc_avg[ev_s].sum()/mean_log_rem:+.4f} events_rem={len(ev_s)}")
# 留一年剔除(描述性): 余篮子再去掉某年全部余笔
for y in sorted({x['yr'] for x in ev}):
    drop_y = set(trio) | {n for n in range(len(ev)) if yr[n] == y}
    v = basket_vals(drop_y)
    print(f"LEAVE-YEAR-OUT drop_year={y} rem_med={np.median(v):.4f} p10={np.percentile(v,10):.4f} "
          f"p90={np.percentile(v,90):.4f} per_seed_diff_med={np.median(v-rem):+.4f} seeds_lower={int((v<rem).sum())}/30")

# ===== 种子构成 =====
print("== SEED composition of remaining basket ==")
order = np.argsort(rem)
print(f"SEED rem min={rem.min():.4f} p10={np.percentile(rem,10):.4f} med={np.median(rem):.4f} "
      f"p90={np.percentile(rem,90):.4f} max={rem.max():.4f} mean={rem.mean():.4f} sd={rem.std(ddof=1):.4f} "
      f"seeds_above_1={int((rem>1).sum())}/30 seeds_above_1.2={int((rem>1.2).sum())}/30 "
      f"seeds_above_drop16_med={int((rem>np.median(drop16)).sum())}/30")
print("SEED sorted_rem=" + ",".join(f"s{int(s)}:{rem[s]:.4f}" for s in order))
# 每种子胜负笔与正负log
win_ct, pos_log, neg_log = [], [], []
for run in runs:
    kt = keep_trades(run, set(trio))
    logs = np.array([np.log(1+t['f']*(t['r']-0.005)) for t in kt])
    win_ct.append(int((logs > 0).sum())); pos_log.append(float(logs[logs>0].sum()))
    neg_log.append(float(logs[logs<0].sum()))
print(f"SEED win_trades_per_seed med={np.median(win_ct):.0f} min={min(win_ct)} max={max(win_ct)} /26 "
      f"pos_log_per_seed med={np.median(pos_log):+.4f} min={min(pos_log):+.4f} max={max(pos_log):+.4f} "
      f"neg_log_per_seed med={np.median(neg_log):+.4f} min={min(neg_log):+.4f} max={max(neg_log):+.4f} "
      f"mean_pos_log={np.mean(pos_log):+.6f} mean_neg_log={np.mean(neg_log):+.6f}")
for tag, seeds in (('BOTTOM3', order[:3]), ('TOP3', order[-3:][::-1])):
    for s in seeds:
        kt = keep_trades(runs[int(s)], set(trio))
        yl = {}
        for t in kt:
            yl[t['yr']] = yl.get(t['yr'], 0.0) + float(np.log(1+t['f']*(t['r']-0.005)))
        best = max(kt, key=lambda t: t['f']*(t['r']-0.005))
        worst = min(kt, key=lambda t: t['f']*(t['r']-0.005))
        print(f"SEED-{tag} seed={int(s)} rem={rem[s]:.4f} base={base[s]:.4f} win={sum(1 for t in kt if t['r']>0.005)}/26 "
              f"year_log=" + ",".join(f"{y}:{yl.get(y,0.0):+.4f}" for y in sorted({x['yr'] for x in ev})) +
              f" best={best['date']}/{syms[best['i']]} net={best['r']-0.005:+.6f} "
              f"worst={worst['date']}/{syms[worst['i']]} net={worst['r']-0.005:+.6f}")
# 种子间离散来源: 余篮子终值与各年log的相关(描述性)
for y in sorted({x['yr'] for x in ev}):
    yl_seed = []
    for run in runs:
        yl_seed.append(sum(float(np.log(1+t['f']*(t['r']-0.005)))
                           for t in keep_trades(run, set(trio)) if t['yr'] == y))
    yl_seed = np.array(yl_seed)
    corr = float(np.corrcoef(yl_seed, np.log(rem))[0, 1]) if yl_seed.std() > 0 else float('nan')
    print(f"SEED-DISP year={y} year_log_sd_across_seeds={yl_seed.std(ddof=1):.4f} "
          f"corr_year_log_vs_log_rem={corr:+.4f}")
print(f"SEED-DISP log_rem_sd={np.log(rem).std(ddof=1):.4f} log_base_sd={np.log(base).std(ddof=1):.4f} "
      f"corr_log_rem_vs_log_base={float(np.corrcoef(np.log(rem), np.log(base))[0,1]):+.4f}")

# ===== 余量来源: 极端余部 vs 非极端 / 事件集中度 =====
print("== SOURCE of remaining margin ==")
hi_rem = [n for n in np.where(hi)[0] if n not in trio]
nonhi = [n for n in np.where(~hi)[0]]
print(f"SOURCE hi_remaining events={len(hi_rem)} ever_included={sum(1 for n in hi_rem if incl[n]>0)} "
      f"avg_log={logc_avg[hi_rem].sum():+.6f} share_of_mean_log_rem={logc_avg[hi_rem].sum()/mean_log_rem:+.4f} "
      f"event_net_sum={net[hi_rem].sum():+.6f}")
print(f"SOURCE nonhi events={len(nonhi)} ever_included={sum(1 for n in nonhi if incl[n]>0)} "
      f"avg_log={logc_avg[nonhi].sum():+.6f} share_of_mean_log_rem={logc_avg[nonhi].sum()/mean_log_rem:+.4f} "
      f"event_net_sum={net[nonhi].sum():+.6f}")
rem_events = [n for n in range(len(ev)) if n not in trio]
ever = [n for n in rem_events if incl[n] > 0]
always_rem = [n for n in rem_events if incl[n] == 30]
print(f"SOURCE rem_events={len(rem_events)} ever_included_distinct={len(ever)} never_included={len(rem_events)-len(ever)} "
      f"always_included_30of30={len(always_rem)}")
for n in sorted(always_rem, key=lambda n: -logc_avg[n]):
    print(f"ALWAYS-REM {ev[n]['date']} {syms[ev[n]['i']]} yr={yr[n]} hi={bool(hi[n])} turn%={turn[n]:.4f} "
          f"net={net[n]:+.6f} avg_log={logc_avg[n]:+.6f} share_of_mean_log_rem={logc_avg[n]/mean_log_rem:+.4f} "
          f"same_day_cands={len(by[ev[n]['en']])}")
ranked = sorted(ever, key=lambda n: -logc_avg[n])
for k, n in enumerate(ranked[:10], 1):
    print(f"TOPREM {k} {ev[n]['date']} {syms[ev[n]['i']]} yr={yr[n]} hi={bool(hi[n])} incl={incl[n]}/30 "
          f"net={net[n]:+.6f} avg_log={logc_avg[n]:+.6f} share_of_mean_log_rem={logc_avg[n]/mean_log_rem:+.4f}")
for k in (1, 3, 5, 10, 20):
    s = float(logc_avg[ranked[:k]].sum())
    print(f"TOPK k={k} cum_avg_log={s:+.6f} share_of_mean_log_rem={s/mean_log_rem:+.4f}")
neg_ranked = sorted(ever, key=lambda n: logc_avg[n])
for k, n in enumerate(neg_ranked[:5], 1):
    print(f"BOTREM {k} {ev[n]['date']} {syms[ev[n]['i']]} yr={yr[n]} hi={bool(hi[n])} incl={incl[n]}/30 "
          f"net={net[n]:+.6f} avg_log={logc_avg[n]:+.6f} share_of_mean_log_rem={logc_avg[n]/mean_log_rem:+.4f}")
# 描述性脆弱度: 余篮子再剔 top-k 贡献事件(事后识别, 非过滤)
for k in (1, 3, 5, 10):
    v = basket_vals(set(trio) | set(ranked[:k]))
    print(f"DROP-TOPK-REM k={k} rem_med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} "
          f"per_seed_diff_med={np.median(v-rem):+.4f} seeds_lower={int((v<rem).sum())}/30")
# 余笔事件级分布(150事件)与入选加权
net_rem_ev = net[rem_events]
print(f"EVENT-REM n={len(rem_events)} net_sum={net_rem_ev.sum():+.6f} net_mean={net_rem_ev.mean():+.6f} "
      f"net_med={np.median(net_rem_ev):+.6f} win_rate={float((net_rem_ev>0).mean()):.4f} "
      f"pos_n={int((net_rem_ev>0).sum())} pos_sum={net_rem_ev[net_rem_ev>0].sum():+.6f} "
      f"neg_n={int((net_rem_ev<0).sum())} neg_sum={net_rem_ev[net_rem_ev<0].sum():+.6f}")

# ===== P2 辅助: 余篮子最大回撤 / 余事件按周等权t =====
dds = []
for run in runs:
    kt = keep_trades(run, set(trio))
    eq = np.concatenate([[1.0], np.cumprod([1 + t['f']*(t['r']-0.005) for t in kt])])
    dds.append(float(np.min(eq/np.maximum.accumulate(eq) - 1)))
print(f"P2 rem_maxdd_per_seed med={np.median(dds):.4f} min={min(dds):.4f} max={max(dds):.4f} (trade-point equity only)")
wk = {}
for n in rem_events:
    wk.setdefault(iso_week(ev[n]['date']), []).append(net[n])
wk_mean = np.array([np.mean(v) for v in wk.values()])
t_wk = wk_mean.mean()/(wk_mean.std(ddof=1)/np.sqrt(len(wk_mean)))
print(f"P2 rem_weekly_eq weeks={len(wk_mean)} week_mean_net={wk_mean.mean():+.6f} "
      f"week_sd={wk_mean.std(ddof=1):.6f} t={t_wk:+.4f} (150 remaining events, descriptive)")
print("TRIALS: 0 new parameter sets (descriptive remaining-basket composition audit only, trio/threshold inherited from 5425/5420, no selection); cumulative historical trials unverified")
print("formal_pass=0 (548 remaining-basket composition audit only, no filter, freeze unchanged, no pass report)")
