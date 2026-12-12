#!/usr/bin/env python3
"""852 R2事件随机对照: 同事件样本随机日期1000次命中率分布.
样本与851完全一致(ctrl_change+earn_up, 各自及合并; 事件日0=signal_date, 同过滤).
命中定义(事先写死): CAR[0,20]>0 的事件占比; CAR=对主板等权的算术累计超额(同851).
随机对照: 每事件保留同一只股票, 事件日从该股全部合格日(t-21>=0,t+20<T,t非ST,
C[t-1]>=3有限,端点C[t-21]/C[t+20]有限)中均匀抽取(可抽中真实日,不排除),
1000次整样本重抽, seed=20261212固定. 报告真实命中率在随机分布中的分位数
(随机命中率<=真实值的比例)及随机分布均值/分位; 附带CAR[0,20]均值的同口径对照(描述).
零新参、不扫阈值.
"""
import glob, hashlib, os
import numpy as np, pandas as pd

WORK = os.environ.get('W4_WORK', '/home/hatch/workspace/18w-work')
DATA = os.environ.get('W4_DATA_DIR', WORK + '/data')
ANN = os.environ.get('ANN_DIR', '/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann')
REPS, SEED = 1000, 20261212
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
print(f'panel {days[0]}..{days[-1]} T={T} N={N} reps={REPS} seed={SEED}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
elig = np.zeros((T, N), bool); elig[1:] = np.isfinite(C[:-1]) & (C[:-1] >= 3) & (~isST[:-1]) & np.isfinite(C[1:])
ew = np.array([R[t][elig[t]].mean() if elig[t].any() else 0.0 for t in range(T)])
s_idx, e_idx = days.index('2021-01-04'), days.index('2026-11-30')
print(f'EW_BENCH gross {days[s_idx]}..{days[e_idx]} terminal={np.prod(1+ew[s_idx:e_idx+1]):.4f} days={e_idx-s_idx+1} (own caliber, not K2-verified)')
AR = R - ew[:, None]
cumAR = np.vstack([np.zeros((1, N)), np.cumsum(AR, axis=0)])

fs = sorted(glob.glob(f'{ANN}/classified/ann_classified_20??.csv'))
cl = pd.concat([pd.read_csv(f, dtype={'code': str}) for f in fs], ignore_index=True)
print(f'ann rows={len(cl)} files={len(fs)} signal {cl.signal_date.min()}..{cl.signal_date.max()}')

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

# per-stock eligible random dates (same filters as real events)
ok = np.zeros((T, N), bool)
ok[21:T-20] = (~isST[21:T-20]) & np.isfinite(C[20:T-21]) & (C[20:T-21] >= 3) \
    & np.isfinite(C[0:T-41]) & np.isfinite(C[41:T])
elig_days = {i: np.where(ok[:, i])[0] for i in range(N)}
lens = np.array([len(v) for v in elig_days.values()])
print(f'eligible random days per stock: min={lens.min()} med={int(np.median(lens))} max={lens.max()} stocks_with_zero={int((lens==0).sum())}')

def car020(tarr, iarr):
    return cumAR[tarr + 21, iarr] - cumAR[tarr, iarr]

def run(tag, recs):
    t = np.array([r[0] for r in recs]); i = np.array([r[1] for r in recs])
    yrs = np.array([int(r[2][:4]) for r in recs])
    real = car020(t, i); real_hit = float((real > 0).mean()); real_mean = float(real.mean())
    # random draws: group events by stock for vectorized choice
    rng = np.random.default_rng(SEED)
    hit = np.empty(REPS); mean = np.empty(REPS)
    by_stock = {}
    for j, ii in enumerate(i): by_stock.setdefault(int(ii), []).append(j)
    draws = np.empty((REPS, len(recs)), dtype=np.int32)
    for ii, js in by_stock.items():
        pool = elig_days[ii]
        draws[:, js] = pool[rng.integers(0, len(pool), size=(REPS, len(js)))]
    for rep in range(REPS):
        v = car020(draws[rep].astype(int), i)
        hit[rep] = (v > 0).mean(); mean[rep] = v.mean()
    print(f'\n== {tag} n={len(recs)} signal {min(r[2] for r in recs)}..{max(r[2] for r in recs)}')
    print(f'{tag} REAL hit_CAR020={real_hit:.4f} mean_CAR020={real_mean:.4f} med={np.median(real):.4f} '
          f'p10={np.percentile(real,10):.4f} p90={np.percentile(real,90):.4f}')
    for nm, dist, rv in (('hit', hit, real_hit), ('meanCAR', mean, real_mean)):
        print(f'{tag} RAND {nm}: mean={dist.mean():.4f} sd={dist.std(ddof=1):.4f} '
              f'p5={np.percentile(dist,5):.4f} p25={np.percentile(dist,25):.4f} p50={np.percentile(dist,50):.4f} '
              f'p75={np.percentile(dist,75):.4f} p95={np.percentile(dist,95):.4f} '
              f'min={dist.min():.4f} max={dist.max():.4f} real_pctile={(dist<=rv).mean():.4f} '
              f'z={(rv-dist.mean())/dist.std(ddof=1):.2f}')
    for cost in (0.0025, 0.005, 0.01):
        print(f'{tag} REAL CAR[1,20]-cost{cost:.4f} mean={float((cumAR[t+21,i]-cumAR[t+1,i]).mean())-cost:.4f} '
              f'hit={float(((cumAR[t+21,i]-cumAR[t+1,i])-cost>0).mean()):.4f}')
    for lab, m in (('2021-23', yrs <= 2023), ('2024-26', yrs >= 2024)):
        print(f'{tag} {lab} n={int(m.sum())} real_hit={float((real[m]>0).mean()):.4f} real_meanCAR={float(real[m].mean()):.4f}')
    for y in range(2021, 2027):
        m = yrs == y
        if m.sum(): print(f'{tag} year={y} n={int(m.sum())} real_hit={float((real[m]>0).mean()):.4f} real_meanCAR={float(real[m].mean()):.4f}')
    weeks = pd.to_datetime([r[2] for r in recs]).strftime('%G-W%V')
    wk = pd.Series(real).groupby(weeks).mean()
    wt = float(wk.mean() / (wk.std(ddof=1) / np.sqrt(len(wk))))
    print(f'{tag} CAR[0,20] weekly n={len(wk)} wmean={wk.mean():.4f} t={wt:.2f} (overlap, t overstated)')
    return recs

samples = {}
for cat in ('ctrl_change', 'earn_up'):
    fun, recs = build(cat); samples[cat] = recs
    print(f'FUNNEL {cat} {fun}')
run('ctrl_change', samples['ctrl_change'])
run('earn_up', samples['earn_up'])
run('combined', samples['ctrl_change'] + samples['earn_up'])
print('\nTRIALS: 3 samples x 1000 random reps, 1 frozen hit definition CAR[0,20]>0, seed 20261212, no parameter/threshold search')
print('DONE 852')
