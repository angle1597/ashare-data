#!/usr/bin/env python3
"""4011 冷门池与大盘择时对照: 指数跌破20日线时空仓 vs 不空仓, 只看回撤与终值差. paper only.
机制: 冷门池回撤多与大盘系统性下跌同源, 代理净值跌破20日线时停新进可少在下行段开新仓,
代价是反弹初期踏空与信号滞后; 本项只测这一个择时格, 不扫阈值/均线长度 (试验计数=1).
本地无指数序列: 用 elig 等权净值作大盘代理, 标注「指数未核实/代理」.
择时定义 (二选一写明): 只停新进 —— 入场日 t 若代理净值 NAV[t-1] < 其20日均线
(mean NAV[t-20..t-1], 均为 t 日收盘前可知), 当日不进新槽; 已有持仓继续持有至原定
10日到期离场, 不提前清仓. 对照组=3071爆发日>20不进槽变体不择时 (中位2.7307),
另复现基线2.3811. 冻结引擎逐字参考 4002/ref3071: 信号层+8槽等权+持10日+T+1收盘买
+成本往返比例+30种子0-29. 成本三档 0.25/0.5/1%.
formal_pass=0 (本项不新增过线判定, 即使择时版好看也不报过线, 只写文件).
"""
import sys, os, math, datetime, time, hashlib, pathlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
t0 = time.time()
W = pathlib.Path.home() / "workspace"
for p in [W/"18w-work/data/cache_full5_v2.npz", W/"18w-work/bs_aligned_v2.npz"]:
    print(f"INPUT {p.name} sha256={hashlib.sha256(p.read_bytes()).hexdigest()[:16]} bytes={p.stat().st_size}")
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy(); isST = bs['isST']
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 冷门引擎信号层 (3071/4002 verbatim) ----------
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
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
P_coarse = np.cumprod(1+Rc, axis=0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f} cand_total={int(cn.sum())} cand_max={int(cn.max())}")
print(f"FUNNEL main_prefix={int(main.sum())}/{N} elig_median={np.median([int(elig[t].sum()) for t in sig]):.0f}")

# ---------- 大盘代理: elig 等权净值 (指数未核实/代理) ----------
proxy_daily = np.zeros(T)
for t in range(T):
    ii = np.where(elig[t])[0]
    proxy_daily[t] = Rc[t, ii].mean() if len(ii) else 0.0
proxy_nav = np.cumprod(1+proxy_daily)
# 入场日 t 的择时信号: NAV[t-1] vs mean(NAV[t-20..t-1]), t收盘前可知
blocked = np.zeros(T, bool)
for t in range(20, T):
    blocked[t] = proxy_nav[t-1] < proxy_nav[t-20:t].mean()
ew_elig = proxy_nav[s:e+1]/proxy_nav[s-1]  # 与4002口径一致: 窗口内cumprod(1+daily)
# 注: 4002 ew_elig = cumprod(1+Rc均值) 自s起, 等于 proxy_nav[s:e+1]/proxy_nav[s-1]
print(f"PROXY elig_ew_terminal={ew_elig[-1]:.4f} curve_dd={float((ew_elig/np.maximum.accumulate(ew_elig)-1).min()):.4f} label=index_unverified_proxy")
entry_days = list(range(s, e))
nb = sum(1 for t in entry_days if blocked[t])
print(f"TIMING blocked_entry_days={nb}/{len(entry_days)} frac={nb/len(entry_days):.4f}")
# 最长连续停新进段
best = cur = 0
for t in entry_days:
    cur = cur+1 if blocked[t] else 0; best = max(best, cur)
print(f"TIMING longest_blocked_streak_days={best}")
for y in range(2021, 2027):
    yd = [t for t in entry_days if days[t].startswith(str(y))]
    print(f"TIMING_YEAR {y} blocked={sum(1 for t in yd if blocked[t])}/{len(yd)} frac={sum(1 for t in yd if blocked[t])/len(yd):.4f}")

# ---------- 组合引擎 (3071 verbatim + timing开关) ----------
def cand_lists(s_, e_, univ=None, random=False, skip_burst=False, timing=False):
    out = {}
    for t in range(s_, e_):
        if skip_burst and int(mask[t-1].sum()) > 20: continue
        if timing and blocked[t]: continue
        mm = (elig[t] & traded[t] & ~luS[t]) if random else (mask[t-1] & traded[t] & elig[t] & ~luS[t])
        if univ is not None: mm = mm & univ
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat, record=False):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    cap_ent = np.zeros(K)
    eq = np.zeros(e_-s_+1); trades = []; picks_log = []
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = Pmat[t, i]/Pmat[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                trades.append((ent[j], t, int(i), r, r-cost, cap_ent[j]))
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            pick = []
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
            if record:
                picks_log.append((t, len(cands[t]), len(cl), len(free), len(pick)))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    open_pos = [(int(ent[j]), int(hold[j]), float(cap_ent[j]),
                 float(Pmat[e_, hold[j]]/Pmat[ent[j], hold[j]]-1))
                for j in range(K) if hold[j] >= 0]
    return eq, trades, picks_log, open_pos

def stats(seeds, cost, s_, e_, cands, Pmat):
    terms, dds, ntr, curves = [], [], [], []
    for sd in seeds:
        eq, tr, _, _ = run(sd, cost, s_, e_, cands, Pmat)
        terms.append(eq[-1]); curves.append(eq); ntr.append(len(tr))
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms); curve = np.median(curves, axis=0)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                curve_dd=float(np.min(curve/np.maximum.accumulate(curve)-1)),
                ntr=float(np.median(ntr)), curve=curve, terms=terms)

seeds = list(range(30))
cand = cand_lists(s, e)
cand_v = cand_lists(s, e, skip_burst=True)
cand_t = cand_lists(s, e, skip_burst=True, timing=True)
print(f"CAND_DAYS baseline={len(cand)} variant={len(cand_v)} timing={len(cand_t)} removed_by_timing={len(cand_v)-len(cand_t)}")

# ---------- 复现先行 ----------
base05 = stats(seeds, 0.005, s, e, cand, P_coarse)
var05 = stats(seeds, 0.005, s, e, cand_v, P_coarse)
print(f"BASELINE_REPLICA med={base05['med']:.4f} p10={base05['p10']:.4f} dd_seedmed={base05['dd']:.4f} curve_dd={base05['curve_dd']:.4f} target=2.3811")
print(f"VARIANT_REPLICA med={var05['med']:.4f} p10={var05['p10']:.4f} dd_seedmed={var05['dd']:.4f} curve_dd={var05['curve_dd']:.4f} target=2.7307")
assert abs(base05['med'] - 2.3811) < 0.00005, "baseline replica failed, stop"
assert abs(var05['med'] - 2.7307) < 0.00005, "variant replica failed, stop"
print("REPLICA_OK baseline=2.3811 variant=2.7307")

# ---------- 三档成本: 择时 vs 不择时(对照) ----------
costs = [0.0025, 0.005, 0.01]
tim_by, var_by = {}, {}
for cost in costs:
    tim_by[cost] = stats(seeds, cost, s, e, cand_t, P_coarse)
    var_by[cost] = var05 if cost == 0.005 else stats(seeds, cost, s, e, cand_v, P_coarse)
    a, b = tim_by[cost], var_by[cost]
    print(f"COST {cost:.4f} timing_med={a['med']:.4f} p10={a['p10']:.4f} p90={a['p90']:.4f} curve_dd={a['curve_dd']:.4f} dd_seedmed={a['dd']:.4f} trades_med={a['ntr']:.0f} | control_med={b['med']:.4f} p10={b['p10']:.4f} p90={b['p90']:.4f} curve_dd={b['curve_dd']:.4f} dd_seedmed={b['dd']:.4f} trades_med={b['ntr']:.0f} | diff_med={a['med']-b['med']:+.4f} diff_ratio={a['med']/b['med']-1:+.4f} diff_curve_dd={a['curve_dd']-b['curve_dd']:+.4f} diff_dd_seedmed={a['dd']-b['dd']:+.4f}")

# 回撤区间 (0.5%)
for lab, st in [('timing', tim_by[0.005]), ('control', var_by[0.005])]:
    cur = st['curve']; dd_arr = cur/np.maximum.accumulate(cur)-1
    kmin = int(np.argmin(dd_arr)); kpeak = int(np.argmax(cur[:kmin+1]))
    print(f"DRAWDOWN {lab} cost=0.0050 curve_mdd={dd_arr[kmin]:.4f} peak_day={days[s+kpeak]} peak_val={cur[kpeak]:.4f} trough_day={days[s+kmin]} trough_val={cur[kmin]:.4f} dd_seedmed={st['dd']:.4f}")

# ---------- 两段 (各自新资金重跑, 0.5%) ----------
e1 = max(i for i, x in enumerate(days) if x <= '2023-12-31')
s2 = days.index(next(x for x in days if x >= '2024-01-01'))
for lab, (a_, b_) in [('2021-23', (s, e1)), ('2024-26', (s2, e))]:
    ct = cand_lists(a_, b_, skip_burst=True, timing=True)
    cv = cand_lists(a_, b_, skip_burst=True)
    st_t = stats(seeds, 0.005, a_, b_, ct, P_coarse)
    st_v = stats(seeds, 0.005, a_, b_, cv, P_coarse)
    print(f"SEGMENT {lab} {days[a_]}..{days[b_]} timing_med={st_t['med']:.4f} p10={st_t['p10']:.4f} p90={st_t['p90']:.4f} curve_dd={st_t['curve_dd']:.4f} dd_seedmed={st_t['dd']:.4f} trades_med={st_t['ntr']:.0f} | control_med={st_v['med']:.4f} p10={st_v['p10']:.4f} p90={st_v['p90']:.4f} curve_dd={st_v['curve_dd']:.4f} dd_seedmed={st_v['dd']:.4f} trades_med={st_v['ntr']:.0f} | diff_med={st_t['med']-st_v['med']:+.4f} diff_curve_dd={st_t['curve_dd']-st_v['curve_dd']:+.4f}")

# ---------- 逐年 (中位曲线年末/上年末, 0.5%; 2021以窗口首日曲线值为基) ----------
month_end = {}
for t in range(s, e+1):
    month_end[days[t][:7]] = t
print("YEARLY_TABLE year year_end_day timing_curve control_curve timing_yret control_yret proxy_yret")
prev = None
for y in range(2021, 2027):
    ms = [m for m in sorted(month_end) if m.startswith(str(y))]
    k = month_end[ms[-1]] - s
    tv, cv_, pv = tim_by[0.005]['curve'][k], var_by[0.005]['curve'][k], ew_elig[k]
    if prev is None:
        ty = tv/tim_by[0.005]['curve'][0]-1; cy = cv_/var_by[0.005]['curve'][0]-1; py = pv/ew_elig[0]-1
    else:
        ty = tv/prev[0]-1; cy = cv_/prev[1]-1; py = pv/prev[2]-1
    print(f"YEAR {y} {days[s+k]} {tv:.4f} {cv_:.4f} {ty:+.4f} {cy:+.4f} {py:+.4f}")
    prev = (tv, cv_, pv)

# ---------- 按周 t ----------
def weekly_logrets(curve):
    wk = {}
    for k in range(len(curve)):
        key = datetime.date.fromisoformat(days[s+k]).isocalendar()[:2]; wk[key] = curve[k]
    vals = np.array([wk[k] for k in sorted(wk)])
    return np.diff(np.log(vals))
w_p = weekly_logrets(ew_elig)
for cost in costs:
    w_t = weekly_logrets(tim_by[cost]['curve']); w_c = weekly_logrets(var_by[cost]['curve'])
    m = min(len(w_t), len(w_c), len(w_p))
    for lab, diff in [('timing_vs_proxy', w_t[:m]-w_p[:m]), ('control_vs_proxy', w_c[:m]-w_p[:m]),
                      ('timing_minus_control', w_t[:m]-w_c[:m])]:
        tstat = diff.mean()/(diff.std(ddof=1)/math.sqrt(m)); pval = math.erfc(abs(tstat)/math.sqrt(2))
        print(f"WEEKLY {lab} cost={cost:.4f} n={m} mean={diff.mean():.5f} sd={diff.std(ddof=1):.5f} t={tstat:.4f} p~{pval:.4f}")

print("NOTE index_unverified_proxy=elig_ew timing=stop_new_entries_only_holdings_kept signal_lag=T-1")
print("NOTE in_sample_only=1 true_oos=0 rolling_oos=not_done_reason=timing_rule_fixed_ex_ante_single_cell_no_param_to_roll;_segments_and_yearly_reported_instead")
print("TRIALS timing_cells=1 (20d_MA_only, no threshold/MA-length scan)")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
