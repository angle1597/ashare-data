#!/usr/bin/env python3
"""4739 冷门池单票上限与分散度 K=10/20/30 敏感性诊断. paper only, formal_pass=0.
信号层复刻4721/4001/3071冻结定义; 锚 2026-12-08 elig2822 cand3 先复现, 不对停下.
组合: 信号T收盘定候选, T+1开盘买(开盘涨幅>=9.5%剔除; 候选>20爆发日不进新仓沿3071),
K槽等权(每槽1/K, 空槽现金), 持10交易日到期收盘卖(封跌停/停牌顺延<=60日, 窗口末强制),
超空槽数时随机抽取(30种子, 报终值中位p10p90), 成本往返0.25/0.5/1%到期扣除.
入场价粗复权: P_coarse[T]*O[T+1]/Cf[T]; 出场/盯市 P_coarse (单日|收益|>25%截0).
3档预先固定, 不选最优、不扫参、不跑分半、不报过线.
"""
import sys, os, math, datetime, time, pathlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
t0 = time.time()
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all='ignore'):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)

# 锚复现
ta = days.index('2026-12-08')
print(f"ANCHOR 2026-12-08 elig={int(elig[ta].sum())} cand={int(mask[ta].sum())} syms={[syms[i] for i in np.where(mask[ta])[0]]} target elig=2822 cand=3")
assert int(elig[ta].sum()) == 2822 and int(mask[ta].sum()) == 3, "anchor mismatch, stop"

s = days.index(next(x for x in days if x >= '2021-01-04')); e = T-1
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1}")
sig = list(range(s, e))  # 信号日, 入场 s+1..e-1..e? 入场t<e
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"CAND_DIST n_sig={len(cn)} mean={cn.mean():.2f} median={np.median(cn):.1f} p75={np.percentile(cn,75):.1f} p90={np.percentile(cn,90):.1f} p99={np.percentile(cn,99):.1f} max={cn.max()} zero={int((cn==0).sum())} total={int(cn.sum())}")
for k in (10, 20, 30):
    print(f"CAND_GT{k} days={int((cn>k).sum())} share={(cn>k).mean():.4f}")
print(f"BURST_GT20 days={int((cn>20).sum())} cand_on_burst={int(cn[cn>20].sum())} share_cand={cn[cn>20].sum()/cn.sum():.4f}")
print(f"ELIG_DAY median={np.median([int(elig[t].sum()) for t in sig]):.0f}")

# 入场候选表: entry t, 信号t-1, 爆发跳过, 开盘涨幅>=9.5%剔除, 须有成交且开盘有限
def cand_lists(s_, e_):
    out = {}; skipped_burst = 0; gap_excl = 0
    for t in range(s_+1, e_):
        if int(mask[t-1].sum()) > 20:
            skipped_burst += 1; continue
        ii = np.where(mask[t-1])[0]
        keep = []
        for i in ii:
            if not traded[t, i] or not np.isfinite(O[t, i]) or O[t, i] <= 0: continue
            if O[t, i]/Cf[t-1, i]-1 >= 0.095:
                gap_excl += 1; continue
            keep.append(int(i))
        if keep: out[t] = np.array(keep)
    return out, skipped_burst, gap_excl

def run(seed, cost, s_, e_, cands, K, Hd=10):
    rng = np.random.default_rng(seed)
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int)
    exd = np.zeros(K, int); entP = np.zeros(K)
    eq = np.zeros(e_-s_+1); trades = 0; trunc_days = 0; entry_days = 0
    hold_cnt = np.zeros(e_-s_+1)
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_ or t >= exd[j]+60):
                r = P[t, i]/entP[j]-1; cap[j] *= (1+r-cost); hold[j] = -1; trades += 1
        if t < e_ and t in cands:
            entry_days += 1
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [int(i) for i in cands[t] if i not in held]
            if free and cl:
                if len(cl) > len(free): trunc_days += 1
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = i; ent[j] = t; exd[j] = t+Hd
                    entP[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/entP[j]
        eq[t-s_] = v.sum(); hold_cnt[t-s_] = int((hold >= 0).sum())
    return eq, trades, trunc_days, entry_days, hold_cnt

def stats(cost, s_, e_, cands, K, seeds=range(30)):
    terms, dds, ntr, curves, truncs, avghold, cashshare = [], [], [], [], [], [], []
    for sd in seeds:
        eq, tr, td, ed, hc = run(sd, cost, s_, e_, cands, K)
        terms.append(eq[-1]); curves.append(eq); ntr.append(tr); truncs.append(td)
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
        avghold.append(hc.mean()); cashshare.append(1-hc.mean()/K)
    terms = np.array(terms)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms,10)),
                p90=float(np.percentile(terms,90)), dd=float(np.median(dds)),
                dd_p10=float(np.percentile(dds,10)), ntr=float(np.median(ntr)),
                trunc=float(np.median(truncs)), avghold=float(np.median(avghold)),
                cash=float(np.median(cashshare)), curve=np.median(curves,axis=0))

cand, skb, gapx = cand_lists(s, e)
print(f"ENTRY funnel entry_days_with_cand={len(cand)} burst_skipped_entry_days={skb} gap_ge9.5_excluded_stockdays={gapx} cand_after_filters={sum(len(v) for v in cand.values())}")

# 对照: elig等权 (主板合格池, 粗复权)
ew = np.zeros(T)
for t in range(s, e+1):
    ii = np.where(elig[t])[0]; ew[t] = Rc[t, ii].mean() if len(ii) else 0.0
nav = np.cumprod(1+ew[s:e+1])
print(f"BENCH eligEW terminal={nav[-1]:.4f} mdd={float((nav/np.maximum.accumulate(nav)-1).min()):.4f}")

def weekly(curve, s_, e_):
    wk = {}
    for t in range(s_, e_+1):
        key = datetime.date.fromisoformat(days[t]).isocalendar()[:2]; wk[key] = curve[t-s_]
    return np.diff(np.log(np.array([wk[k] for k in sorted(wk)])))
w_b = weekly(nav, s, e)
def tstat(x):
    return float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else float('nan')

results = {}
for K in (10, 20, 30):
    for cost in (0.0025, 0.005, 0.01):
        r = stats(cost, s, e, cand, K); results[(K, cost)] = r
        print(f"K{K} cost={cost:.4f} med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} dd_med={r['dd']:.4f} dd_p10={r['dd_p10']:.4f} trades_med={r['ntr']:.0f} trunc_days_med={r['trunc']:.0f} avg_hold={r['avghold']:.2f} cash_share={r['cash']:.3f}")
    r = results[(K, 0.005)]
    w_s = weekly(r['curve'], s, e); m = min(len(w_s), len(w_b)); diff = w_s[:m]-w_b[:m]
    print(f"K{K} WEEKLY n={m} strat_mean={w_s[:m].mean():.5f} bench_mean={w_b[:m].mean():.5f} excess={diff.mean():.5f} excess_t={tstat(diff):.4f} own_t={tstat(w_s[:m]):.4f} excess_ratio_vs_bench={r['med']/nav[-1]-1:+.4f}")

def seg(a, b, K, cost=0.005):
    ss = days.index(next(x for x in days if x >= a)); ee = max(i for i, x in enumerate(days) if x <= b)
    c, _, _ = cand_lists(ss, ee)
    return stats(cost, ss, ee, c, K), ss, ee

for lab, a, b in [('2021-23','2021-01-04','2023-12-31'), ('2024-26','2024-01-01','2026-12-08')]:
    ss = days.index(next(x for x in days if x >= a)); ee = max(i for i, x in enumerate(days) if x <= b)
    bn = float(np.prod(1+ew[ss:ee+1]))
    line = f"SEG {lab} {days[ss]}..{days[ee]} bench={bn:.4f}"
    for K in (10, 20, 30):
        r, _, _ = seg(a, b, K)
        line += f" | K{K} med={r['med']:.4f} p10={r['p10']:.4f} dd={r['dd']:.4f}"
    print(line)

year_med = {K: {} for K in (10, 20, 30)}
for y in range(2021, 2027):
    a, b = f'{y}-01-01', ('2026-12-08' if y == 2026 else f'{y}-12-31')
    ss = days.index(next(x for x in days if x >= a)); ee = max(i for i, x in enumerate(days) if x <= b)
    bn = float(np.prod(1+ew[ss:ee+1]))
    line = f"YEAR {y} {days[ss]}..{days[ee]} bench={bn:.4f}"
    for K in (10, 20, 30):
        r, _, _ = seg(a, b, K); year_med[K][y] = r['med']
        line += f" | K{K} med={r['med']:.4f} dd={r['dd']:.4f}"
    print(line)
for K in (10, 20, 30):
    roll = [year_med[K][y] for y in range(2023, 2027)]
    print(f"ROLL K{K} fixed-param yearly-med cum2023-26={np.prod(roll):.4f} years={[f'{x:.4f}' for x in roll]} (伪样本外: 参数冻结逐年独立重跑中位连乘)")

print("TRIALS configs=3 pre-fixed K in {10,20,30}; sensitivity only, no best-K selection, no split-half")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
