#!/usr/bin/env python3
"""4153 62候选涨停买不进比例逐年统计: 只描述可执行性, formal_pass=0.
口径(4136/4103冻结引擎逐字): 冷门三过滤mask(20日涨幅分位>0.6+20日均成交额分位<=0.2+
相对60日高回撤分位<=0.2), elig62含主板/上市>=120日/PIT非ST/价>=3/bad60=0;
信号日t-1, 入场日t(窗口2021-01-04..2026-11-30内t=s..e-1), 持10日(本项只看入场日).
封涨停买不进 luS[t]=traded & 日涨幅>=9.5% & 收盘>=最高*0.999 (4136同定义, 近似封板).
两层分母并报: (A)原始候选 mask[t-1] 全量(与3036的187/8423对账);
(B)爆发门(候选>20不进槽)后且入场日traded&elig62者(真正会尝试买入的池, 买得进=6258对4136).
逐年按入场日年份. 试验计数=1个描述配置, 无阈值扫描. 只读本地面板, 不下单.
数据: ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz
复跑: cd 4153_topic && python3 run.py > output.txt
"""
import warnings
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
W = Path.home() / "workspace"
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float); T, N = C.shape
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=1 descriptive_only")
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
nhist = np.cumsum(traded, 0)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
elig62 = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig62[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask = elig62 & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"WINDOW entry {days[s]}..{days[e-1]} entry_days={e-s} signal=entry-1")

yr = defaultdict(Counter); weeks = set(); burst_days = 0; cand_days = 0
for t in range(s, e):
    ii = np.where(mask[t-1])[0]; y = days[t][:4]
    if len(ii): cand_days += 1
    weeks.add(days[t][:4] + "-" + str(np.datetime64(days[t]).astype('datetime64[W]')))
    yr[y]['raw'] += len(ii); yr[y]['raw_sealed'] += int(luS[t, ii].sum()) if len(ii) else 0
    if len(ii) > 20:
        burst_days += 1; yr[y]['burst_cand'] += len(ii); yr[y]['burst_sealed'] += int(luS[t, ii].sum())
    else:
        jj = [j for j in ii if traded[t, j] and elig62[t, j]]
        yr[y]['pool'] += len(jj); yr[y]['pool_sealed'] += int(sum(luS[t, j] for j in jj))
        yr[y]['buyable'] += int(sum(1 for j in jj if not luS[t, j]))
tot = Counter()
for y in sorted(yr):
    c = yr[y]; tot.update(c)
    print(f"YEAR {y} raw={c['raw']} raw_sealed={c['raw_sealed']} raw_rate={c['raw_sealed']/c['raw']:.4f} "
          f"pool_postburst_elig={c['pool']} pool_sealed={c['pool_sealed']} pool_rate={c['pool_sealed']/c['pool']:.4f} "
          f"buyable={c['buyable']} burst_cand={c['burst_cand']} burst_sealed={c['burst_sealed']}")
print(f"TOTAL raw={tot['raw']} raw_sealed={tot['raw_sealed']} raw_rate={tot['raw_sealed']/tot['raw']:.4f} "
      f"pool={tot['pool']} pool_sealed={tot['pool_sealed']} pool_rate={tot['pool_sealed']/tot['pool']:.4f} buyable={tot['buyable']} "
      f"burst_days={burst_days} burst_cand={tot['burst_cand']} burst_sealed={tot['burst_sealed']} cand_days={cand_days} entry_weeks={len(weeks)}")
for label, ys in [('2021-23', ['2021','2022','2023']), ('2024-26', ['2024','2025','2026'])]:
    c = Counter()
    for y in ys: c.update(yr[y])
    print(f"SEG {label} raw={c['raw']} raw_sealed={c['raw_sealed']} raw_rate={c['raw_sealed']/c['raw']:.4f} "
          f"pool={c['pool']} pool_sealed={c['pool_sealed']} pool_rate={c['pool_sealed']/c['pool']:.4f} buyable={c['buyable']}")
print(f"RECONCILE 3036_ref=187/8423={187/8423:.4f} local_raw={tot['raw_sealed']}/{tot['raw']} match={int(tot['raw_sealed']==187 and tot['raw']==8423)} buyable_ref4136=6258 match={int(tot['buyable']==6258)}")
print("formal_pass=0 (executability descriptive audit only; sealed-limitup approx luS, no threshold scan, no buy signal)")
