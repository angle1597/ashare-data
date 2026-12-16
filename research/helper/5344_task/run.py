#!/usr/bin/env python3
"""5344 滚动样本外复评:过线候选62/548/632的12个月滚动窗口逐窗终值/收益.
口径(不改冻结定义、不调参、新试验0):
 窗口:12个月,步进6个月,起点2021-01/07,...,2025-07共10窗(窗=[起点,起点+12月)),
       另加末端12月窗2025-12-01..2026-11-30(覆盖最新数据;与前窗步进不规则,单独标注).
       相邻窗重叠6个月,不独立,不对窗终值做t检验;另汇总不重叠子集(每年1月起点5窗).
 62: 沿5200引擎(T信号T+1收盘买,8槽,持10日,候选>20爆发日不进槽,30种子0-29),
     逐窗重启(同5273逐年重启口径,窗末强制平仓计入终值).
 548/632: 沿冻结脚本build(5)事件+basket(30种子,单票序贯非重叠),逐窗终值=入场日落入
     窗内的被选中交易因子连乘30种子中位(无交易种子记1.0;持5日,个别离场可溢出窗末几日).
 对照: 主板等权mret(5200口径,无成本)同窗连乘;548/632另随机对照(冻结control,seeds1000-1029).
**不是真OOS**: 三线参数/规则均已用全样本(2021-2026)选定并冻结,滚动窗只是全样本内的
 分段稳定性复评,窗内数据参与过选参;真OOS未核实(纸面HOLD 0/30,无纸面成交).
formal_pass=0(只复评审计,不重新报过线、不改冻结)."""
import datetime as dt
import numpy as np
from collections import defaultdict

COSTS = [0.0025, 0.005, 0.01]
# (label, start_inclusive, end_inclusive)
WINDOWS = []
y, m = 2021, 1
for k in range(10):
    sy, sm = y + (m - 1 + 6 * k) // 12, (m - 1 + 6 * k) % 12 + 1
    ey, em = sy + (sm - 1 + 11) // 12, (sm - 1 + 11) % 12 + 1
    import calendar
    WINDOWS.append((f"{sy}-{sm:02d}", f"{sy}-{sm:02d}-01",
                    f"{ey}-{em:02d}-{calendar.monthrange(ey, em)[1]:02d}"))
WINDOWS.append(("trail2025-12", "2025-12-01", "2026-11-30"))
print("WINDOWS 12m step6m x10 + trailing12m:", WINDOWS)
print("NOT_TRUE_OOS params selected on full sample; rolling windows are in-sample segment audit only; true OOS UNVERIFIED, paper HOLD 0/30")

def mdd_of(curve):
    curve = np.asarray(curve, float)
    return float((curve / np.maximum.accumulate(curve) - 1).min())

def weekly_t(series):
    x = np.asarray(series, float)
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))

def summarize(tag, meds05):
    a = np.array(meds05)
    print(f"[SUMMARY {tag}] n_windows={len(a)} med_of_window_meds@0.5%={np.median(a):.4f} "
          f"min={a.min():.4f} max={a.max():.4f} windows_gt1={int((a > 1).sum())}/{len(a)} "
          f"windows_lt1={int((a < 1).sum())}/{len(a)} last={a[-1]:.4f} "
          f"(overlapping windows, not independent, no t)")

# ================= 62 =================
src = open('/home/hatch/workspace/5200_task/run.py').read()
cut = src.index('o=run(curve=True')
g = {}
exec(src[:cut], g)
run, days, mret = g['run'], g['days'], g['mret']
o = run(curve=True, collect=True)
assert abs(float(np.median(o['fin'][:, 1])) - 2.7307) < 5e-4, "62 replica fail"
print(f"[62 FULL] terminal_med@0.25/0.5/1%=" +
      "/".join(f"{np.median(o['fin'][:,ci]):.4f}" for ci in range(3)) +
      f" p10@0.5%={np.percentile(o['fin'][:,1],10):.4f} p90@0.5%={np.percentile(o['fin'][:,1],90):.4f} "
      f"mdd_med@0.5%={np.median(o['mdd'][:,1]):.4f} mdd_worst={o['mdd'][:,1].min():.4f} "
      f"trades_med={np.median(o['ntr']):.0f}")
# weekly excess t vs EQW (5200 method)
cur = np.median(o['curves'][:, :, 1], axis=0)
dd = days[o['s']:o['e'] + 1]
lr = np.diff(np.log(cur)); br = mret[o['s'] + 1:o['e'] + 1]
wk = {}
for i, x in enumerate(dd[1:]):
    key = dt.date.fromisoformat(x).isocalendar()[:2]
    wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
ex = np.array([wk[k][0] - wk[k][1] for k in sorted(wk)])
print(f"[62 WEEKLY] weeks={len(ex)} excess_t_vs_EQW={weekly_t(ex):+.4f} cont_curve_mdd@0.5%={mdd_of(cur):.4f}")
for tag, kw in [("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))]:
    oo = run(**kw)
    print(f"[62 SEG {tag}] med@0.25/0.5/1%=" +
          "/".join(f"{np.median(oo['fin'][:,ci]):.4f}" for ci in range(3)) +
          f" trades_med={np.median(oo['ntr']):.0f}")

def eqw_window(start, end):
    idx = [i for i, d in enumerate(days) if start <= d <= end]
    # mret[i] is day-i return; window return compounds returns of days in window
    return float(np.prod(1 + mret[idx]))

meds62 = []
for label, st, en in WINDOWS:
    oo = run(start=st, end=en)
    meds = [float(np.median(oo['fin'][:, ci])) for ci in range(3)]
    meds62.append(meds[1])
    print(f"[62 WIN {label} {st}..{en}] med@0.25/0.5/1%={meds[0]:.4f}/{meds[1]:.4f}/{meds[2]:.4f} "
          f"ret@0.5%={meds[1]-1:+.4f} p10@0.5%={np.percentile(oo['fin'][:,1],10):.4f} "
          f"p90@0.5%={np.percentile(oo['fin'][:,1],90):.4f} mdd_med@0.5%={np.median(oo['mdd'][:,1]):.4f} "
          f"trades_med={np.median(oo['ntr']):.0f} burst={oo['burst']}/{oo['sigdays']} "
          f"eqw_nocost={eqw_window(st,en):.4f}")
summarize("62 all11", meds62)
summarize("62 nonoverlap Jan-start 2021-2025", meds62[::2][:5])
# yearly row: Jan windows = 2021-2025 calendar; add 2026 partial
oo = run(start="2026-01-01", end="2026-11-30")
print(f"[62 YEAR2026partial] med@0.5%={np.median(oo['fin'][:,1]):.4f} trades_med={np.median(oo['ntr']):.0f} "
      f"(2021-2025 yearly = Jan windows above)")

# ================= 548 / 632 =================
for name, path, expect_n, expect_med in [
        ('548', '/home/hatch/workspace/18w-work/548_qturn_lowcold.py', 153, 1.9259),
        ('632', '/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py', 35, 1.5274)]:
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

    def prod_vals(trades_list, cost):
        vals = []
        for trs in trades_list:
            v = 1.0
            for x in trs:
                v *= 1 + x['f'] * (x['r'] - cost)
            vals.append(v)
        return np.array(vals)

    # daily mark-to-market curves @0.5% (5273 method) for window MDD
    curves = []
    for r in runs:
        eq = np.ones(e_idx - s_idx + 1); cap = 1.0; pos = s_idx
        for x in r['trades']:
            en_, ex_, i = x['en'], x['ex'], x['i']
            eq[pos - s_idx:en_ - s_idx] = cap
            for t in range(en_, ex_):
                eq[t - s_idx] = cap * (1 + x['f'] * (Cf[t, i] / O[en_, i] - 1))
            cap *= 1 + x['f'] * (x['r'] - 0.005)
            eq[ex_ - s_idx] = cap; pos = ex_ + 1
        eq[pos - s_idx:] = cap
        curves.append(eq)
    curves = np.array(curves)
    assert np.allclose(curves[:, -1], [r['terminal'] for r in runs], atol=1e-9)
    win_days = ddays[s_idx:e_idx + 1]

    full = [prod_vals([r['trades'] for r in runs], c) for c in COSTS]
    assert abs(float(np.median(full[1])) - expect_med) < 5e-4, f'{name} replica fail'
    wk2 = defaultdict(list)
    for x in ev:
        wk2[dt.date.fromisoformat(x['date']).isocalendar()[:2]].append(x['r'] - 0.005)
    wseries = np.array([np.mean(wk2[k]) for k in sorted(wk2)])
    print(f"[{name} FULL] events={len(ev)} event_weeks={len(wseries)} weekly_t={weekly_t(wseries):+.4f} "
          f"taken_med={np.median([len(r['trades']) for r in runs]):.0f} "
          f"terminal_med@0.25/0.5/1%=" + "/".join(f"{np.median(v):.4f}" for v in full) +
          f" p10@0.5%={np.percentile(full[1],10):.4f} p90@0.5%={np.percentile(full[1],90):.4f} "
          f"mdd_daily_med@0.5%={np.median([mdd_of(c) for c in curves]):.4f} "
          f"mdd_worst={min(mdd_of(c) for c in curves):.4f}")
    ctrl_by = gg['control'](5)
    cruns = [basket(ctrl_by, 1000 + sd) for sd in range(30)]
    cmed = float(np.median([r['terminal'] for r in cruns]))
    print(f"[{name} CONTROL] random_med@0.5%={cmed:.4f} increment={np.median(full[1])-cmed:+.4f} diff_t=UNVERIFIED(not computed)")
    for tag, m in [("2021-23", lambda y: y <= 2023), ("2024-26", lambda y: y >= 2024)]:
        v = prod_vals([[x for x in r['trades'] if m(x['yr'])] for r in runs], 0.005)
        print(f"[{name} SEG {tag}] med@0.5%={np.median(v):.4f}")
    for y in range(2021, 2027):
        v = prod_vals([[x for x in r['trades'] if x['yr'] == y] for r in runs], 0.005)
        print(f"[{name} YEAR {y}] events={sum(1 for x in ev if x['yr']==y)} med@0.5%={np.median(v):.4f}")

    meds = []
    for label, st, en in WINDOWS:
        ev_w = [x for x in ev if st <= x['date'] <= en]
        taken = [[x for x in r['trades'] if st <= x['date'] <= en] for r in runs]
        vals = [prod_vals(taken, c) for c in COSTS]
        med = float(np.median(vals[1])); meds.append(med)
        idx = [i for i, d in enumerate(win_days) if st <= d <= en]
        wmdds = []
        for c in curves:
            start_val = c[idx[0] - 1] if idx[0] > 0 else 1.0
            wmdds.append(mdd_of(np.concatenate([[start_val], c[idx]]) / start_val))
        ev_mean = float(np.mean([x['r'] - 0.005 for x in ev_w])) if ev_w else float('nan')
        print(f"[{name} WIN {label} {st}..{en}] events={len(ev_w)} "
              f"taken_med={np.median([len(t) for t in taken]):.0f} "
              f"med@0.25/0.5/1%=" + "/".join(f"{np.median(v):.4f}" for v in vals) +
              f" ret@0.5%={med-1:+.4f} p10@0.5%={np.percentile(vals[1],10):.4f} "
              f"p90@0.5%={np.percentile(vals[1],90):.4f} mdd_daily_med@0.5%={np.median(wmdds):.4f} "
              f"event_net_mean@0.5%={ev_mean:+.4f} eqw_nocost={eqw_window(st,en):.4f}")
    summarize(f"{name} all11", meds)
    summarize(f"{name} nonoverlap Jan-start 2021-2025", meds[::2][:5])

print("formal_pass=0 (rolling-window audit only; NOT true OOS, params fit on full sample; no pass re-claim, frozen unchanged, paper HOLD 0/30)")
print("DONE 5344")
