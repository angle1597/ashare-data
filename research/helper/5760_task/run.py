#!/usr/bin/env python3
"""5760 小市值剔除检验: 剔除市值后20%后62终值(防微盘幻觉,只诊断不改冻结)。
引擎逐字复用5607_task/run.py前段(SHA门/62冻结引擎/8槽/爆发日>20不进槽/次日收盘买持10日/30种子,assert复现2.7307与5607小盘5448/6258)。
主口径A=入场日elig_base横截面(全主板合格宇宙)市值20分位剔除; B=信号日同口径; C=候选池内全样本20分位(描述性)。
市值=收盘价Cf x fin_bs totalShare(pubDate<=当日最新披露,PIT)。formal_pass=0,不立过滤不选优。"""
import datetime as dt, hashlib, math, pathlib, time
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw

t0 = time.time()
W = pathlib.Path.home() / "workspace"
WORK = W / "18w-work"; DATA = WORK / "data"
COSTS = (0.0025, 0.005, 0.01)
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
assert sha(DATA/'cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(WORK/'bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA GATE PASSED v2', flush=True)
d = np.load(DATA/'cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape; assert (T, N) == (1500, 3446)
bs = np.load(WORK/'bs_aligned_v2.npz', allow_pickle=False)
isST = bs['isST'].astype(bool); ISST = bs['isST'].astype(float)
assert list(bs['days']) == days and list(bs['syms']) == syms
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days])
s = days.index('2021-01-04'); e = days.index('2026-11-30')
print(f'v2 T={T} N={N} window {days[s]}..{days[e]}', flush=True)

# ================= 62 (verbatim 5540) =================
main = np.array([x[2:5] in ('600','601','603','605','000','001','002','003') for x in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig_base = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig_np = main & traded & (nhist >= 120) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, elig):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
def make_mask(elig):
    return elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
mask_base, mask_np = make_mask(elig_base), make_mask(elig_np)
P_coarse = np.cumprod(1+Rc, axis=0)
def cand_lists62(mask, elig, sealed_excl=True):
    out = {}
    for t in range(s, e):
        if int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t]
        if sealed_excl: mm = mm & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out
def pool_count(c): return sum(len(v) for v in c.values())
def exit62(t, i):
    for u in range(t+10, e+1):
        if traded[u, i] and not dnS[u, i]: return u
    return e
def run62(seed, cands, cost, force_lt3_10d=False):
    """verbatim 5540 run62; force_lt3_10d=True is diagnostic C only (non-executable)."""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); trades = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e
                                           or (force_lt3_10d and Cf[ent[j], i] < 3)):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1; fac = 1 + r - cost
                cap[j] *= fac; trades.append((int(ent[j]), int(i), float(fac), int(t))); hold[j] = -1
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * P_coarse[t, hold[j]] / P_coarse[ent[j], hold[j]]
        eq[t-s] = v.sum()
    return eq, trades

cands_base = cand_lists62(mask_base, elig_base)
cands_np = cand_lists62(mask_np, elig_np)
# diagnostic D: noprice universe/mask/burst unchanged, drop lt3 at entry only
print(f'62 pool baseline={pool_count(cands_base)} noprice={pool_count(cands_np)}', flush=True)

# ================= 5760 小市值剔除检验 (appended; 62 engine above verbatim from 5607) =================
# 机制: 62冷门池87.1%落在elig市值最小三分位(5607); 若终值靠最小微盘, 流动性/冲击成本下不可捕获=微盘幻觉。
# 检验: 冻结候选池(爆发日门/信号不变)事后剔除市值后20%再跑同一8槽/持10日/30种子引擎, 看终值剩多少。
# 口径A(主, 与5607同口径): 入场日 elig_base 横截面(全主板合格宇宙, 非候选池内)总市值20分位, 候选市值<=阈值剔除。
# 口径B(时点敏感性): 信号日(t-1) elig_base 横截面20分位, 入场前可知, PIT干净。
# 口径C(候选池内分位, 描述性): 全样本6258候选入场市值20分位为固定线剔除后20%; 阈值含未来信息, 只作对照不可交易。
# 市值=收盘价Cf x fin_bs totalShare(pubDate<=当日最新披露,PIT前向填充), 同5607; 非成交额代理。
# 只诊断不改冻结不立过滤不选优; formal_pass=0。
import csv, gzip
from collections import defaultdict

fin = defaultdict(list)
with gzip.open(DATA/'fin_bs.csv.gz','rt') as f:
    for row in csv.DictReader(f):
        code = row['code'].replace('.','')
        try: ts = float(row['totalShare'])
        except Exception: continue
        if ts > 0 and row['pubDate']:
            fin[code].append((row['pubDate'], ts))
for k in fin: fin[k].sort()
print(f'FIN codes_with_totalShare={len(fin)} syms={N} syms_without_fin={sum(1 for x in syms if x not in fin)}', flush=True)
TS = np.full((T,N), np.nan)
for i,x in enumerate(syms):
    rec = fin.get(x)
    if not rec: continue
    pubs = [r[0] for r in rec]; vals = [r[1] for r in rec]
    idx = np.searchsorted(np.array(pubs), np.array(days), side='right') - 1
    ok = idx >= 0
    TS[ok,i] = np.array(vals)[idx[ok]]
MCAP = Cf * TS
print(f'MCAP elig_coverage={np.isfinite(MCAP[s:e][elig_base[s:e]]).mean():.4f} '
      f'elig_mcap_med_yi={np.nanmedian(MCAP[s:e][elig_base[s:e]])/1e8:.1f}', flush=True)
assert pool_count(cands_base) == 6258

# 复现5607小盘占比(入场日elig三分位)作锚
small_n = 0
thr_entry_q20 = {}; thr_signal_q20 = {}
for t in cands_base:
    v = MCAP[t][elig_base[t]]; v = v[np.isfinite(v)]
    thr_entry_q20[t] = float(np.percentile(v, 20))
    lo33 = float(np.percentile(v, 100/3))
    small_n += int(sum(1 for i in cands_base[t] if np.isfinite(MCAP[t,i]) and MCAP[t,i] <= lo33))
    v1 = MCAP[t-1][elig_base[t-1]]; v1 = v1[np.isfinite(v1)]
    thr_signal_q20[t] = float(np.percentile(v1, 20))
print(f'ANCHOR5607 small_tercile_n={small_n} share={small_n/6258:.4f}', flush=True)
assert small_n == 5448
pool_mcaps = np.array([MCAP[t,i] for t,ii in cands_base.items() for i in ii], float)
assert np.isfinite(pool_mcaps).all()
thr_pool_q20 = float(np.percentile(pool_mcaps, 20))
print(f'THRESH entry_elig_q20_med_yi={np.median(list(thr_entry_q20.values()))/1e8:.1f} '
      f'signal_elig_q20_med_yi={np.median(list(thr_signal_q20.values()))/1e8:.1f} '
      f'pool_pooled_q20_yi={thr_pool_q20/1e8:.1f} pool_mcap_med_yi={np.median(pool_mcaps)/1e8:.1f}', flush=True)

def filt(pred):
    out = {}
    for t, ii in cands_base.items():
        keep = np.array([i for i in ii if pred(t, int(i))], dtype=int)
        if len(keep): out[t] = keep
    return out

ARMS = {
 'BASE': cands_base,
 'A_elig_entry_q20': filt(lambda t,i: np.isfinite(MCAP[t,i]) and MCAP[t,i] > thr_entry_q20[t]),
 'B_elig_signal_q20': filt(lambda t,i: np.isfinite(MCAP[t-1,i]) and MCAP[t-1,i] > thr_signal_q20[t]),
 'C_pool_pooled_q20': filt(lambda t,i: MCAP[t,i] > thr_pool_q20),
}

def pool_stats(cands):
    facs = []; mc = []
    for t, ii in cands.items():
        for i in ii:
            u = exit62(t, int(i))
            facs.append(P_coarse[u,i]/P_coarse[t,i] - 0.005); mc.append(MCAP[t,i]/1e8)
    r = np.array(facs) - 1
    if len(r) == 0: return dict(n=0)
    tt = r.mean()/(r.std(ddof=1)/math.sqrt(len(r))) if len(r) > 2 else float('nan')
    return dict(n=len(r), mean=float(r.mean()), med=float(np.median(r)), win=float((r>0).mean()),
                t=float(tt), mcap_med=float(np.median(mc)))

def maxdd(eq):
    peak = np.maximum.accumulate(eq); return float(np.min(eq/peak - 1))

# 期间边界(eq下标=t-s)
def last_idx(year):
    return max(t for t in range(s, e+1) if yrs[t] <= year) - s
bounds = [(2021, None, last_idx(2021)), (2022, last_idx(2021), last_idx(2022)),
          (2023, last_idx(2022), last_idx(2023)), (2024, last_idx(2023), last_idx(2024)),
          (2025, last_idx(2024), last_idx(2025)), (2026, last_idx(2025), e-s)]

for name, cands in ARMS.items():
    ps = pool_stats(cands)
    print(f'ARM {name} pool_n={ps["n"]} share_of_base={ps["n"]/6258:.4f} entry_days={len(cands)} '
          f'pool_mcap_med_yi={ps["mcap_med"]:.1f} pool_mean_net@0.5%={ps["mean"]:+.4f} pool_med={ps["med"]:+.4f} '
          f'pool_win={ps["win"]:.3f} pool_t_naive={ps["t"]:+.2f}', flush=True)
    for cost in COSTS:
        terms = []; ntr = []; dds = []; eqs = []; trades_by_seed = []
        for sd in range(30):
            eq, trades = run62(sd, cands, cost)
            terms.append(eq[-1]); ntr.append(len(trades)); dds.append(maxdd(eq)); eqs.append(eq); trades_by_seed.append(trades)
        terms = np.array(terms)
        print(f'TERMINAL {name} cost={cost:.4f} med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} '
              f'p90={np.percentile(terms,90):.4f} trades_med={np.median(ntr):.0f} maxdd_med={np.median(dds):.4f}', flush=True)
        if name == 'BASE' and cost == 0.005:
            assert abs(float(np.median(terms)) - 2.7307) < 5e-5, np.median(terms)
            print('ASSERT reproduce_5607_baseline_med@0.5%=2.7307 OK', flush=True)
        if cost == 0.005:
            # 两段与逐年: 逐种子期间比值取中位
            i23 = last_idx(2023)
            r1 = [eq[i23] for eq in eqs]; r2 = [eq[-1]/eq[i23] for eq in eqs]
            print(f'PERIOD {name} 2021-23_med={np.median(r1):.4f} 2024-26_med={np.median(r2):.4f}', flush=True)
            ys = []
            for y, a, b in bounds:
                vals = [eq[b]/(eq[a] if a is not None else 1.0) for eq in eqs]
                ys.append(f'{y}:{np.median(vals):.4f}')
            print(f'YEARLY {name} ' + ' '.join(ys), flush=True)
            ms = int(np.argsort(terms)[15]); wk = {}
            for en, i, fac, ex in trades_by_seed[ms]:
                y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
                wk[(y,w)] = wk.get((y,w), 0.0) + math.log(fac)
            x = np.array(list(wk.values()))
            wt = x.mean()/(x.std(ddof=1)/math.sqrt(len(x))) if len(x) > 2 else float('nan')
            print(f'WEEKLY {name} median_seed={ms} weeks={len(x)} weekly_t={wt:.2f}', flush=True)

# 被剔除部分池层(主口径A的补集)
exclA = filt(lambda t,i: not (np.isfinite(MCAP[t,i]) and MCAP[t,i] > thr_entry_q20[t]))
ps = pool_stats(exclA)
print(f'EXCLUDED_A pool_n={ps["n"]} share_of_base={ps["n"]/6258:.4f} pool_mcap_med_yi={ps["mcap_med"]:.1f} '
      f'pool_mean_net@0.5%={ps["mean"]:+.4f} pool_med={ps["med"]:+.4f} pool_win={ps["win"]:.3f} pool_t_naive={ps["t"]:+.2f}', flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}', flush=True)
print('formal_pass=0')
print('DONE 5760')
