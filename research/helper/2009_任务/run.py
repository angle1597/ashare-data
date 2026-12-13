#!/usr/bin/env python3
"""2009 大盘状态分段: 等权代理20日线上下 x 波动率高低, W4四格表现.
W4口径逐字同stage2004(247信号/3.7996复现门): t-1涨停>=9.5%且t-2未涨停,
rp60<=0.5, 主板非ST(t-1)价>=3, t开盘/前收 in [0.96,0.97]买, t+1收盘卖(跌停/缺失顺延),
单票满仓1万整手比例, 两遍式, 30种子.
大盘代理(无指数数据, 代理未核实): 主板等权日收益(同2004: main&valid&~ISST当日均值,
|R|>25%置0)复利净值. 状态在买入日t开盘前可知: 用t-1净值 vs 含t-1的20日均线;
波动=等权日收益[t-20:t]共20个收益std(ddof=1), 全样本(eval期交易日)中位分高/低
(中位阈值含未来信息, 仅描述分段, 非可交易门, 不扫阈值).
四格: 事件层笔数/净均值(扣0.5%)/胜率; 组合层30种子中位终值贡献(该格成交连乘)
与格内子序列最大回撤(逐种子算后取中位). trials=1次描述分段.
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

# ---- 等权代理净值 / 20日线 / 波动 ----
Rc = np.where(bad, 0.0, R)
ew_ret = np.array([np.mean(Rc[t, main & valid[t] & ~ISST[t]]) for t in range(T)])
ew_level = np.cumprod(1 + ew_ret)
ew_ma20 = np.full(T, np.nan); ew_vol20 = np.full(T, np.nan)
for t in range(19, T):
    ew_ma20[t] = np.mean(ew_level[t-19:t+1])
    ew_vol20[t] = np.std(ew_ret[t-19:t+1], ddof=1)  # 截至t的20个日收益
# 买入日t的状态: 用t-1收盘信息
above = np.zeros(T, bool); vol_at = np.full(T, np.nan)
for t in range(1, T):
    above[t] = ew_level[t-1] > ew_ma20[t-1]
    vol_at[t] = ew_vol20[t-1]
vol_med = float(np.nanmedian(vol_at[s:e]))  # eval期交易日中位(描述用,含未来)
highvol = vol_at > vol_med
print(json.dumps(dict(ew_terminal_gross=round(float(ew_level[e]/ew_level[s-1]), 4),
    vol20_median_eval=round(vol_med, 5),
    eval_days=int(e-s), above_days=int(above[s:e].sum()),
    highvol_days=int(highvol[s:e].sum())), ensure_ascii=False))
# 等权自身四格日收益(上下文)
for nm, m in [('above_high', above & highvol), ('above_low', above & ~highvol),
              ('below_high', ~above & highvol), ('below_low', ~above & ~highvol)]:
    sel = m.copy(); sel[:s] = False; sel[e:] = False
    r = ew_ret[sel]
    print(json.dumps(dict(ew_cell=nm, days=int(sel.sum()),
        mean_daily=round(float(np.mean(r)), 5),
        cum=round(float(np.prod(1+r)), 4)), ensure_ascii=False))

# ---- W4信号(同2004) ----
prevC = np.vstack([Cf[:1], Cf[:-1]]); open_ratio = O / prevC
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
rp60 = (Cf - L60) / (H60 - L60)

def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

band = {}
for t in range(s+1, e):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    v = [int(i) for i in cand if 0.96 <= open_ratio[t, i] <= 0.97]
    if v: band[t] = v
print('W4 signals', sum(len(v) for v in band.values()), 'days', len(band))

def cell_of(t):
    return ('above' if above[t] else 'below') + '_' + ('high' if highvol[t] else 'low')

# 事件层
ev = defaultdict(list)
for t, v in band.items():
    for i in v:
        x = exit_defer(t, i, t+1)
        if x and x > t: ev[cell_of(t)].append(float(C[x, i]/O[t, i] - 1))

# 组合层 30种子(同2004两遍式)
def lot_fraction(p, cap=10000.0):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(cap // (p*100)) * 100
    return sh*p/cap if sh > 0 else 0.0

def run(cost):
    runs = []
    for sd in range(30):
        rng = np.random.default_rng(sd); tl = []; free = s
        for en in sorted(band):
            if en < free or en >= e: continue
            idx = [i for i in band[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_defer(en, i, en+1)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x + 1
        taken = []; free2 = s
        for en, x, i in tl:
            if en < free2: continue
            f = lot_fraction(O[en, i])
            if f <= 0: continue
            taken.append(dict(en=en, ex=x, i=i, r=float(C[x, i]/O[en, i]-1),
                              f=float(f), yr=int(yrs[en]), cell=cell_of(en)))
            free2 = x + 1
        runs.append(taken)
    return runs

CELLS = ['above_low', 'above_high', 'below_low', 'below_high']
for cost in (0.0025, 0.005, 0.01):
    runs = run(cost)
    terms = np.array([np.prod([1+t['f']*(t['r']-cost) for t in tr]) for tr in runs])
    print(json.dumps(dict(cost=cost, terminal_median=round(float(np.median(terms)), 4),
        p10=round(float(np.percentile(terms, 10)), 4),
        p90=round(float(np.percentile(terms, 90)), 4),
        n_trades_med=int(np.median([len(tr) for tr in runs]))), ensure_ascii=False))
    if cost != 0.005: continue
    # 全程回撤(中位种子)与两段/逐年
    med = runs[int(np.argsort(terms)[15])]
    curve = np.cumprod([1.0] + [1+t['f']*(t['r']-cost) for t in med])
    print(json.dumps(dict(maxdd_median_seed=round(float(np.min(curve/np.maximum.accumulate(curve)-1)), 4),
        seg21_23=round(float(np.median([np.prod([1+t['f']*(t['r']-cost) for t in tr if t['yr'] <= 2023] or [1.0]) for tr in runs])), 4),
        seg24_26=round(float(np.median([np.prod([1+t['f']*(t['r']-cost) for t in tr if t['yr'] >= 2024] or [1.0]) for tr in runs])), 4),
        yearly={y: round(float(np.median([np.prod([1+t['f']*(t['r']-cost) for t in tr if t['yr'] == y] or [1.0]) for tr in runs])), 4) for y in range(2021, 2027)}), ensure_ascii=False))
    for c in CELLS:
        r = np.array(ev[c]); net = r - cost
        contrib, dds, ns = [], [], []
        for tr in runs:
            sub = [1+t['f']*(t['r']-cost) for t in tr if t['cell'] == c]
            ns.append(len(sub)); contrib.append(float(np.prod(sub)) if sub else 1.0)
            cv = np.cumprod([1.0] + sub)
            dds.append(float(np.min(cv/np.maximum.accumulate(cv)-1)) if len(cv) > 1 else 0.0)
        # 格内事件周t(ISO周)
        wk = defaultdict(list)
        for t, v in band.items():
            if cell_of(t) != c: continue
            iso = np.datetime64(days[t]).astype('datetime64[W]').astype(str)
            for i in v:
                x = exit_defer(t, i, t+1)
                if x and x > t: wk[iso].append(float(C[x, i]/O[t, i]-1) - cost)
        wm = np.array([np.mean(v) for v in wk.values()])
        wt = float(np.mean(wm)/(np.std(wm, ddof=1)/np.sqrt(len(wm)))) if len(wm) > 2 else None
        print(json.dumps(dict(cell=c, n_events=int(len(r)),
            net_mean=round(float(np.mean(net)), 5), net_median=round(float(np.median(net)), 5),
            win_rate_net=round(float(np.mean(net > 0)), 4),
            n_taken_med=int(np.median(ns)),
            terminal_contrib_median=round(float(np.median(contrib)), 4),
            contrib_p10=round(float(np.percentile(contrib, 10)), 4),
            contrib_p90=round(float(np.percentile(contrib, 90)), 4),
            cell_maxdd_median=round(float(np.median(dds)), 4),
            weeks=len(wm), weekly_t=round(wt, 3) if wt is not None else None), ensure_ascii=False))
print('DONE')
