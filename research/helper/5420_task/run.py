#!/usr/bin/env python3
"""5420 548极端高换手集中构成审计(续5412): top10% 16事件年份/净收益构成与
剔后篮子1.2777来源, 只审计不立过滤.
口径完全复用5412: 548全部可买事件153(公告后首日开盘买, 持5日), 主读数=en-1真换手
(turn_aligned_v2.npz, 单位%), 极端组=en-1换手>=样本p90(门槛5.6304%, 16事件),
净收益@0.5%=毛收益-0.005(事件级加性); 剔组篮子=同一种子原篮子去掉极端组成交笔
(置现金不补位不重选), 30种子中位. 切点含全样本信息, 不可作事前过滤.
篮子来源分解: 每种子 base=keep_prod*dropped_prod(乘法可交换), 故
log(base/drop)=sum_{dropped} log(1+f*(r-0.005)) 精确可加, 按事件/年份归因;
中位终值差本身不可加, 归因用30种子平均log差. formal_pass=0."""
import numpy as np

def ranks(x):
    return np.argsort(np.argsort(x)).astype(float)
def spear(x, y):
    return float(np.corrcoef(ranks(x), ranks(y))[0, 1])

# ===== 548 frozen events + basket (reuse 18w-work script, as 5412) =====
src = open('/home/hatch/workspace/18w-work/548_qturn_lowcold.py').read()
g = {}; exec(src[:src.index('out=dict(funnel=funnel')], g)
days, syms = g['days'], g['syms']
by, sk = g['build'](5)
ev = [x for v in by.values() for x in v]
runs = [g['basket'](by, sd) for sd in range(30)]
base = np.array([r['terminal'] for r in runs])
assert len(ev) == 153, len(ev)
assert abs(float(np.median(base)) - 1.9259) < 5e-4, np.median(base)
for c in (0.0025, 0.005, 0.01):
    vals = [float(np.prod([1 + x['f']*(x['r']-c) for x in r['trades']])) if r['trades'] else 1.0 for r in runs]
    print(f"[548 BASKET] cost{c*100:.2f}% med={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} p90={np.percentile(vals,90):.4f}")
print(f"[548 BASKET] entry_days={len(by)} trades_per_seed_med={np.median([len(r['trades']) for r in runs]):.0f}")

# ===== en-1 turnover, top10% extreme group (5412 definition) =====
tz = np.load('/home/hatch/workspace/18w-work/turn_aligned_v2.npz', allow_pickle=True)
TURN = tz['turn'].astype(float)
assert list(tz['days']) == days and list(tz['syms']) == syms, "turn grid mismatch"
en = np.array([x['en'] for x in ev]); ii = np.array([x['i'] for x in ev])
r = np.array([x['r'] for x in ev]); net = r - 0.005
yr = np.array([x['yr'] for x in ev]); f_ev = np.array([x['f'] for x in ev])
turn = TURN[en - 1, ii]
assert np.isfinite(turn).all(), "turn missing"
thr = float(np.percentile(turn, 90))
hi = turn >= thr; lo = ~hi
assert int(hi.sum()) == 16, int(hi.sum())
assert abs(thr - 5.6304) < 5e-4, thr
share = float(net[hi].sum() / net.sum())
assert abs(share - 0.2958) < 5e-4, share
print(f"REPRO thr%={thr:.4f} hi_n={int(hi.sum())}/153 hi_net_sum={net[hi].sum():+.6f} "
      f"all_net_sum={net.sum():+.6f} rest_net_sum={net[lo].sum():+.6f} hi_share={share:+.4f} "
      f"hi_net_mean={net[hi].mean():+.6f} hi_net_med={np.median(net[hi]):+.6f} hi_win={(net[hi]>0).mean():.4f} "
      f"rest_net_mean={net[lo].mean():+.6f} rest_net_med={np.median(net[lo]):+.6f} rest_win={(net[lo]>0).mean():.4f}")
print(f"REPRO turn% hi min={turn[hi].min():.4f} med={np.median(turn[hi]):.4f} max={turn[hi].max():.4f} | "
      f"rest med={np.median(turn[lo]):.4f} max={turn[lo].max():.4f} | spearman_all={spear(turn, net):+.4f} "
      f"spearman_within_hi={spear(turn[hi], net[hi]):+.4f} spearman_within_rest={spear(turn[lo], net[lo]):+.4f}")
print(f"HI sign split: pos_n={int((net[hi]>0).sum())} pos_net_sum={net[hi][net[hi]>0].sum():+.6f} "
      f"neg_n={int((net[hi]<=0).sum())} neg_net_sum={net[hi][net[hi]<=0].sum():+.6f}")
print(f"HI entry_days_distinct={len(set(en[hi].tolist()))} rest_entry_days_distinct={len(set(en[lo].tolist()))} "
      f"f(lot_frac) hi med={np.median(f_ev[hi]):.4f} min={f_ev[hi].min():.4f} max={f_ev[hi].max():.4f} | "
      f"rest med={np.median(f_ev[lo]):.4f}")

# ===== year composition: hi vs rest vs all (event-level additive net) =====
print("YEAR-COMP year | hi_n hi_net_sum hi_share_of_allnet hi_mean hi_med hi_win hi_turn_med | "
      "rest_n rest_net_sum rest_mean | all_n all_net_sum hi_frac_of_year_events")
for y in sorted(set(yr.tolist())):
    m = yr == y; mh, ml = m & hi, m & lo
    print(f"YEAR {y} hi_n={int(mh.sum())} hi_net_sum={net[mh].sum():+.6f} "
          f"hi_share_of_allnet={net[mh].sum()/net.sum():+.4f} "
          f"hi_mean={net[mh].mean() if mh.any() else float('nan'):+.6f} "
          f"hi_med={np.median(net[mh]) if mh.any() else float('nan'):+.6f} "
          f"hi_win={(net[mh]>0).mean() if mh.any() else float('nan'):.4f} "
          f"hi_turn_med={np.median(turn[mh]) if mh.any() else float('nan'):.4f} | "
          f"rest_n={int(ml.sum())} rest_net_sum={net[ml].sum():+.6f} rest_share_of_allnet={net[ml].sum()/net.sum():+.4f} "
          f"rest_mean={net[ml].mean() if ml.any() else float('nan'):+.6f} | "
          f"all_n={int(m.sum())} all_net_sum={net[m].sum():+.6f} hi_frac={mh.sum()/m.sum():.4f}")

# ===== basket drop reproduction + exact log attribution =====
evkey = {(int(x['en']), int(x['i'])): n for n, x in enumerate(ev)}
def basket_drop(dmask):
    vals, dropped = [], []
    for run in runs:
        keep = [t for t in run['trades'] if not dmask[evkey[(int(t['en']), int(t['i']))]]]
        dropped.append(len(run['trades']) - len(keep))
        vals.append(float(np.prod([1 + t['f']*(t['r']-0.005) for t in keep])) if keep else 1.0)
    return np.array(vals), np.array(dropped)
drop_vals, dropped_n = basket_drop(hi)
assert abs(float(np.median(drop_vals)) - 1.2777) < 5e-4, np.median(drop_vals)
log_gap = np.log(base) - np.log(drop_vals)  # per seed, exact sum of dropped log-factors
print(f"BASKET-DROP base_med={np.median(base):.4f} drop_med={np.median(drop_vals):.4f} "
      f"drop_p10={np.percentile(drop_vals,10):.4f} drop_p90={np.percentile(drop_vals,90):.4f} "
      f"per_seed_diff_med={np.median(drop_vals-base):+.4f} seeds_drop_gt_base={int((drop_vals>base).sum())}/30 "
      f"dropped_per_seed min={dropped_n.min()} med={np.median(dropped_n):.0f} max={dropped_n.max()} "
      f"mean_log_gap={log_gap.mean():+.6f} med_log_gap={np.median(log_gap):+.6f} "
      f"exp_mean_log_gap={np.exp(log_gap.mean()):.4f}")
# per-event inclusion + log contribution across seeds
incl = np.zeros(len(ev), int); logc = np.zeros(len(ev))
for run in runs:
    for t in run['trades']:
        n = evkey[(int(t['en']), int(t['i']))]
        incl[n] += 1
        logc[n] += np.log(1 + t['f']*(t['r'] - 0.005))
logc_avg = logc / 30.0
assert abs(logc_avg[hi].sum() - log_gap.mean()) < 1e-9
print(f"BASKET hi_events_ever_included={int((incl[hi]>0).sum())}/16 incl_count_hi min={incl[hi].min()} "
      f"med={np.median(incl[hi]):.0f} max={incl[hi].max()} | rest_ever={int((incl[lo]>0).sum())}/137 "
      f"incl_med_rest={np.median(incl[lo]):.0f}")
print("BASKET-LOG-ATTR by year (avg per-seed log contribution of dropped hi trades, share of mean log gap):")
for y in sorted(set(yr[hi].tolist())):
    m = hi & (yr == y)
    print(f"  LOGATTR year={y} hi_n={int(m.sum())} avg_log={logc_avg[m].sum():+.6f} "
          f"share={logc_avg[m].sum()/log_gap.mean():+.4f} incl_total={int(incl[m].sum())}")
# counterfactual: drop only hi events of one year / only top-k net hi events
for y in sorted(set(yr[hi].tolist())):
    vals, dn = basket_drop(hi & (yr == y))
    print(f"DROP-ONLY-YEAR {y} med={np.median(vals):.4f} per_seed_diff_med={np.median(vals-base):+.4f} "
          f"dropped_per_seed_med={np.median(dn):.0f}")
order_hi = np.where(hi)[0][np.argsort(-net[hi])]
cum = np.cumsum(net[order_hi]) / net.sum()
top3 = order_hi[[0, 3, 7]]  # three hi events included in all 30 seeds (ranks 1/4/8 by net)
print(f"BASKET top3_always_included avg_log_share={logc_avg[top3].sum()/log_gap.mean():+.4f} "
      f"events=" + ",".join(f"{ev[n]['date']}/{syms[ev[n]['i']][-6:]}" for n in top3))
for k in (1, 2, 3, 4, 8, 16):
    dm = np.zeros(len(ev), bool); dm[order_hi[:k]] = True
    vals, dn = basket_drop(dm)
    print(f"DROP-TOPK k={k} cum_net_share_of_all={cum[k-1]:+.4f} cum_net_share_of_hi={net[order_hi[:k]].sum()/net[hi].sum():+.4f} "
          f"basket_med={np.median(vals):.4f} per_seed_diff_med={np.median(vals-base):+.4f} "
          f"dropped_per_seed_med={np.median(dn):.0f} avg_log_share={logc_avg[order_hi[:k]].sum()/log_gap.mean():+.4f}")
# leave-one-out within hi: drop single hi event only (largest basket effect)
loo = []
for n in order_hi:
    dm = np.zeros(len(ev), bool); dm[n] = True
    vals, _ = basket_drop(dm)
    loo.append((float(np.median(vals)), n))
loo.sort()
print("DROP-SINGLE lowest basket medians (single hi event dropped): " +
      " ".join(f"{ev[n]['date']}/{syms[ev[n]['i']][-6:]}:{v:.4f}" for v, n in loo[:4]))

# ===== 16-event detail sorted by net desc =====
print("HI16 detail rank date sym yr turn_en-1% net@0.5% f incl/30 avg_log_contrib share_of_mean_log_gap cum_net_share_of_hi same_day_cands")
for rank, n in enumerate(order_hi, 1):
    print(f"HI16 {rank} {ev[n]['date']} {syms[ev[n]['i']]} yr={yr[n]} turn%={turn[n]:.4f} "
          f"net={net[n]:+.6f} f={f_ev[n]:.4f} incl={incl[n]}/30 avg_log={logc_avg[n]:+.6f} "
          f"log_share={logc_avg[n]/log_gap.mean():+.4f} cum_net_share_hi={net[order_hi[:rank]].sum()/net[hi].sum():+.4f} "
          f"same_day_cands={len(by[ev[n]['en']])}")
print("TRIALS: 0 new parameter sets (descriptive composition/attribution audit only, threshold inherited from 5412 sample p90, no selection); cumulative historical trials unverified")
print("formal_pass=0 (548 extreme-turnover composition audit only, no filter, freeze unchanged, no pass report)")
