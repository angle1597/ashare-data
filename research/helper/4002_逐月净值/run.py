#!/usr/bin/env python3
"""4002 62规则逐月净值 (3071爆发日>20不进槽变体为主, 基线终值对照): paper only.
冻结引擎逐字参考 ref3071/run.py: 信号层+8槽等权+持10日+T+1收盘买+成本往返比例+30种子0-29.
成本三档 0.25/0.5/1% (往返比例). 逐月净值=30种子中位净值曲线月末值.
回撤=中位曲线最大回撤 (另报种子回撤中位对照3071). 按周t=周对数超额(vs等权)t.
等权两列: elig粗复权等权 (3071口径) + 全主板前缀粗复权等权 (main&traded, 含ST/低价/新股,
仍为粗复权Rc口径, 非原始未复权等权).
注意: 标题'样本外'名不副实 - 全期为样本内回测, 无真OOS.
先复现基线中位2.3811/变体2.7307 (0.5%), 复现不了停下 (assert).
本项不新增过线判定: formal_pass=0 (本项).
"""
import sys, os, math, datetime, time
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pathlib
t0 = time.time()
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy(); isST = bs['isST']
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 冷门引擎信号层 (3071/3061 verbatim) ----------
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

# ---------- 组合引擎 (3071 verbatim) ----------
def cand_lists(s_, e_, univ=None, random=False, skip_burst=False):
    out = {}
    for t in range(s_, e_):
        if skip_burst and int(mask[t-1].sum()) > 20: continue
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
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)}")

# ---------- 复现先行 ----------
base05 = stats(seeds, 0.005, s, e, cand, P_coarse)
var05 = stats(seeds, 0.005, s, e, cand_v, P_coarse)
print(f"BASELINE_REPLICA med={base05['med']:.4f} p10={base05['p10']:.4f} dd_seedmed={base05['dd']:.4f} curve_dd={base05['curve_dd']:.4f} target=2.3811")
print(f"VARIANT_REPLICA med={var05['med']:.4f} p10={var05['p10']:.4f} dd_seedmed={var05['dd']:.4f} curve_dd={var05['curve_dd']:.4f} target=2.7307")
assert abs(base05['med'] - 2.3811) < 0.00005, "baseline replica failed, stop"
assert abs(var05['med'] - 2.7307) < 0.00005, "variant replica failed, stop"
print("REPLICA_OK baseline=2.3811 variant=2.7307")

# ---------- 等权两列 ----------
def ew_curve(univ_fn):
    # univ_fn(t)->bool array; daily mean Rc, nav from s (nav[s-1]=1 convention: cumprod incl day s)
    daily = np.zeros(e-s+1); ns = []
    for k, t in enumerate(range(s, e+1)):
        ii = np.where(univ_fn(t))[0]; ns.append(len(ii))
        daily[k] = Rc[t, ii].mean() if len(ii) else 0.0
    return np.cumprod(1+daily), daily, float(np.median(ns))
ew_elig, ew_elig_d, ew_elig_n = ew_curve(lambda t: elig[t])
ew_full, ew_full_d, ew_full_n = ew_curve(lambda t: main & traded[t])
for lab, nav, nmed in [('elig', ew_elig, ew_elig_n), ('fullmain', ew_full, ew_full_n)]:
    print(f"EW {lab} terminal={nav[-1]:.4f} curve_dd={float((nav/np.maximum.accumulate(nav)-1).min()):.4f} n_per_day_median={nmed:.0f}")

# ---------- 三档成本 ----------
costs = [0.0025, 0.005, 0.01]
var_by, base_by = {}, {}
for cost in costs:
    var_by[cost] = var05 if cost == 0.005 else stats(seeds, cost, s, e, cand_v, P_coarse)
    base_by[cost] = base05 if cost == 0.005 else stats(seeds, cost, s, e, cand, P_coarse)
    v, b = var_by[cost], base_by[cost]
    print(f"COST {cost:.4f} variant_med={v['med']:.4f} p10={v['p10']:.4f} p90={v['p90']:.4f} curve_dd={v['curve_dd']:.4f} dd_seedmed={v['dd']:.4f} trades_med={v['ntr']:.0f} | baseline_med={b['med']:.4f} p10={b['p10']:.4f} curve_dd={b['curve_dd']:.4f} dd_seedmed={b['dd']:.4f} diff={v['med']-b['med']:+.4f} variant_excess_vs_ewelig={v['med']/ew_elig[-1]-1:+.4f} variant_excess_vs_ewfull={v['med']/ew_full[-1]-1:+.4f}")

# ---------- 逐月表 (月末=该月窗口内最后交易日) ----------
month_end = {}  # 'YYYY-MM' -> t index (global)
for t in range(s, e+1):
    month_end[days[t][:7]] = t
months = sorted(month_end)
print(f"MONTHS n={len(months)} {months[0]}..{months[-1]}")
print("MONTHLY_TABLE month month_end_day var_0.25 var_0.5 var_1.0 base_0.5 ew_elig ew_fullmain var05_mret var05_dd_from_peak")
prev = None
monthly_rows = []
for m in months:
    t = month_end[m]; k = t - s
    vals = [var_by[c]['curve'][k] for c in costs]
    cur05 = var_by[0.005]['curve']
    dd = cur05[k]/np.maximum.accumulate(cur05)[k]-1
    mret = (cur05[k]/prev-1) if prev is not None else float('nan')
    row = (m, days[t], vals[0], vals[1], vals[2], base_by[0.005]['curve'][k], ew_elig[k], ew_full[k], mret, dd)
    monthly_rows.append(row)
    print(f"MONTH {m} {days[t]} {vals[0]:.4f} {vals[1]:.4f} {vals[2]:.4f} {base_by[0.005]['curve'][k]:.4f} {ew_elig[k]:.4f} {ew_full[k]:.4f} {mret:+.4f} {dd:.4f}" if prev is not None else
          f"MONTH {m} {days[t]} {vals[0]:.4f} {vals[1]:.4f} {vals[2]:.4f} {base_by[0.005]['curve'][k]:.4f} {ew_elig[k]:.4f} {ew_full[k]:.4f} nan {dd:.4f}")
    prev = cur05[k]

# 逐年 (年末月末值 / 上年末月末值; 2021年以窗口首日曲线值1.0为基? 曲线首日非1, 故2021用12月末/曲线首日并注明)
print("YEARLY_TABLE year year_end_day var_0.25 var_0.5 var_1.0 base_0.5 ew_elig ew_fullmain var05_yret ewelig_yret ewfull_yret")
prev_row = None
for y in range(2021, 2027):
    ms = [r for r in monthly_rows if r[0].startswith(str(y))]
    r = ms[-1]
    if prev_row is None:
        # 基期=窗口首日 (2021-01-04) 各曲线值
        base_vals = [var_by[c]['curve'][0] for c in costs] + [ew_elig[0], ew_full[0]]
        yret05 = r[3]/base_vals[1]-1; yret_e = r[6]/base_vals[3]-1; yret_f = r[7]/base_vals[4]-1
    else:
        yret05 = r[3]/prev_row[3]-1; yret_e = r[6]/prev_row[6]-1; yret_f = r[7]/prev_row[7]-1
    print(f"YEAR {y} {r[1]} {r[2]:.4f} {r[3]:.4f} {r[4]:.4f} {r[5]:.4f} {r[6]:.4f} {r[7]:.4f} {yret05:+.4f} {yret_e:+.4f} {yret_f:+.4f}")
    prev_row = r

# 回撤细节: 中位曲线最大回撤区间 (0.5%变体 + 三档)
for cost in costs:
    cur = var_by[cost]['curve']; dd_arr = cur/np.maximum.accumulate(cur)-1
    kmin = int(np.argmin(dd_arr)); kpeak = int(np.argmax(cur[:kmin+1]))
    print(f"DRAWDOWN variant cost={cost:.4f} curve_mdd={dd_arr[kmin]:.4f} peak_day={days[s+kpeak]} peak_val={cur[kpeak]:.4f} trough_day={days[s+kmin]} trough_val={cur[kmin]:.4f} dd_seedmed={var_by[cost]['dd']:.4f}")
for lab, nav in [('ew_elig', ew_elig), ('ew_fullmain', ew_full)]:
    dd_arr = nav/np.maximum.accumulate(nav)-1; kmin = int(np.argmin(dd_arr)); kpeak = int(np.argmax(nav[:kmin+1]))
    print(f"DRAWDOWN {lab} curve_mdd={dd_arr[kmin]:.4f} peak_day={days[s+kpeak]} trough_day={days[s+kmin]}")

# ---------- 按周 t ----------
def weekly_logrets(curve):
    # curve indexed k=0..e-s aligned to days[s..e]; ISO周取周内最后交易日值, 差分对数
    wk = {}
    for k in range(len(curve)):
        key = datetime.date.fromisoformat(days[s+k]).isocalendar()[:2]; wk[key] = curve[k]
    vals = np.array([wk[k] for k in sorted(wk)])
    return np.diff(np.log(vals))
for lab, bench in [('elig', ew_elig), ('fullmain', ew_full)]:
    w_b = weekly_logrets(bench)
    for cost in costs:
        w_s = weekly_logrets(var_by[cost]['curve'])
        m = min(len(w_s), len(w_b)); diff = w_s[:m]-w_b[:m]
        tstat = diff.mean()/(diff.std(ddof=1)/math.sqrt(m)); pval = math.erfc(abs(tstat)/math.sqrt(2))
        print(f"WEEKLY variant cost={cost:.4f} vs ew_{lab} n={m} strat_mean={w_s[:m].mean():.5f} bench_mean={w_b[:m].mean():.5f} excess={diff.mean():.5f} excess_sd={diff.std(ddof=1):.5f} t={tstat:.4f} p~{pval:.4f}")
    w_s = weekly_logrets(base_by[0.005]['curve']); m = min(len(w_s), len(w_b)); diff = w_s[:m]-w_b[:m]
    tstat = diff.mean()/(diff.std(ddof=1)/math.sqrt(m)); pval = math.erfc(abs(tstat)/math.sqrt(2))
    print(f"WEEKLY baseline cost=0.0050 vs ew_{lab} n={m} excess={diff.mean():.5f} t={tstat:.4f} p~{pval:.4f}")

print("NOTE in_sample_only=1 true_oos=0 formal_pass_this_item=0 (no new gate judgement; 3071 formal_pass=1 stands as its own item)")
print("TRIALS configs=0 new (descriptive monthly path of frozen 3071 variant/baseline, 3 cost columns)")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
