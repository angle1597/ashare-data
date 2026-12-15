#!/usr/bin/env python3
"""4228 季节性与星期效应: 全主板等权按月份/星期的收益, 检验是否显著(周t, 多重检验校正)。
等权口径沿4223的PIT版(规范锚, 无前视): 每日等权再平衡, valid=C有限且|R|<=0.25(|R|>0.25记0,
 Cf前向填充粗复权), 资格取t-1日(有成交&非ST&Cf>=3)。窗口2021-01-04..2026-11-30(同4223,
 2026为至11-30部分年, 12月只有2021-2025共5个年-月)。毛收益, 未扣成本(择时进出成本另计, 本项不测策略)。
主检验族(预固定17个): 12个月份 + 5个星期, 每组日收益均值 vs 其余日均值的Welch两样本t
 (季节性是相对效应, vs 0会混入市场漂移, 故主检验用vs其余); Bonferroni校正alpha=0.05/17。
次级诊断(全部计入试验数): 每组vs0单样本t(17)、聚类t(17: 月份=年-月均值层Welch,
 星期=ISO周内去均值后跨周单样本t即周t)、月份/星期哑变量联合F检验(2)。
试验计数=17+17+17+2=53; 另报主检验p按53个全校正的严格版。formal_pass=0, 不设门不跑五线。
数据源仅本地 cache_full5_v2.npz + bs_aligned_v2.npz。"""
import warnings, hashlib, datetime
warnings.filterwarnings("ignore")
import numpy as np
from scipy import stats
W = '/home/hatch/workspace/18w-work'

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()[:16]

print('SHA cache_full5_v2', sha(f'{W}/data/cache_full5_v2.npz'),
      'bs_aligned_v2', sha(f'{W}/bs_aligned_v2.npz'))
d = np.load(f'{W}/data/cache_full5_v2.npz')
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]
syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{W}/bs_aligned_v2.npz')
isST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t - 1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
Rc = np.where(np.abs(R) > 0.25, 0.0, R)
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
idx = [t for t, x in enumerate(days) if '2021-01-04' <= x <= '2026-11-30']
rets, ns, dates = [], [], []
for t in idx:
    m = valid[t] & np.isfinite(C[t - 1]) & (V[t - 1] > 0) & (~isST[t - 1]) & (Cf[t - 1] >= 3)
    ns.append(int(m.sum())); rets.append(float(np.mean(Rc[t, m]))); dates.append(days[t])
r = np.array(rets)
dt = [datetime.date.fromisoformat(x) for x in dates]
month = np.array([x.month for x in dt])
weekday = np.array([x.weekday() for x in dt])  # Mon=0
year = np.array([x.year for x in dt])
print(f'PANEL T={T} N={N} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 '
      f'n_days={len(r)} daily_n_mean={np.mean(ns):.1f}')
print(f'EW_PIT gross={np.prod(1 + r):.4f} (4223锚点1.3400) mean_day%={r.mean()*100:+.4f} '
      f'sd_day%={r.std(ddof=1)*100:.4f} win_day%={np.mean(r > 0)*100:.2f} '
      f'trial_count=53 (主族17=12月+5星期vs其余Welch; 次级vs0 17+聚类t 17+联合F 2)')
print(f'BONF alpha_primary17={0.05/17:.6f} alpha_all53={0.05/53:.6f}')

def welch(a, bb):
    na, nb = len(a), len(bb)
    va, vb = a.var(ddof=1), bb.var(ddof=1)
    se = np.sqrt(va / na + vb / nb)
    t = (a.mean() - bb.mean()) / se
    df = (va / na + vb / nb) ** 2 / ((va / na) ** 2 / (na - 1) + (vb / nb) ** 2 / (nb - 1))
    return t, df, 2 * stats.t.sf(abs(t), df)

def onesample(a):
    t = a.mean() / (a.std(ddof=1) / np.sqrt(len(a)))
    return t, 2 * stats.t.sf(abs(t), len(a) - 1)

# 聚类层: 年-月均值(月份用); ISO周内去均值(星期用, 周t)
ym_keys = sorted(set(zip(year.tolist(), month.tolist())))
ym_mean = {k: r[(year == k[0]) & (month == k[1])].mean() for k in ym_keys}
week_key = [(x.isocalendar()[0], x.isocalendar()[1]) for x in dt]
demeaned = np.full(len(r), np.nan)
n_weeks_used = 0
for wk in sorted(set(week_key)):
    ii = np.array([i for i, k in enumerate(week_key) if k == wk])
    if len(ii) >= 2:
        demeaned[ii] = r[ii] - r[ii].mean()
        n_weeks_used += 1
print(f'CLUSTER year_months={len(ym_keys)} iso_weeks_ge2days={n_weeks_used}')

rows = {}
def group_table(name, labels, codes, cluster_fn):
    print(f'-- {name}: mean_day%=组内日均收益 diff_pp=组内-其余(百分点/日) '
          f'factor=组内日收益连乘 t/p=主检验Welch p_bonf17/p_bonf53 '
          f't_vs0/p_vs0 t_cluster/p_cluster win%=组内正收益日占比')
    for lab, code in labels:
        g = r[codes == code]; rest = r[codes != code]
        t, df, p = welch(g, rest)
        t0, p0 = onesample(g)
        tc, pc, nc = cluster_fn(code)
        rows[(name, lab)] = dict(n=len(g), mean=g.mean(), diff=g.mean() - rest.mean(),
                                 t=t, p=p, tc=tc, pc=pc)
        print(f'{name} {lab} n={len(g)} mean_day%={g.mean()*100:+.4f} '
              f'median_day%={np.median(g)*100:+.4f} sd_day%={g.std(ddof=1)*100:.4f} '
              f'factor={np.prod(1 + g):.4f} win%={np.mean(g > 0)*100:.2f} '
              f'diff_pp={100*(g.mean() - rest.mean()):+.4f} t={t:+.4f} df={df:.1f} p={p:.6f} '
              f'p_bonf17={min(1.0, 17 * p):.6f} p_bonf53={min(1.0, 53 * p):.6f} '
              f't_vs0={t0:+.4f} p_vs0={p0:.6f} t_cluster={tc:+.4f} p_cluster={pc:.6f} '
              f'p_cluster_bonf53={min(1.0, 53 * pc):.6f} n_cluster={nc}')

def month_cluster(code):
    a = np.array([v for (y, m), v in ym_mean.items() if m == code])
    bb = np.array([v for (y, m), v in ym_mean.items() if m != code])
    t, df, p = welch(a, bb)
    return t, p, len(a)

def weekday_cluster(code):
    a = demeaned[(weekday == code) & np.isfinite(demeaned)]
    t, p = onesample(a)
    return t, p, len(a)

group_table('MONTH', [(f'{m:02d}月', m) for m in range(1, 13)], month, month_cluster)
WD = ['周一', '周二', '周三', '周四', '周五']
group_table('WEEKDAY', [(WD[i], i) for i in range(5)], weekday, weekday_cluster)

# 联合F: 组哑变量(全组无截距) vs 仅截距
def joint_f(codes, k):
    rss0 = float(((r - r.mean()) ** 2).sum())
    rss1 = 0.0
    for c in range(k):
        g = r[codes == c]
        rss1 += float(((g - g.mean()) ** 2).sum())
    F = ((rss0 - rss1) / (k - 1)) / (rss1 / (len(r) - k))
    return F, stats.f.sf(F, k - 1, len(r) - k), 1 - rss1 / rss0

for nm, codes, k in [('MONTH', month - 1, 12), ('WEEKDAY', weekday, 5)]:
    F, p, r2 = joint_f(codes, k)
    print(f'JOINT_F {nm} F={F:.4f} df=({k-1},{len(r)-k}) p={p:.6f} R2={r2:.6f}')

# 描述性矩阵(不做检验): 年x月连乘因子; 年x星期日均%
print('MATRIX_MONTH_FACTOR year ' + ' '.join(f'{m:02d}' for m in range(1, 13)))
for y in range(2021, 2027):
    cells = []
    for m in range(1, 13):
        g = r[(year == y) & (month == m)]
        cells.append(f'{np.prod(1 + g):.4f}' if len(g) else '  NA  ')
    print(f'YM {y} ' + ' '.join(cells))
print('MATRIX_WEEKDAY_MEANPCT year ' + ' '.join(WD))
for y in range(2021, 2027):
    cells = [f'{r[(year == y) & (weekday == i)].mean()*100:+.4f}' for i in range(5)]
    print(f'YW {y} ' + ' '.join(cells))

best_m = max((v for (nm, _), v in rows.items() if nm == 'MONTH'), key=lambda v: abs(v['t']))
best_w = max((v for (nm, _), v in rows.items() if nm == 'WEEKDAY'), key=lambda v: abs(v['t']))
sig17 = [f'{nm}{lab}' for (nm, lab), v in rows.items() if v['p'] < 0.05 / 17]
sig_raw = [f'{nm}{lab}' for (nm, lab), v in rows.items() if v['p'] < 0.05]
print(f'SUMMARY max_abs_t_month={best_m["t"]:+.4f} p={best_m["p"]:.6f} '
      f'max_abs_t_weekday={best_w["t"]:+.4f} p={best_w["p"]:.6f}')
print(f'SUMMARY raw_p<0.05: {sig_raw if sig_raw else "none"}; '
      f'bonf17_sig: {sig17 if sig17 else "none"}')
for mo in range(1, 13):
    a = np.array([v for (y, m), v in ym_mean.items() if m == mo]) * 100
    print(f'MONTH_YM {mo:02d}月 ym_mean_day%=' + ' '.join(f'{v:+.4f}' for v in a) +
          f' sd={a.std(ddof=1):.4f} pos_years={int((a > 0).sum())}/{len(a)}')
sig_cl = [f'{nm}{lab}' for (nm, lab), v in rows.items() if v['pc'] < 0.05 / 53]
print(f'SUMMARY cluster_bonf53_sig: {sig_cl if sig_cl else "none"}')
print('NOTE 毛收益未扣成本; 季节/星期择时进出需付往返成本且本项未测任何择时策略; '
      '粗复权(Cf前填)与|R|>0.25记0沿4223未核实; 日收益自相关使Welch t偏乐观, 聚类t为对照。')
print('formal_pass=0')
