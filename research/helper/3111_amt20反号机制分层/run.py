#!/usr/bin/env python3
"""3111 amt20反号机制分层 (只检验机制不调参).
3106剔爆发amt20强度五分位组前向10日收益逐年与pooled.
引擎/口径/候选/强度/前向收益定义逐字复用3106 (复制改分析段).
复现assert: 剔爆发amt20 pooled +0.0081、全池-0.0461、逐年值、n=6385/8420等.
分位切法(主口径): pooled切点——剔爆发6385个候选amt20强度sa=1-Pamt的20/40/60/80分位为切点,
Q1=sa最低五分之一 ... Q5=sa最高(成交额最冷); 逐年表套用同一组pooled切点(逐年n不等).
对照口径: 逐年内切——每年内按sa秩等分五组(每组约当年n/5), 只报Q1..Q5均值与Q5-Q1作对照.
分析写死全报: 每组n/前向10日净收益均值/中位/胜率, 逐年2021-2026+pooled; Q5-Q1逐年+pooled;
单调性(相邻4步递增/递减计数, 以组均值为准); 与3106 amt20 Spearman逐年对照.
不调参不新增过滤不设计排序. 候选同日相关、10日窗口重叠, 不作显著性断言. formal_pass=0.
"""
import sys, os, math, time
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
is_sh = np.array([s.startswith('sh') for s in syms])

# ---------- 冷门引擎信号层 (3093 verbatim, pct 改存矩阵) ----------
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
Pr20 = pct(r20); Pamt = pct(amt20); Poff = pct(off60)
mask = elig & (Pr20 > 0.6) & (Pamt <= 0.2) & (Poff <= 0.2)
P_coarse = np.cumprod(1+Rc, axis=0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} cand_total={int(cn.sum())}")

# ---------- 组合引擎 (3093 verbatim) ----------
def cand_lists(s_, e_, univ=None, random=False, skip_burst=False):
    out = {}
    for t in range(s_, e_):
        if skip_burst and int(mask[t-1].sum()) > 20: continue
        mm = (elig[t] & traded[t] & ~luS[t]) if random else (mask[t-1] & traded[t] & elig[t] & ~luS[t])
        if univ is not None: mm = mm & univ
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat, record=False, deterministic=False):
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
                if deterministic:
                    pick = sorted(cl, key=lambda i: syms[i])[:len(free)]
                else:
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
            if record:
                picks_log.append((t, len(cands[t]), len(cl), len(free), len(pick),
                                  tuple(int(i) for i in pick), tuple(sorted(int(h) for h in held))))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    open_pos = [(int(ent[j]), int(hold[j]), float(cap_ent[j]),
                 float(Pmat[e_, hold[j]]/Pmat[ent[j], hold[j]]-1))
                for j in range(K) if hold[j] >= 0]
    return eq, trades, picks_log, open_pos

cand_v = cand_lists(s, e, skip_burst=True)
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} cand_on_burst={int(sum(int(mask[t].sum()) for t in burst_sig))}")

# ---------- 复现 (assert 不过即停) ----------
eq, trades, log, open_pos = run(0, 0.005, s, e, cand_v, P_coarse, record=True, deterministic=True)
term = float(eq[-1]); dd = float(np.min(eq/np.maximum.accumulate(eq)-1))
entries = [(x[0], x[2]) for x in trades] + [(x[0], x[1]) for x in open_pos]
sh_share = float(np.mean([is_sh[i] for _, i in entries]))
print(f"DET_FULL term={term:.4f} dd={dd:.4f} trades={len(trades)} open_at_end={len(open_pos)} entries={len(entries)} entry_sh_share={sh_share:.4f} target_term=2.3442 target_sh=0.7152 target_n=913 target_closed=910")
assert abs(term - 2.3442) < 0.00005 and abs(sh_share - 0.7152) < 0.00005 and len(entries) == 913 and len(trades) == 910, "replica failed, stop"
print("REPLICA_OK term=2.3442 sh_share=0.7152 entries=913 closed=910")

# ---------- 3096: 候选池与前向收益 ----------
def fwd_net_sig(t, i):
    """T信号, T+1收盘买, T+11起首个可卖日收盘卖, 扣0.5%; T+11>e 返回 None."""
    ent = t + 1
    if ent + 10 > e: return None
    x = ent + 10
    while x < e and not (traded[x, i] and not dnS[x, i]): x += 1
    return float(P_coarse[x, i]/P_coarse[ent, i] - 1 - 0.005)

recs = []  # t, i, burst, executable, s_r, s_amt, s_off, comp, fwd
n_immature = 0; n_cand_all = 0
for t in sig:
    ii = np.where(mask[t])[0]
    burst = len(ii) > 20
    for i in ii:
        i = int(i); n_cand_all += 1
        r = fwd_net_sig(t, i)
        if r is None:
            n_immature += 1; continue
        ent = t + 1
        executable = bool(traded[ent, i] and elig[ent, i] and not luS[ent, i])
        sr = float(Pr20[t, i]); sa = 1.0 - float(Pamt[t, i]); so = 1.0 - float(Poff[t, i])
        recs.append(dict(t=t, i=i, yr=int(days[t][:4]), burst=burst, exe=executable,
                         sr=sr, sa=sa, so=so, comp=(sr+sa+so)/3.0, fwd=r))
print(f"CAND_POOL signal_candidates={n_cand_all} matured={len(recs)} immature_excluded={n_immature} "
      f"burst_candidates={sum(x['burst'] for x in recs)} nonburst={sum(not x['burst'] for x in recs)} "
      f"executable_T1={sum(x['exe'] for x in recs)} nonexecutable_T1={sum(not x['exe'] for x in recs)}")

def avg_rank(a):
    a = np.asarray(a, float); order = np.argsort(a, kind='mergesort')
    ranks = np.empty(len(a), float); ranks[order] = np.arange(len(a), dtype=float)
    # 平均并列秩
    sa = a[order]; i = 0
    while i < len(a):
        j = i
        while j + 1 < len(a) and sa[j+1] == sa[i]: j += 1
        if j > i: ranks[order[i:j+1]] = (i + j) / 2.0
        i = j + 1
    return ranks

def spearman(x, y):
    if len(x) < 3: return float('nan')
    rx, ry = avg_rank(x), avg_rank(y)
    if rx.std() == 0 or ry.std() == 0: return float('nan')
    return float(np.corrcoef(rx, ry)[0, 1])

def stats(a):
    a = np.asarray(a, float)
    return len(a), float(a.mean()), float(np.median(a)), float(np.mean(a > 0))

# ---------- 3101: 复现assert (3096 output四位小数) ----------
def sp(sub, key):
    return spearman([x[key] for x in sub], [x['fwd'] for x in sub])

nonburst = [x for x in recs if not x['burst']]
burst = [x for x in recs if x['burst']]
comp_all = sp(recs, 'comp'); comp_nb = sp(nonburst, 'comp')
burst_mean = float(np.mean([x['fwd'] for x in burst]))
print(f"REPLICA3101 n_all={len(recs)} comp_spearman_all={comp_all:+.4f} target=-0.1080 "
      f"comp_spearman_nonburst={comp_nb:+.4f} target=-0.0430 "
      f"burst_fwd_mean={burst_mean:+.4f} target=-0.0403 n_burst={len(burst)} n_nonburst={len(nonburst)}")
assert len(recs) == 8420
assert abs(comp_all - (-0.1080)) < 0.00005, "comp spearman replica failed"
assert abs(comp_nb - (-0.0430)) < 0.00005, "nonburst spearman replica failed"
assert abs(burst_mean - (-0.0403)) < 0.00005, "burst mean replica failed"
print("REPLICA3101_OK n=8420 comp=-0.1080 nonburst_comp=-0.0430 burst_fwd_mean=-0.0403")

# ---------- 3111 复现assert: 3106 amt20关键数 ----------
years = list(range(2021, 2027))
AMT_NB_YR = {2021:-0.0081, 2022:0.0008, 2023:-0.0306, 2024:0.0195, 2025:0.0684, 2026:-0.0149}
AMT_ALL_YR = {2021:-0.0081, 2022:0.0008, 2023:-0.0337, 2024:-0.0603, 2025:0.0756, 2026:-0.0403}
N_NB_YR = {2021:728, 2022:1424, 2023:1178, 2024:893, 2025:1313, 2026:849}
N_ALL_YR = {2021:728, 2022:1445, 2023:1200, 2024:2783, 2025:1360, 2026:904}
pa_nb, pa_all = sp(nonburst, 'sa'), sp(recs, 'sa')
print(f"REPLICA3106 amt20_pooled_nonburst={pa_nb:+.4f} target=+0.0081 amt20_pooled_all={pa_all:+.4f} target=-0.0461 n_nonburst={len(nonburst)} n_all={len(recs)}")
assert len(nonburst) == 6385 and len(recs) == 8420
assert abs(pa_nb - 0.0081) < 0.00005 and abs(pa_all - (-0.0461)) < 0.00005, "amt20 pooled replica failed"
for y in years:
    sub = [x for x in recs if x['yr'] == y]; nb = [x for x in sub if not x['burst']]
    v_nb, v_all = sp(nb, 'sa'), sp(sub, 'sa')
    print(f"REPLICA3106_YEAR {y} amt20_nonburst={v_nb:+.4f} target={AMT_NB_YR[y]:+.4f} amt20_all={v_all:+.4f} target_all={AMT_ALL_YR[y]:+.4f} n_nonburst={len(nb)} n_all={len(sub)}")
    assert len(nb) == N_NB_YR[y] and len(sub) == N_ALL_YR[y]
    assert abs(v_nb - AMT_NB_YR[y]) < 0.00005 and abs(v_all - AMT_ALL_YR[y]) < 0.00005, f"amt20 yearly replica failed {y}"
print("REPLICA3106_OK amt20_pooled_nonburst=+0.0081 amt20_pooled_all=-0.0461 n_nonburst=6385 n_all=8420 yearly_ok=6/6")

# ---------- 3111 分析: amt20强度五分位 (pooled切点主口径) ----------
sa_all = np.array([x['sa'] for x in nonburst])
cuts = np.quantile(sa_all, [0.2, 0.4, 0.6, 0.8])
print(f"SA_RANGE nonburst sa_min={sa_all.min():.4f} sa_max={sa_all.max():.4f} sa_median={np.median(sa_all):.4f} (sa=1-Pamt, 候选Pamt<=0.2故sa>=0.8)")
print("CUTS pooled_quintile_cuts " + " ".join(f"c{int(q*100)}={c:.4f}" for q, c in zip([0.2,0.4,0.6,0.8], cuts)))
print("CUT_RULE Q1: sa<=c20; Q2: c20<sa<=c40; Q3: c40<sa<=c60; Q4: c60<sa<=c80; Q5: sa>c80 (Q5=amt20强度最高=成交额最冷)")
def q_of(sa):
    return int(np.searchsorted(cuts, sa, side='left'))  # 0..4
for x in nonburst:
    x['q'] = q_of(x['sa'])

def grp_line(tag, sub):
    """sub: list of recs with q; 打印Q1-Q5 n/mean/median/win + Q5-Q1 + 单调性; 返回means list"""
    means = []
    for q in range(5):
        g = [x['fwd'] for x in sub if x['q'] == q]
        if g:
            n, m, med, wr = stats(g)
        else:
            n, m, med, wr = 0, float('nan'), float('nan'), float('nan')
        means.append(m)
        print(f"{tag} Q{q+1} n={n} mean={m:+.4f} median={med:+.4f} win={wr:.4f}")
    steps = [means[i+1]-means[i] for i in range(4)]
    up = sum(1 for d in steps if d > 0); dn = sum(1 for d in steps if d < 0)
    print(f"{tag} Q5minusQ1 mean_diff={means[4]-means[0]:+.4f} steps=" + ",".join(f"{d:+.4f}" for d in steps) +
          f" up_steps={up}/4 down_steps={dn}/4 monotone_up={'YES' if up==4 else 'NO'} monotone_down={'YES' if dn==4 else 'NO'}")
    return means

print("== POOLED_QUINTILE pooled切点 pooled五分位 (剔爆发) ==")
pooled_means = grp_line("POOLED", nonburst)
print(f"POOLED total_n={len(nonburst)} overall_mean={np.mean([x['fwd'] for x in nonburst]):+.4f} overall_median={np.median([x['fwd'] for x in nonburst]):+.4f} overall_win={np.mean([x['fwd']>0 for x in nonburst]):.4f}")
print("== YEARLY_QUINTILE_POOLEDCUTS pooled切点逐年套用 ==")
yr_means = {}
for y in years:
    sub = [x for x in nonburst if x['yr'] == y]
    print(f"-- {y} n={len(sub)} amt20_spearman_nonburst={sp(sub,'sa'):+.4f} --")
    yr_means[y] = grp_line(f"YR{y}", sub)

print("== WITHIN_YEAR_QUINTILE 对照: 逐年内按sa秩等分五组 (只报均值/Q5-Q1/单调步) ==")
for y in years:
    sub = sorted([x for x in nonburst if x['yr'] == y], key=lambda x: x['sa'])
    n = len(sub); means = []; ns = []
    for q in range(5):
        g = [sub[i]['fwd'] for i in range(n) if min(i*5//n, 4) == q]
        ns.append(len(g)); means.append(float(np.mean(g)))
    steps = [means[i+1]-means[i] for i in range(4)]
    up = sum(1 for d in steps if d > 0)
    print(f"WITHIN {y} ns={ns} means=" + ",".join(f"{m:+.4f}" for m in means) +
          f" Q5minusQ1={means[4]-means[0]:+.4f} up_steps={up}/4")
# pooled内切对照即pooled切点本身(近似等分), 不重复

print("== SPEARMAN_VS_QUINTILE 对照汇总: 3106 amt20 Spearman vs 五分位Q5-Q1 (pooled切点) ==")
for y in years:
    sub = [x for x in nonburst if x['yr'] == y]
    print(f"CMP {y} spearman={sp(sub,'sa'):+.4f} Q5minusQ1={yr_means[y][4]-yr_means[y][0]:+.4f} "
          f"Qmeans=" + ",".join(f"{m:+.4f}" for m in yr_means[y]))
print(f"CMP pooled spearman={pa_nb:+.4f} (all_pool={pa_all:+.4f}) Q5minusQ1={pooled_means[4]-pooled_means[0]:+.4f} "
      f"Qmeans=" + ",".join(f"{m:+.4f}" for m in pooled_means))
print("NOTE candidates same-day correlated and 10d windows overlap; no significance claim")
print("NOTE 不调参不新增过滤不设计排序; 五分位为描述性机制分层")
print("TRIALS count=1 (本机制检验一项; 不调参/不新增过滤)")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
