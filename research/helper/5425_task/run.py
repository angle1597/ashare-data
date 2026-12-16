#!/usr/bin/env python3
"""5425 548必入选3事件构成审计(续5420): 2024-26年3个必入选极端高换手事件逐笔/种子构成.
只审计不立过滤, formal_pass=0. 口径完全复用5420/5412: 548全部可买事件153
(季报epsTTM负转正披露x低位冷票, 公告后首日开盘买持5日), en-1真换手
(turn_aligned_v2.npz, %), 极端组=en-1换手>=样本p90(5.6304%, 16事件),
净收益@0.5%=毛收益-0.005(事件级加性); 篮子=单仓位顺序制30种子,
剔除=同一种子原篮子去掉该成交笔(置现金不补位不重选).
信号日=fin_bs pubDate(冻结脚本keep表), 入场日=pubDate后首个交易日(ev['date']).
目标3事件=5420的top3_always_included: 2026-08-03 sh600641 / 2025-04-28 sh600678 /
2024-04-26 sz002494(入场日/代码). 注: 5420 HI16中另有sh605358亦30/30入选(负收益),
本项一并核对并标注, 不改目标集. 禁止扫阈值/立过滤/报过线."""
import bisect, datetime as dt
import numpy as np

def iso_week(datestr):
    y, w, _ = dt.date.fromisoformat(datestr).isocalendar()
    return (y, w)

# ===== 548 frozen events + basket (reuse 18w-work script, as 5420) =====
src = open('/home/hatch/workspace/18w-work/548_qturn_lowcold.py').read()
g = {}; exec(src[:src.index('out=dict(funnel=funnel')], g)
days, syms = g['days'], g['syms']
by, sk = g['build'](5)
ev = [x for v in by.values() for x in v]
runs = [g['basket'](by, sd) for sd in range(30)]
base = np.array([r['terminal'] for r in runs])
assert len(ev) == 153, len(ev)
assert abs(float(np.median(base)) - 1.9259) < 5e-4, np.median(base)

def basket_vals(drop_idx, cost=0.005):
    """原篮子去掉drop_idx事件成交笔(置现金)后30种子终值."""
    vals = []
    for run in runs:
        keep = [t for t in run['trades']
                if evkey[(int(t['en']), int(t['i']))] not in drop_idx]
        vals.append(float(np.prod([1 + t['f']*(t['r']-cost) for t in keep])) if keep else 1.0)
    return np.array(vals)

evkey = {(int(x['en']), int(x['i'])): n for n, x in enumerate(ev)}
for c in (0.0025, 0.005, 0.01):
    vals = basket_vals(set(), c)
    print(f"[548 BASKET] cost{c*100:.2f}% med={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} p90={np.percentile(vals,90):.4f}")
print(f"[548 BASKET] entry_days={len(by)} trades_per_seed_med={np.median([len(r['trades']) for r in runs]):.0f} "
      f"trades_per_seed_min={min(len(r['trades']) for r in runs)} max={max(len(r['trades']) for r in runs)}")

# P2辅助: 独立周数(入场日ISO周) / 分段与逐年篮子子乘积 / 最大回撤(逐种子成交点权益)
entry_weeks = {iso_week(x['date']) for x in ev}
print(f"P2 sample events=153 entry_days={len(by)} entry_iso_weeks={len(entry_weeks)} "
      f"entry_range={min(x['date'] for x in ev)}..{max(x['date'] for x in ev)}")
for name, m in (('2021-23', lambda y: y <= 2023), ('2024-26', lambda y: y >= 2024)):
    vals = [float(np.prod([1+x['f']*(x['r']-0.005) for x in r['trades'] if m(x['yr'])]))
            if any(m(x['yr']) for x in r['trades']) else np.nan for r in runs]
    print(f"P2 segment {name} basket_subprod_med={np.nanmedian(vals):.4f} p10={np.nanpercentile(vals,10):.4f} p90={np.nanpercentile(vals,90):.4f}")
for y in sorted({x['yr'] for x in ev}):
    vals = [float(np.prod([1+x['f']*(x['r']-0.005) for x in r['trades'] if x['yr'] == y]))
            if any(x['yr'] == y for x in r['trades']) else np.nan for r in runs]
    ntr = np.median([sum(1 for x in r['trades'] if x['yr'] == y) for r in runs])
    print(f"P2 year {y} events={sum(1 for x in ev if x['yr']==y)} basket_subprod_med={np.nanmedian(vals):.4f} trades_per_seed_med={ntr:.0f}")
dds = []
for run in runs:
    eq = np.cumprod([1 + t['f']*(t['r']-0.005) for t in run['trades']])
    eq = np.concatenate([[1.0], eq])
    dds.append(float(np.min(eq/np.maximum.accumulate(eq) - 1)))
print(f"P2 maxdd_per_seed med={np.median(dds):.4f} min={min(dds):.4f} max={max(dds):.4f} (trade-point equity only)")
# 按周等权t: 事件净收益@0.5%按入场ISO周取周均值, t=mean/(sd/sqrt(n_weeks))
net_all = np.array([x['r'] - 0.005 for x in ev])
wk = {}
for x, nv in zip(ev, net_all):
    wk.setdefault(iso_week(x['date']), []).append(nv)
wk_mean = np.array([np.mean(v) for v in wk.values()])
t_wk = wk_mean.mean()/(wk_mean.std(ddof=1)/np.sqrt(len(wk_mean)))
print(f"P2 weekly_eq weeks={len(wk_mean)} week_mean_net={wk_mean.mean():+.6f} week_sd={wk_mean.std(ddof=1):.6f} t={t_wk:+.4f}")

# ===== en-1 turnover, extreme group (5420 definition) =====
tz = np.load('/home/hatch/workspace/18w-work/turn_aligned_v2.npz', allow_pickle=True)
TURN = tz['turn'].astype(float)
assert list(tz['days']) == days and list(tz['syms']) == syms, "turn grid mismatch"
en = np.array([x['en'] for x in ev]); ii = np.array([x['i'] for x in ev])
r = np.array([x['r'] for x in ev]); net = r - 0.005
yr = np.array([x['yr'] for x in ev]); f_ev = np.array([x['f'] for x in ev])
turn = TURN[en - 1, ii]
assert np.isfinite(turn).all(), "turn missing"
thr = float(np.percentile(turn, 90))
hi = turn >= thr
assert int(hi.sum()) == 16 and abs(thr - 5.6304) < 5e-4, (int(hi.sum()), thr)
share = float(net[hi].sum() / net.sum())
assert abs(share - 0.2958) < 5e-4, share
print(f"REPRO-5420 thr%={thr:.4f} hi_n=16/153 hi_net_sum={net[hi].sum():+.6f} all_net_sum={net.sum():+.6f} "
      f"hi_share={share:+.4f} base_med={np.median(base):.4f}")

# per-event inclusion + log contribution across seeds (5420 exact decomposition)
incl = np.zeros(len(ev), int); logc = np.zeros(len(ev))
seq_pos = {n: [] for n in range(len(ev))}      # 在各种子篮子中的成交序号(1起)
prev_gap = {n: [] for n in range(len(ev))}     # 与上一成交笔离场日的交易日间隔(en-prev_ex)
for run in runs:
    for k, t in enumerate(run['trades']):
        n = evkey[(int(t['en']), int(t['i']))]
        incl[n] += 1
        logc[n] += np.log(1 + t['f']*(t['r'] - 0.005))
        seq_pos[n].append(k + 1)
        prev_gap[n].append(int(t['en']) - int(run['trades'][k-1]['ex']) if k > 0 else -1)
logc_avg = logc / 30.0
drop16 = basket_vals(set(np.where(hi)[0].tolist()))
assert abs(float(np.median(drop16)) - 1.2777) < 5e-4, np.median(drop16)
mean_log_gap = float((np.log(base) - np.log(drop16)).mean())
assert abs(logc_avg[hi].sum() - mean_log_gap) < 1e-9
assert abs(mean_log_gap - 0.390029) < 5e-6, mean_log_gap
print(f"REPRO-5420 drop16_med={np.median(drop16):.4f} mean_log_gap={mean_log_gap:+.6f} "
      f"hi_ever_included={int((incl[hi]>0).sum())}/16")
# 2022/23年6笔极端事件从未选中核对
old6 = hi & (yr <= 2023)
print(f"REPRO-5420 hi_2022_23 n={int(old6.sum())} incl_total={int(incl[old6].sum())} "
      f"events=" + ",".join(f"{ev[n]['date']}/{syms[ev[n]['i']]}:incl{incl[n]}" for n in np.where(old6)[0]))
assert int(old6.sum()) == 6 and int(incl[old6].sum()) == 0
# 全部30/30入选的极端事件(核对'3个必入选'表述)
always_hi = [n for n in np.where(hi)[0] if incl[n] == 30]
print(f"ALWAYS-INCL hi events incl=30/30 n={len(always_hi)}: " +
      " ".join(f"{ev[n]['date']}/{syms[ev[n]['i']]} net={net[n]:+.6f} log_share={logc_avg[n]/mean_log_gap:+.4f}"
               for n in sorted(always_hi, key=lambda n: -net[n])))

# ===== target trio: 5420 top3_always_included =====
targets = [('2026-08-03', 'sh600641'), ('2025-04-28', 'sh600678'), ('2024-04-26', 'sz002494')]
expect = {  # 5420 output.txt HI16 / DROP-SINGLE 原值, 逐项断言
    'sh600641': dict(turn=9.4944, net=0.231364, f=0.7590, log_share=0.4148, drop_single=1.6383),
    'sh600678': dict(turn=8.2653, net=0.137857, f=0.9898, log_share=0.3280, drop_single=1.6947),
    'sz002494': dict(turn=9.0288, net=0.092493, f=0.9693, log_share=0.2201, drop_single=1.7675),
}
# 信号日恢复: 冻结脚本keep=(code6, pubDate), 入场=pubDate后首个交易日
keep = g['keep']
sig_by_code = {}
for code6, sd in keep:
    sig_by_code.setdefault(code6, []).append(sd)

trio = []
for entry_date, sym in targets:
    cand = [n for n, x in enumerate(ev) if x['date'] == entry_date and syms[x['i']] == sym]
    assert len(cand) == 1, (entry_date, sym, cand)
    n = cand[0]; trio.append(n)
    x = ev[n]
    sigs = [sd for sd in sig_by_code.get(sym[-6:], [])
            if bisect.bisect_right(days, sd) == x['en']]
    assert len(sigs) == 1, (sym, sigs)
    pct_rank = float((turn <= turn[n]).mean())          # 153事件en-1换手中的分位(<=占比)
    rank_desc = int((turn > turn[n]).sum()) + 1          # 换手降序名次
    net_rank_desc = int((net > net[n]).sum()) + 1
    vals1 = basket_vals({n})
    e = expect[sym]
    assert abs(turn[n] - e['turn']) < 5e-4 and abs(net[n] - e['net']) < 5e-6
    assert abs(f_ev[n] - e['f']) < 5e-4 and incl[n] == 30
    assert abs(logc_avg[n]/mean_log_gap - e['log_share']) < 5e-4
    assert abs(float(np.median(vals1)) - e['drop_single']) < 5e-4
    pos = np.array(seq_pos[n]); gaps = np.array(prev_gap[n])
    print(f"TRIO {sym} signal_pubDate={sigs[0]} entry={x['date']} en-1={days[x['en']-1]} exit={days[x['ex']]} "
          f"hold_trading_days={x['ex']-x['en']+1} same_day_cands={len(by[x['en']])} yr={yr[n]}")
    print(f"TRIO {sym} turn_en-1%={turn[n]:.4f} turn_pctile_in153={pct_rank:.4f} turn_rank_desc={rank_desc}/153 "
          f"gross_r={r[n]:+.6f} net@0.5%={net[n]:+.6f} net_rank_desc={net_rank_desc}/153 f={f_ev[n]:.4f} "
          f"factor@0.5%={1+f_ev[n]*net[n]:.6f}")
    print(f"TRIO {sym} incl={incl[n]}/30 incl_share={incl[n]/30:.4f} seq_pos min={pos.min()} med={np.median(pos):.0f} max={pos.max()} "
          f"prev_exit_gap_td min={gaps.min()} med={np.median(gaps):.0f} max={gaps.max()} "
          f"avg_log={logc_avg[n]:+.6f} log_share_of_mean_gap={logc_avg[n]/mean_log_gap:+.4f}")
    print(f"TRIO {sym} drop_single basket med={np.median(vals1):.4f} p10={np.percentile(vals1,10):.4f} p90={np.percentile(vals1,90):.4f} "
          f"vs_base_med_diff={np.median(vals1)-np.median(base):+.4f} per_seed_diff_med={np.median(vals1-base):+.4f} "
          f"seeds_lower={int((vals1<base).sum())}/30")

# trio合计与组合剔除
trio_log_share = float(logc_avg[trio].sum() / mean_log_gap)
assert abs(trio_log_share - 0.9629) < 5e-4, trio_log_share
print(f"TRIO-SUM net_sum={net[trio].sum():+.6f} share_of_hi_net={net[trio].sum()/net[hi].sum():+.4f} "
      f"share_of_all_net={net[trio].sum()/net.sum():+.4f} avg_log_sum={logc_avg[trio].sum():+.6f} "
      f"log_share_of_mean_gap={trio_log_share:+.4f} entry_iso_weeks={len({iso_week(ev[n]['date']) for n in trio})}")
for n in trio:
    print(f"TRIO-SHARE {syms[ev[n]['i']]} share_of_trio_log={logc_avg[n]/logc_avg[trio].sum():+.4f} "
          f"share_of_trio_net={net[n]/net[trio].sum():+.4f}")
import itertools
for k in (2, 3):
    for combo in itertools.combinations(trio, k):
        vals = basket_vals(set(combo))
        print(f"DROP-COMBO {'+'.join(syms[ev[n]['i']] for n in combo)} basket med={np.median(vals):.4f} "
              f"p10={np.percentile(vals,10):.4f} p90={np.percentile(vals,90):.4f} "
              f"per_seed_diff_med={np.median(vals-base):+.4f} seeds_lower={int((vals<base).sum())}/30")
for c in (0.0025, 0.005, 0.01):
    vals = basket_vals(set(trio), c)
    print(f"DROP-TRIO cost{c*100:.2f}% basket med={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} p90={np.percentile(vals,90):.4f}")
# 第4笔30/30(负收益)对账: 5420'3个必入选'未含它
extra = [n for n in always_hi if n not in trio]
for n in extra:
    vals1 = basket_vals({n})
    print(f"EXTRA-ALWAYS {ev[n]['date']} {syms[ev[n]['i']]} turn%={turn[n]:.4f} net={net[n]:+.6f} incl={incl[n]}/30 "
          f"log_share={logc_avg[n]/mean_log_gap:+.4f} drop_single_med={np.median(vals1):.4f} "
          f"same_day_cands={len(by[ev[n]['en']])}")
print(f"ALWAYS4 log_share_sum={logc_avg[always_hi].sum()/mean_log_gap:+.4f} "
      f"(trio {trio_log_share:+.4f} + extra {logc_avg[extra].sum()/mean_log_gap:+.4f})")
print("TRIALS: 0 new parameter sets (descriptive per-event/seed audit only, threshold and trio inherited from 5420, no selection); cumulative historical trials unverified")
print("formal_pass=0 (548 trio composition audit only, no filter, freeze unchanged, no pass report)")
