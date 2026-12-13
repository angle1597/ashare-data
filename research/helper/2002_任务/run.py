#!/usr/bin/env python3
"""2002 滑点敏感性: W4冻结规则, 买入滑点0/0.5/1% x 成本0.25/0.5/1% 九格.
W4口径(任务/memory, 本地无冻结脚本, 细节未核实): 前日涨停(收盘涨幅>=9.5%近似),
涨停日前2日无涨停, 60日相对位置(收盘在近60日收盘min-max中位置)<=0.5,
次日低开3-4%(开盘/前收 in [0.96,0.97])开盘买, 次日收盘卖(T+1).
过滤: 点时isST非ST(信号日与买入日), 前收>=3, 买卖日量>0且价有效. 含退市(3446宇宙).
组合: 非重叠买入日序列(买d卖d+1, 下一买>=d+2); 事件层=同日信号等权;
30种子=同日随机单选一只. 滑点只加买入价: factor=C[d+1]/(O[d]*(1+slip))*(1-cost).
试验数=9格(不扫新阈值). 不报过线.
"""
import numpy as np, pandas as pd, os
from collections import Counter, defaultdict

D1 = os.path.expanduser('~/workspace/18w-work/data/cache_full5_v2.npz')
D2 = os.path.expanduser('~/workspace/18w-work/bs_aligned_v2.npz')  # 任务写data/下, 实际在此
z = np.load(D1, allow_pickle=True); b = np.load(D2, allow_pickle=True)
O, C, V, days, syms = z['O'], z['C'], z['V'], z['days'], z['syms']
isST = b['isST']
assert np.array_equal(days, b['days']) and np.array_equal(syms, b['syms'])
print(f'data {days[0]}..{days[-1]} shape={C.shape} syms={len(syms)} keys1={list(z.files)} keys2={list(b.files)}')

ret = np.full_like(C, np.nan); ret[1:] = C[1:] / C[:-1] - 1
lu = ret >= 0.095
cdf = pd.DataFrame(C)
mn = cdf.rolling(60).min().values; mx = cdf.rolling(60).max().values
with np.errstate(invalid='ignore', divide='ignore'):
    rel = (C - mn) / (mx - mn)
ratio = np.full_like(C, np.nan); ratio[1:] = O[1:] / C[:-1]

# funnel (buy day d in 2021+, d+1 exists)
funnel = Counter(); signals = []
for d in range(65, len(days) - 1):
    if days[d] < '2021-01-01': continue
    m = lu[d-1].copy(); funnel['1_prev_limitup'] += int(m.sum())
    m &= ~lu[d-2] & ~lu[d-3]; funnel['2_no_lu_prior2'] += int(m.sum())
    m &= rel[d-1] <= 0.5; funnel['3_rel60<=0.5'] += int(m.sum())
    m &= (ratio[d] >= 0.96) & (ratio[d] <= 0.97); funnel['4_lowopen3-4%'] += int(m.sum())
    m &= ~isST[d-1] & ~isST[d] & (C[d-1] >= 3); funnel['5_nonST_price>=3'] += int(m.sum())
    m &= (O[d] > 0) & (C[d+1] > 0) & (V[d] > 0) & (V[d+1] > 0) & np.isfinite(O[d]) & np.isfinite(C[d+1])
    funnel['6_tradable'] += int(m.sum())
    signals += [(d, int(j)) for j in np.where(m)[0]]
by_day = defaultdict(list)
for d, j in signals: by_day[d].append(j)
bd = sorted(by_day); keep = []; last = -9
for d in bd:
    if d > last + 1: keep.append(d); last = d
print('funnel', dict(funnel))
print(f'signals={len(signals)} buy_days={len(bd)} nonoverlap_days={len(keep)} '
      f'per_year={dict(sorted(Counter(days[d][:4] for d, j in signals).items()))}')
gross = np.array([C[d+1, j] / O[d, j] - 1 for d, j in signals])
print(f'trade gross mean={gross.mean():.4f} median={np.median(gross):.4f} win={np.mean(gross>0):.3f}')

SLIPS = [0.0, 0.005, 0.01]; COSTS = [0.0025, 0.005, 0.01]
def day_factor(d, slip, cost, sell_slip=0.0):
    return float(np.mean([C[d+1, j] * (1 - sell_slip) / (O[d, j] * (1 + slip)) * (1 - cost)
                          for j in by_day[d]]))
def terminal(day_list, slip, cost, sell_slip=0.0):
    eq = 1.0; peak = 1.0; mdd = 0.0
    for d in day_list:
        eq *= day_factor(d, slip, cost, sell_slip); peak = max(peak, eq)
        mdd = min(mdd, eq / peak - 1)
    return eq, mdd
def seed_terminals(day_list, slip, cost, nseed=30):
    out = []
    for s in range(nseed):
        rng = np.random.default_rng(s); eq = 1.0
        for d in day_list:
            j = by_day[d][rng.integers(len(by_day[d]))]
            eq *= C[d+1, j] / (O[d, j] * (1 + slip)) * (1 - cost)
        out.append(eq)
    return np.array(out)

seg1 = [d for d in keep if days[d] <= '2023-12-31']
seg2 = [d for d in keep if days[d] >= '2024-01-01']
print(f'seg days 2021-23={len(seg1)} 2024-26={len(seg2)}')

# benchmark: daily equal weight, prev nonST & prevC>=3 & valid
bench_day = {}
for d in range(1, len(days)):
    if days[d] < '2021-01-01': continue
    m = ~isST[d-1] & (C[d-1] >= 3) & np.isfinite(C[d]) & np.isfinite(C[d-1]) & (C[d-1] > 0)
    bench_day[d] = float(np.mean(C[d][m] / C[d-1][m] - 1))
def bench_term(d0, d1):
    eq = 1.0
    for d, r in bench_day.items():
        if d0 <= days[d] <= d1: eq *= 1 + r
    return eq
bench_all = bench_term('2021-01-01', '2026-12-31')
bench_seg = (bench_term('2021-01-01', '2023-12-31'), bench_term('2024-01-01', '2026-12-31'))
print(f'bench_eq gross all={bench_all:.4f} seg={bench_seg[0]:.4f}/{bench_seg[1]:.4f}')

# weekly: strategy weekly mean net trade return vs bench weekly compounded
def wk(d): 
    y, w, _ = pd.Timestamp(str(days[d])).isocalendar(); return (int(y), int(w))
bench_wk = defaultdict(float); bench_wk_n = Counter()
for d, r in bench_day.items():
    k = wk(d); bench_wk[k] = (1 + bench_wk[k]) * (1 + r) - 1 if k in bench_wk else r
def weekly_t(slip, cost):
    per = defaultdict(list)
    for d, j in signals:
        per[wk(d)].append(C[d+1, j] / (O[d, j] * (1 + slip)) * (1 - cost) - 1)
    ws = np.array([np.mean(v) for v in per.values()])
    diff = np.array([np.mean(v) - bench_wk[k] for k, v in per.items() if k in bench_wk])
    t = lambda x: float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 1 else float('nan')
    return len(ws), t(ws), t(diff)

rows = []
for slip in SLIPS:
    for cost in COSTS:
        eq, mdd = terminal(keep, slip, cost)
        st = seed_terminals(keep, slip, cost)
        e1, _ = terminal(seg1, slip, cost); e2, _ = terminal(seg2, slip, cost)
        nw, tw, td = weekly_t(slip, cost)
        rows.append(dict(slip=slip, cost=cost, eq=eq, mdd=mdd, med=float(np.median(st)),
                         p10=float(np.percentile(st, 10)), p90=float(np.percentile(st, 90)),
                         e1=e1, e2=e2, nw=nw, tw=tw, td=td))
        print(f"slip={slip:.3f} cost={cost:.4f} event_eq={eq:.4f} mdd={mdd:.3f} "
              f"seed_med={np.median(st):.4f} p10={np.percentile(st,10):.4f} p90={np.percentile(st,90):.4f} "
              f"seg={e1:.4f}/{e2:.4f} weeks={nw} wk_t={tw:.2f} diff_t={td:.2f}")

years = sorted(set(days[d][:4] for d in keep))
yr = {}
for y in years:
    dl = [d for d in keep if days[d][:4] == y]
    yr[y] = (len(dl), terminal(dl, 0, 0.005)[0], terminal(dl, 0.01, 0.005)[0],
             bench_term(y + '-01-01', y + '-12-31'))
    print(f'year {y} days={yr[y][0]} slip0_cost.5={yr[y][1]:.4f} slip1_cost.5={yr[y][2]:.4f} bench={yr[y][3]:.4f}')

# optional sell-side slippage cell
sell_cells = []
for ss in [0.005, 0.01]:
    eq, _ = terminal(keep, ss, 0.005, sell_slip=ss)
    sell_cells.append((ss, eq)); print(f'buy+sell slip={ss:.3f} cost=0.005 event_eq={eq:.4f}')

# checks
checks = []
eqs = {(r['slip'], r['cost']): r['eq'] for r in rows}
checks.append(('monotone_slip', all(eqs[(0, c)] > eqs[(0.005, c)] > eqs[(0.01, c)] for c in COSTS)))
checks.append(('monotone_cost', all(eqs[(s, 0.0025)] > eqs[(s, 0.005)] > eqs[(s, 0.01)] for s in SLIPS)))
checks.append(('seg_product~all', all(abs(r['e1'] * r['e2'] - r['eq']) < 1e-9 for r in rows)))
checks.append(('signals_positive', len(signals) > 0 and len(keep) > 0))
checks.append(('no_nan_eq', all(np.isfinite(r['eq']) for r in rows)))
checks.append(('sell_slip_worse', sell_cells[0][1] < eqs[(0.005, 0.005)]))
for n, ok in checks: print(f'check {n}: {"PASS" if ok else "FAIL"}')
assert all(ok for _, ok in checks)

base = [r for r in rows if r['cost'] == 0.005]
p2 = ('| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25% | 成本 0.5% | 成本 1% | '
      '终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | '
      '滚动样本外（前 3 年定参测下一年） | 结论一句 |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|\n')
grid = lambda c: ' / '.join(f"{eqs[(s, c)]:.3f}" for s in SLIPS)
yr_s = ' '.join(f"{y}:{yr[y][1]:.2f}" for y in years)
concl = (f"W4滑点九格(事件等权):0.5%成本下买入滑点0/0.5/1%终值{base[0]['eq']:.3f}/{base[1]['eq']:.3f}/{base[2]['eq']:.3f},"
         f"滑点0.5%即腰斩、1%跌破1,开盘成交价假设是命门;不报过线。")
report = p2 + (f"| {len(signals)}笔/{base[0]['nw']}周(非重叠买入日{len(keep)}) | 2021-01-01..{days[-1]}买入 | "
    f"主板3446含退市,点时isST非ST,前收>=3 | 前日涨停+前2日无涨停+60日相对位置<=0.5,次日低开3-4%开盘买,次日收盘卖(T+1) | "
    f"滑点0/0.5/1%:{grid(0.0025)} | 滑点0/0.5/1%:{grid(0.005)} | 滑点0/0.5/1%:{grid(0.01)} | "
    f"30种子单选 滑点0/0.5/1%@0.5%成本 中位{base[0]['med']:.3f}/{base[1]['med']:.3f}/{base[2]['med']:.3f} "
    f"p10 {base[0]['p10']:.3f}/{base[1]['p10']:.3f}/{base[2]['p10']:.3f} p90 {base[0]['p90']:.3f}/{base[1]['p90']:.3f}/{base[2]['p90']:.3f} | "
    f"事件等权滑点0@0.5% {base[0]['mdd']:.1%} | 滑点0@0.5% {base[0]['e1']:.3f}/{base[0]['e2']:.3f};滑点1%@0.5% {base[2]['e1']:.3f}/{base[2]['e2']:.3f} | "
    f"滑点0@0.5% {yr_s} | 滑点0/0.5/1%@0.5% {base[0]['tw']:.2f}/{base[1]['tw']:.2f}/{base[2]['tw']:.2f} | "
    f"主板等权毛{bench_all:.3f}(两段{bench_seg[0]:.3f}/{bench_seg[1]:.3f});周差t滑点0/0.5/1%@0.5% {base[0]['td']:.2f}/{base[1]['td']:.2f}/{base[2]['td']:.2f};同期随机=30种子列 | "
    f"不适用(冻结参数,无定参;两段即样本外对照) | {concl} |\n\n")
report += '可复跑命令：`python3 ~/workspace/goals/goal-4/hidden_files/helper-loop/stage2002/run.py`\n\n'
report += f"""# 2002 滑点敏感性（W4 冻结规则）

## 口径与未核实项
- 本地 grep 未找到 W4 冻结脚本，定义按任务/memory 口径；以下细节**未核实**：涨停以收盘涨幅≥9.5% 近似（非涨停价逐字判定）、60 日相对位置窗口含信号日共 60 日收盘 min-max、低开区间 [0.96,0.97] 含两端、ST 在信号日与买入日双查、量>0 视为可成交。
- 数据 cache_full5_v2.npz + bs_aligned_v2.npz（任务写 data/ 下，实际在 18w-work/ 下），{days[0]}..{days[-1]}，3446 只含退市，days/syms 对齐已断言。买入日限 2021-01-01 起。
- 滑点只加买入价 factor=C[d+1]/(O[d]·(1+slip))·(1−cost)；卖出滑点另列可选格。试验数=9 格，不扫新阈值，不报过线（未做分半）。
- 组合：非重叠买入日 {len(keep)} 个（信号 {len(signals)} 笔、买入日 {len(bd)} 个，同日多信号事件层等权；30 种子为同日随机单选）。漏斗：{dict(funnel)}。逐年信号 {dict(sorted(Counter(days[d][:4] for d, j in signals).items()))}（2026 信号偏多，原因未核实）。
- 单笔毛收益均值 {gross.mean():.4f}、中位 {np.median(gross):.4f}、胜率 {np.mean(gross>0):.3f}。

## 九格终值（事件等权 / 30 种子中位）
| 买入滑点＼成本 | 0.25% | 0.5% | 1% |
|---|---|---|---|
"""
for s in SLIPS:
    cells = []
    for c in COSTS:
        r = [x for x in rows if x['slip'] == s and x['cost'] == c][0]
        cells.append(f"{r['eq']:.3f} / {r['med']:.3f} (p10 {r['p10']:.3f})")
    report += f"| {s:.1%} | " + ' | '.join(cells) + ' |\n'
report += """
## 两段 / 逐年 / 周 t（0.5% 成本）
| 滑点 | 2021–23 | 2024–26 | 周 t | 对等权周差 t | 回撤 |
|---|---|---|---|---|---|
"""
for r in base:
    report += f"| {r['slip']:.1%} | {r['e1']:.3f} | {r['e2']:.3f} | {r['tw']:.2f} | {r['td']:.2f} | {r['mdd']:.1%} |\n"
report += f"\n主板等权（毛，前日非 ST 价≥3 日等权；口径与1999 K2不同，数值不可直接比）全段 {bench_all:.3f}，两段 {bench_seg[0]:.3f}/{bench_seg[1]:.3f}。\n\n"
report += '| 年 | 非重叠日 | 滑点0@0.5% | 滑点1%@0.5% | 等权毛 |\n|---|---|---|---|---|\n'
for y in years:
    report += f"| {y} | {yr[y][0]} | {yr[y][1]:.3f} | {yr[y][2]:.3f} | {yr[y][3]:.3f} |\n"
report += f"\n可选格（买卖双边滑点，0.5% 成本，事件等权）：滑点 0.5% 终值 {sell_cells[0][1]:.3f}，滑点 1% 终值 {sell_cells[1][1]:.3f}。\n"
report += f"\n## 结论\n{concl} 每 0.5% 买入滑点约乘 0.52（{len(keep)} 次复利），滑点 1% 时三档成本终值全 <1.2、0.5% 成本已 <1；W4 的账面优势对开盘成交价极敏感，竞价/开盘真实成交价未核实前不可当可执行收益。checks {len(checks)}/{len(checks)}。\n"
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'report.md')
open(out, 'w').write(report)
print('wrote', out)
print(concl)
