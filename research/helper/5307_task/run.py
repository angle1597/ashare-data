#!/usr/bin/env python3
"""5307 双在场反向两段构成审计(续5302):段10/段12两线持仓事件与收益来源对照. 只审计.
口径完全复用5302/5297:548/632沿冻结脚本build(5)事件+basket(30种子,单票序贯非重叠,
持仓期Cf/open盯市,成本离场日扣),中位曲线(30种子逐日水平中位)有变动日=在场代理,
段=双在场连续段,段收益=段内中位曲线日收益复利. 本项只深挖反向段10(2025-04-28)与
段12(2026-11-05..06):逐日中位曲线收益 vs 30种子各自日收益分布、段内被选中持仓事件
(票/入场/离场/种子选中频次/f/事件r/逐日种子收益/成本分解)、可买池未选中事件、
等权代理同期、成本三档段收益. 中位曲线是逐日水平中位(15/16名种子均值),不是任一种子
曲线,段12的548将单独核对中位秩种子切换与典型种子方向的背离.
对账断言:双在场40日/12段;段10 +0.0728/-0.0311、段12 +0.0393/-0.0216 与5302一致.
formal_pass=0(只审计,不调权,不报过线)."""
import csv
import datetime as dt
import numpy as np
from collections import Counter, defaultdict

COSTS = [0.0025, 0.005, 0.01]
NAMES = ['62', '548', '632']
SEG_5302 = {10: ('2025-04-28', '2025-04-28', 1, +0.0728, -0.0311, -0.0141),
            12: ('2026-11-05', '2026-11-06', 2, +0.0393, -0.0216, +0.0044)}
META = {}
with open('/home/hatch/workspace/18w-work/data/meta.csv', encoding='utf-8') as fh:
    for row in csv.DictReader(fh):
        META[row['code'].replace('.', '')] = row['name']

def mdd_of(curve):
    curve = np.asarray(curve, float)
    return float((curve / np.maximum.accumulate(curve) - 1).min())

def tstat(x):
    x = np.asarray(x, float)
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 1 and x.std(ddof=1) > 0 else float('nan')

def corr(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    return float(np.corrcoef(x, y)[0, 1]) if len(x) >= 3 and x.std(ddof=1) > 0 and y.std(ddof=1) > 0 else float('nan')

def comp(r):
    return float(np.prod(1 + np.asarray(r, float)) - 1)

# ---------- 三线曲线:与5302逐字同口径,另保留548/632事件与种子持仓 ----------
src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}
exec(src[:src.index('# --- stratification')], g)
o, days_all = g['o'], g['days']
win = days_all[o['s']:o['e'] + 1]
cur62 = np.transpose(o['curves'], (0, 2, 1))
mret = g['mret'][o['s']:o['e'] + 1]
assert abs(float(np.median(o['fin'][:, 1])) - 2.7307) < 5e-4

lines = {'62': cur62}
store = {}
for name, path, expect_n, expect_med in [
        ('548', '/home/hatch/workspace/18w-work/548_qturn_lowcold.py', 153, 1.9259),
        ('632', '/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py', 35, 1.5274)]:
    s2 = open(path).read()
    gg = {}
    exec(s2[:s2.index('out=dict(funnel=funnel')], gg)
    by, sk = gg['build'](5)
    ev = [x for v in by.values() for x in v]
    assert len(ev) == expect_n
    assert gg['days'][gg['s']:gg['e'] + 1] == win, f'{name} window misalign'
    basket, Cf, O = gg['basket'], gg['Cf'], gg['O']
    s_idx, e_idx = gg['s'], gg['e']
    runs = [basket(by, sd) for sd in range(30)]
    curves = np.ones((30, 3, e_idx - s_idx + 1))
    for si, r in enumerate(runs):
        for ci, cost in enumerate(COSTS):
            eq = curves[si, ci]; cap = 1.0; pos = s_idx
            for x in r['trades']:
                en, ex, i = x['en'], x['ex'], x['i']
                eq[pos - s_idx:en - s_idx] = cap
                for t in range(en, ex):
                    eq[t - s_idx] = cap * (1 + x['f'] * (Cf[t, i] / O[en, i] - 1))
                cap *= 1 + x['f'] * (x['r'] - cost)
                eq[ex - s_idx] = cap; pos = ex + 1
            eq[pos - s_idx:] = cap
    assert abs(float(np.median(curves[:, 1, -1])) - expect_med) < 5e-4
    lines[name] = curves
    store[name] = dict(by=by, runs=runs, curves=curves, Cf=Cf, O=O, s=s_idx,
                       days=gg['days'], syms=gg['syms'])
    print(f"[{name}] events={len(ev)} taken_med={np.median([len(r['trades']) for r in runs]):.0f} "
          f"signal_days_buyable={len(by)} funnel={gg['funnel']}")

nd = len(win)
med = {n: np.median(lines[n], axis=0) for n in NAMES}
print(f"window {win[0]}..{win[-1]} trading_days={nd} daily_rets={nd-1} (three lines date-aligned, asserted)")

def rets_of(curves3):
    return np.array([np.diff(c) / c[:-1] for c in curves3])

R = rets_of([med[n][1] for n in NAMES])
mkt = mret[1:]
act548, act632 = np.abs(R[1]) > 1e-12, np.abs(R[2]) > 1e-12
both = act548 & act632
exp_indep = act548.mean() * act632.mean() * len(R[1])
same = float((np.sign(R[1][both]) == np.sign(R[2][both])).mean())
print(f"[RECON 5302 @0.5%] n548={int(act548.sum())} n632={int(act632.sum())} n_both={int(both.sum())} "
      f"expected_indep={exp_indep:.1f} corr_both={corr(R[1][both],R[2][both]):+.4f} same_sign={same:.4f} "
      f"mean548_both={R[1][both].mean():+.6f} mean632_both={R[2][both].mean():+.6f}")
assert int(both.sum()) == 40 and abs(exp_indep - 12.4) < 0.05
assert abs(corr(R[1][both], R[2][both]) - 0.4712) < 5e-4 and abs(same - 0.7250) < 1e-9

def runs_of(mask):
    out, start = [], None
    for t in range(len(mask)):
        if mask[t] and start is None:
            start = t
        if start is not None and (not mask[t] or t == len(mask) - 1):
            end = t if (mask[t] and t == len(mask) - 1) else t - 1
            out.append((start, end)); start = None
    return out

bruns = runs_of(both)
assert len(bruns) == 12 and sum(e - s + 1 for s, e in bruns) == 40
print(f"[RUNS both] n_runs=12 total_days=40 (5302 recon asserted)")
seg_comp = {}
for k, (s, e) in enumerate(bruns, 1):
    seg_comp[k] = (comp(R[1][s:e+1]), comp(R[2][s:e+1]), comp(mkt[s:e+1]))
    if k in SEG_5302:
        d0, d1, ln, c5, c6, cm = SEG_5302[k]
        assert win[s+1] == d0 and win[e+1] == d1 and e - s + 1 == ln
        assert abs(seg_comp[k][0] - c5) < 5e-5 and abs(seg_comp[k][1] - c6) < 5e-5 \
            and abs(seg_comp[k][2] - cm) < 5e-5, (k, seg_comp[k])
        print(f"[RECON seg{k:02d}] {d0}..{d1} len={ln} comp548={seg_comp[k][0]:+.4f} "
              f"comp632={seg_comp[k][1]:+.4f} compEQW={seg_comp[k][2]:+.4f} match5302_within_5e-5=YES")
opp = [k for k in seg_comp if np.sign(seg_comp[k][0]) != np.sign(seg_comp[k][1])]
assert opp == [10, 12], opp
print(f"[SEG-DIR] same={12-len(opp)}/12 opp_segs={opp} (both 548up632dn, asserted)")

# ---------- P2 基础数(成本/终值/回撤/周t/两半/逐年双在场) ----------
for ci, c in enumerate(COSTS):
    Rc = rets_of([med[n][ci] for n in NAMES])
    for n in ['548', '632']:
        fin = lines[n][:, ci, -1]
        print(f"[COST {n} {c*100:.2f}%] term_med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
              f"p90={np.percentile(fin,90):.4f} medcurve_mdd={mdd_of(med[n][ci]):.4f} "
              f"seed_mdd_med={np.median([mdd_of(lines[n][si,ci]) for si in range(30)]):.4f}")
    print(f"[COST both40 {c*100:.2f}%] comp548={comp(Rc[1][both]):+.4f} comp632={comp(Rc[2][both]):+.4f} "
          f"seg10_548={comp(Rc[1][bruns[9][0]:bruns[9][1]+1]):+.4f} seg10_632={comp(Rc[2][bruns[9][0]:bruns[9][1]+1]):+.4f} "
          f"seg12_548={comp(Rc[1][bruns[11][0]:bruns[11][1]+1]):+.4f} seg12_632={comp(Rc[2][bruns[11][0]:bruns[11][1]+1]):+.4f}")
ret_dates = win[1:]
yr = np.array([int(d[:4]) for d in ret_dates])
for tag, yrs in [('2021-23', (2021, 2023)), ('2024-26', (2024, 2026))]:
    m = both & (yr >= yrs[0]) & (yr <= yrs[1])
    print(f"[HALF {tag}] both_days={int(m.sum())} comp548={comp(R[1][m]):+.4f} comp632={comp(R[2][m]):+.4f} compEQW={comp(mkt[m]):+.4f}")
for y in range(2021, 2027):
    m = both & (yr == y)
    if m.sum():
        print(f"[YEAR {y}] both_days={int(m.sum())} comp548={comp(R[1][m]):+.4f} comp632={comp(R[2][m]):+.4f}")
wk_ret = {n: defaultdict(float) for n in NAMES}; wk_mkt = defaultdict(float)
for t, d in enumerate(ret_dates):
    k = dt.date.fromisoformat(d).isocalendar()[:2]
    for j, n in enumerate(NAMES):
        wk_ret[n][k] += np.log1p(R[j][t])
    wk_mkt[k] += np.log1p(mkt[t])
keys = sorted(wk_mkt)
W = {n: np.array([wk_ret[n][k] for k in keys]) for n in NAMES}
wmkt = np.array([wk_mkt[k] for k in keys])
for n in NAMES:
    print(f"[WEEKLY {n} @0.5%] n_wk={len(keys)} t={tstat(W[n]):+.4f} diff_vs_EQW_t={tstat(W[n]-wmkt):+.4f}")
print(f"[WEEKLY EQWproxy] n_wk={len(keys)} t={tstat(wmkt):+.4f} term={np.exp(wmkt.sum()):.4f}")

# ---------- 段10/12 逐日与持仓事件审计 ----------
def event_key(x, days):
    return (x['sym'], days[x['en']], days[x['ex']])

def seed_day_ret(st, si, t):
    k = t - st['s']
    c = st['curves'][si, 1]
    return float(c[k] / c[k-1] - 1)

for segk in (10, 12):
    s, e = bruns[segk - 1]
    seg_dates = [win[t+1] for t in range(s, e+1)]
    print(f"\n[SEG{segk:02d} HEAD] {seg_dates[0]}..{seg_dates[-1]} len={len(seg_dates)} "
          f"comp548={seg_comp[segk][0]:+.4f} comp632={seg_comp[segk][1]:+.4f} compEQW={seg_comp[segk][2]:+.4f} "
          f"gap548minus632={seg_comp[segk][0]-seg_comp[segk][1]:+.4f} "
          f"log548={np.log1p(R[1][s:e+1]).sum():+.4f} log632={np.log1p(R[2][s:e+1]).sum():+.4f} "
          f"excess_vs_EQW548={seg_comp[segk][0]-seg_comp[segk][2]:+.4f} excess_vs_EQW632={seg_comp[segk][1]-seg_comp[segk][2]:+.4f}")
    for name, j in [('548', 1), ('632', 2)]:
        st = store[name]; days, Cf, O = st['days'], st['Cf'], st['O']
        medcurve = med[name][1]
        # 种子段复利分布(诊断:中位曲线段收益 vs 典型种子段收益)
        seed_seg = np.array([comp([seed_day_ret(st, si, days.index(d)) for d in seg_dates]) for si in range(30)])
        print(f"[SEG{segk:02d} {name} seed-seg-comp] medcurve_comp={seg_comp[segk][j-1]:+.4f} "
              f"median_seed_comp={np.median(seed_seg):+.4f} mean_seed_comp={seed_seg.mean():+.4f} "
              f"p10={np.percentile(seed_seg,10):+.4f} p90={np.percentile(seed_seg,90):+.4f} "
              f"min={seed_seg.min():+.4f} max={seed_seg.max():+.4f} pos_seeds={int((seed_seg>0).sum())}/30 "
              f"neg_seeds={int((seed_seg<0).sum())}/30")
        for d in seg_dates:
            t = days.index(d); k = t - st['s']
            srets = np.array([seed_day_ret(st, si, t) for si in range(30)])
            order_prev = np.argsort(st['curves'][:, 1, k-1]); order_cur = np.argsort(st['curves'][:, 1, k])
            taken = Counter(); taken_x = {}
            for si, r in enumerate(st['runs']):
                for x in r['trades']:
                    if x['en'] <= t <= x['ex']:
                        taken[event_key(x, days)] += 1; taken_x[event_key(x, days)] = x
            pool = [x for v in st['by'].values() for x in v if x['en'] <= t <= x['ex']]
            print(f"[SEG{segk:02d} {name} DAY {d}] medcurve_ret={R[j][t-st['s']-1]:+.4f} EQW_ret={mkt[t-st['s']-1]:+.4f} "
                  f"seed_ret_median={np.median(srets):+.4f} seed_ret_mean={srets.mean():+.4f} "
                  f"seed_ret_p10={np.percentile(srets,10):+.4f} p90={np.percentile(srets,90):+.4f} "
                  f"min={srets.min():+.4f} max={srets.max():+.4f} std={srets.std(ddof=1):.4f} "
                  f"pos_seeds={int((srets>1e-12).sum())}/30 neg_seeds={int((srets<-1e-12).sum())}/30 "
                  f"zero_seeds={int((np.abs(srets)<=1e-12).sum())}/30 "
                  f"distinct_taken={len(taken)} seeds_covered={sum(taken.values())}/30 pool_overlapping={len(pool)} "
                  f"median_rank_seeds_prev=[{int(order_prev[14])},{int(order_prev[15])}] "
                  f"median_rank_seeds_cur=[{int(order_cur[14])},{int(order_cur[15])}] "
                  f"medcurve_minus_median_seed={R[j][t-st['s']-1]-np.median(srets):+.4f} "
                  f"medcurve_minus_mean_seed={R[j][t-st['s']-1]-srets.mean():+.4f}")
            for lab, order, kk in [('prev', order_prev, k-1), ('cur', order_cur, k)]:
                for rank_pos in (14, 15):
                    si = int(order[rank_pos])
                    hold = [x['sym'] for x in st['runs'][si]['trades'] if x['en'] <= t <= x['ex']]
                    print(f"[SEG{segk:02d} {name} MEDRANK {d} {lab}] rank={rank_pos+1} seed={si} "
                          f"level={st['curves'][si,1,kk]:.4f} seed_day_ret={srets[si]:+.4f} holding={hold}")
        # 段内被选中事件聚合表(跨段日同一事件只列一行,逐日种子收益并列)
        agg = {}
        for si, r in enumerate(st['runs']):
            for x in r['trades']:
                if x['en'] <= days.index(seg_dates[-1]) and x['ex'] >= days.index(seg_dates[0]):
                    key = event_key(x, days)
                    agg.setdefault(key, dict(x=x, seeds=[]))['seeds'].append(si)
        for key, rec in sorted(agg.items(), key=lambda kv: (-len(kv[1]['seeds']), kv[0])):
            x = rec['x']; en, ex, i = x['en'], x['ex'], x['i']
            day_strs = []
            for d in seg_dates:
                t = days.index(d)
                if en <= t <= ex:
                    sr = seed_day_ret(st, rec['seeds'][0], t)
                    stock_cc = Cf[t, i] / Cf[t-1, i] - 1
                    phase = 'entry' if t == en else ('exit' if t == ex else f'hold{t-en+1}')
                    extra = ''
                    if t == en:
                        extra = f" close_over_open={Cf[t,i]/O[en,i]-1:+.4f}"
                    if t == ex:
                        prior_cum = x['f'] * (Cf[ex-1, i] / O[en, i] - 1)
                        price_only = (1 + x['f'] * x['r']) / (1 + prior_cum) - 1
                        extra = (f" prior_cum_mtm={prior_cum:+.4f} price_only_day_ret={price_only:+.4f} "
                                 f"cost_pp_day={sr-price_only:+.4f}")
                    day_strs.append(f"{d}[{phase}] close={Cf[t,i]:.2f} stock_cc={stock_cc:+.4f} seed_ret={sr:+.4f}{extra}")
            seg_end_t = min(ex, days.index(seg_dates[-1]))
            cum_end = (x['f'] * (x['r'] - 0.005) if seg_end_t == ex
                       else x['f'] * (Cf[seg_end_t, i] / O[en, i] - 1))
            print(f"[SEG{segk:02d} {name} TAKEN] {x['sym']} {META.get(x['sym'],'未核实')} en={days[en]} ex={days[ex]} "
                  f"hold_days={ex-en+1} seg_phase=day{max(days.index(seg_dates[0]),en)-en+1}..{seg_end_t-en+1} "
                  f"freq={len(rec['seeds'])}/30 f={x['f']:.4f} open_en={O[en,i]:.2f} event_r={x['r']:+.4f} "
                  f"net_f_r_minus_cost05={x['f']*(x['r']-0.005):+.4f} cost_drag_f_cost={x['f']*0.005:.4f} "
                  f"cum_at_seg_end={cum_end:+.4f} | " + ' ; '.join(day_strs))
        # 可买池中与段重叠但未被任何种子选中者 + 未选原因计数(忙于前笔/同日选了别的)
        pool_all = {}
        for v in st['by'].values():
            for x in v:
                if x['en'] <= days.index(seg_dates[-1]) and x['ex'] >= days.index(seg_dates[0]):
                    pool_all[event_key(x, days)] = x
        untaken = {k2: x for k2, x in pool_all.items() if k2 not in agg}
        print(f"[SEG{segk:02d} {name} POOL] pool_overlapping_distinct={len(pool_all)} taken_distinct={len(agg)} "
              f"untaken_distinct={len(untaken)}")
        for key, x in sorted(untaken.items()):
            busy = chose_other = free_skip = 0
            for r in st['runs']:
                covering = [y for y in r['trades'] if y['en'] <= x['en'] <= y['ex']]
                same_day = [y for y in r['trades'] if y['en'] == x['en']]
                if same_day:
                    chose_other += 1
                elif covering:
                    busy += 1
                else:
                    free_skip += 1
            print(f"[SEG{segk:02d} {name} UNTAKEN] {x['sym']} {META.get(x['sym'],'未核实')} en={days[x['en']]} ex={days[x['ex']]} "
                  f"f={x['f']:.4f} event_r={x['r']:+.4f} freq=0/30 seeds_busy_at_en={busy} "
                  f"seeds_chose_other_same_day={chose_other} seeds_free_no_take={free_skip}")
        # 单事件线:全程逐日中位曲线收益(看段只是持仓哪一段切片)
        if len(agg) == 1:
            x = next(iter(agg.values()))['x']
            path = ' '.join(f"{days[t]}:{medcurve[t-st['s']]/medcurve[t-st['s']-1]-1:+.4f}"
                            for t in range(x['en'], x['ex'] + 1))
            print(f"[SEG{segk:02d} {name} EVENT-PATH] {x['sym']} en={days[x['en']]} ex={days[x['ex']]} "
                  f"medcurve_daily={path} full_net={x['f']*(x['r']-0.005):+.4f}")

# 锁定关键构成事实(防口径漂移)
def taken_freq(segk, name):
    s, e = bruns[segk - 1]; st = store[name]; days = st['days']
    t0, t1 = days.index(win[s+1]), days.index(win[e+1])
    c = Counter()
    for r in st['runs']:
        for x in r['trades']:
            if x['en'] <= t1 and x['ex'] >= t0:
                c[event_key(x, days)] += 1
    return c
assert list(taken_freq(10, '548').values()) == [30]
assert list(taken_freq(10, '632').values()) == [30]
assert list(taken_freq(12, '632').values()) == [30]
c12 = taken_freq(12, '548')
assert len(c12) == 11 and sum(c12.values()) == 30, c12
st = store['548']; t = st['days'].index('2026-11-06')
srets = np.array([seed_day_ret(st, si, t) for si in range(30)])
assert int((srets > 1e-12).sum()) == 6 and int((srets < -1e-12).sum()) == 24
print("[LOCK] seg10 both lines single-event 30/30; seg12 632 single-event 30/30, "
      "548 11 events freq-sum 30; seg12 548 2026-11-06 seed pos6/neg24 (asserted)")
print("formal_pass=0 (both-active opposite-segment composition audit only; no weight tuning, no pass claim)")
print("rolling_OOS=UNVERIFIED(not run; no true OOS, paper 0/30)")
print("random_control_diff_t=UNVERIFIED(no random-stock control in this audit; EQW proxy reported)")
print("stock_names=meta.csv current snapshot (PIT name on entry date UNVERIFIED)")
