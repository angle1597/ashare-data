#!/usr/bin/env python3
"""3077 爆发日不进槽留一簇检验 (预注册归因): paper only.
引擎逐字复用3071/3068/3061粗复权口径 (见3071 run.py): 主板前缀, 上市>=120日,
价>=3, PIT逐日isST剔除, 近60日无|单日收益|>25%, 候选=20日涨幅分位>0.6+
20日均成交额分位<=0.2+相对60日高回撤分位<=0.2; T日信号, T+1收盘买
(复核资格/有成交/非封涨停), 8槽等权, 持10日收盘卖, 封跌停/停牌顺延,
成本0.5%往返, 30种子0-29. 爆发日=信号日候选数mask[T].sum()>20 (3068/3071冻结定义).
唯一改动: 跳过集合按信号日年份拆三格归因 -- 仅跳非2024爆发日(6日) /
仅跳2024爆发日(36日) / 全跳(42日=3071变体); 跳过=入场日T+1不进槽, 空槽留现金,
已持仓照常, 不顺延补买. 先复现基线2.3811与全跳2.7307, 复现不了停下(assert).
只归因不扫阈值, 不产生新候选, formal_pass=0 固定. 归因格数=3, 全报不挑.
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

# ---------- 冷门引擎信号层 (3061 verbatim) ----------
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
lastdigit = np.array([int(s[-1]) for s in syms])

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
# 信号日 = s..e-1 (入场 s+1..e), 与3061 cn口径一致
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f} cand_total={int(cn.sum())} cand_max={int(cn.max())} cand_p90={np.percentile(cn,90):.1f} cand_p99={np.percentile(cn,99):.1f}")
print(f"REPLICA_CHECK cand_median_target=4.0 cand_mean_target=5.89 zero_target=203/1430")

# ---------- 组合引擎 (3061 verbatim + 归因记录) ----------
def cand_lists(s_, e_, univ=None, random=False, skip_mode=None):
    # skip_mode: None=基线; 'non2024'=仅跳非2024爆发日; '2024'=仅跳2024爆发日; 'all'=全跳(3071变体)
    out = {}
    for t in range(s_, e_):
        if skip_mode and int(mask[t-1].sum()) > 20:
            y = days[t-1][:4]
            if skip_mode == 'all' or (skip_mode == '2024' and y == '2024') or (skip_mode == 'non2024' and y != '2024'):
                continue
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
    terms = np.array(terms)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                ntr=float(np.median(ntr)), curve=np.median(curves, axis=0), terms=terms)

def bootstrap_p10(trades, cost, nb=500):
    f = np.array([1+t[3]-cost for t in trades]); n = len(f)
    if n < 16: return float('nan')
    rng = np.random.default_rng(7); out = []; per = n//8
    for _ in range(nb):
        samp = rng.choice(f, size=per*8, replace=True).reshape(8, per)
        out.append(np.prod(samp, axis=1).mean())
    return float(np.percentile(out, 10))


seeds = list(range(30))
MODES = [None, 'non2024', '2024', 'all']
LAB = {None: 'baseline', 'non2024': 'skip_non2024_only', '2024': 'skip_2024_only', 'all': 'skip_all'}
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
b24 = [t for t in burst_sig if days[t][:4] == '2024']
bnon = [t for t in burst_sig if days[t][:4] != '2024']
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} share={len(burst_sig)/len(sig):.4f} y2024={len(b24)} non2024={len(bnon)} cand_on_burst={int(sum(int(mask[t].sum()) for t in burst_sig))} cand_2024={int(sum(int(mask[t].sum()) for t in b24))} cand_non2024={int(sum(int(mask[t].sum()) for t in bnon))}")
print("BURST_NON2024 " + " ".join(f"{days[t]}:{int(mask[t].sum())}" for t in bnon))
print("BURST_2024 " + " ".join(f"{days[t]}:{int(mask[t].sum())}" for t in b24))
assert len(burst_sig) == 42 and len(b24) == 36 and len(bnon) == 6

def seg_bounds(a, b):
    ss = days.index(next(x for x in days if x >= a)); ee = max(i for i, x in enumerate(days) if x <= b)
    return ss, ee

def run_mode(mode, s_=None, e_=None, univ=None):
    s_ = s if s_ is None else s_; e_ = e if e_ is None else e_
    return stats(seeds, 0.005, s_, e_, cand_lists(s_, e_, univ=univ, skip_mode=mode), P_coarse)

# ---------- 复现先行: 基线 + 全跳 (3071变体), 不过停下 ----------
full = {}
for mode in MODES:
    full[mode] = run_mode(mode)
base, var = full[None], full['all']
print(f"BASELINE_REPLICA med={base['med']:.4f} p10={base['p10']:.4f} p90={base['p90']:.4f} dd_med={base['dd']:.4f} trades_med={base['ntr']:.0f} target=2.3811")
assert abs(base['med'] - 2.3811) < 0.00005, "baseline replica failed, stop"
print(f"SKIP_ALL_REPLICA med={var['med']:.4f} p10={var['p10']:.4f} p90={var['p90']:.4f} dd_med={var['dd']:.4f} trades_med={var['ntr']:.0f} target=2.7307")
assert abs(var['med'] - 2.7307) < 0.0001, "3071 variant replica failed, stop"

# ---------- 三格终值 (全期) + 种子配对 ----------
for mode in MODES:
    r = full[mode]
    paired = r['terms'] / base['terms']
    print(f"FULL {LAB[mode]} med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} dd_med={r['dd']:.4f} trades_med={r['ntr']:.0f} diff_vs_base={r['med']-base['med']:+.4f} ratio_med={r['med']/base['med']:.4f} log_gain={math.log(r['med']/base['med']):+.4f} paired_ratio_med={float(np.median(paired)):.4f} paired_ratio_p10={float(np.percentile(paired,10)):.4f} seeds_above_base={int((paired>1).sum())}/30")

# 留一簇分解 (对数增益可加): 全跳 = 仅2024 + 仅非2024 + 交互(槽位再配置/复利路径)
g_all = math.log(full['all']['med']/base['med'])
g_24 = math.log(full['2024']['med']/base['med'])
g_non = math.log(full['non2024']['med']/base['med'])
print(f"DECOMP_LOG g_all={g_all:+.4f} g_2024only={g_24:+.4f} share_of_all={g_24/g_all:.4f} g_non2024only={g_non:+.4f} share_of_all={g_non/g_all:.4f} interaction={g_all-g_24-g_non:+.4f} share_interaction={(g_all-g_24-g_non)/g_all:.4f}")
print(f"LEAVE_ONE_CLUSTER remove_2024_cluster_remaining_gain_log={g_non:+.4f} remaining_med={full['non2024']['med']:.4f} vs_base_diff={full['non2024']['med']-base['med']:+.4f} | remove_non2024_remaining_gain_log={g_24:+.4f} remaining_med={full['2024']['med']:.4f} vs_base_diff={full['2024']['med']-base['med']:+.4f}")

# ---------- 代码末位奇偶两半 (爆发日仍按全候选计数>20判定) ----------
for name, univ in [('odd', lastdigit % 2 == 1), ('even', lastdigit % 2 == 0)]:
    hb = run_mode(None, univ=univ)
    for mode in MODES:
        r = hb if mode is None else run_mode(mode, univ=univ)
        print(f"HALF {name} {LAB[mode]} med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} dd_med={r['dd']:.4f} trades_med={r['ntr']:.0f} diff_vs_half_base={r['med']-hb['med']:+.4f} log_gain={math.log(r['med']/hb['med']):+.4f}")

# ---------- 两段 (独立重跑) ----------
for lab, a, b in [('2021-23','2021-01-04','2023-12-31'), ('2024-26','2024-01-01','2026-11-30')]:
    ss, ee = seg_bounds(a, b); sb = run_mode(None, ss, ee)
    for mode in MODES:
        r = sb if mode is None else run_mode(mode, ss, ee)
        print(f"SEG {lab} {LAB[mode]} med={r['med']:.4f} p10={r['p10']:.4f} dd_med={r['dd']:.4f} diff_vs_seg_base={r['med']-sb['med']:+.4f} log_gain={math.log(r['med']/sb['med']):+.4f}")

# ---------- 逐年增益分解 (逐年独立重跑, 四格) ----------
year_log_all = {}
for y in range(2021, 2027):
    ss, ee = seg_bounds(f'{y}-01-01', f'{y}-12-31' if y < 2026 else '2026-11-30')
    yb = run_mode(None, ss, ee)
    nb = sum(1 for t in burst_sig if days[t][:4] == str(y))
    parts = []
    for mode in MODES:
        r = yb if mode is None else run_mode(mode, ss, ee)
        lg = math.log(r['med']/yb['med'])
        if mode == 'all': year_log_all[y] = lg
        parts.append(f"{LAB[mode]}_med={r['med']:.4f} diff={r['med']-yb['med']:+.4f} log={lg:+.4f}")
    print(f"YEAR {y} {days[ss]}..{days[ee]} burst_sig_days={nb} " + " | ".join(parts))
ysum = sum(year_log_all.values())
print(f"YEAR_LOG_SUM skip_all yearly_independent_log_sum={ysum:+.4f} full_period_log_gain={g_all:+.4f} gap_full_minus_yearsum={g_all-ysum:+.4f} (独立重跑逐年不加总至全期: 跨年槽位/复利路径差异) 2024_log={year_log_all[2024]:+.4f} share_of_yearsum={year_log_all[2024]/ysum if ysum else float('nan'):.4f}")
print("YEAR_LOG_ALL " + " ".join(f"{y}:{year_log_all[y]:+.4f}" for y in sorted(year_log_all)))

# ---------- 逐笔校验 seed0: 各格爆发日进槽应与跳过集合一致 ----------
for mode in MODES:
    _, tr, _, _ = run(0, 0.005, s, e, cand_lists(s, e, skip_mode=mode), P_coarse)
    e24 = sum(1 for x in tr if int(mask[x[0]-1].sum()) > 20 and days[x[0]-1][:4] == '2024')
    enon = sum(1 for x in tr if int(mask[x[0]-1].sum()) > 20 and days[x[0]-1][:4] != '2024')
    print(f"TRADE_CHECK seed0 {LAB[mode]} trades={len(tr)} burst2024_entry_trades={e24} burst_non2024_entry_trades={enon}")

print("TRIALS attribution_cells=3 preregistered (non2024-only / 2024-only / all); no threshold scan, no new candidate, all reported")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
