#!/usr/bin/env python3
"""5273 逐年收益与最大回撤表:2016-2026 主线三条(62爆发日版/548季报转正x低冷/632中标->增持x低冷).
口径(不改冻结定义、不调参):
 62: 沿5200引擎(T信号T+1收盘买,8槽,持10日,候选>20爆发日不进槽,30种子0-29).
     逐年主口径=每年1月重启(与5272逐年数对账断言);辅口径=全程中位曲线按日历切分.
     年内最大回撤=重启口径30种子各自日盯市MDD的中位;连续切分MDD另列.
 548/632: 沿冻结脚本 build(5) 事件+basket(30种子,单票序贯非重叠,cap*=1+f*(r-cost)).
     逐年终值=该入场年被选中交易因子连乘(无交易种子记1.0空仓),30种子中位,成本三列同法.
     年内最大回撤=每种子全程日盯市曲线(持仓期按Cf/open盯市,成本在离场日扣)按日历年切分、
     年初归一、峰值年内重置的MDD,30种子中位(及最差种子);全程MDD同法不重置.
 2016-2020: 冻结面板 cache_full5_v2 起于2020-09-28、冻结窗2021-01-04..2026-11-30,
     且需120日历史/60日位置,故2016-2020不可算(不换数据、不改规则).
formal_pass=0(审计表,不报过线)."""
import datetime as dt
import numpy as np
from collections import defaultdict

COSTS = [0.0025, 0.005, 0.01]
YEARS = list(range(2021, 2027))
print("2016-2020: NOT_COMPUTABLE frozen panel starts 2020-09-28, frozen window 2021-01-04..2026-11-30, needs 120d hist/60d pos; no data switch, no rule change")

def mdd_of(curve):
    curve = np.asarray(curve, float)
    pk = np.maximum.accumulate(curve)
    return float((curve / pk - 1).min())

def weekly_t(series):
    x = np.asarray(series, float)
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))

# ================= 62 =================
src = open('/home/hatch/workspace/5200_task/run.py').read()
cut = src.index('# --- stratification')
g = {}
exec(src[:cut], g)
run, days, COSTS62 = g['run'], g['days'], g['COSTS']
o = g['o']
assert abs(float(np.median(o['fin'][:, 1])) - 2.7307) < 5e-4
print(f"[62 FULL] trades_med={np.median(o['ntr']):.0f} weeks={len(g['ex'])} weekly_excess_t={weekly_t(g['ex']):+.4f}")
for ci, c in enumerate(COSTS62):
    f = o['fin'][:, ci]
    print(f"  cost{c*100:.2f}% med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} mdd_med={np.median(o['mdd'][:,ci]):.4f} mdd_worst_seed={o['mdd'][:,ci].min():.4f}")

EXPECT62 = {2021:1.1985, 2022:1.1476, 2023:1.0513, 2024:1.1425, 2025:1.5663, 2026:0.8494}
# continuous median curve @0.5%
cur = np.median(o['curves'][:, :, 1], axis=0)
dd = days[o['s']:o['e']+1]
print(f"[62 CONT median-curve @0.5%] terminal={cur[-1]:.4f} full_mdd={mdd_of(cur):.4f} (vs seed-mdd median above)")
for y in YEARS:
    oo = run(start=f"{y}-01-01", end=min(f"{y}-12-31", "2026-11-30"))
    meds = [float(np.median(oo['fin'][:, ci])) for ci in range(3)]
    assert abs(meds[1] - EXPECT62[y]) < 5e-4, f"62 year {y} replica fail {meds[1]} vs 5272 {EXPECT62[y]}"
    # continuous slice
    idx = [i for i, d in enumerate(dd) if int(d[:4]) == y]
    start_val = cur[idx[0]-1] if idx[0] > 0 else 1.0
    seg_curve = np.concatenate([[start_val], cur[idx]]) / start_val
    print(f"[62 YEAR {y}] restart_med@0.25/0.5/1%={meds[0]:.4f}/{meds[1]:.4f}/{meds[2]:.4f} "
          f"restart_mdd_med@0.5%={np.median(oo['mdd'][:,1]):.4f} restart_mdd_worst={oo['mdd'][:,1].min():.4f} "
          f"trades_med={np.median(oo['ntr']):.0f} burst={oo['burst']}/{oo['sigdays']} "
          f"cont_slice_ratio={seg_curve[-1]:.4f} cont_slice_mdd={mdd_of(seg_curve):.4f}")
for tag, kw in [("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))]:
    oo = run(**kw)
    print(f"[62 SEG {tag}] med@0.25/0.5/1%=" + "/".join(f"{np.median(oo['fin'][:,ci]):.4f}" for ci in range(3)) +
          f" mdd_med@0.5%={np.median(oo['mdd'][:,1]):.4f} trades_med={np.median(oo['ntr']):.0f}")

# ================= 548 / 632 =================
for name, path, expect_n, expect_med, expect_seg in [
        ('548 qturn-lowcold', '/home/hatch/workspace/18w-work/548_qturn_lowcold.py', 153, 1.9259, (1.3065, 1.4433)),
        ('632 bidincseq-lowcold', '/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py', 35, 1.5274, (1.1941, 1.2830))]:
    src = open(path).read()
    cut = src.index('out=dict(funnel=funnel')
    gg = {}
    exec(src[:cut], gg)
    by, sk = gg['build'](5)
    ev = [x for v in by.values() for x in v]
    assert len(ev) == expect_n, f'{name} events {len(ev)} != {expect_n}'
    basket, Cf, O, ddays = gg['basket'], gg['Cf'], gg['O'], gg['days']
    s_idx, e_idx = gg['s'], gg['e']
    runs = [basket(by, sd) for sd in range(30)]

    def prod_med(trades_list, cost):
        vals = []
        for trs in trades_list:
            v = 1.0
            for x in trs:
                v *= 1 + x['f'] * (x['r'] - cost)
            vals.append(v)
        return float(np.median(vals)), float(np.percentile(vals, 10)), float(np.percentile(vals, 90))

    # daily mark-to-market curve per seed @0.5% over frozen window
    curves = []
    for r in runs:
        eq = np.ones(e_idx - s_idx + 1)
        cap = 1.0
        pos = s_idx  # next unfilled global day index
        for x in r['trades']:
            en, ex, i = x['en'], x['ex'], x['i']
            eq[pos-s_idx:en-s_idx] = cap
            for t in range(en, ex):
                eq[t-s_idx] = cap * (1 + x['f'] * (Cf[t, i] / O[en, i] - 1))
            cap *= 1 + x['f'] * (x['r'] - 0.005)
            eq[ex-s_idx] = cap
            pos = ex + 1
        eq[pos-s_idx:] = cap
        curves.append(eq)
    curves = np.array(curves)
    assert np.allclose(curves[:, -1], [r['terminal'] for r in runs], atol=1e-9)
    full_mdds = np.array([mdd_of(c) for c in curves])

    wk = defaultdict(list)
    for x in ev:
        wk[dt.date.fromisoformat(x['date']).isocalendar()[:2]].append(x['r'] - 0.005)
    wseries = np.array([np.mean(wk[k]) for k in sorted(wk)])
    meds = [prod_med([r['trades'] for r in runs], c) for c in COSTS]
    assert abs(meds[1][0] - expect_med) < 5e-4, f'{name} terminal replica {meds[1][0]} vs {expect_med}'
    print(f"[{name} FULL] events={len(ev)} event_weeks={len(wseries)} weekly_t={weekly_t(wseries):+.4f} "
          f"taken_med={np.median([len(r['trades']) for r in runs]):.0f} skips={sk}")
    for c, (md, p10, p90) in zip(COSTS, meds):
        print(f"  cost{c*100:.2f}% med={md:.4f} p10={p10:.4f} p90={p90:.4f}")
    print(f"  full_mdd_daily_mark@0.5% med={np.median(full_mdds):.4f} worst_seed={full_mdds.min():.4f}")

    # control (random same-day pool, seeds 1000-1029 as frozen evaluate)
    ctrl_by = gg['control'](5)
    cruns = [basket(ctrl_by, 1000 + sd) for sd in range(30)]
    cmed = float(np.median([r['terminal'] for r in cruns]))
    print(f"  control_random_med@0.5%={cmed:.4f} increment={meds[1][0]-cmed:+.4f} diff_t=UNVERIFIED(not computed)")

    for tag, m in [("2021-23", lambda y: y <= 2023), ("2024-26", lambda y: y >= 2024)]:
        md, _, _ = prod_med([[x for x in r['trades'] if m(x['yr'])] for r in runs], 0.005)
        print(f"[{name} SEG {tag}] med@0.5%={md:.4f} (expect {expect_seg[0] if tag=='2021-23' else expect_seg[1]})")

    win_days = ddays[s_idx:e_idx+1]
    for y in YEARS:
        ev_y = [x for x in ev if x['yr'] == y]
        taken_y = [[x for x in r['trades'] if x['yr'] == y] for r in runs]
        ymeds = [prod_med(taken_y, c)[0] for c in COSTS]
        idx = [i for i, d in enumerate(win_days) if int(d[:4]) == y]
        ymdds = []
        for c in curves:
            start_val = c[idx[0]-1] if idx[0] > 0 else 1.0
            seg_curve = np.concatenate([[start_val], c[idx]]) / start_val
            ymdds.append(mdd_of(seg_curve))
        ymdds = np.array(ymdds)
        ev_mean = float(np.mean([x['r'] - 0.005 for x in ev_y])) if ev_y else float('nan')
        print(f"[{name} YEAR {y}] events={len(ev_y)} taken_med={np.median([len(t) for t in taken_y]):.0f} "
              f"med@0.25/0.5/1%={ymeds[0]:.4f}/{ymeds[1]:.4f}/{ymeds[2]:.4f} "
              f"mdd_daily_med@0.5%={np.median(ymdds):.4f} mdd_worst_seed={ymdds.min():.4f} "
              f"event_net_mean@0.5%={ev_mean:+.4f}")

print('formal_pass=0 (yearly return/MDD audit only; no new trials, no definition change, no pass claim)')
print('rolling_OOS=UNVERIFIED(not run in this item; no true OOS, paper 0/30)')
