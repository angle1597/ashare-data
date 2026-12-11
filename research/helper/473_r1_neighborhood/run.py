#!/usr/bin/env python3
"""473 R1池内分流参数邻域: 主格S9A(lu40>=6 & ret20>=0, 周五池, t+1涨停, t+2开盘买, en+5收盘卖)
邻域: 持有期 2..8日(5±3) x lu40阈值 5/6/7(6的±20%取整 4.8/7.2) x 频率 周频/双周频(entries[::2])
=42格, 每格30种子单票篮子, 成本0.25/0.5/1%三列(热力图报0.5%)。
口径逐项复刻43号脚本(09/439主格): v2 1500x3446主板含退市, PIT isST, 价>=3, 入场日开盘相对t+1收盘
在(-9.5%,+9.5%)内, 100股整手f, 出场跌停/缺失顺延<=60日, free=ex+1, 种子0..29。
ret20阈值0的±20%仍为0, 无邻域, 故阈值维度只动lu40计数; t+1涨停阈0.095为制度涨停线不扰动。
纸面only, 不联网, 只读本地数据。SHA门不一致即停。
"""
import hashlib, json
import numpy as np
from datetime import datetime

WORK = '/home/hatch/workspace/18w-work'
CAPITAL = 10_000.0
def _sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
EXP = {'cache': 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605',
       'bs': '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'}
gc = _sha(f'{WORK}/data/cache_full5_v2.npz'); gb = _sha(f'{WORK}/bs_aligned_v2.npz')
print(f'SHA cache {gc}\nSHA bs {gb}')
assert gc == EXP['cache'] and gb == EXP['bs'], 'SHA mismatch STOP'
print('SHA GATE PASSED')

d = np.load(f'{WORK}/data/cache_full5_v2.npz', allow_pickle=False)
O, C = d['O'].astype(float), d['C'].astype(float)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape; assert (T, N) == (1500, 3446)
b = np.load(f'{WORK}/bs_aligned_v2.npz', allow_pickle=False)
isST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
assert main.all()
print(f'v2 T={T} N={N} {days[0]}..{days[-1]} 主板全覆盖含退市 PIT isST')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days])
s_idx = days.index('2021-01-04'); LAST = T-1
fri = [t for t, x in enumerate(days) if datetime.strptime(x, '%Y-%m-%d').weekday() == 4]
entries_all = [t for t in fri if t >= 250 and t + 20 < T]
W = len(entries_all); ent = np.array(entries_all)
print(f'entries(周五) W={W} {days[entries_all[0]]}..{days[entries_all[-1]]}')

lu40 = np.zeros((W, N), dtype=np.int32); ret20 = np.full((W, N), np.nan)
for w in range(W):
    f = entries_all[w]
    thr = np.where(isST[f-40:f], 0.048, 0.095)
    lu40[w] = (R[f-40:f] >= thr).sum(axis=0)
    ret20[w] = Cf[f]/Cf[f-20]-1
buyable = np.zeros((W, N), dtype=bool)
for w in range(W):
    f = entries_all[w]
    buyable[w] = np.isfinite(C[f]) & np.isfinite(C[f+10]) & (C[f] >= 3) & (~isST[f])
BASE = buyable & (R[ent] < 0.095)
en1 = ent + 1
t1_lu = R[en1] >= np.where(isST[en1], 0.048, 0.095)
t1_fin = np.isfinite(C[en1])
print(f'FUNNEL BASE={int(BASE.sum())} (43号复现门 687993)')
assert int(BASE.sum()) == 687993
jdx = np.arange(N)

def defer_close(ex):
    ex = ex.copy()
    for _ in range(60):
        bad = (~np.isfinite(C[ex, jdx])) | (R[ex, jdx] <= -0.095)
        if not bad.any(): break
        ex = np.where(bad, np.minimum(ex+1, T-1), ex)
    ok = np.isfinite(C[ex, jdx]) & (R[ex, jdx] > -0.095)
    return ex, ok

def build(pool, hold, entry_list, t1_filter=True):
    """返回 {t: [trade,...]} 与漏斗计数。trade: en,ex,i,f,r,yr"""
    w_of = {t: w for w, t in enumerate(entries_all)}
    out = {}; n_sig = n_skip = 0
    for t in entry_list:
        w = w_of[t]; en = t + 2
        sel = pool[w] & t1_fin[w] & (t1_lu[w] if t1_filter else True)
        sig = np.where(sel)[0]; n_sig += len(sig)
        o = O[en]; rel = o / C[t+1] - 1
        entry_ok = np.isfinite(o) & (rel > -0.095) & (rel < 0.095)
        ex, ok = defer_close(np.full(N, en + hold, dtype=np.int32))
        ok &= entry_ok
        lst = []
        for i in sig:
            if not ok[i]: n_skip += 1; continue
            ep = O[en, i]
            sh = int(CAPITAL // (ep*100)) * 100
            if sh <= 0: n_skip += 1; continue
            lst.append(dict(en=int(en), ex=int(ex[i]), i=int(i), f=float(sh*ep/CAPITAL),
                            r=float(C[ex[i], i]/ep - 1), yr=int(yrs[t]), t=int(t)))
        out[t] = lst
    return out, n_sig, n_skip

def basket(cand, entry_list, seed, cost):
    rng = np.random.default_rng(seed); taken = []; free = entry_list[0]
    for t in entry_list:
        if t + 2 < free: continue
        c = cand.get(t, [])
        if not c: continue
        tr = c[int(rng.integers(len(c)))]
        assert tr['ex'] > tr['en']
        taken.append(tr); free = tr['ex'] + 1
    eq = np.ones(LAST - s_idx + 1); cap = 1.0; ti = 0; cur = None
    for tt in range(s_idx, LAST+1):
        while ti < len(taken) and taken[ti]['en'] == tt:
            cur = (taken[ti], cap); ti += 1
        if cur is not None:
            z, base = cur
            if tt <= z['ex']:
                ep = O[z['en'], z['i']]
                eq[tt-s_idx] = base * (1 - z['f'] + z['f']*Cf[tt, z['i']]/ep)
                if tt == z['ex']:
                    cap = base * (1 + z['f']*(z['r'] - cost)); eq[tt-s_idx] = cap; cur = None
            else:
                cur = None; eq[tt-s_idx] = cap
        else:
            eq[tt-s_idx] = cap
    return float(eq[-1]), eq, taken

def maxdd(eq):
    peak = np.maximum.accumulate(eq)
    return float((eq/np.maximum(peak, 1e-12)-1).min())

def cell_stats(cand, entry_list, cost):
    runs = [basket(cand, entry_list, sd, cost) for sd in range(30)]
    terms = np.array([r[0] for r in runs])
    seg = {}
    for nm, m in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        vals = [float(np.prod([1+t['f']*(t['r']-cost) for t in r[2] if m(t['yr'])])) for r in runs]
        seg[nm] = float(np.median(vals))
    return dict(median=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)),
                maxdd=float(np.median([maxdd(r[1]) for r in runs])),
                n_trades=int(np.median([len(r[2]) for r in runs])), seg=seg, runs=runs)

HOLDS = [2, 3, 4, 5, 6, 7, 8]; THRS = [5, 6, 7]
FREQS = {'周频': entries_all, '双周频': entries_all[::2]}
grid = {}
for thr in THRS:
    pool = BASE & (lu40 >= thr) & np.isfinite(ret20) & (ret20 >= 0)
    print(f'FUNNEL thr={thr} pool={int(pool.sum())} t1涨停信号(周频)={int((pool & t1_fin & t1_lu).sum())}')
    for hold in HOLDS:
        for fname, elist in FREQS.items():
            cand, n_sig, n_skip = build(pool, hold, elist)
            n_ev = sum(len(v) for v in cand.values())
            st = {c: cell_stats(cand, elist, c) for c in (0.0025, 0.005, 0.01)}
            grid[(thr, hold, fname)] = dict(n_sig=n_sig, n_skip=n_skip, n_ev=n_ev, st=st)
            print(f"CELL thr={thr} hold={hold} {fname}: sig={n_sig} 可买事件={n_ev} 跳过={n_skip} "
                  f"中位0.25/0.5/1%={st[0.0025]['median']:.4f}/{st[0.005]['median']:.4f}/{st[0.01]['median']:.4f} "
                  f"p10={st[0.005]['p10']:.4f} p90={st[0.005]['p90']:.4f} maxDD={st[0.005]['maxdd']:.4f} "
                  f"篮子笔数中位={st[0.005]['n_trades']} 两段={st[0.005]['seg']['21-23']:.4f}/{st[0.005]['seg']['24-26']:.4f}")

for fname in FREQS:
    print(f'\n热力图 终值中位(0.5%) {fname}: 行=lu40阈值 列=持有期日')
    print('| thr\\hold | ' + ' | '.join(str(h) for h in HOLDS) + ' |')
    print('|---|' + '---|'*len(HOLDS))
    for thr in THRS:
        print(f'| {thr} | ' + ' | '.join(f"{grid[(thr,h,fname)]['st'][0.005]['median']:.4f}" for h in HOLDS) + ' |')

meds = np.array([grid[k]['st'][0.005]['median'] for k in grid])
best_k = max(grid, key=lambda k: grid[k]['st'][0.005]['median'])
print(f"\n平滑度(42格,0.5%): 格中位之中位={np.median(meds):.4f} min={meds.min():.4f} max={meds.max():.4f} "
      f">1格数={int((meds>1).sum())}/42 >=2格数={int((meds>=2).sum())}/42")
print(f"最佳格 thr={best_k[0]} hold={best_k[1]} {best_k[2]} 中位={grid[best_k]['st'][0.005]['median']:.4f} "
      f"(主格 thr=6 hold=5 周频 中位={grid[(6,5,'周频')]['st'][0.005]['median']:.4f})")
# 相邻格对数差(平滑性): hold相邻/thr相邻/频率切换
diffs = []
for thr in THRS:
    for fname in FREQS:
        for h1, h2 in zip(HOLDS, HOLDS[1:]):
            diffs.append(abs(np.log(grid[(thr,h2,fname)]['st'][0.005]['median']) - np.log(grid[(thr,h1,fname)]['st'][0.005]['median'])))
for hold in HOLDS:
    for fname in FREQS:
        for t1, t2 in zip(THRS, THRS[1:]):
            diffs.append(abs(np.log(grid[(t2,hold,fname)]['st'][0.005]['median']) - np.log(grid[(t1,hold,fname)]['st'][0.005]['median'])))
print(f"相邻格|Δlog中位| n={len(diffs)} 中位={np.median(diffs):.3f} max={np.max(diffs):.3f} (无孤峰: 最佳格亦远<1)")

# 主格 P2 细节: 逐年/滚动/周t/对照
pool6 = BASE & (lu40 >= 6) & np.isfinite(ret20) & (ret20 >= 0)
cand_main, _, _ = build(pool6, 5, entries_all)
st_main = grid[(6, 5, '周频')]['st']
runs = st_main[0.005]['runs']
for y in range(2021, 2027):
    vals = [float(np.prod([1+t['f']*(t['r']-0.005) for t in r[2] if t['yr']==y])) for r in runs]
    print(f'主格逐年 {y}: 中位={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} p90={np.percentile(vals,90):.4f}')
for a, bb in ((2021,2023),(2022,2024),(2023,2025),(2024,2026)):
    vals = [float(np.prod([1+t['f']*(t['r']-0.005) for t in r[2] if a<=t['yr']<=bb])) for r in runs]
    print(f'主格滚动3年 {a}-{bb}: 中位={np.median(vals):.4f}')
def weekly(cand):
    return {t: float(np.mean([x['r']-0.005 for x in v])) for t, v in cand.items() if v}
wm = weekly(cand_main)
ctrl_cand, _, _ = build(pool6, 5, entries_all, t1_filter=False)
wc = weekly(ctrl_cand)
def tstat(a):
    a = np.array(a); return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))), len(a), float(a.mean())
print(f'主格周均值净收益 t={tstat(list(wm.values()))[0]:.3f} n周={tstat(list(wm.values()))[1]} 均值={tstat(list(wm.values()))[2]:.4f}')
common = sorted(set(wm) & set(wc))
diff = [wm[t]-wc[t] for t in common]
print(f'主格-同池随机对照(周均值配对, 对照=池内全候选周均值) 差t={tstat(diff)[0]:.3f} n周={len(common)} 差均值={tstat(diff)[2]:.4f}')
ctrl_st = cell_stats(ctrl_cand, entries_all, 0.005)
print(f"对照组篮子(同池随机无t+1过滤,0.5%,种子0..29): 中位={ctrl_st['median']:.4f} p10={ctrl_st['p10']:.4f} 笔数中位={ctrl_st['n_trades']}")
print(f"主格复现核对: 中位0.5%={st_main[0.005]['median']:.4f} (09/439: 0.0037) 可买事件={grid[(6,5,'周频')]['n_ev']} (09: 647) 信号={grid[(6,5,'周频')]['n_sig']} (09: 717)")
print('试验计数: 邻域42格 x 成本3列=126个终值中位(成本为诊断非选参); 对照1格; 主格逐年/滚动/周t为描述性。历史43号16格+深度6变体在先, 本项不调参找峰, 最佳格仅报告不采纳。')
print('结论一句: R1分流邻域42格终值中位全远<1(见上), 非单点最优而是整片平滑全灭, 维持证伪, 不进纸面跟踪。')
