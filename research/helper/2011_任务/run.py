#!/usr/bin/env python3
"""2011 随机对照组: W4买入日历上随机选股1000次, W4终值所处分位.

W4口径同stage2004/2009(247信号/186日/0.5%终值中位3.7996复现门):
t-1涨停>=9.5%且t-2未涨停, rp60<=0.5, 主板非ST(t-1)价>=3,
t开盘/前收 in [0.96,0.97]买, t+1收盘卖(跌停/缺失顺延),
单票满仓1万整手比例, 两遍式, 30种子.

随机对照主口径(持仓数/日历完全匹配): 1000次, 第k次取W4种子 k%30 的
成交日历(入场日/离场日/笔数逐笔相同), 每个入场日在主板非ST(t-1)
前收>=3且t开盘有限的股票中均匀随机选1只, t开盘买、W4同离场日收盘卖
(该股当日缺失/跌停则顺延至可卖日, 顺延与下一笔重叠时仍按顺序连乘,
此为近似, 见report), 整手比例同W4(1万), 扣0.5%往返.
敏感性(字面口径): 186个信号日逐日随机1只同持1日(t开盘买t+1收盘卖,
缺失/跌停顺延), 连乘不计重叠; W4同法逐日随机选1只信号股1000次对照.
冷门策略本项不做(任务注明难复现可只W4). trials=1个对照设计(+1敏感性),
不扫参数. 随机种子固定20261213起.
"""
import json
import numpy as np
from collections import defaultdict

WORK = '/home/hatch/workspace/18w-work'; DATA = WORK + '/data'
d = np.load(f'{DATA}/cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{WORK}/bs_aligned_v2.npz', allow_pickle=False)
ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
print(f'inspect cache keys={d.files} O/C/H/L/V {O.shape} days {days[0]}..{days[-1]} syms {N}')
print(f'inspect bs keys={b.files} isST {ISST.shape} amt {b["amt"].shape} axes aligned OK')
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; valid = np.isfinite(C) & ~bad
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
s = didx['2021-01-04']; e = didx['2026-11-30']
COST = 0.005

# 等权代理(同2009, 上下文对照)
Rc = np.where(bad, 0.0, R)
ew_ret = np.array([np.mean(Rc[t, main & valid[t] & ~ISST[t]]) for t in range(T)])
ew_level = np.cumprod(1 + ew_ret)
print(json.dumps(dict(ew_terminal_gross=round(float(ew_level[e]/ew_level[s-1]), 4)),
                 ensure_ascii=False))

# ---- W4信号(同2004/2009) ----
prevC = np.vstack([Cf[:1], Cf[:-1]]); open_ratio = O / prevC
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
rp60 = (Cf - L60) / (H60 - L60)

def exit_defer(i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

band = {}
for t in range(s+1, e):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    v = [int(i) for i in cand if 0.96 <= open_ratio[t, i] <= 0.97]
    if v: band[t] = v
print('W4 signals', sum(len(v) for v in band.values()), 'days', len(band),
      'first', days[min(band)], 'last', days[max(band)])

def lot_fraction(p, cap=10000.0):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(cap // (p*100)) * 100
    return sh*p/cap if sh > 0 else 0.0

# W4组合层30种子(同2004两遍式)
def w4_runs():
    runs = []
    for sd in range(30):
        rng = np.random.default_rng(sd); tl = []; free = s
        for en in sorted(band):
            if en < free or en >= e: continue
            idx = [i for i in band[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_defer(i, en+1)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x + 1
        taken = []; free2 = s
        for en, x, i in tl:
            if en < free2: continue
            f = lot_fraction(O[en, i])
            if f <= 0: continue
            taken.append(dict(en=en, ex=x, i=i, r=float(C[x, i]/O[en, i]-1),
                              f=float(f), yr=int(yrs[en])))
            free2 = x + 1
        runs.append(taken)
    return runs

runs = w4_runs()
terms = np.array([np.prod([1+t['f']*(t['r']-COST) for t in tr]) for tr in runs])
w4_med = float(np.median(terms))
print(json.dumps(dict(w4_cost=COST, w4_terminal_median=round(w4_med, 4),
    w4_p10=round(float(np.percentile(terms, 10)), 4),
    w4_p90=round(float(np.percentile(terms, 90)), 4),
    w4_min=round(float(terms.min()), 4), w4_max=round(float(terms.max()), 4),
    n_trades_med=int(np.median([len(tr) for tr in runs])),
    n_trades_min=int(min(len(tr) for tr in runs)),
    n_trades_max=int(max(len(tr) for tr in runs))), ensure_ascii=False))
med = runs[int(np.argsort(terms)[15])]
curve = np.cumprod([1.0] + [1+t['f']*(t['r']-COST) for t in med])
print(json.dumps(dict(maxdd_median_seed=round(float(np.min(curve/np.maximum.accumulate(curve)-1)), 4),
    seg21_23=round(float(np.median([np.prod([1+t['f']*(t['r']-COST) for t in tr if t['yr'] <= 2023] or [1.0]) for tr in runs])), 4),
    seg24_26=round(float(np.median([np.prod([1+t['f']*(t['r']-COST) for t in tr if t['yr'] >= 2024] or [1.0]) for tr in runs])), 4),
    yearly={y: round(float(np.median([np.prod([1+t['f']*(t['r']-COST) for t in tr if t['yr'] == y] or [1.0]) for tr in runs])), 4) for y in range(2021, 2027)}), ensure_ascii=False))
# 成本敏感性(同一批成交)
for cost in (0.0025, 0.01):
    tt = np.array([np.prod([1+t['f']*(t['r']-cost) for t in tr]) for tr in runs])
    print(json.dumps(dict(w4_cost=cost, w4_terminal_median=round(float(np.median(tt)), 4)),
                     ensure_ascii=False))
# W4事件层周t
wk = defaultdict(list)
for t, v in band.items():
    iso = np.datetime64(days[t]).astype('datetime64[W]').astype(str)
    for i in v:
        x = exit_defer(i, t+1)
        if x and x > t: wk[iso].append(float(C[x, i]/O[t, i]-1) - COST)
wm = np.array([np.mean(v) for v in wk.values()])
print(json.dumps(dict(w4_event_weeks=len(wm),
    w4_weekly_t=round(float(np.mean(wm)/(np.std(wm, ddof=1)/np.sqrt(len(wm)))), 3)),
    ensure_ascii=False))

# ---- 随机池: 每个入场日主板非ST(t-1)前收>=3且开盘有限 ----
pool = {}
for t in sorted(band):
    pool[t] = np.where(main & ~ISST[t-1] & (Cf[t-1] >= 3)
                       & np.isfinite(O[t]) & (O[t] > 0))[0]
ps = np.array([len(pool[t]) for t in sorted(band)])
print(json.dumps(dict(pool_days=len(ps), pool_min=int(ps.min()),
    pool_median=int(np.median(ps)), pool_max=int(ps.max())), ensure_ascii=False))

def random_terminal(rng, calendar):
    """calendar=[(en,ex),...]; 逐笔随机选股, 同入场/离场日, 整手+0.5%."""
    term = 1.0; rets = []; deferred = 0
    for en, ex in calendar:
        p = pool[en]
        i = int(p[rng.integers(len(p))])
        x = exit_defer(i, ex)
        if x is None:  # 数据末端仍不可卖: 按最后有限收盘计(极少, 计数)
            x = T - 1
            while x > en and not np.isfinite(C[x, i]): x -= 1
        if x > ex: deferred += 1
        f = lot_fraction(O[en, i])
        r = float(C[x, i]/O[en, i] - 1)
        term *= 1 + f*(r - COST); rets.append(r - COST)
    return term, rets, deferred

# 主口径: 1000次匹配30个W4日历
rng = np.random.default_rng(20261213)
calendars = [[(t['en'], t['ex']) for t in tr] for tr in runs]
rand_terms = []; all_rets = []; defers = []
for k in range(1000):
    term, rets, dfd = random_terminal(rng, calendars[k % 30])
    rand_terms.append(term); all_rets.extend(rets); defers.append(dfd)
rand_terms = np.array(rand_terms); all_rets = np.array(all_rets)
pct = float(np.mean(rand_terms < w4_med) * 100)
print(json.dumps(dict(
    design='matched_calendar_1000',
    rand_median=round(float(np.median(rand_terms)), 4),
    rand_mean=round(float(np.mean(rand_terms)), 4),
    rand_p5=round(float(np.percentile(rand_terms, 5)), 4),
    rand_p10=round(float(np.percentile(rand_terms, 10)), 4),
    rand_p25=round(float(np.percentile(rand_terms, 25)), 4),
    rand_p75=round(float(np.percentile(rand_terms, 75)), 4),
    rand_p90=round(float(np.percentile(rand_terms, 90)), 4),
    rand_p95=round(float(np.percentile(rand_terms, 95)), 4),
    rand_p99=round(float(np.percentile(rand_terms, 99)), 4),
    rand_max=round(float(rand_terms.max()), 4),
    rand_frac_ge_1=round(float(np.mean(rand_terms >= 1)), 4),
    rand_frac_ge_2=round(float(np.mean(rand_terms >= 2)), 4),
    rand_frac_ge_w4med=round(float(np.mean(rand_terms >= w4_med)), 4),
    n_rand_ge_w4med=int(np.sum(rand_terms >= w4_med)),
    w4med_percentile=round(pct, 2),
    w4_p10_percentile=round(float(np.mean(rand_terms < np.percentile(terms, 10))*100), 2),
    rand_per_trade_net_mean=round(float(np.mean(all_rets)), 5),
    rand_per_trade_net_median=round(float(np.median(all_rets)), 5),
    rand_trades_total=int(len(all_rets)),
    defer_per_run_mean=round(float(np.mean(defers)), 2)), ensure_ascii=False))

# 敏感性: 186信号日逐日1只(随机 vs W4信号股), 同持1日, 不计重叠
sig_days = sorted(band)
rng2 = np.random.default_rng(20261214)
r2, w2 = [], []
for k in range(1000):
    term, _, _ = random_terminal(rng2, [(t, t+1) for t in sig_days])
    r2.append(term)
    term = 1.0
    for t in sig_days:
        i = int(band[t][rng2.integers(len(band[t]))])
        x = exit_defer(i, t+1)
        if x is None: continue
        term *= 1 + lot_fraction(O[t, i])*(float(C[x, i]/O[t, i]-1) - COST)
    w2.append(term)
r2, w2 = np.array(r2), np.array(w2)
print(json.dumps(dict(
    design='literal_186_signal_days_1000',
    rand_median=round(float(np.median(r2)), 4),
    rand_p90=round(float(np.percentile(r2, 90)), 4),
    rand_p99=round(float(np.percentile(r2, 99)), 4),
    rand_max=round(float(r2.max()), 4),
    w4_median=round(float(np.median(w2)), 4),
    w4_p10=round(float(np.percentile(w2, 10)), 4),
    w4_p90=round(float(np.percentile(w2, 90)), 4),
    w4med_percentile=round(float(np.mean(r2 < np.median(w2))*100), 2),
    n_rand_ge_w4med=int(np.sum(r2 >= np.median(w2)))), ensure_ascii=False))
print('DONE')
