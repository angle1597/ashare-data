#!/usr/bin/env python3
"""863 W4 2026回撤段信号质量构成(只描述,不立过滤,不扫参数,纸面).

858最深段(中位曲线口径):峰2026-04-24→谷2026-07-29,深度-0.2969,段内W4信号28个.
本项按841/858引擎逐字重建W4事件层(非seed路径):基础池=前日涨停R>=9.5%、t-2无涨停、
主板、信号日point-in-time非ST、价>=3、rp60<=0.50;落带=次日开盘比O[t]/Cf[t-1]∈[0.960,0.970];
信号收益=开盘买、持1日次日收盘卖(停牌/跌停收盘顺延至首个可卖日),事件层全量等权描述,
净收益=毛收益-往返成本(0.25/0.5/1%三列,主列0.5%).
对照:段内(入场日∈[2026-04-24,2026-07-29]含两端,与858段内28个一致) vs 全期基线
(入场2021-01-05..2026-11-27) vs 2026其余时段(2026入场且不在段内).零新参.
面板cache_full5_v2+bs_aligned_v2(止2026-12-08).
"""
import os, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np
BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for f in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    h = hashlib.sha256(open(f'{BASE}/{f}', 'rb').read()).hexdigest()
    print(f'MANIFEST863 {f} sha256={h}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'PANEL863 {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
rp60 = (Cf-L60)/(H60-L60)
didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
SEG0, SEG1 = '2026-04-24', '2026-07-29'
print(f'WINDOW863 entry {days[S+1]}..{days[E-1]} entry_days={E-S-1} seg={SEG0}..{SEG1} seg_trading_days_incl={didx[SEG1]-didx[SEG0]+1} (858 peak_to_trough_days=64为差值口径)')

def exit_day(en, i):
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

rows = []  # (entry_idx, date, sym, open_ratio, is_signal, gross_ret, exit_idx)
for t in range(S+1, E):
    base = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) \
        & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.50)
    for i in np.where(base)[0]:
        op = O[t, i]/Cf[t-1, i] if np.isfinite(O[t, i]) else np.nan
        sig = bool(np.isfinite(op) and 0.960 <= op <= 0.970)
        ret, x = np.nan, None
        if sig:
            x = exit_day(t, int(i))
            if x is not None:
                ret = C[x, i]/O[t, i]-1
        rows.append((t, days[t], syms[i], float(op), sig, float(ret), x))
nsig = sum(r[4] for r in rows); nsigday = len(set(r[0] for r in rows if r[4]))
print(f'FUNNEL863 base_pool={len(rows)} signals={nsig} signal_days={nsigday} (841/858载 base12993/247/186)')
assert len(rows) == 12993 and nsig == 247 and nsigday == 186

def group(name, sel, entry_days):
    base = [r for r in rows if sel(r)]; sig = [r for r in base if r[4]]
    ops = np.array([r[3] for r in base if np.isfinite(r[3])])
    rets = np.array([r[5] for r in sig if np.isfinite(r[5])])
    defer = sum(1 for r in sig if r[6] is not None and r[6] > r[0]+1)
    print(f'GROUP863 {name} entry_days={entry_days} base={len(base)} base_per_day={len(base)/entry_days:.4f} '
          f'base_finite_open={len(ops)} signals={len(sig)} signal_days={len(set(r[0] for r in sig))} '
          f'sig_per_day={len(sig)/entry_days:.4f} land_rate={len(sig)/len(ops):.4f} '
          f'open_med={np.median(ops):.4f} open_mean={np.mean(ops):.4f} '
          f'bucket_below0.960={np.mean(ops<0.960):.4f} bucket_band={np.mean((ops>=0.960)&(ops<=0.970)):.4f} '
          f'bucket_0.970_1.000={np.mean((ops>0.970)&(ops<=1.000)):.4f} bucket_above1.000={np.mean(ops>1.000):.4f} '
          f'sig_open_mean={np.mean([r[3] for r in sig]):.4f} sig_open_med={np.median([r[3] for r in sig]):.4f} defer_exit={defer}')
    for c in (0.0, 0.0025, 0.005, 0.01):
        net = rets - c
        print(f'RET863 {name} cost={c:.4f} n={len(net)} mean={net.mean():.6f} med={np.median(net):.6f} '
              f'win={np.mean(net>0):.4f} sd={net.std(ddof=1):.6f} min={net.min():.6f} max={net.max():.6f} sum={net.sum():.6f}')
    return sig

seg = lambda r: SEG0 <= r[1] <= SEG1
seg_days = didx[SEG1]-didx[SEG0]+1
d2026 = [t for t in range(S+1, E) if days[t].startswith('2026')]
group('SEG_20260424_20260729', seg, seg_days)
group('FULL_2021_2026', lambda r: True, E-S-1)
group('Y2026_REST', lambda r: r[1].startswith('2026') and not seg(r), len(d2026)-seg_days)
group('Y2026_ALL', lambda r: r[1].startswith('2026'), len(d2026))
group('PRE2026_2021_2025', lambda r: r[1] < '2026', (E-S-1)-len(d2026))
for y in range(2021, 2027):
    dy = [t for t in range(S+1, E) if days[t].startswith(str(y))]
    group(f'YEAR{y}', lambda r, y=y: r[1].startswith(str(y)), len(dy))
print('SEG_SIGNALS863 entry sym open_ratio gross_ret exit')
for r in rows:
    if seg(r) and r[4]:
        print(f'SIG863 {r[1]} {r[2]} op={r[3]:.4f} gross={r[5]:.6f} net0.5%={r[5]-0.005:.6f} exit={days[r[6]] if r[6] else "未核实"}')
print('ANCHOR863 seg_signals=28 (858载28) full_signals=247 full_event_gross_mean=0.012585 (841载+1.26%/中位+0.67%/胜率54.7%)')
print('TRIALS863 零新参零参数搜索;段定义冻结自858;只描述不立过滤')
print('NOTE863 paper only;事件层全量等权,非单票占仓seed路径;滑点未核实;退市最后崩跌段完整性未核实')
print('DONE863')
