#!/usr/bin/env python3
"""851 R2公告窄口: 事件窗口前后20日累计超额(CAR), 按公告类型分(表内全部6类).
事件日0 = signal_date(公告后首个可交易日, 第4项分类表口径, 全时段bucket合并);
同类同股同signal_date去重(留最早disclose_ts, 同103). 超额AR = 个股日收益 - 主板等权日收益
(等权: 前日非ST且价>=3、当日收盘有限, 同850/103自算口径, 毛收益).
CAR[a,b] = sum AR[a..b] (算术累计, 非复利). 个股收益用前向填充收盘(停牌日记0, 披露).
过滤: 在v2宇宙内、t0非ST、C[t0-1]>=3有限、窗口端点C[t0-21]/C[t0+20]有限、t0-21>=0且t0+20<T.
零新参、不扫阈值; 描述性事件研究, 非可交易组合(成本列仅对CAR[1,20]作假设性扣减标注).
"""
import glob, hashlib, os
import numpy as np, pandas as pd

WORK = os.environ.get('W4_WORK', '/home/hatch/workspace/18w-work')
DATA = os.environ.get('W4_DATA_DIR', WORK + '/data')
ANN = os.environ.get('ANN_DIR', '/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann')
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{WORK}/bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA GATE PASSED cache_full5_v2 + bs_aligned_v2')
d = np.load(f'{DATA}/cache_full5_v2.npz'); C = d['C'].astype(float)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape; assert (T, N) == (1500, 3446)
b = np.load(f'{WORK}/bs_aligned_v2.npz'); isST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
di = {x: i for i, x in enumerate(days)}; ci = {s[-6:]: i for i, s in enumerate(syms)}
print(f'panel {days[0]}..{days[-1]} T={T} N={N}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
elig = np.zeros((T, N), bool); elig[1:] = np.isfinite(C[:-1]) & (C[:-1] >= 3) & (~isST[:-1]) & np.isfinite(C[1:])
ew = np.array([R[t][elig[t]].mean() if elig[t].any() else 0.0 for t in range(T)])
s_idx, e_idx = days.index('2021-01-04'), days.index('2026-11-30')
print(f'EW_BENCH gross {days[s_idx]}..{days[e_idx]} terminal={np.prod(1+ew[s_idx:e_idx+1]):.4f} days={e_idx-s_idx+1} (own caliber, not K2-verified)')
AR = R - ew[:, None]
cumAR = np.vstack([np.zeros((1, N)), np.cumsum(AR, axis=0)])  # cumAR[t+1]-cumAR[a] = sum AR[a..t]

fs = sorted(glob.glob(f'{ANN}/classified/ann_classified_20??.csv'))
cl = pd.concat([pd.read_csv(f, dtype={'code': str}) for f in fs], ignore_index=True)
print(f'ann rows={len(cl)} files={len(fs)} signal {cl.signal_date.min()}..{cl.signal_date.max()}')
print('ann categories', cl.groupby(['category', 'category_cn']).size().to_dict())

def build(cat):
    e0 = cl[cl.category == cat].copy()
    e0['code6'] = e0.code.astype(str).str.zfill(6)
    e = e0.sort_values('disclose_ts').drop_duplicates(['code6', 'signal_date'], keep='first')
    fun = dict(rows=len(e0), dedup=len(e), not_in=0, window=0, st=0, prev=0, endpoint=0, kept=0)
    recs = []
    for r in e.itertuples():
        sd = str(r.signal_date)[:10]
        if sd not in di or r.code6 not in ci: fun['not_in'] += 1; continue
        t, i = di[sd], ci[r.code6]
        if t - 21 < 0 or t + 20 >= T: fun['window'] += 1; continue
        if isST[t, i]: fun['st'] += 1; continue
        if not np.isfinite(C[t-1, i]) or C[t-1, i] < 3: fun['prev'] += 1; continue
        if not (np.isfinite(C[t-21, i]) and np.isfinite(C[t+20, i])): fun['endpoint'] += 1; continue
        fun['kept'] += 1
        recs.append((t, i, sd))
    return fun, recs

def car(recs, a, bb):
    t = np.array([r[0] for r in recs]); i = np.array([r[1] for r in recs])
    return cumAR[t + bb + 1, i] - cumAR[t + a, i]

def tstat(a):
    a = np.asarray(a, float); a = a[np.isfinite(a)]
    if len(a) < 2 or a.std(ddof=1) == 0: return len(a), float('nan'), float('nan')
    return len(a), float(a.mean()), float(a.mean() / (a.std(ddof=1) / np.sqrt(len(a))))

CATS = [('ctrl_change', '控股权变更'), ('earn_up', '业绩预增'), ('restructure', '资产重组'),
        ('contract', '重大合同'), ('buyback', '回购方案'), ('increase', '增持计划')]
SEGS = [(-20, -1), (0, 0), (1, 5), (1, 20), (0, 20), (-20, 20)]
allrecs = {}
for cat, cn in CATS:
    fun, recs = build(cat); allrecs[cat] = recs
    yrs = np.array([int(r[2][:4]) for r in recs])
    weeks = pd.to_datetime([r[2] for r in recs]).strftime('%G-W%V')
    print(f'\n== {cat} {cn} funnel {fun} signal_range {recs[0][2] if recs else "-"}..{max(r[2] for r in recs) if recs else "-"}')
    for a, bb in SEGS:
        v = car(recs, a, bb); n, m, t = tstat(v)
        print(f'{cat} CAR[{a},{bb}] n={n} mean={m:.4f} med={np.median(v):.4f} win={(v>0).mean():.4f} '
              f'p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} event_t={t:.2f}')
    v120 = car(recs, 1, 20)
    for cost in (0.0025, 0.005, 0.01):
        print(f'{cat} CAR[1,20]-cost{cost:.4f} mean={v120.mean()-cost:.4f} win={(v120-cost>0).mean():.4f}')
    v020 = car(recs, 0, 20)
    wk = pd.Series(v020).groupby(weeks).mean()
    nw, wm, wt = tstat(wk.values)
    print(f'{cat} CAR[0,20] weekly n={nw} wmean={wm:.4f} t={wt:.2f} (overlap, t overstated)')
    for lab, m in (('2021-23', yrs <= 2023), ('2024-26', yrs >= 2024)):
        n, mm, t = tstat(v020[m])
        wkm = pd.Series(v020[m]).groupby(weeks[m]).mean(); n2, wm2, wt2 = tstat(wkm.values)
        print(f'{cat} {lab} CAR[0,20] n={n} mean={mm:.4f} med={np.median(v020[m]):.4f} win={(v020[m]>0).mean():.4f} '
              f'event_t={t:.2f} weekly n={n2} wmean={wm2:.4f} t={wt2:.2f}')
    for y in range(2021, 2027):
        m = yrs == y
        if m.sum() == 0: continue
        n, mm, t = tstat(v020[m])
        print(f'{cat} year={y} CAR[0,20] n={n} mean={mm:.4f} med={np.median(v020[m]):.4f} win={(v020[m]>0).mean():.4f} event_t={t:.2f}')
    # CAR curve: mean AR per rel day + cumulative from -20
    tarr = np.array([r[0] for r in recs]); iarr = np.array([r[1] for r in recs])
    print(f'{cat} CURVE rel meanAR cumCAR_from-20')
    cum = 0.0
    for k in range(-20, 21):
        mar = float(AR[tarr + k, iarr].mean()); cum += mar
        print(f'{cat} rel={k:+d} meanAR={mar:.4f} cum={cum:.4f}')
print('\nTRIALS: 6 categories x 6 CAR segments + curve 41 rel days, 1 frozen event definition, no parameter/threshold search')
print('DONE 851')
