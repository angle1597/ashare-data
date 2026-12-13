#!/usr/bin/env python3
"""2013 W4持仓周期敏感性: 持有1(基准)/3/5/10/20日对比, 成本0.25/0.5/1%三档.
W4口径逐字同stage2009(247信号/0.5%终值中位3.7996复现门): t-1涨停>=9.5%且
t-2未涨停, rp60<=0.5, 主板非ST(t-1)价>=3, t开盘/前收 in [0.96,0.97]买.
持有N: 第en+N日收盘卖(N=1即基准en+1, T+1可执行); 离场日缺失/跌停(<=-9.5%)
顺延至下一可卖日, 顺延笔数/天数逐档打印; 顺延后超出面板(2026-12-08)者该档
剔除并计数(样本随档变化, 另给五档共同样本事件均值对照).
事件等权: 全部信号事件毛/净均值中位胜率. 组合层: 单票满仓1万整手比例,
顺序占用free=exit+1, 同日多候选随机抽1, 30种子(0..29, 各档同种子集),
两遍式同2009. 两段2021-23/2024-26独立起跑; 逐年=事件净均值(0.5%)+
连续组合年因子中位; 周t=组合周对数收益(按入场周归属, 0.5%)减主板等权周
对数收益, 逐种子t后取中位. trials=5持有期x3成本=15组合, 描述性, 不选最优.
"""
import json, math, warnings
warnings.filterwarnings('ignore')
from datetime import date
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
print(f'window entry {days[s+1]}..{days[e-1]} panel {days[0]}..{days[-1]} main={int(main.sum())}')

# 主板等权代理(同2009, 周t对照)
Rc = np.where(bad, 0.0, R)
ew_ret = np.array([np.mean(Rc[t, main & valid[t] & ~ISST[t]]) for t in range(T)])
print(json.dumps(dict(ew_terminal_gross=round(float(np.prod(1+ew_ret[s:e])), 4)), ensure_ascii=False))

prevC = np.vstack([Cf[:1], Cf[:-1]]); open_ratio = O / prevC
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
rp60 = (Cf - L60) / (H60 - L60)

def exit_defer(en, i, x):
    """x起找可卖日: 缺失或跌停顺延. 返回(x, 顺延天数)或(None,顺延)."""
    x0 = x
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return (x, x - x0) if x < T and np.isfinite(C[x, i]) else (None, x - x0)

band = {}
funnel = dict(lu_prev=0, no_lu_prev2=0, main_nonST_price3=0, rp60=0, open_band=0)
for t in range(s+1, e):
    a = LU[t-1]; funnel['lu_prev'] += int(a.sum())
    a = a & ~LU[t-2]; funnel['no_lu_prev2'] += int(a.sum())
    a = a & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3); funnel['main_nonST_price3'] += int(a.sum())
    a = a & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5); funnel['rp60'] += int(a.sum())
    cand = np.where(a)[0]
    v = [int(i) for i in cand if 0.96 <= open_ratio[t, i] <= 0.97]
    funnel['open_band'] += len(v)
    if v: band[t] = v
print('FUNNEL', funnel, 'signals', sum(len(v) for v in band.values()), 'days', len(band))

HOLDS = [1, 3, 5, 10, 20]; COSTS = [0.0025, 0.005, 0.01]; CLAB = ['0.25%', '0.5%', '1%']

# 事件层: 每信号每档 (en, i, exit, gross_r, defer_days) 或 None
events = {h: [] for h in HOLDS}
for t, v in band.items():
    for i in v:
        for h in HOLDS:
            x, df = exit_defer(t, i, t + h)
            events[h].append(dict(en=t, i=i, ex=x, df=df,
                                  r=float(C[x, i]/O[t, i] - 1) if x else None))
common_keys = None
for h in HOLDS:
    ks = {(ev['en'], ev['i']) for ev in events[h] if ev['ex'] is not None}
    common_keys = ks if common_keys is None else common_keys & ks
print(f'common_sample_all_holds n={len(common_keys)}')

def lot_fraction(p, cap=10000.0):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(cap // (p*100)) * 100
    return sh*p/cap if sh > 0 else 0.0

# 周键
wk_of = {}
for t in range(s, e):
    y, m, dd = map(int, days[t].split('-')); wk_of[t] = date(y, m, dd).isocalendar()[:2]
weeks = sorted(set(wk_of.values())); wk_idx = {k: i for i, k in enumerate(weeks)}
ew_wk = np.zeros(len(weeks))
for t in range(s, e):
    ew_wk[wk_idx[wk_of[t]]] += math.log1p(ew_ret[t])

def simulate(h, year_set=None):
    """30种子单票顺序组合; 返回每种子成交表. year_set=None为全程."""
    runs = []
    for sd in range(30):
        rng = np.random.default_rng(sd); tl = []; free = s
        for en in sorted(band):
            if en < free or en >= e: continue
            if year_set is not None and yrs[en] not in year_set: continue
            idx = [i for i in band[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x, df = exit_defer(en, i, en + h)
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

def term_stats(runs, ci):
    terms, mdds, ntrs = [], [], []
    for taken in runs:
        eq = 1.0; peak = 1.0; mdd = 0.0
        for tr in taken:
            eq *= 1 + tr['f']*(tr['r'] - COSTS[ci]); peak = max(peak, eq)
            mdd = min(mdd, eq/peak - 1)
        terms.append(eq); mdds.append(mdd); ntrs.append(len(taken))
    return dict(term_med=round(float(np.median(terms)), 4),
                term_p10=round(float(np.percentile(terms, 10)), 4),
                term_p90=round(float(np.percentile(terms, 90)), 4),
                mdd_med=round(float(np.median(mdds)), 4),
                ntr_med=float(np.median(ntrs)))

for h in HOLDS:
    ev = events[h]; ok = [x for x in ev if x['ex'] is not None]
    gross = np.array([x['r'] for x in ok])
    runs = simulate(h)
    seg1 = simulate(h, {2021, 2022, 2023}); seg2 = simulate(h, {2024, 2025, 2026})
    # 周t (0.5%, 入场周归属, 逐种子)
    ts = []
    for taken in runs:
        wk = np.zeros(len(weeks))
        for tr in taken:
            wk[wk_idx[wk_of[tr['en']]]] += math.log(1 + tr['f']*(tr['r'] - 0.005))
        diff = wk - ew_wk
        ts.append(diff.mean()/(diff.std(ddof=1)/math.sqrt(len(weeks))))
    # 逐年: 事件净均值0.5% + 连续组合年因子中位
    yr_ev, yr_fac = {}, {}
    for y in range(2021, 2027):
        v = [x['r'] - 0.005 for x in ok if yrs[x['en']] == y]
        yr_ev[y] = dict(n=len(v), net_mean=round(float(np.mean(v)), 4) if v else None)
        facs = []
        for taken in runs:
            fac = 1.0
            for tr in taken:
                if tr['yr'] == y: fac *= 1 + tr['f']*(tr['r'] - 0.005)
            facs.append(fac)
        yr_fac[y] = round(float(np.median(facs)), 4)
    common = np.array([x['r'] for x in ok if (x['en'], x['i']) in common_keys])
    out = dict(hold=h, events_total=len(ev), events_valid=len(ok),
               events_excluded_beyond_panel=len(ev)-len(ok),
               defer_trades=sum(1 for x in ok if x['df'] > 0),
               defer_days_total=int(sum(x['df'] for x in ok)),
               defer_days_max=int(max([x['df'] for x in ok], default=0)),
               actual_hold_days_med=float(np.median([x['ex']-x['en'] for x in ok])),
               event_gross_mean=round(float(gross.mean()), 4),
               event_gross_med=round(float(np.median(gross)), 4),
               event_win_gross=round(float(np.mean(gross > 0)), 3),
               event_sd=round(float(gross.std(ddof=1)), 4),
               event_net_mean={CLAB[ci]: round(float(gross.mean()-COSTS[ci]), 4) for ci in range(3)},
               common_sample_gross_mean=round(float(common.mean()), 4),
               common_sample_net05_mean=round(float(common.mean()-0.005), 4),
               portfolio={CLAB[ci]: term_stats(runs, ci) for ci in range(3)},
               seg_2021_23_05=term_stats(seg1, 1), seg_2024_26_05=term_stats(seg2, 1),
               seg_2021_23={CLAB[ci]: term_stats(seg1, ci)['term_med'] for ci in range(3)},
               seg_2024_26={CLAB[ci]: term_stats(seg2, ci)['term_med'] for ci in range(3)},
               yearly_event_net05=yr_ev, yearly_factor_med05=yr_fac,
               weekly_t_vs_ew_med=round(float(np.median(ts)), 2),
               weekly_t_p10=round(float(np.percentile(ts, 10)), 2),
               weekly_t_p90=round(float(np.percentile(ts, 90)), 2),
               weeks=len(weeks))
    print(json.dumps(out, ensure_ascii=False))
print('NOTE trials=5 holds x 3 costs=15 combos descriptive, no optimum selection; '
      'longer hold = fewer sequential trades + idle cash (single-stock occupancy); '
      'weekly t assigns trade log to entry week, overlapping holds not split across weeks; '
      'EW proxy gross, no index in panel (未核实); auction fill/slippage 未核实; '
      'rule chosen on full sample, not OOS. Paper only.')
