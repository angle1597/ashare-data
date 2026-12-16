#!/usr/bin/env python3
"""5284 多主线组合:三主线等权相关性与组合回撤(62/548/632). 只审计不立新组合规则.
口径沿5273日盯市: 62沿5200引擎(T信号T+1收盘买,8槽,持10日,候选>20爆发日不进槽,30种子);
548/632沿冻结脚本build(5)事件+basket(30种子,单票序贯非重叠,持仓期Cf/open盯市,成本离场日扣).
三线日曲线同窗2021-01-04..2026-11-30对齐(断言日期逐日一致).
组合: 主口径=三线中位曲线等权(日/月/年再平衡 + 不再平衡对照); 辅=同种子号配对30组日再平衡分布
(种子号配对任意、三线种子独立,仅示种子离散度,非真实联合抽样).
相关: 日收益(中位曲线) + 周收益(ISO周log收益求和) Pearson; 另列548/632持仓日条件相关与空仓占比.
formal_pass=0(审计,不报过线,不立组合规则)."""
import datetime as dt
import numpy as np
from collections import defaultdict

COSTS = [0.0025, 0.005, 0.01]
NAMES = ['62', '548', '632']
YEARS = list(range(2021, 2027))

def mdd_of(curve):
    curve = np.asarray(curve, float)
    return float((curve / np.maximum.accumulate(curve) - 1).min())

def tstat(x):
    x = np.asarray(x, float)
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))

# ---------- 62 ----------
src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}
exec(src[:src.index('# --- stratification')], g)
o, days = g['o'], g['days']
win = days[o['s']:o['e'] + 1]
cur62 = np.transpose(o['curves'], (0, 2, 1))          # seed,cost,day
mret = g['mret'][o['s']:o['e'] + 1]
assert abs(float(np.median(o['fin'][:, 1])) - 2.7307) < 5e-4

# ---------- 548 / 632 ----------
lines = {'62': cur62}
invested = {}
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
    inv = np.zeros((30, e_idx - s_idx + 1), bool)
    for si, r in enumerate(runs):
        for x in r['trades']:
            inv[si, x['en'] - s_idx:x['ex'] - s_idx + 1] = True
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
    invested[name] = inv
    print(f"[{name}] events={len(ev)} taken_med={np.median([len(r['trades']) for r in runs]):.0f} skips={sk}")

nd = len(win)
print(f"window {win[0]}..{win[-1]} trading_days={nd} daily_rets={nd-1} (three lines date-aligned, asserted)")

# ---------- single lines ----------
med = {n: np.median(lines[n], axis=0) for n in NAMES}   # cost,day
for n in NAMES:
    for ci, c in enumerate(COSTS):
        fin = lines[n][:, ci, -1]
        mdds = np.array([mdd_of(lines[n][si, ci]) for si in range(30)])
        print(f"[SINGLE {n}] cost{c*100:.2f}% term_med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
              f"p90={np.percentile(fin,90):.4f} mdd_seed_med={np.median(mdds):.4f} mdd_worst={mdds.min():.4f} "
              f"medcurve_term={med[n][ci,-1]:.4f} medcurve_mdd={mdd_of(med[n][ci]):.4f}")

# cash / flat share @0.5%
for n in NAMES:
    r = np.diff(med[n][1]) / med[n][1][:-1]
    flat = float((np.abs(r) < 1e-12).mean())
    extra = ''
    if n in invested:
        inv_share = invested[n].mean(axis=1)
        extra = (f" invested_day_share_seed_med={np.median(inv_share):.4f} "
                 f"p10={np.percentile(inv_share,10):.4f} p90={np.percentile(inv_share,90):.4f}")
    print(f"[CASH {n} @0.5%] medcurve_zero_ret_day_share={flat:.4f}{extra}")

# ---------- correlations (median curves @0.5%) ----------
rets = {n: np.diff(med[n][1]) / med[n][1][:-1] for n in NAMES}
def corr(a, b):
    return float(np.corrcoef(a, b)[0, 1])
print(f"[CORR daily @0.5% median-curve n={nd-1}] 62-548={corr(rets['62'],rets['548']):.4f} "
      f"62-632={corr(rets['62'],rets['632']):.4f} 548-632={corr(rets['548'],rets['632']):.4f}")
for n in NAMES:
    print(f"[VOL daily @0.5%] {n} sd={rets[n].std(ddof=1):.4f} mean={rets[n].mean():+.6f}")
# weekly log rets by ISO week
wk = {n: defaultdict(float) for n in NAMES}; wkm = defaultdict(float)
for i, d in enumerate(win[1:]):
    k = dt.date.fromisoformat(d).isocalendar()[:2]
    for n in NAMES:
        wk[n][k] += np.log1p(rets[n][i])
    wkm[k] += np.log1p(mret[i + 1])
keys = sorted(wk['62'])
wret = {n: np.array([wk[n][k] for k in keys]) for n in NAMES}
wmkt = np.array([wkm[k] for k in keys])
print(f"[CORR weekly-log @0.5% median-curve n={len(keys)}wk {keys[0]}..{keys[-1]}] "
      f"62-548={corr(wret['62'],wret['548']):.4f} 62-632={corr(wret['62'],wret['632']):.4f} "
      f"548-632={corr(wret['548'],wret['632']):.4f}")
# conditional: days where 548/632 median curve moves (proxy invested), and both-move days
for a, b in [('62', '548'), ('62', '632'), ('548', '632')]:
    sel = (np.abs(rets[b]) > 1e-12) if a == '62' else (np.abs(rets[a]) > 1e-12) & (np.abs(rets[b]) > 1e-12)
    print(f"[CORR daily conditional {a}-{b}] n={int(sel.sum())} corr={corr(rets[a][sel],rets[b][sel]):.4f} "
          f"(subset: {'548/632 medcurve moves' if a=='62' else 'both medcurves move'})")

# ---------- portfolios: median-curve equal weight, rebalance freq ----------
def port_curve(curves3, freq):
    """curves3: list of 3 day-curves starting ~1. freq: daily/monthly/annual/never."""
    R = np.array([np.diff(c) / c[:-1] for c in curves3])   # 3 x (nd-1)
    if freq == 'daily':
        pr = R.mean(axis=0)
        return np.concatenate([[1.0], np.cumprod(1 + pr)])
    if freq == 'never':
        return np.mean([c / c[0] for c in curves3], axis=0)
    # periodic: reset weights at first trading day of each month/year
    w = np.full(3, 1 / 3); val = 1.0; out = [1.0]; prev = None
    for i, d in enumerate(win[1:]):
        key = d[:7] if freq == 'monthly' else d[:4]
        if prev is not None and key != prev:
            w = np.full(3, 1 / 3)
        pr = float(w @ R[:, i]); val *= 1 + pr
        w = w * (1 + R[:, i]); w = w / w.sum()
        out.append(val); prev = key
    return np.array(out)

for ci, c in enumerate(COSTS):
    for freq in ['daily', 'monthly', 'annual', 'never']:
        pc = port_curve([med[n][ci] for n in NAMES], freq)
        print(f"[PORT medcurve EW {freq}] cost{c*100:.2f}% term={pc[-1]:.4f} mdd={mdd_of(pc):.4f}")

# per-seed paired daily-rebalance distribution
for ci, c in enumerate(COSTS):
    terms, mdds = [], []
    for si in range(30):
        pc = port_curve([lines[n][si, ci] for n in NAMES], 'daily')
        terms.append(pc[-1]); mdds.append(mdd_of(pc))
    terms, mdds = np.array(terms), np.array(mdds)
    print(f"[PORT seed-paired EW daily] cost{c*100:.2f}% term_med={np.median(terms):.4f} "
          f"p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} "
          f"mdd_med={np.median(mdds):.4f} mdd_worst={mdds.min():.4f} (seed pairing arbitrary)")

# yearly + segments, daily-rebal median curve @0.5%, vs singles (continuous slice)
pc = port_curve([med[n][1] for n in NAMES], 'daily')
def slice_stats(curve, sel_idx):
    sv = curve[sel_idx[0] - 1] if sel_idx[0] > 0 else 1.0
    seg = np.concatenate([[sv], curve[sel_idx]]) / sv
    return seg[-1], mdd_of(seg)
for y in YEARS:
    idx = [i for i, d in enumerate(win) if int(d[:4]) == y]
    pt, pm = slice_stats(pc, idx)
    ss = " ".join(f"{n}={slice_stats(med[n][1],idx)[0]:.4f}/{slice_stats(med[n][1],idx)[1]:.4f}" for n in NAMES)
    print(f"[YEAR {y} @0.5% cont-slice ratio/mdd] PORT_dailyEW={pt:.4f}/{pm:.4f} {ss}")
for tag, yrs in [('2021-23', (2021, 2023)), ('2024-26', (2024, 2026))]:
    idx = [i for i, d in enumerate(win) if yrs[0] <= int(d[:4]) <= yrs[1]]
    pt, pm = slice_stats(pc, idx)
    ss = " ".join(f"{n}={slice_stats(med[n][1],idx)[0]:.4f}/{slice_stats(med[n][1],idx)[1]:.4f}" for n in NAMES)
    print(f"[SEG {tag} @0.5% cont-slice ratio/mdd] PORT_dailyEW={pt:.4f}/{pm:.4f} {ss}")

# weekly t: portfolio & singles vs mainboard EQW proxy (log)
pr_daily = np.mean([rets[n] for n in NAMES], axis=0)
wkp = defaultdict(float)
for i, d in enumerate(win[1:]):
    wkp[dt.date.fromisoformat(d).isocalendar()[:2]] += np.log1p(pr_daily[i])
wp = np.array([wkp[k] for k in keys])
print(f"[WEEKLY t @0.5% n={len(keys)}wk] PORT mean={wp.mean():+.6f} t={tstat(wp):+.4f} "
      f"excess_vs_EQWproxy mean={(wp-wmkt).mean():+.6f} t={tstat(wp-wmkt):+.4f}")
for n in NAMES:
    print(f"[WEEKLY t @0.5%] {n} mean={wret[n].mean():+.6f} t={tstat(wret[n]):+.4f} "
          f"excess_vs_EQWproxy t={tstat(wret[n]-wmkt):+.4f}")
print(f"[EQW proxy] weekly-log term={np.exp(wmkt.sum()):.4f} (mainboard EQW daily-mean proxy, 5194/5200 mret)")

print("CITED 5022 (4-line incl W4, weekly event-mean compounding, 62 seed0 full-capital): "
      "term@0.5%=2.9588 maxDD=-18.82% weekly_t=3.03; 3-line(548/632/W4) term=2.5979 maxDD=-10.12%")
print("CITED 5028 (62 weight fix sum/8): 4-line term@0.5%=2.6859 maxDD=-9.67% weekly_t=3.82; "
      "old -18.82% reproduced, 9.15pp/48.6% caliber amplification")
print("CITED 5273 singles @0.5%: 62 term_med=2.7307 mdd_seed_med=-0.2797; 548 1.9259/-0.0914; 632 1.5274/-0.1476")
print("formal_pass=0 (portfolio audit only; no new rule, no pass claim)")
print("rolling_OOS=UNVERIFIED(not run; no true OOS, paper 0/30)")
