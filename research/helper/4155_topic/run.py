#!/usr/bin/env python3
"""4155 随机对照: 62规则同日随机抽样1000次终值分布及分位.
机制: 62终值2.7307若只是同日合格池普涨/槽位复利的产物, 同日同槽位随机选股应能达到相近终值;
若62终值落在随机分布极右尾, 冷门三过滤选股本身有增量(仍不等于可交易/样本外成立).
行业映射: 本地未找到申万/行业映射文件(未核实), 故按任务降级为同日随机(同日elig62合格池),
行业中性未核实, 不编行业.
口径逐字沿4136的62冻结引擎: 冷门三过滤mask, 信号t-1入场t收盘持10日T+1, 8槽,
爆发日候选>20不进槽, 窗口2021-01-04..2026-11-30, 先复现30种子中位2.7307 assert.
随机对照: 同入场日集合(cand_v非空日)、同8槽同持10日同离场顺延同成本,
唯一差别=选股从同日elig62&traded&~封涨停池均匀随机(排除已持仓), 而非mask候选.
1000次固定种子4155000..4155999; 成本0.25/0.5/1%同种子重跑(选股序列同, 仅成本不同).
试验计数: 1个预定随机对照配置, 无阈值扫描; formal_pass=0写死(对照审计非新候选).
数据: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz
复跑: cd 4155_topic && python3 run.py > output.txt
"""
import math
from pathlib import Path
import numpy as np
W = Path.home() / "workspace"
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float); T, N = C.shape
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=1 (one prespecified same-day random control x1000; industry mapping not found locally, unverified)")
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
nhist = np.cumsum(traded, 0)
P = np.cumprod(1 + Rc, axis=0)

def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
import warnings
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
elig62 = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig62[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o + 0.5) / len(ii)
    return P_
mask = elig62 & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL62 window {days[s]}..{days[e]} days={e-s+1}")
cand_v = {}
for t in range(s, e):
    if int(mask[t-1].sum()) > 20: continue
    ii = np.where(mask[t-1] & traded[t] & elig62[t] & ~luS[t])[0]
    if len(ii): cand_v[t] = ii
pool_v = {t: np.where(traded[t] & elig62[t] & ~luS[t])[0] for t in cand_v}
print(f"FUNNEL entry_days={len(cand_v)} cand_instances={sum(len(v) for v in cand_v.values())} pool_size_median={np.median([len(v) for v in pool_v.values()]):.0f} pool_size_min={min(len(v) for v in pool_v.values())}")

def run(seed, cost, random_pool):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); trades = 0
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                cap[j] *= (1 + P[t, i]/P[ent[j], i] - 1 - cost); hold[j] = -1; trades += 1
        if t < e and t in cand_v:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            src = pool_v[t] if random_pool else cand_v[t]
            if free:
                if random_pool:
                    pick = []
                    while len(pick) < len(free):
                        c = int(src[rng.integers(len(src))])
                        if c not in held and c not in pick: pick.append(c)
                else:
                    cl = [i for i in src if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * P[t, hold[j]] / P[ent[j], hold[j]]
        eq[t-s] = v.sum()
    return eq, trades

# 62复现
terms62, eqs62 = [], []
for sd in range(30):
    eq, tr = run(sd, 0.005, False); terms62.append(eq[-1]); eqs62.append(eq)
terms62 = np.array(terms62)
print(f"REPLICA62 median_term={np.median(terms62):.4f} p10={np.percentile(terms62,10):.4f} p90={np.percentile(terms62,90):.4f} target=2.7307")
assert abs(np.median(terms62) - 2.7307) < 0.00005, "62 replica failed, stop"
print("REPLICA_OK 62=2.7307")
mid = max(i for i in range(s, e+1) if days[i] <= '2023-12-31') - s
def seg(eq): return eq[mid]/eq[0], eq[-1]/eq[mid]
def mdd(eq):
    peak = np.maximum.accumulate(eq); return float(np.min(eq/peak - 1))
seg62 = np.array([seg(eq) for eq in eqs62])
print(f"SEG62 2021-23_median={np.median(seg62[:,0]):.4f} 2024-26_median={np.median(seg62[:,1]):.4f} mdd_median={np.median([mdd(eq) for eq in eqs62]):.4f}")

for cost in (0.0025, 0.005, 0.01):
    terms, segs, mdds, ntr = [], [], [], []
    for i in range(1000):
        eq, tr = run(4155000 + i, cost, True)
        terms.append(eq[-1]); segs.append(seg(eq)); ntr.append(tr)
        if cost == 0.005: mdds.append(mdd(eq))
    terms = np.array(terms); segs = np.array(segs)
    if cost == 0.005:
        med62 = float(np.median(terms62))
        print(f"RAND1000 cost=0.005 n=1000 seeds=4155000..4155999 term_mean={terms.mean():.4f} term_med={np.median(terms):.4f} "
              f"p1={np.percentile(terms,1):.4f} p5={np.percentile(terms,5):.4f} p10={np.percentile(terms,10):.4f} p25={np.percentile(terms,25):.4f} "
              f"p75={np.percentile(terms,75):.4f} p90={np.percentile(terms,90):.4f} p95={np.percentile(terms,95):.4f} p99={np.percentile(terms,99):.4f} "
              f"max={terms.max():.4f} share_gt1={(terms>1).mean():.4f} share_ge_62med={(terms>=med62).mean():.4f} "
              f"pct_rank_62med={(terms<med62).mean():.4f} trades_median={np.median(ntr):.0f}")
        print(f"RAND1000 seg2021-23_med={np.median(segs[:,0]):.4f} seg2024-26_med={np.median(segs[:,1]):.4f} mdd_median={np.median(mdds):.4f} "
              f"increment_62med_minus_randmed={med62-np.median(terms):.4f} ratio={med62/np.median(terms):.4f}")
        # 62的30种子各自在随机分布中的分位
        ranks = [(terms < x).mean() for x in terms62]
        print(f"RANK62seeds min={min(ranks):.4f} median={np.median(ranks):.4f} max={max(ranks):.4f}")
    else:
        t62c = np.median([run(sd, cost, False)[0][-1] for sd in range(30)])
        print(f"COST cost={cost} rand1000_med={np.median(terms):.4f} rand_p10={np.percentile(terms,10):.4f} rand_p90={np.percentile(terms,90):.4f} "
              f"62_30seed_med={t62c:.4f} share_rand_ge_62med={(terms>=t62c).mean():.4f}")
print("formal_pass=0 (same-day random-control audit only; industry-neutral unverified, no threshold scan, not a new candidate, downgrade observation)")
