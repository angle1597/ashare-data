#!/usr/bin/env python3
"""5403 参数邻域扫描:R3主线关键阈值±20%九宫格终值热力表(只审计,不选优/不救活/不改冻结)。

R3冻结定义来源(本地核实):~/workspace/18w-work/params_lock_v2.json +
28_rebuild_r3_fixed.py/log。冻结值:panic=主板真实非ST跌停(R<=-9.5%)>=50只;
P4=r20分位<=0.10 且 量比(5/60)分位<=0.30;次日开盘买(仅要求开盘有限,无开盘带);
移动止盈回撤3%、最长持有10日、跌停/缺失顺延;单只1万、100股取整、30种子。
T+1可执行口径:入场日触发移动止盈->en+1收盘卖(T+1-strict,28号终值1.230即此口径;
同日收盘记账版1.403已作废不用)。旧2.363(ST过滤宇宙)作废不用。
九宫格两关键阈值:panic只数 40/50/60(50的-20%/原/+20%) x 移动止盈 2.4%/3.0%/3.6%
(3%的-20%/原/+20%);其余冻结参数(P4分位0.10/0.30、价>=3、最长10日)不动。
数据:主跑cache_full5_9y.npz+bs_aligned_9y.npz(任务优先),并同口径复跑R3重建冻结数据
cache_full5_v2+bs_aligned_v2作锚点核对(中心格须复现28号1.230,断言);主板3446,PIT isST按天排除,含退市;
窗口同28号 2021-01-04..2026-11-30。成本0.25%/0.5%/1%(按成交额比例,因子1+f*(r-cost))。
对照:中心格同panic日全宇宙随机选股(种子1000+sd,同离场)终值中位 + 按周log因子差t。
formal_pass=0(审计项,不报过线)。
"""
import math
import numpy as np
from datetime import date

WORK = '/home/hatch/workspace/18w-work'
CAPITAL = 10000.0
PANICS = (40, 50, 60)          # 50 x (0.8, 1.0, 1.2)
TRAILS = (0.024, 0.030, 0.036)  # 3% x (0.8, 1.0, 1.2)
COSTS = (0.0025, 0.005, 0.01)

def run_dataset(label, cache_path, bs_path):
    d = np.load(cache_path, allow_pickle=False)
    O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
    days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
    T, N = C.shape
    didx = {x: i for i, x in enumerate(days)}
    bs = np.load(bs_path, allow_pickle=False)
    ISST = bs['isST'].astype(bool)
    assert list(bs['days']) == days and list(bs['syms']) == syms
    assert N == 3446, (T, N)
    main = np.array([x[-6:][:3] in ('600', '601', '603', '605', '000', '001', '002', '003') for x in syms])
    assert main.all()
    s, e = didx['2021-01-04'], didx['2026-11-30']
    yrs = np.array([int(x[:4]) for x in days])
    print(f'data {label} T={T} N={N} {days[0]}..{days[-1]} window {days[s]}..{days[e]}')

    traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
    Cf = C.copy()
    for t in range(1, T):
        m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t - 1, m]
    R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
    valid = np.isfinite(C) & (np.abs(R) <= 0.25)
    LD = valid & (R <= -0.095)

    def rsum(x, w):
        cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out

    AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0)
    amt20 = rsum(AMT, 20) / 20
    r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
    V5 = np.full_like(C, np.nan); V60 = np.full_like(C, np.nan)
    csV = np.cumsum(np.where(valid, V, 0.0), axis=0); cnA = np.cumsum(valid.astype(float), axis=0)
    V5[5:] = (csV[5:] - csV[:-5]) / np.maximum(cnA[5:] - cnA[:-5], 1)
    V60[60:] = (csV[60:] - csV[:-60]) / np.maximum(cnA[60:] - cnA[:-60], 1)
    with np.errstate(invalid='ignore', divide='ignore'):
        vr = V5 / V60

    nDN = (LD & ~ISST & valid).sum(1)

    def qrank(X, msk):
        out = np.full(N, np.nan); idx = np.where(msk & np.isfinite(X))[0]
        if len(idx):
            out[idx] = (np.argsort(np.argsort(X[idx])) + 0.5) / len(idx)
        return out

    # P4 / ALL pools once for every day that can be a panic day at >=40
    G_P4, G_ALL = {}, {}
    for t in range(s, e):
        if nDN[t] < min(PANICS):
            continue
        U = main & valid[t] & ~ISST[t] & (Cf[t] >= 3) & np.isfinite(r20[t]) & np.isfinite(amt20[t])
        q20 = qrank(r20[t], U); qv = qrank(vr[t], U)
        p4 = U & (q20 <= 0.10) & (qv <= 0.30)  # frozen
        buyable = lambda i: t + 1 < T and np.isfinite(O[t + 1, i])
        G_P4[t] = [int(i) for i in np.where(p4)[0] if buyable(i)]
        G_ALL[t] = [int(i) for i in np.where(U)[0] if buyable(i)]
    for p in PANICS:
        pdays = [t for t in G_P4 if nDN[t] >= p]
        print(f'funnel panic>={p}: days={len(pdays)} '
              f'(21-23:{sum(yrs[t] <= 2023 for t in pdays)} 24-26:{sum(yrs[t] >= 2024 for t in pdays)}) '
              f'median P4/day={float(np.median([len(G_P4[t]) for t in pdays])):.0f} '
              f'median ALL/day={float(np.median([len(G_ALL[t]) for t in pdays])):.0f}')

    def exit_defer(en, i, x):
        while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
            x += 1
        return x if x < T and np.isfinite(C[x, i]) else None

    def exit_trailing_t1(en, i, thr):
        """T+1 executable: entry-day trigger exits at en+1 close (deferred if LD/missing)."""
        last = min(en + 10, e)
        high = O[en, i]
        for dd in range(en, last + 1):
            if np.isfinite(C[dd, i]):
                high = max(high, C[dd, i])
                if C[dd, i] / high - 1 <= -thr:
                    x = exit_defer(en, i, en + 1 if dd == en else dd)
                    return x if x is not None else last
        return exit_defer(en, i, last) or last

    def lot_f(p):
        if not np.isfinite(p) or p <= 0:
            return 0.0
        sh = int(CAPITAL // (p * 100)) * 100
        return sh * p / CAPITAL if sh > 0 else 0.0

    def run_cell(panic_thr, thr, pool=G_P4, seed0=0):
        """30 seeds; returns list of trade lists [(en, ex, i, r, f)]."""
        pdays = [t for t in sorted(pool) if nDN[t] >= panic_thr]
        runs = []
        for sd in range(30):
            rng = np.random.default_rng(seed0 + sd); free = s; trades = []
            for t in pdays:
                en = t + 1
                if en < free or en >= e or not pool[t]:
                    continue
                i = int(rng.choice(pool[t]))
                x = exit_trailing_t1(en, i, thr)
                if x is None or x <= en:  # T+1: never exit on entry day
                    continue
                x = min(x, e)
                f = lot_f(O[en, i])
                if f <= 0:
                    continue
                trades.append((en, x, i, float(C[x, i] / O[en, i] - 1), float(f)))
                free = x + 1
            runs.append(trades)
        return runs

    def terminal(trades, cost, yr_pred=None):
        eq = 1.0
        for en, x, i, r, f in trades:
            if yr_pred is None or yr_pred(int(yrs[en])):
                eq *= 1 + f * (r - cost)
        return eq

    def max_dd(trades, cost=0.005):
        eq = np.ones(e - s + 1); cap = 1.0; ti = 0; cur = None
        for t in range(s, e + 1):
            while ti < len(trades) and trades[ti][0] == t:
                cur = (trades[ti], cap); ti += 1
            if cur is not None:
                (en, x, i, r, f), base = cur
                if t <= x:
                    eq[t - s] = base * (1 - f + f * Cf[t, i] / O[en, i])
                    if t == x:
                        cap = base * (1 + f * (r - cost)); eq[t - s] = cap; cur = None
                else:
                    cur = None; eq[t - s] = cap
            else:
                eq[t - s] = cap
        peak = np.maximum.accumulate(eq)
        return float((eq / np.maximum(peak, 1e-12) - 1).min())

    def weekly_log(trades, cost=0.005):
        wk = {}
        for en, x, i, r, f in trades:
            y, m, dd = map(int, days[en].split('-'))
            k = date(y, m, dd).isocalendar()[:2]
            wk[k] = wk.get(k, 0.0) + math.log(max(1e-12, 1 + f * (r - cost)))
        return wk

    def t_stat(vals):
        vals = np.array(vals, dtype=float)
        if len(vals) < 2 or np.std(vals, ddof=1) == 0:
            return len(vals), float('nan')
        return len(vals), float(np.mean(vals) / (np.std(vals, ddof=1) / np.sqrt(len(vals))))

    # ---- nine-grid heatmap ----
    cells = {}
    print('GRID panic_thr trail n_trades_med med@0.25% med@0.5% med@1% p10@0.5% p90@0.5% maxDDmed@0.5%')
    for p in PANICS:
        for thr in TRAILS:
            runs = run_cell(p, thr)
            med = {c: float(np.median([terminal(tr, c) for tr in runs])) for c in COSTS}
            terms05 = np.array([terminal(tr, 0.005) for tr in runs])
            cells[(p, thr)] = dict(runs=runs, med=med, terms05=terms05,
                                   ntr=int(np.median([len(tr) for tr in runs])),
                                   p10=float(np.percentile(terms05, 10)),
                                   p90=float(np.percentile(terms05, 90)),
                                   dd=float(np.median([max_dd(tr) for tr in runs])))
            c = cells[(p, thr)]
            assert med[0.0025] >= med[0.005] >= med[0.01]  # cost monotonicity
            print(f"GRID {p} {thr:.3f} {c['ntr']} {med[0.0025]:.4f} {med[0.005]:.4f} {med[0.01]:.4f} "
                  f"{c['p10']:.4f} {c['p90']:.4f} {c['dd']:.4f}")
    assert len(cells) == 9
    print('HEATMAP med@0.5% rows=panic 40/50/60 cols=trail 2.4%/3.0%/3.6%')
    for p in PANICS:
        print(f"HEAT panic>={p}: " + ' '.join(f"{cells[(p, thr)]['med'][0.005]:.4f}" for thr in TRAILS))
    meds05 = np.array([cells[k]['med'][0.005] for k in cells])
    center = cells[(50, 0.030)]
    print(f"SUMMARY grid med@0.5% min={meds05.min():.4f} max={meds05.max():.4f} "
          f"cells>1: {(meds05 > 1).sum()}/9 cells>1.44: {(meds05 > 1.44).sum()}/9 "
          f"center(50,3.0%)={center['med'][0.005]:.4f} (28号T+1-strict引用1.230) "
          f"center p10={center['p10']:.4f} p90={center['p90']:.4f} n={center['ntr']}")

    # ---- center detail: segments / yearly / weekly t ----
    runs = center['runs']
    for name, pred in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        vals = [terminal(tr, 0.005, pred) for tr in runs]
        print(f"CENTER seg {name} med@0.5%={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} "
              f"p90={np.percentile(vals,90):.4f} n_med={int(np.median([sum(1 for tr in r if pred(int(yrs[tr[0]]))) for r in runs]))}")
    for y in range(2021, 2027):
        vals = [terminal(tr, 0.005, lambda yy, y=y: yy == y) for tr in runs]
        n = int(np.median([sum(1 for tr in r if yrs[tr[0]] == y) for r in runs]))
        print(f"CENTER year {y} med@0.5%={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} "
              f"p90={np.percentile(vals,90):.4f} n_med={n}")
    med_run = runs[int(np.argsort(center['terms05'])[15])]
    wk = weekly_log(med_run)
    nw, wt = t_stat(list(wk.values()))
    print(f"CENTER weekly_t med-seed weeks={nw} t={wt:.2f} maxDDmed@0.5%={center['dd']:.4f}")

    # ---- control: random from ALL on same panic days, trail 3% ----
    ctrl_runs = run_cell(50, 0.030, pool=G_ALL, seed0=1000)
    ctrl_terms = np.array([terminal(tr, 0.005) for tr in ctrl_runs])
    ctrl_med_run = ctrl_runs[int(np.argsort(ctrl_terms)[15])]
    cwk = weekly_log(ctrl_med_run)
    keys = sorted(set(wk) | set(cwk))
    nd, dt = t_stat([wk.get(k, 0.0) - cwk.get(k, 0.0) for k in keys])
    print(f"CONTROL random-ALL med@0.5%={np.median(ctrl_terms):.4f} p10={np.percentile(ctrl_terms,10):.4f} "
          f"p90={np.percentile(ctrl_terms,90):.4f} n_med={int(np.median([len(tr) for tr in ctrl_runs]))} "
          f"diff_med={center['med'][0.005] - float(np.median(ctrl_terms)):.4f} "
          f"weekly_diff_t weeks={nd} t={dt:.2f}")

    return center['med'][0.005]

med_9y = run_dataset('9y(cache_full5_9y+bs_aligned_9y,任务优先数据)',
                     f'{WORK}/data/cache_full5_9y.npz', f'{WORK}/bs_aligned_9y.npz')
print()
med_v2 = run_dataset('v2(cache_full5_v2+bs_aligned_v2,R3重建冻结数据)',
                     f'{WORK}/data/cache_full5_v2.npz', f'{WORK}/bs_aligned_v2.npz')
print(f'ANCHOR center med@0.5% 9y={med_9y:.4f} v2={med_v2:.4f} 28号引用=1.230')
assert abs(med_v2 - 1.230) < 0.01, 'v2 center must reproduce 28 T+1-strict 1.230'
print('formal_pass=0')
print('DONE 5403')
