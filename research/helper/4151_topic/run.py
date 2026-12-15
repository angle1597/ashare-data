#!/usr/bin/env python3
"""4151 62候选容量测算: 按日成交额5%上限估算可承载资金. paper only, formal_pass=0.
62冻结引擎沿4136/4103逐字(冷门三过滤,信号t-1,入场t收盘,持10日,8槽,爆发日候选>20不进槽,
30种子0-29,窗口2021-01-04..2026-11-30),先复现中位终值2.7307 assert.
成交额口径: 引擎内 AMT=Cf*V 仅作分位排序(V为手,Cf为价,量级约真实成交额1/100,不可作金额);
容量金额一律用 bs_aligned_v2.npz 的 amt(元,BaoStock成交额). 未核实: amt与交易所逐笔成交额一致性.
容量定义(写死): 单槽仓位 <= 当日成交额5%; 8槽等权 => 总资金 X 满足 X/8 <= 0.05*amt,
即 X <= 0.4*amt. 对唯一交易(入场日,股)分布报 amt 分位对应的 X(p10=90%入场可容纳,余类推),
三口径: 入场日amt / 信号日20日均amt(bs amt) / min(入场日,离场日)amt.
另报给定总资金(1万/10万/100万/1000万)下单槽超5%上限的入场占比. 不扫阈值选优,5%为任务预定.
复跑: python3 run.py > output.txt (只读 ~/workspace/18w-work 本地面板)
"""
import pathlib
import numpy as np
from collections import Counter
W = pathlib.Path.home() / "workspace"
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float); AMT_YUAN = bs['amt'].astype(float); T, N = C.shape
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=1 (prespecified 5% capacity audit; no threshold scan)")
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
nhist = np.cumsum(traded, 0); P = np.cumprod(1+Rc, axis=0)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
amt20_yuan = rsum(np.where(traded & np.isfinite(AMT_YUAN), AMT_YUAN, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
import warnings
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); Pp[t, ii] = (o+0.5)/len(ii)
    return Pp
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL62 window {days[s]}..{days[e]} days={e-s+1}")
cand_v = {}
for t in range(s, e):
    if int(mask[t-1].sum()) > 20: continue
    ii = np.where(mask[t-1] & traded[t] & elig[t] & ~luS[t])[0]
    if len(ii): cand_v[t] = ii
cand_inst = [(t, int(j)) for t in sorted(cand_v) for j in cand_v[t]]
print(f"FUNNEL62 candidate_instances_post_burst_entry_eligible={len(cand_inst)} entry_days={len(cand_v)}")

def run62(seed, cost=0.005):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); entries = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                cap[j] *= (1 + P[t, i]/P[ent[j], i] - 1 - cost); hold[j] = -1
        if t < e and t in cand_v:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cand_v[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; entries.append((t, int(i)))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
        eq[t-s] = v.sum()
    return eq, entries

schedules, terms = [], []
for sd in range(30):
    eq, entries = run62(sd); schedules.append(entries); terms.append(eq[-1])
terms = np.array(terms)
print(f"REPLICA62 median_term={np.median(terms):.4f} target=2.7307 entries_per_seed_median={np.median([len(x) for x in schedules]):.0f}")
assert abs(np.median(terms) - 2.7307) < 0.00005, "62 replica failed, stop"
print("REPLICA_OK 62=2.7307")

def exit_t(et, j):
    if et+10 > e: return None
    xi = et+10
    while xi < e and not (traded[xi, j] and not dnS[xi, j]): xi += 1
    return xi

def dist_amt(label, amts):
    x = np.array([a for a in amts if np.isfinite(a) and a > 0], float)
    q = {p: float(np.percentile(x, p)) for p in (10, 25, 50, 75, 90)}
    print(f"AMT {label} n={len(x)} amt_yuan p10={q[10]:.0f} p25={q[25]:.0f} median={q[50]:.0f} p75={q[75]:.0f} p90={q[90]:.0f}")
    print(f"CAPACITY {label} per_slot_5pct_yuan p10={0.05*q[10]:.0f} p25={0.05*q[25]:.0f} median={0.05*q[50]:.0f} p75={0.05*q[75]:.0f} p90={0.05*q[90]:.0f}")
    print(f"CAPACITY {label} total_8slot_yuan(=0.4*amt) p10={0.4*q[10]:.0f} p25={0.4*q[25]:.0f} median={0.4*q[50]:.0f} p75={0.4*q[75]:.0f} p90={0.4*q[90]:.0f}")
    for X in (10000, 100000, 1000000, 10000000):
        print(f"CAPACITY {label} total_capital={X} slot={X/8:.0f} share_entries_slot_gt_5pct_amt={float(np.mean(X/8 > 0.05*x)):.4f} median_participation={float(np.median((X/8)/x)):.4f}")
    return x

# 候选层
dist_amt("candidates_entry_day", [AMT_YUAN[t, j] for t, j in cand_inst])
dist_amt("candidates_signal_amt20_yuan", [amt20_yuan[t-1, j] for t, j in cand_inst])
# 唯一交易层
uniq = sorted(set((et, j) for entries in schedules for et, j in entries))
print(f"FUNNEL62 trades_unique_entry_stock={len(uniq)} pooled30seeds={sum(len(x) for x in schedules)}")
dist_amt("unique_trades_entry_day", [AMT_YUAN[t, j] for t, j in uniq])
dist_amt("unique_trades_signal_amt20_yuan", [amt20_yuan[t-1, j] for t, j in uniq])
closed = [(t, j, exit_t(t, j)) for t, j in uniq]
closed = [(t, j, xi) for t, j, xi in closed if xi is not None]
print(f"FUNNEL62 unique_closed={len(closed)} unclosed_excluded={len(uniq)-len(closed)}")
dist_amt("unique_trades_min_entry_exit_day", [min(AMT_YUAN[t, j], AMT_YUAN[xi, j]) for t, j, xi in closed])
# 逐年(唯一交易入场日)
for y in sorted(set(days[t][:4] for t, _ in uniq)):
    x = np.array([AMT_YUAN[t, j] for t, j in uniq if days[t][:4] == y], float)
    x = x[np.isfinite(x) & (x > 0)]
    print(f"YEAR {y} unique_entries={len(x)} entry_amt_median_yuan={np.median(x):.0f} p10={np.percentile(x,10):.0f} total_8slot_at_median_yuan={0.4*np.median(x):.0f} total_8slot_at_p10_yuan={0.4*np.percentile(x,10):.0f}")
# amt 缺失核查
n_miss = sum(1 for t, j in uniq if not (np.isfinite(AMT_YUAN[t, j]) and AMT_YUAN[t, j] > 0))
print(f"AMT_MISSING unique_entry_day_missing_or_zero={n_miss}/{len(uniq)}")
print("NOTE capacity is a participation arithmetic bound only; market impact/slippage at 5% participation unverified (paper 0/30), not a tradability proof")
print("formal_pass=0 (capacity descriptive audit only; no new strategy, no threshold scan, downgrade observation)")
