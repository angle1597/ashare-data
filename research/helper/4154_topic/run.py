#!/usr/bin/env python3
"""4154 62候选T+1后次日开盘滑点0.25/0.5/1%三档对比: 只描述, formal_pass=0.
口径(4136/4103冻结引擎逐字): 冷门三过滤mask, elig62, 信号日t-1, 爆发日候选>20不进槽,
候选池cand_v=mask[t-1]&traded[t]&elig62[t]&~luS[t], 8槽, 持10日, 封跌停/停牌顺延, 30种子0-29,
窗口2021-01-04..2026-11-30, 往返成本0.5%固定.
对照基线: 入场t收盘(复现中位终值2.7307 assert).
本项变体: 入场改t(信号次日)开盘价, 买入滑点slip in {0,0.25%,0.5%,1%}以入场价*(1+slip)计,
离场仍t+10收盘(顺延同基线), 即只换入场时点+滑点, 选股/槽位/种子不变(各档入场表相同).
开盘复权代理: entry_P=P[t]*O[t]/Cf[t] (P为收盘收益累乘粗复权价; O缺失用Cf).
注: 候选池沿用收盘封涨停剔除; 开盘即涨停(开盘涨幅>=9.5%)者在池内计数单列, 真实排队成交未核实.
试验计数=1个预定三档敏感性配置, 无阈值扫描/选优. 只读本地面板, 不下单.
数据: ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz
复跑: cd 4154_topic && python3 run.py > output.txt
"""
import warnings
from collections import defaultdict
from pathlib import Path
import numpy as np
W = Path.home() / "workspace"
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float); T, N = C.shape
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=1 prespecified_slip_tiers")
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
nhist = np.cumsum(traded, 0); P = np.cumprod(1+Rc, axis=0)
Of = np.where(np.isfinite(O) & (O > 0), O, Cf)
Popen = P * Of / Cf
open_gap = np.zeros_like(C); open_gap[1:] = Of[1:]/Cf[:-1]-1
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
cand_v = {}
for t in range(s, e):
    if int(mask[t-1].sum()) > 20: continue
    ii = np.where(mask[t-1] & traded[t] & elig62[t] & ~luS[t])[0]
    if len(ii): cand_v[t] = ii
n_cand = sum(len(v) for v in cand_v.values())
n_open_lu = sum(int((open_gap[t, ii] >= 0.095).sum()) for t, ii in cand_v.items())
print(f"WINDOW {days[s]}..{days[e]} cand_buyable={n_cand} cand_days={len(cand_v)} open_gap_ge9.5pct_in_pool={n_open_lu} share={n_open_lu/n_cand:.4f}")

def run62(seed, entry_mode, slip=0.0, cost=0.005):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    entP = np.ones(K); eq = np.zeros(e-s+1); entries = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                r = P[t, i]/entP[j]-1; cap[j] *= (1+r-cost); hold[j] = -1
        if t < e and t in cand_v:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cand_v[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
                    entP[j] = (P[t, i] if entry_mode == 'close' else Popen[t, i]*(1+slip))
                    entries.append((t, int(i)))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/entP[j]
        eq[t-s] = v.sum()
    return eq, entries

def maxdd(eq):
    peak = np.maximum.accumulate(eq); return float(np.min(eq/peak-1))
def trade_net(entry_t, j, entry_mode, slip):
    if entry_t+10 > e: return None
    xi = entry_t+10
    while xi < e and not (traded[xi, j] and not dnS[xi, j]): xi += 1
    ep = P[entry_t, j] if entry_mode == 'close' else Popen[entry_t, j]*(1+slip)
    return P[xi, j]/ep-1-0.005
def weekly_t(pairs):
    wk = defaultdict(list)
    for t, r in pairs: wk[str(np.datetime64(days[t]).astype('datetime64[W]'))].append(r)
    m = np.array([np.mean(v) for v in wk.values()])
    return len(m), float(m.mean()), float(m.mean()/(m.std(ddof=1)/np.sqrt(len(m)))) if len(m) > 1 and m.std(ddof=1) > 0 else float('nan')

for label, mode, slip in [('BASE_close', 'close', 0.0), ('OPEN_slip0', 'open', 0.0),
                          ('OPEN_slip0.25pct', 'open', 0.0025), ('OPEN_slip0.5pct', 'open', 0.005),
                          ('OPEN_slip1pct', 'open', 0.01)]:
    terms, dds, pooled = [], [], []
    for sd in range(30):
        eq, entries = run62(sd, mode, slip); terms.append(eq[-1]); dds.append(maxdd(eq))
        pooled += entries
    terms = np.array(terms); dds = np.array(dds)
    pairs = [(t, trade_net(t, j, mode, slip)) for t, j in pooled]
    closed = [(t, r) for t, r in pairs if r is not None]; unclosed = len(pairs)-len(closed)
    x = np.array([r for _, r in closed]); nw, wm, wt = weekly_t(closed)
    print(f"TIER {label} term_med={np.median(terms):.4f} term_p10={np.percentile(terms,10):.4f} term_p90={np.percentile(terms,90):.4f} "
          f"dd_med={np.median(dds):.4f} entries_per_seed_med={len(pooled)/30:.0f} pooled_closed={len(closed)} unclosed={unclosed} "
          f"trade_mean={x.mean():.4f} trade_med={np.median(x):.4f} trade_p10={np.percentile(x,10):.4f} trade_p90={np.percentile(x,90):.4f} "
          f"win={(x>0).mean():.4f} weeks={nw} weekly_mean={wm:.4f} weekly_t={wt:.3f}")
    for seg, ys in [('2021-23', ('2021','2022','2023')), ('2024-26', ('2024','2025','2026'))]:
        xs = np.array([r for t, r in closed if days[t][:4] in ys])
        print(f"  SEG {label} {seg} n={len(xs)} mean={xs.mean():.4f} med={np.median(xs):.4f} win={(xs>0).mean():.4f}")
    yr = {}
    for y in ['2021','2022','2023','2024','2025','2026']:
        xs = np.array([r for t, r in closed if days[t][:4] == y])
        yr[y] = f"n={len(xs)},mean={xs.mean():.4f}" if len(xs) else "n=0"
    print(f"  YEAR {label} " + " ".join(f"{y}:{yr[y]}" for y in yr))
    if label == 'BASE_close':
        assert abs(np.median(terms)-2.7307) < 0.00005, "62 replica failed, stop"
        print("REPLICA_OK 62_close_median=2.7307")
print("formal_pass=0 (entry-timing/slippage sensitivity only; real queue fill at open unverified, no threshold scan, downgrade observation)")
