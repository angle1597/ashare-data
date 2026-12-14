#!/usr/bin/env python3
"""4013 冷门池交易日历效应: 3071爆发日>20不进槽变体实际入场笔按入场日星期/月初月末分组, 扣0.5%.
冻结引擎逐字参考 helper-0517-1215/4002_逐月净值/run.py (源 ref3071/run.py):
信号层+8槽等权+持10日+T+1收盘买+成本往返比例+30种子0-29. 先复现变体中位2.7307/基线2.3811, 不过停.
分组: 30种子全部已平仓笔池化 (非字典序单路径), 按入场日星期一~五、月初(该月前3个交易日)/
月末(后3个交易日)/月中分组; 净收益=粗复权持有收益-0.005. 笔数/净均值/中位/胜率/t.
注意池化笔跨种子重复、同种子内持仓重叠, 池化t为名义值(依赖未校正); 另报种子层t(30个种子组均值).
不新增过滤规则. 试验计数=分组描述0新配置. formal_pass=0. paper only.
机制: 日历效应若真, 须有周末信息累积/月末机构调仓等强制流; 本池持10日跨两周, 入场星期
对持有窗口构成影响被稀释, 先验大概率噪声, 分组只作描述不作规则.
"""
import sys, os, math, datetime, time
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pathlib
from collections import defaultdict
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

# ---------- 冷门引擎信号层 (4002/ref3071 verbatim) ----------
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

# ---------- 组合引擎 (4002/ref3071 verbatim) ----------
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
print(f"BASELINE_REPLICA med={base05['med']:.4f} p10={base05['p10']:.4f} p90={base05['p90']:.4f} dd_seedmed={base05['dd']:.4f} curve_dd={base05['curve_dd']:.4f} target=2.3811")
print(f"VARIANT_REPLICA med={var05['med']:.4f} p10={var05['p10']:.4f} p90={var05['p90']:.4f} dd_seedmed={var05['dd']:.4f} curve_dd={var05['curve_dd']:.4f} target=2.7307")
assert abs(base05['med'] - 2.3811) < 0.00005, "baseline replica failed, stop"
assert abs(var05['med'] - 2.7307) < 0.00005, "variant replica failed, stop"
print("REPLICA_OK baseline=2.3811 variant=2.7307")

# ---------- 固定表素材: 三档成本/等权/两段/逐年/周t ----------
def ew_curve(univ_fn):
    daily = np.zeros(e-s+1); ns = []
    for k, t in enumerate(range(s, e+1)):
        ii = np.where(univ_fn(t))[0]; ns.append(len(ii))
        daily[k] = Rc[t, ii].mean() if len(ii) else 0.0
    return np.cumprod(1+daily), daily, float(np.median(ns))
ew_elig, _, ew_elig_n = ew_curve(lambda t: elig[t])
print(f"EW elig terminal={ew_elig[-1]:.4f} curve_dd={float((ew_elig/np.maximum.accumulate(ew_elig)-1).min()):.4f} n_per_day_median={ew_elig_n:.0f}")

costs = [0.0025, 0.005, 0.01]
var_by = {}
for cost in costs:
    var_by[cost] = var05 if cost == 0.005 else stats(seeds, cost, s, e, cand_v, P_coarse)
    v = var_by[cost]
    print(f"COST {cost:.4f} variant_med={v['med']:.4f} p10={v['p10']:.4f} p90={v['p90']:.4f} curve_dd={v['curve_dd']:.4f} dd_seedmed={v['dd']:.4f} trades_med={v['ntr']:.0f}")
print(f"CONTROL baseline05_med={base05['med']:.4f} diff_variant_minus_baseline={var05['med']-base05['med']:+.4f} variant_excess_vs_ewelig={var05['med']/ew_elig[-1]-1:+.4f}")

# 两段: 中位曲线截面 (非独立重跑), 分界2023年末/2024年初
cur = var05['curve']
k23 = max(k for k in range(e-s+1) if days[s+k] <= '2023-12-31')
print(f"SEGMENTS seg1 {days[s]}..{days[s+k23]} curve_ratio={cur[k23]/cur[0]:.4f} (curve_start={cur[0]:.4f} curve_mid={cur[k23]:.4f}) seg2 {days[s+k23+1]}..{days[e]} curve_ratio={cur[-1]/cur[k23]:.4f} note=median_curve_section_not_independent_rerun")

# 逐年: 年末月末中位曲线值比 (2021以窗口首日曲线值为基)
month_end = {}
for t in range(s, e+1):
    month_end[days[t][:7]] = t
prev = None
for y in range(2021, 2027):
    ms = sorted(m for m in month_end if m.startswith(str(y)))
    t = month_end[ms[-1]]; val = cur[t-s]
    base = cur[0] if prev is None else prev
    print(f"YEAR {y} end_day={days[t]} curve={val:.4f} yret={val/base-1:+.4f}")
    prev = val

def weekly_logrets(curve):
    wk = {}
    for k in range(len(curve)):
        key = datetime.date.fromisoformat(days[s+k]).isocalendar()[:2]; wk[key] = curve[k]
    vals = np.array([wk[k] for k in sorted(wk)])
    return np.diff(np.log(vals))
w_b = weekly_logrets(ew_elig)
for lab, curve in [('variant05', var05['curve']), ('baseline05', base05['curve'])]:
    w_s = weekly_logrets(curve); m = min(len(w_s), len(w_b)); diff = w_s[:m]-w_b[:m]
    tstat = diff.mean()/(diff.std(ddof=1)/math.sqrt(m)); pval = math.erfc(abs(tstat)/math.sqrt(2))
    print(f"WEEKLY {lab} vs ew_elig n={m} excess_mean={diff.mean():.5f} excess_sd={diff.std(ddof=1):.5f} t={tstat:.4f} p~{pval:.4f}")

# ---------- 日历分组: 30种子变体已平仓笔池化, 扣0.5% ----------
# 月内交易日序: 用全数据交易日历 days (含窗口外), 每月交易日列表
month_days = defaultdict(list)
for t, dstr in enumerate(days):
    month_days[dstr[:7]].append(t)
def month_pos(t):
    lst = month_days[days[t][:7]]; idx = lst.index(t)
    if idx < 3: return 'month_start_first3'
    if idx >= len(lst)-3: return 'month_end_last3'
    return 'month_mid'
WD = ['Mon','Tue','Wed','Thu','Fri','Sat','Sun']
all_trades = []  # (seed, ent_t, exit_t, sym_idx, gross, net)
open_n = 0
for sd in seeds:
    eq, tr, _, open_pos = run(sd, 0.005, s, e, cand_v, P_coarse)
    open_n += len(open_pos)
    for (ent, ext, i, r, net, cap_ent) in tr:
        all_trades.append((sd, ent, ext, i, r, net))
nets = np.array([x[5] for x in all_trades])
print(f"TRADES pooled_closed_n={len(all_trades)} per_seed_median={np.median([sum(1 for x in all_trades if x[0]==sd) for sd in seeds]):.0f} open_at_end_total_across_seeds={open_n} (open excluded from grouping)")
print(f"TRADES_ALL net_mean={nets.mean():+.5f} net_median={np.median(nets):+.5f} winrate={np.mean(nets>0):.4f} sd={nets.std(ddof=1):.5f} gross_mean={np.mean([x[4] for x in all_trades]):+.5f}")
ent_weekdays = [datetime.date.fromisoformat(days[x[1]]).weekday() for x in all_trades]
print(f"TRADES_UNIQUE unique_entry_sym_pairs={len(set((x[1],x[3]) for x in all_trades))} unique_entry_days={len(set(x[1] for x in all_trades))} pooled_over_unique={len(all_trades)/len(set((x[1],x[3]) for x in all_trades)):.2f}")
print(f"ENTRY_WEEKDAY_CHECK weekend_entries={sum(1 for w in ent_weekdays if w>=5)} entry_day_range={days[min(x[1] for x in all_trades)]}..{days[max(x[1] for x in all_trades)]}")

def group_report(title, key_fn, order):
    print(f"GROUP_TABLE {title}")
    means = {}
    for g in order:
        rows = [x for x in all_trades if key_fn(x) == g]
        a = np.array([x[5] for x in rows]); n = len(a)
        if n == 0:
            print(f"GROUP {title} {g} n=0"); continue
        mean, med, sd = a.mean(), np.median(a), a.std(ddof=1)
        t_pool = mean/(sd/math.sqrt(n)); p_pool = math.erfc(abs(t_pool)/math.sqrt(2))
        # 种子层: 每种子组内均值, 30个值做t
        seed_means = []
        for sd_ in seeds:
            aa = np.array([x[5] for x in rows if x[0] == sd_])
            if len(aa): seed_means.append(aa.mean())
        sm = np.array(seed_means)
        t_seed = sm.mean()/(sm.std(ddof=1)/math.sqrt(len(sm))) if len(sm) > 1 and sm.std(ddof=1) > 0 else float('nan')
        means[g] = mean
        rest = np.array([x[5] for x in all_trades if key_fn(x) != g])
        diff_rest = mean - rest.mean()
        se_welch = math.sqrt(sd**2/n + rest.std(ddof=1)**2/len(rest))
        t_diff = diff_rest/se_welch
        zero_frac = float(np.mean(np.abs(a + 0.005) < 1e-12))
        print(f"GROUP {title} {g} n={n} share={n/len(all_trades):.4f} net_mean={mean:+.5f} net_median={med:+.5f} winrate={np.mean(a>0):.4f} sd={sd:.5f} t_pooled_nominal={t_pool:.4f} p_pooled_nominal~{p_pool:.4f} seed_mean_of_means={sm.mean():+.5f} seed_sd={sm.std(ddof=1):.5f} t_seed30={t_seed:.4f} n_seeds={len(sm)} diff_vs_rest={diff_rest:+.5f} t_diff_welch_nominal={t_diff:.4f} zero_gross_frac={zero_frac:.4f}")
    if means:
        gmax = max(means, key=means.get); gmin = min(means, key=means.get)
        print(f"GROUP_RANGE {title} max={gmax} {means[gmax]:+.5f} min={gmin} {means[gmin]:+.5f} range={means[gmax]-means[gmin]:.5f}")

group_report('weekday', lambda x: WD[datetime.date.fromisoformat(days[x[1]]).weekday()], WD[:5])
group_report('monthpos', lambda x: month_pos(x[1]), ['month_start_first3','month_mid','month_end_last3'])

# 稳定性描述: 星期组均值分两段 (入场<2024 / >=2024), 只看形态是否同向, 不作规则
for lab, cond in [('seg1_entry_lt2024', lambda x: days[x[1]] < '2024-01-01'),
                  ('seg2_entry_ge2024', lambda x: days[x[1]] >= '2024-01-01')]:
    parts = []
    for g in WD[:5]:
        a = np.array([x[5] for x in all_trades if cond(x) and WD[datetime.date.fromisoformat(days[x[1]]).weekday()] == g])
        parts.append(f"{g}:n={len(a)},mean={a.mean():+.5f}")
    a_all = np.array([x[5] for x in all_trades if cond(x)])
    print(f"WEEKDAY_SEGMENT {lab} all_n={len(a_all)} all_mean={a_all.mean():+.5f} " + " ".join(parts))
for lab, cond in [('seg1_entry_lt2024', lambda x: days[x[1]] < '2024-01-01'),
                  ('seg2_entry_ge2024', lambda x: days[x[1]] >= '2024-01-01')]:
    parts = []
    for g in ['month_start_first3','month_mid','month_end_last3']:
        a = np.array([x[5] for x in all_trades if cond(x) and month_pos(x[1]) == g])
        parts.append(f"{g}:n={len(a)},mean={a.mean():+.5f}")
    print(f"MONTHPOS_SEGMENT {lab} " + " ".join(parts))

print("MULTIPLE_COMPARISON groups=8 (5 weekday + 3 monthpos, two overlapping partitions of same trades) bonferroni_alpha_0.05/8=0.00625 nominal_|t|_threshold~2.73; pooled t inflated by cross-seed duplication and overlapping 10d holds, seed30 t still shares same market period; any single-group 'significance' is not a rule")
print("NOTE no_new_filter=1 descriptive_grouping_only=1 in_sample_only=1 true_oos=0 rolling_oos_not_done=descriptive calendar split of frozen in-sample trades, no candidate rule to validate; adding calendar filter would be new config requiring preregistration")
print("TRIALS configs=0 new (grouping description of frozen 3071 variant trades, 8 groups reported in full)")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
