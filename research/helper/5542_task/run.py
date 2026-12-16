#!/usr/bin/env python3
"""5542 市场状态分段审计: 62/548/632 事件层按入场日市场状态(站上/跌破MA60)分组.
指数口径: 真指数序列本地未找到(未核实,不编); 用主板等权代理净值(5194/5200 mret 同口径:
cache_full5_v2 主板&有成交&非|单日|>25% 的日收益均值, 连乘得代理净值 NAV).
状态 PIT: 入场日 t 的状态取 t-1 收盘 NAV[t-1] vs MA60=mean(NAV[t-60..t-1]), 入场开盘前可知, 无未来函数.
池(沿5541): 62=冻结脚本 build_grid('A') 全部可买候选1463; 548=548b_qturn_events.csv 153; 632=冻结 build(5) 35.
净@成本=r-cost(加性); 篮子log贡献=sum log(1+r-0.005); 组内回撤(成交点)=同入场日事件等权均净收益
为一个成交点、按入场日顺序连乘的最大回撤(另报逐笔顺序回撤作对照; 均非槽位篮子逐日盯市,
62逐笔全仓连乘1463笔终值天文数字、回撤无经济含义).
状态占比对照: 全窗交易日与各池入场区间内交易日的站上占比 vs 事件入场占比.
只审计 formal_pass=0, 不立状态过滤."""
import csv, math, collections, statistics as st
import numpy as np

W = '/home/hatch/workspace'

# --- proxy NAV / MA60 state (5200 mret caliber) ---
d = np.load(f'{W}/18w-work/data/cache_full5_v2.npz', allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in 'OCHLV']
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
main = np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
NAV = np.cumprod(1 + mret)
MA60 = np.full(T, np.nan)
cs = np.concatenate([[0.0], np.cumsum(NAV)])
MA60[59:] = (cs[60:] - cs[:-60]) / 60
above = NAV > MA60  # state at close of day t
didx = {x: i for i, x in enumerate(days)}
print(f'panel T={T} N={N} {days[0]}..{days[-1]} proxyNAV end={NAV[-1]:.4f}')
print('true index series: NOT FOUND locally (unverified); proxy=mainboard EQW NAV (5194/5200 mret)')
s0, e0 = didx['2021-01-04'], didx['2026-11-30']
win = above[s0:e0+1]
print(f'全窗2021-01-04..2026-11-30 交易日={len(win)} 站上MA60(当日收盘)={int(win.sum())} 占比={win.mean():.4f}')

def state_of(entry_date):
    t = didx[entry_date]
    return bool(above[t-1])  # PIT: prior close

def exec_trunc(path, marker):
    src = open(path).read(); src = src[:src.index(marker)]
    g = {'__name__': '__main__'}; exec(compile(src, path, 'exec'), g); return g

pools = {}
g = exec_trunc(f'{W}/18w-work/62_ld_nextday_stabilize.py', '\ngrids = {}')
res = g['build_grid']('A'); gdays = g['days']
assert gdays == days
pools['62'] = [(days[tr['en']], tr['sym'][-6:], tr['r_entry']) for v in res['trades'].values() for tr in v]
pools['548'] = [(r['date'], r['sym'][-6:], float(r['r'])) for r in csv.DictReader(open(f'{W}/18w-work/548b_qturn_events.csv'))]
g2 = exec_trunc(f'{W}/18w-work/632_bidincseq_lowcold.py', 'out=dict(funnel=funnel,grids={})')
by, sk = g2['build'](5)
pools['632'] = [(tr['date'], tr['sym'][-6:], tr['r']) for v in by.values() for tr in v]

def mdd(rs, cost=0.005):
    eq, peak, dd = 1.0, 1.0, 0.0
    for r in rs:
        eq *= max(1 + r - cost, 1e-9); peak = max(peak, eq); dd = min(dd, eq / peak - 1)
    return dd

def day_mdd(sel, cost=0.005):
    """成交点回撤: 同入场日事件等权均净收益为一个成交点, 按入场日顺序连乘的最大回撤."""
    byd = collections.defaultdict(list)
    for dt, c, r, s_ in sel: byd[dt].append(r)
    pts = [st.mean(byd[dt]) for dt in sorted(byd)]
    return mdd(pts, cost), len(pts)

for name, ev in pools.items():
    ev = sorted(ev)
    assert all(x[0] in didx for x in ev), f'{name} entry date not in panel'
    rows = [(dt, c, r, state_of(dt)) for dt, c, r in ev]
    tot_log = sum(math.log(max(1 + r - 0.005, 1e-9)) for _, _, r, _ in rows)
    a, b = didx[rows[0][0]], didx[rows[-1][0]]
    base = above[a-1:b]  # prior-close state for each trading day in entry range
    print(f"\n== {name} n={len(rows)} {rows[0][0]}..{rows[-1][0]} 入场日数={len(set(x[0] for x in rows))} "
          f"总净log@0.5%={tot_log:+.4f} 全池成交点回撤(入场日等权)={day_mdd(rows)[0]:.4f} "
          f"r范围=[{min(x[2] for x in rows):.4f},{max(x[2] for x in rows):.4f}]")
    print(f"对照: 入场区间交易日先验状态站上占比={base.mean():.4f} ({int(base.sum())}/{len(base)}日)")
    for lab, sel in [('站上MA60', [x for x in rows if x[3]]), ('跌破MA60', [x for x in rows if not x[3]])]:
        rs = [x[2] for x in sel]; n = len(rs)
        lg = sum(math.log(max(1 + r - 0.005, 1e-9)) for r in rs)
        print(f" {lab}: n={n} 占比={n/len(rows):.4f} 入场日={len(set(x[0] for x in sel))} "
              f"净均@0.25/0.5/1%={st.mean(rs)-0.0025:+.4f}/{st.mean(rs)-0.005:+.4f}/{st.mean(rs)-0.01:+.4f} "
              f"胜率@0.5%={sum(1 for r in rs if r > 0.005)/n:.4f} 中位净@0.5%={st.median(rs)-0.005:+.4f}")
        dm, nd = day_mdd(sel)
        print(f"   篮子log贡献={lg:+.4f} 占总净log={lg/tot_log:.4f} 逐笔均log={lg/n:+.4f} "
              f"组内回撤(成交点,入场日等权{nd}点)={dm:.4f} 逐笔顺序回撤={mdd(rs):.4f}")
    # yearly above-share of events
    yr = collections.defaultdict(lambda: [0, 0])
    for dt, c, r, s_ in rows:
        yr[dt[:4]][0] += int(s_); yr[dt[:4]][1] += 1
    print(' 逐年站上事件/总:', {y: f'{v[0]}/{v[1]}' for y, v in sorted(yr.items())})
print('\nformal_pass=0 只审计不立过滤')
