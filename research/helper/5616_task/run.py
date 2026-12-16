#!/usr/bin/env python3
"""5616 (engine head verbatim 5601) 5601 62冷门池冻结规则逐年净值曲线与0.25/0.5/1%三档成本终值。
引擎逐字复用5592_task/run.py前段(62冻结规则引擎/数据SHA门/窗口2021-01-04..2026-11-30/8槽/爆发日候选>20不进槽/信号次日收盘买持10日/跌停停牌顺延/30种子),不改规则;仅追加逐年统计段。
基线臂=含>=3过滤的冻结规则(mask_base/elig_base/cands_base)。
逐年:年末净值(该年最后交易日eq,2026为2026-11-30)30种子中位/p10/p90;当年子乘积=年末/上年末(2021上年末=1.0)逐种子后中位/p10/p90;当年最大回撤=年内逐日eq相对年内迄今峰值(含上年末净值作年首峰值种子)最小值,逐种子后中位/p10/p90。
formal_pass=0,不报过线。"""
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

# ================= 5616 随机对照放大10000次 (appended; engine above verbatim 5601) =================
# 口径(与5602同入场日同笔数随机对照同式,全窗放大):复制中位种子成交表(入场日/每日笔数/槽位归属),
# 每入场日从当日随机池无放回抽同等笔数(同日不重复,跨日可重复,不排斥已持仓,池含62候选本身),
# 持10日跌停/停牌顺延至首个可卖日或样本末截尾,成本0.5% fac=P_exit/P_ent-0.005(与引擎同式)。
# 随机终值=同槽位资本复利 sum_j (1/8)*prod_{slot j} fac (固定入场表下与引擎终值同式);
# 另报槽权对数子乘积 exp(sum log fac/8) (5602口径)作可比量。主池:主板非ST(PIT)价>=3有交易非涨停封死;
# 敏感性池:去掉价>=3(纯主板非ST有交易非涨停封死)。5547原文件本地未核实,故两口径+前1000子集一并报。
assert pool_count(cands_base) == 6258, pool_count(cands_base)
print(f'62 pool baseline={pool_count(cands_base)}', flush=True)

def run62_slot(seed, cands, cost):
    """run62逐字逻辑,仅trades多记槽位j;与run62同种子结果须逐笔一致(assert)。"""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); trades = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1; fac = 1 + r - cost
                cap[j] *= fac; trades.append((int(ent[j]), int(i), float(fac), int(t), int(j), False)); hold[j] = -1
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
    for j in range(K):  # 样本末未离场持仓:按eq盯市口径记fac=P[e]/P[ent](不扣成本),open=True
        if hold[j] >= 0:
            trades.append((int(ent[j]), int(hold[j]), float(P_coarse[e, hold[j]]/P_coarse[ent[j], hold[j]]), int(e), int(j), True))
    return eq, trades

terms, eqs, all_tr = [], [], []
for sd in range(30):
    eq, trades = run62(sd, cands_base, 0.005)
    terms.append(eq[-1]); eqs.append(eq); all_tr.append(trades)
terms = np.array(terms); med = float(np.median(terms)); ms = int(np.argsort(terms)[15])
assert abs(med - 2.7307) < 5e-5, med
print(f'ASSERT reproduce_5601_baseline_med@0.5%={med:.4f} OK p10={np.percentile(terms,10):.4f} '
      f'p90={np.percentile(terms,90):.4f} median_seed={ms} median_seed_terminal={terms[ms]:.4f} '
      f'trades_med={np.median([len(t) for t in all_tr]):.0f}', flush=True)
eq_ms, tr_ms = run62_slot(ms, cands_base, 0.005)
assert np.allclose(eq_ms, eqs[ms]) and [(a,b,c,d) for a,b,c,d,_,o in tr_ms if not o] == all_tr[ms]
# 槽位复利恒等式:终值 = sum_j (1/8) prod fac(slot j)
slot_prod_strat = np.array([np.prod([fac for _,_,fac,_,j,_ in tr_ms if j == jj]) for jj in range(8)])
assert abs(slot_prod_strat.mean() - terms[ms]) < 1e-9, (slot_prod_strat.mean(), terms[ms])
strat_sub = math.exp(sum(math.log(fac) for _,_,fac,_,_,_ in tr_ms)/8)
strat_sub_med = float(np.median([math.exp(sum(math.log(x[2]) for x in run62_slot(sd, cands_base, 0.005)[1])/8) for sd in range(30)]))
def weekly_t(trades):
    wk = {}
    for en, fac in trades:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
    x = np.array(list(wk.values()))
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))
nw_ms, wt_ms = weekly_t([(x[0], x[2]) for x in tr_ms if not x[5]])
print(f'WEEKLY median_seed={ms} weeks={nw_ms} weekly_t={wt_ms:.2f}', flush=True)
sched = {}
for en, i, fac, ex, j, o in tr_ms: sched.setdefault(en, []).append(j)
print(f'SCHED median_seed={ms} trades={len(tr_ms)} entry_days={len(sched)} '
      f'slot_trades={[sum(1 for x in tr_ms if x[4]==jj) for jj in range(8)]} open_at_end={sum(1 for x in tr_ms if x[5])} '
      f'strat_terminal_seed={terms[ms]:.4f} strat_terminal_med30={med:.4f} '
      f'strat_subprod_seed={strat_sub:.4f} strat_subprod_med30={strat_sub_med:.4f}', flush=True)

sellable = traded & ~dnS
next_sell = np.full((T+1, N), e+1, dtype=int)
for t in range(T-1, -1, -1):
    next_sell[t] = np.where(sellable[t], t, next_sell[t+1])

R = 10000
trade_slot = np.array([x[4] for x in tr_ms]); trade_open = np.array([x[5] for x in tr_ms])          # 成交表顺序(离场序)槽位
# 按入场日分组:每组在logfac矩阵中的列位
cols_by_day = {}
for c, (en, i, fac, ex, j, o) in enumerate(tr_ms): cols_by_day.setdefault(en, []).append(c)

def run_random(price_floor, seed):
    rng = np.random.default_rng(seed)
    logfac = np.empty((R, len(tr_ms)))
    pool_sizes = []
    for t in sorted(cols_by_day):
        cols = cols_by_day[t]; k = len(cols)
        m = main & traded[t] & (ISST[t] < 0.5) & ~luS[t]
        if price_floor: m = m & (Cf[t] >= 3)
        pool = np.where(m)[0]; pool_sizes.append(len(pool))
        idx = rng.integers(0, len(pool), size=(R, k))
        if k > 1:  # 同日不重复:重抽含重复的行(向量化)
            for _ in range(100):
                srt = np.sort(idx, axis=1)
                badrows = np.where((srt[:, 1:] == srt[:, :-1]).any(axis=1))[0]
                if len(badrows) == 0: break
                idx[badrows] = rng.integers(0, len(pool), size=(len(badrows), k))
            else: raise RuntimeError('dedup resample not converged')
        picks = pool[idx]                                # R x k
        ex = np.minimum(next_sell[min(t+10, e+1), picks], e)
        facs = P_coarse[ex, picks]/P_coarse[t, picks] - 0.005
        oc = [q for q, c in enumerate(cols) if trade_open[c]]
        if oc: facs[:, oc] = P_coarse[e, picks[:, oc]]/P_coarse[t, picks[:, oc]]  # 末日盯市不扣成本,同eq口径
        assert np.all(facs > 0)
        logfac[:, cols] = np.log(facs)
    sub = np.exp(logfac.sum(axis=1)/8)
    term = np.zeros(R)
    for jj in range(8):
        term += 0.125*np.exp(logfac[:, trade_slot == jj].sum(axis=1))
    return term, sub, pool_sizes

def pct_report(name, rand, strat):
    n_ge = int((rand >= strat).sum()); n_lt = int((rand < strat).sum())
    pctile = n_lt/len(rand)*100
    p_raw = n_ge/len(rand); p_adj = (n_ge+1)/(len(rand)+1)
    se_pp = math.sqrt(p_adj*(1-p_adj)/len(rand))*100  # 分位蒙特卡洛SE(百分点)
    # Clopper-Pearson 95%CI for p=P(rand>=strat):二分求解二项尾(无scipy依赖)
    from math import comb, log
    def binom_cdf_le(k, n, p):
        if p <= 0: return 1.0
        if p >= 1: return 0.0 if k < n else 1.0
        # log-sum-exp
        terms_ = [log(comb(n, i)) + i*log(p) + (n-i)*log(1-p) for i in range(k+1)]
        mx = max(terms_); return math.exp(mx)*sum(math.exp(x-mx) for x in terms_)
    def solve(target, lo, hi, increasing):
        for _ in range(60):
            mid = (lo+hi)/2; v = binom_cdf_le(n_ge, len(rand), mid)
            if (v > target) == increasing: hi = mid
            else: lo = mid
        return (lo+hi)/2
    # CP: P(X>=n_ge|p_lo)=0.025 -> CDF(n_ge-1)=0.975 ; P(X<=n_ge|p_hi)=0.025
    if n_ge == 0: p_lo = 0.0
    else:
        lo, hi = 0.0, 1.0
        for _ in range(50):
            mid = (lo+hi)/2
            if binom_cdf_le(n_ge-1, len(rand), mid) > 0.975: lo = mid
            else: hi = mid
        p_lo = (lo+hi)/2
    lo, hi = 0.0, 1.0
    for _ in range(50):
        mid = (lo+hi)/2
        if binom_cdf_le(n_ge, len(rand), mid) > 0.025: lo = mid
        else: hi = mid
    p_hi = (lo+hi)/2
    half = len(rand)//2
    pct_h = [float((rand[:half] < strat).mean()*100), float((rand[half:] < strat).mean()*100)]
    pct_1k = float((rand[:1000] < strat).mean()*100)
    print(f'PCT {name} strat={strat:.4f} rand_med={np.median(rand):.4f} p10={np.percentile(rand,10):.4f} '
          f'p90={np.percentile(rand,90):.4f} p99={np.percentile(rand,99):.4f} p99.9={np.percentile(rand,99.9):.4f} '
          f'max={rand.max():.4f} n_ge={n_ge}/{len(rand)} pctile={pctile:.2f} p_raw={p_raw:.5f} p_adj={p_adj:.5f} '
          f'mc_se_pp={se_pp:.3f} cp95_p=[{p_lo:.5f},{p_hi:.5f}] pctile_halves={pct_h[0]:.2f}/{pct_h[1]:.2f} '
          f'pctile_first1000={pct_1k:.2f}', flush=True)
    return pctile, p_adj

for label, pf, seed in (('ge3', True, 56160101), ('noprice', False, 56160102)):
    term_r, sub_r, ps = run_random(pf, seed)
    print(f'RAND {label} reps={R} seed={seed} pool_size_med={np.median(ps):.0f} min={min(ps)} max={max(ps)} '
          f'term_med={np.median(term_r):.4f} sub_med={np.median(sub_r):.4f}', flush=True)
    pct_report(f'{label}_terminal_vs_med30', term_r, med)
    pct_report(f'{label}_terminal_vs_medianseed', term_r, float(terms[ms]))
    pct_report(f'{label}_subprod_vs_medianseed', sub_r, strat_sub)
    pct_report(f'{label}_subprod_vs_med30', sub_r, strat_sub_med)

print(f'ELAPSED_SEC {time.time()-t0:.1f}', flush=True)
print('formal_pass=0')
print('DONE 5616')
